"""
============================================================
ingest.py — Veri Hazırlama (Indexing) Pipeline'ı
------------------------------------------------------------
Bu script, PDF yönetmelik dosyalarını okuyup parçalara böler,
vektöre çevirir ve ChromaDB'ye kaydeder.

Kullanım:
    python ingest.py
    python ingest.py --pdf data/pdfs/lisans_yonetmeligi.pdf
    python ingest.py --reset   (mevcut veritabanını sıfırlar)

Gereksinimler:
    pip install -r requirements.txt
============================================================
"""

import argparse
import re
import sys
import shutil
from pathlib import Path

from loguru import logger
from tqdm import tqdm

# LangChain bileşenleri
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter  # langchain 1.x'te ayrı pakete taşındı
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma

# Proje yapılandırması
from app.config import settings


# ============================================================
# LOGGER AYARI
# ============================================================
logger.remove()  # Varsayılan handler'ı kaldır
logger.add(
    sys.stderr,
    format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{message}</cyan>",
    level="INFO",
)
logger.add(
    "logs/ingest.log",
    rotation="1 MB",
    retention="7 days",
    level="DEBUG",
)


# ============================================================
# ADIM 1: PDF YÜKLEME
# ============================================================
def pdf_yukle(pdf_yolu: Path) -> list:
    """
    Belirtilen PDF dosyasını LangChain'in PyPDFLoader'ı ile yükler.

    Her sayfa ayrı bir Document nesnesi olarak döner.
    Document nesnesi; page_content (metin) ve metadata (kaynak, sayfa no)
    alanlarından oluşur.

    Args:
        pdf_yolu: PDF dosyasının tam yolu

    Returns:
        LangChain Document listesi
    """
    if not pdf_yolu.exists():
        logger.error(f"PDF bulunamadı: {pdf_yolu}")
        raise FileNotFoundError(f"PDF dosyası bulunamadı: {pdf_yolu}")

    logger.info(f"PDF yükleniyor: {pdf_yolu.name}")

    yukleyici = PyPDFLoader(str(pdf_yolu))
    belgeler = yukleyici.load()

    # Metadata'ya dosya adını ekle (ileride çok PDF desteğinde işe yarar)
    for belge in belgeler:
        belge.metadata["kaynak_dosya"] = pdf_yolu.name

    logger.success(f"Yüklendi: {len(belgeler)} sayfa")
    return belgeler


# ============================================================
# ADIM 2: METİN PARÇALAMA (CHUNKING)
# ============================================================
def metni_parcala(belgeler: list) -> list:
    """
    LangChain belgelerini mantıklı metin parçalarına (chunk) böler.

    --- NEDEN BU PARAMETRELER? ---

    chunk_size = 500 TOKEN (yaklaşık):
        Yönetmelik metinleri; madde, fıkra ve bent yapısındadır.
        Her madde genellikle 100–400 kelimedir. 500 karakterlik chunk,
        tek bir maddeyi veya 1-2 alt fıkrayı kapsayacak boyuttadır.
        Bu sayede LLM'e gönderilen bağlam çok geniş olmaz (maliyet/hız),
        ama anlam bütünlüğü de bozulmaz.
        → Çok küçük olsaydı (örn. 100): Cümle ortasından keser, anlamsız.
        → Çok büyük olsaydı (örn. 2000): LLM bağlamı dolup yanıltıcı olur.

    chunk_overlap = 100 TOKEN:
        İki ardışık chunk arasında 100 karakterlik örtüşme bırakırız.
        Bunun sebebi: Bir maddenin son cümlesi bir sonraki chunk'ın
        başıyla anlam bütünlüğü kuruyorsa, örtüşme sayesinde kaybolmaz.
        Soru tam iki chunk sınırına denk gelse bile doğru cevap bulunur.
        → Overlap = 0 olsaydı: Sınır noktasındaki bilgiler kaybolabilir.

    separators (ayraçlar):
        RecursiveCharacterTextSplitter önce büyük ayraçlarla (\\n\\n, \\n)
        bölmeyi dener, başaramazsa karakter bazında keser.
        Yönetmelik için öncelik sırası: paragraf > satır > boşluk > harf.

    Args:
        belgeler: PDF'den gelen LangChain Document listesi

    Returns:
        Parçalanmış Document listesi (chunk'lar)
    """
    logger.info("Metin parçalama başlıyor...")

    parcalayici = RecursiveCharacterTextSplitter(
        chunk_size=settings.CHUNK_SIZE,          # Hedef parça boyutu (karakter)
        chunk_overlap=settings.CHUNK_OVERLAP,    # Örtüşme miktarı (karakter)
        separators=[
            "\n\n",   
            "\n",     
            " ",      
            "",       
        ],
        length_function=len,  # Uzunluk ölçümü için Python'un len() fonksiyonu
    )

    parcalar = parcalayici.split_documents(belgeler)

    logger.success(f"Parçalama tamamlandı: {len(parcalar)} chunk oluşturuldu")
    logger.info(f"Ortalama chunk boyutu: ~{sum(len(p.page_content) for p in parcalar) // len(parcalar)} karakter")

    return parcalar


# ============================================================
# ADIM 2.5: MADDE NUMARASI ETİKETLEME
# ============================================================
# Yönetmelik metinlerinde maddeler "MADDE 8 – (1) ..." biçiminde geçer.
# Sadece BÜYÜK HARFLİ "MADDE" yakalanır; metin içindeki "20 nci maddede
# belirtilen" gibi küçük harfli atıflar bilinçli olarak eşleşmez.
MADDE_DESENI = re.compile(r"MADDE\s+(\d+)")


def madde_numaralarini_etiketle(parcalar: list) -> list:
    """
    Her chunk'a hangi yönetmelik maddesine ait olduğunu metadata olarak yazar.

    NEDEN GEREKLİ?
    Mimari dokümanındaki "Kaynak Gösterme" hedefi, cevabın hangi maddeden
    geldiğinin belirtilmesini gerektiriyor (örn. "Kaynak: Lisans Yönetmeliği,
    MADDE 8"). Sayfa numarası tek başına yeterli değil — bir sayfada birden
    fazla madde olabiliyor.

    NASIL ÇALIŞIR?
    Chunk'lar belge sırasına göre geldiği için, madde numarası sıralı olarak
    takip edilir:
      - Chunk içinde "MADDE N" geçiyorsa o numara(lar) kullanılır.
      - Hiç geçmiyorsa, chunk bir önceki maddenin DEVAMIDIR; son görülen
        madde numarası taşınır.
      - Chunk bir maddenin ortasında başlayıp yeni bir maddeye geçiyorsa
        aralık olarak etiketlenir (örn. "MADDE 8-9").

    Args:
        parcalar: Belge sırasına göre dizilmiş chunk listesi

    Returns:
        metadata["madde"] alanı doldurulmuş aynı liste
    """
    logger.info("Madde numaraları etiketleniyor...")

    son_madde_no = None
    etiketlenen = 0

    for parca in parcalar:
        metin = parca.page_content
        eslesmeler = MADDE_DESENI.findall(metin)

        if eslesmeler:
            ilk_no = int(eslesmeler[0])
            son_no = int(eslesmeler[-1])

            
            ilk_konum = MADDE_DESENI.search(metin).start()
            if ilk_konum > 0 and son_madde_no is not None and son_madde_no < ilk_no:
                baslangic_no = son_madde_no
            else:
                baslangic_no = ilk_no

            etiket = (
                f"MADDE {baslangic_no}"
                if baslangic_no == son_no
                else f"MADDE {baslangic_no}-{son_no}"
            )
            son_madde_no = son_no
            etiketlenen += 1
        else:
            # Devam parçası: önceki maddeye ait
            etiket = f"MADDE {son_madde_no}" if son_madde_no else "belirlenemedi"

        parca.metadata["madde"] = etiket

    logger.success(
        f"Madde etiketleme tamamlandı: {etiketlenen}/{len(parcalar)} chunk'ta "
        f"doğrudan madde başlığı bulundu, kalanlar devam parçası olarak işaretlendi"
    )
    return parcalar


# ============================================================
# ADIM 3: EMBEDDİNG MODELİ YÜKLEME
# ============================================================
def embedding_modeli_yukle() -> HuggingFaceEmbeddings:
    """
    HuggingFace'den ücretsiz bir embedding modeli yükler.

    --- MODEL SEÇİMİNİN GEREKÇESİ ---
    Kullandığımız model: sentence-transformers/all-MiniLM-L6-v2

    Avantajları:
    - Tamamen ücretsiz ve açık kaynak (Apache 2.0 lisansı)
    - İlk çalıştırmada ~80MB indirilir, sonra cache'den kullanılır
    - CPU'da bile hızlı çalışır (GPU gerekmez)
    - 384 boyutlu vektör üretir (yeterince zengin temsil)
    - Semantik benzerlik görevlerinde MTEB benchmark'ta yüksek skor
    - Çok dilli metinlerde de makul sonuç verir
    - Türkçe yönetmelik metinleri için alternatif:
      "emrecan/bert-base-turkish-cased-mean-nli-stsb-tr" (tamamen Türkçe)

    model_kwargs: Modelin CPU mi GPU mi kullanacağını belirler.
    encode_kwargs: normalize_embeddings=True ile vektörler L2 normalize
                   edilir → cosine similarity yerine dot product yeter.

    Returns:
        HuggingFaceEmbeddings nesnesi
    """
    logger.info(f"Embedding modeli yükleniyor: {settings.EMBEDDING_MODEL_NAME}")
    logger.info("İlk çalıştırmada model internetten indirilecek (~80MB)...")

    embedding = HuggingFaceEmbeddings(
        model_name=settings.EMBEDDING_MODEL_NAME,
        model_kwargs={"device": "cpu"},   # GPU varsa "cuda" yap
        encode_kwargs={"normalize_embeddings": True},
    )

    logger.success("Embedding modeli hazır!")
    return embedding


# ============================================================
# ADIM 4: CHROMADB'YE KAYDETME
# ============================================================
def chromadb_kaydet(parcalar: list, embedding: HuggingFaceEmbeddings) -> Chroma:
    """
    Metin parçalarını vektöre çevirip ChromaDB'ye kaydeder.

    ChromaDB 0.5.x → persist_directory parametresi
    ChromaDB 0.6.x → PersistentClient (persist_directory kaldırıldı)
    Her iki API de try/except ile destekleniyor.

    Args:
        parcalar: Metinden oluşturulan chunk listesi
        embedding: Hazırlanmış embedding modeli

    Returns:
        Doldurulmuş Chroma vektör veritabanı nesnesi
    """
    settings.CHROMA_PERSIST_DIR.mkdir(parents=True, exist_ok=True)

    logger.info(f"ChromaDB'ye yazılıyor: {settings.CHROMA_PERSIST_DIR}")
    logger.info(f"Collection adı: {settings.CHROMA_COLLECTION_NAME}")
    logger.info(f"Toplam chunk sayısı: {len(parcalar)}")

    BATCH_BOYUTU = 100
    tum_parcalar_toplam = len(parcalar)

    def _chroma_olustur(belgeler):
        """chromadb sürümüne göre doğru API'yi kullan."""
        try:
            # chromadb 0.6.x: PersistentClient zorunlu
            import chromadb as _chromadb
            client = _chromadb.PersistentClient(path=str(settings.CHROMA_PERSIST_DIR))
            return Chroma.from_documents(
                documents=belgeler,
                embedding=embedding,
                client=client,
                collection_name=settings.CHROMA_COLLECTION_NAME,
            )
        except TypeError:
            # chromadb 0.5.x: persist_directory parametresi (fallback)
            return Chroma.from_documents(
                documents=belgeler,
                embedding=embedding,
                persist_directory=str(settings.CHROMA_PERSIST_DIR),
                collection_name=settings.CHROMA_COLLECTION_NAME,
            )

    # İlk batch'i yazarak Chroma nesnesini oluştur
    ilk_batch = parcalar[:BATCH_BOYUTU]
    veritabani = _chroma_olustur(ilk_batch)

    # Kalan batch'leri ekle
    if tum_parcalar_toplam > BATCH_BOYUTU:
        for baslangic in tqdm(
            range(BATCH_BOYUTU, tum_parcalar_toplam, BATCH_BOYUTU),
            desc="Chunk'lar ChromaDB'ye yazılıyor",
            unit="batch",
        ):
            bitis = min(baslangic + BATCH_BOYUTU, tum_parcalar_toplam)
            veritabani.add_documents(parcalar[baslangic:bitis])

    logger.success(f"ChromaDB'ye {tum_parcalar_toplam} chunk başarıyla kaydedildi!")
    logger.info(f"Veritabanı konumu: {settings.CHROMA_PERSIST_DIR.resolve()}")

    return veritabani



# ============================================================
# ANA PIPELINE FONKSİYONU
# ============================================================
def pipeline_calistir(pdf_yollari: list) -> None:
    """
    Tam veri hazırlama pipeline'ını sırayla çalıştırır:
    PDF'leri Yükle → Parçala → Embed Et → ChromaDB'ye Kaydet

    Birden fazla yönetmelik PDF'i tek seferde işlenebilir; her PDF'in
    kaynak_dosya metadata'sı ayrı tutulur, böylece arama sonuçlarında
    hangi yönetmelikten geldiği görülebilir.

    Args:
        pdf_yollari: İşlenecek PDF dosyalarının Path nesneleri listesi
    """
    logger.info("=" * 55)
    logger.info("  RAG Yönetmelik Asistanı — Veri Hazırlama Başlıyor")
    logger.info("=" * 55)

    # 1. Tüm PDF'leri yükle
    tum_belgeler = []
    for pdf_yolu in pdf_yollari:
        tum_belgeler.extend(pdf_yukle(pdf_yolu))
    logger.success(f"Toplam {len(pdf_yollari)} PDF'den {len(tum_belgeler)} sayfa yüklendi")

    # 2. Metni parçalara böl
    parcalar = metni_parcala(tum_belgeler)

    # 2.5. Her parçaya ait olduğu madde numarasını etiketle (kaynak gösterme için)
    parcalar = madde_numaralarini_etiketle(parcalar)

    # 3. Embedding modelini yükle
    embedding = embedding_modeli_yukle()

    # 4. ChromaDB'ye kaydet
    chromadb_kaydet(parcalar, embedding)

    logger.info("=" * 55)
    logger.success("  Pipeline başarıyla tamamlandı!")
    logger.info("  Artık `python run_api.py` ile API'yi başlatabilirsiniz.")
    logger.info("=" * 55)


# ============================================================
# KOMUT SATIRI ARAYÜZÜ
# ============================================================
def main():
    """
    Komut satırı argümanlarını işler ve pipeline'ı başlatır.

    Örnekler:
        python ingest.py                                   (data/pdfs içindeki TÜM PDF'ler)
        python ingest.py --pdf data/pdfs/baska_yonetmelik.pdf   (sadece tek dosya)
        python ingest.py --reset
    """
    parser = argparse.ArgumentParser(
        description="Yönetmelik PDF'lerini ChromaDB'ye indeksle",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--pdf",
        type=Path,
        default=None,
        help="Tek bir PDF dosyasının yolu. Belirtilmezse data/pdfs içindeki TÜM PDF'ler işlenir.",
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Mevcut ChromaDB veritabanını sil ve sıfırdan başla",
    )
    arglar = parser.parse_args()

    # --reset bayrağı verilmişse veritabanını sil
    if arglar.reset and settings.CHROMA_PERSIST_DIR.exists():
        logger.warning(f"ChromaDB sıfırlanıyor: {settings.CHROMA_PERSIST_DIR}")
        shutil.rmtree(settings.CHROMA_PERSIST_DIR)
        logger.info("Veritabanı silindi. Yeniden oluşturuluyor...")

    # PDF dizinini oluştur (yoksa)
    settings.DATA_DIR.mkdir(parents=True, exist_ok=True)

    # Eğer veritabanı zaten varsa uyar
    if settings.CHROMA_PERSIST_DIR.exists() and not arglar.reset:
        logger.warning(
            "ChromaDB zaten mevcut! Üzerine yazılacak ya da duplicate oluşabilir. "
            "Temiz başlamak için: python ingest.py --reset"
        )

    # İşlenecek PDF listesini belirle
    if arglar.pdf:
        pdf_listesi = [arglar.pdf]
    else:
        pdf_listesi = sorted(settings.DATA_DIR.glob("*.pdf"))
        if not pdf_listesi:
            logger.error(f"{settings.DATA_DIR} içinde hiç PDF bulunamadı.")
            sys.exit(1)
        logger.info(f"{len(pdf_listesi)} PDF bulundu: {', '.join(p.name for p in pdf_listesi)}")

    # Pipeline'ı başlat
    pipeline_calistir(pdf_listesi)


if __name__ == "__main__":
    # Log dizinini oluştur
    Path("logs").mkdir(exist_ok=True)
    main()
