"""
============================================================
rag_engine.py — RAG Motoru (Retrieval-Augmented Generation)
------------------------------------------------------------
Bu modül, ChromaDB'deki vektör veritabanına bağlanır,
kullanıcının sorusuna en yakın chunk'ları getirir (retrieval)
ve yerel HuggingFace LLM ile cevap üretir (generation).

Retrieval artık HİBRİT: BM25 (anahtar kelime) + Chroma (vektör/anlamsal)
sonuçları EnsembleRetriever ile (reciprocal rank fusion) harmanlanır.
Bu sayede "Madde 14", "yaz okulu" gibi kesin ifadeler BM25 tarafından,
anlamca yakın ama farklı kelimelerle sorulan sorular ise vektör arama
tarafından yakalanır — mimari dokümanındaki "Hibrit Arama" stratejisi.

Qwen2.5 ChatML formatı kullanılarak sıfır halüsinasyon ve
net Türkçe yanıtlar elde edilir.
============================================================
"""

from functools import lru_cache
from loguru import logger

# LangChain 1.x uyumlu import'lar
from langchain_huggingface import HuggingFaceEmbeddings, HuggingFacePipeline
from langchain_chroma import Chroma
from langchain_core.prompts import PromptTemplate, ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import (
    RunnablePassthrough,
    RunnableLambda,
    RunnableParallel,
)

# Hibrit Arama: BM25 (anahtar kelime) + Vektör (anlamsal) birleşimi
# NOT: EnsembleRetriever, LangChain 1.x'te langchain-classic paketine taşındı
# (eski konumu: langchain.retrievers — artık orada değil).
from langchain_community.retrievers import BM25Retriever
from langchain_classic.retrievers import EnsembleRetriever

# HuggingFace
from transformers import AutoTokenizer, AutoModelForCausalLM, pipeline
import torch

# Proje yapılandırması
from app.config import settings


# ============================================================
# PROMPT ŞABLONU (Qwen2.5 Native ChatML Formatı)
# ============================================================
NOT_FOUND_MESAJI = "Bu konuda yönetmelikte bilgi bulunmamaktadır."

# --- PROMPT TASARIM NOTU (NİHAİ SÜRÜM) ---------------------------------
# Bu şablon, üç farklı prompt sürümünün 28 soruluk test setiyle
# ölçülmesi sonucunda seçilmiştir. Ölçüm sonuçları (Qwen2.5-3B, bfloat16):
#
#   SÜRÜM A (bu şablon — "strict"):
#     Doğru 19/28, YANLIŞ 1, HALÜSİNASYON 0, KAÇIRDI 8
#     → Kritik hata: 1/28  (o da anahtar kelime eşleşme kusuru, gerçek hata değil)
#
#   SÜRÜM B (yumuşatılmış + few-shot örnekli):
#     Reddetme sıfırlandı ANCAK reddetmelerin çoğu doğru cevaba değil
#     YANLIŞ cevaba dönüştü (5 soruluk denemede 2 yanlış).
#     → Güvenli hata, tehlikeli hataya dönüştü.
#
#   SÜRÜM C (soru başa+sona alınmış, konum yanlılığı önlemi):
#     Denenmedi — B'nin gösterdiği eğilim nedeniyle riskli görüldü.
#
# SEÇİM GEREKÇESİ:
# Bu proje bir YÖNETMELİK asistanıdır; öğrenciyi yanlış yönlendirmek,
# cevap verememekten çok daha zararlıdır. Sürüm A, "bilmiyorum" demeyi
# tercih ederek yanlış bilgi üretimini pratikte sıfıra indirmektedir.
# %40'lık kaçırma oranı bilinçli olarak kabul edilen bir maliyettir:
# bu durumda kullanıcı yönetmeliğe kendisi bakar, yanlış yönlendirilmez.
#
# Kaçırma oranının asıl sebebi prompt değil, CPU üzerinde çalıştırılabilen
# model ölçeğidir (bkz. README "Bilinen Sınırlar"). Daha büyük bir modelle
# (8B+) veya GPU ile bu oran belirgin şekilde düşecektir.
# -----------------------------------------------------------------------
PROMPT_SABLONU = """<|im_start|>system
You are a strict text extraction assistant for Turkish university regulations.
Read EVERY passage below carefully and find the sentence that answers the Question.
When you find it, copy that sentence EXACTLY as written in the passage.
DO NOT rephrase. DO NOT summarize. DO NOT use outside knowledge. DO NOT invent numbers.
Only if NONE of the passages contain the answer, output exactly this: "{not_found}"
<|im_end|>
<|im_start|>user
{context}

Question: {question}
<|im_end|>
<|im_start|>assistant
"""

PROMPT = PromptTemplate(
    template=PROMPT_SABLONU,
    input_variables=["context", "question"],
    partial_variables={"not_found": NOT_FOUND_MESAJI},
)


# --- Ollama için sohbet formatlı prompt ---
# Yukarıdaki şablon ChatML etiketlerini elle içeriyor çünkü transformers
# arka ucunda tokenizer'a ham metin gönderiliyor. Ollama ise modelin kendi
# sohbet şablonunu otomatik uyguluyor, dolayısıyla etiketleri elle yazmak
# çift şablon oluşturur.
#
# ÖNEMLİ DENEY NOTU:
# İlk denemede Ollama'ya talimatı düz metin olarak, yani kullanıcı mesajının
# içinde gönderdim. Sonuç kötü oldu: 7B model, 3B modelin doğru cevapladığı
# soruları bile "bilgi bulunmamaktadır" diye reddetti. Sebep, sistem ve
# kullanıcı rolü ayrımının kaybolmasıydı. Modeller sistem rolündeki metni
# kalıcı bir davranış kuralı gibi ele alır; aynı metin kullanıcı mesajına
# düşünce reddetme talimatı gereğinden fazla öne çıktı.
# Bu yüzden ChatPromptTemplate ile sistem ve kullanıcı rolleri ayrıldı.
# Böylece transformers tarafındaki ChatML yapısıyla aynı düzen kuruldu.
# --- TEŞHİS SONUCU ve BU TALİMATIN GEREKÇESİ -------------------------
# teshis.py ile yapılan ölçümde şu bulundu: 7B model, doğru cevabı içeren
# metin önündeyken bile reddediyordu. Aynı bağlam üç farklı biçimde
# soruldu ve ÜÇÜNDE DE doğru cevap alındı:
#   A) Hiç talimat verilmeden          -> doğru
#   B) Kısa Türkçe talimatla           -> doğru, neredeyse birebir alıntı
#   C) İngilizce, reddetme satırı yok  -> doğru
# Yani sorun modelde veya bağlamda değil, talimattaydı.
#
# Kök sebep: eski talimat "cevabı bulamazsan TAM OLARAK şunu yaz" deyip
# reddetme cümlesini modele hazır veriyordu. Bu, modele o cevabı önermek
# anlamına geliyor ve şüphede kalınca oraya kaçıyordu. C denemesinde bu
# satır kaldırılınca sorun anında kayboldu.
#
# Yeni talimat B denemesi temel alınarak yazıldı:
#   - Türkçe. Model Türkçe metinle çalışıyor, talimatın da Türkçe olması
#     tutarlılık sağlıyor. (Not: bu, 1.5B modelde İngilizce talimatın daha
#     iyi çalıştığı yönündeki eski bulgunun tersi. Model büyüdükçe bu
#     dengenin değiştiği görülüyor.)
#   - Kısa. Ne kadar çok kural, o kadar çok kaçış yolu.
#   - Önce ne YAPILACAĞI söyleniyor, reddetme en sonda ve dar şartlı.
SISTEM_TALIMATI_KATI = (
    "Aşağıdaki yönetmelik metinlerine bakarak soruyu cevapla.\n"
    "Cevabı metinden aynen alıntıla. Kendi cümleni kurma, özetleme, sayı uydurma.\n"
    "Sadece soruyu cevaplayan cümleyi yaz, fazlasını ekleme.\n"
    "Sorunun konusu metinlerde hiç geçmiyorsa yalnızca şunu yaz: "
    f"{NOT_FOUND_MESAJI}"
)

# Esnek sürüm. Katı sürümde 7B model, metni okuyabildiği halde cevap
# vermekten kaçınıyordu. Örneğin Madde 29'daki iki ayrı bilgiden birini
# veriyor, hemen yanındaki diğerini reddediyordu. Farklar:
#   1) "strict" ifadesi yok, reddetme eğilimini tetikliyordu.
#   2) Reddetme şartı daraltıldı: "cevap yoksa" değil, "sorunun KONUSU
#      hiçbir metinde geçmiyorsa".
#   3) "Cevap genellikle metinlerde vardır" olumlu yönlendirmesi eklendi.
#   4) Başarılı bir çıkarım örneği eklendi. Örnekteki MADDE 10 bilinçli
#      olarak test setinde yer almayan bir maddedir, böylece ölçüm sonucu
#      örnek üzerinden şişirilmiş olmaz.
SISTEM_TALIMATI_ESNEK = (
    "Your task: find the sentence in the passages that answers the Question, "
    "and quote it exactly.\n\n"
    "Rules:\n"
    "- Copy the sentence word for word from the passage. Never rephrase, "
    "summarize, or invent numbers.\n"
    "- Quote only the part that answers the Question, nothing else.\n"
    "- Do not add comments or explanations of your own.\n"
    "- The answer is normally present in the passages. Write "
    f'"{NOT_FOUND_MESAJI}" ONLY when the subject of the Question does not '
    "appear in any passage at all.\n\n"
    "Example:\n\n"
    "Passage 1:\n"
    "Ogrenci kimlik kartlari\n"
    "MADDE 10 - (1) Universiteye kesin kayit yaptiran ogrenciye, fotografli "
    "bir ogrenci kimlik karti verilir.\n\n"
    "Question: Kesin kayit yaptiran ogrenciye ne verilir?\n"
    "Answer: Universiteye kesin kayit yaptiran ogrenciye, fotografli bir "
    "ogrenci kimlik karti verilir."
)


def _sohbet_prompt_olustur(talimat: str) -> ChatPromptTemplate:
    return ChatPromptTemplate.from_messages([
        ("system", talimat),
        ("human", "{context}\n\nQuestion: {question}"),
    ])


def aktif_prompt():
    """
    Arka uca ve katılık ayarına göre doğru prompt şablonunu döner.

    transformers arka ucu her zaman katı ChatML şablonunu kullanır; o
    yapılandırmanın tam ölçümü mevcut ve değiştirilmesi karşılaştırmayı bozar.
    Ollama arka ucunda ise PROMPT_MODU ayarıyla katı ve esnek sürüm
    arasında geçiş yapılabilir.
    """
    if settings.LLM_BACKEND.lower() != "ollama":
        return PROMPT

    if settings.PROMPT_MODU.lower() == "esnek":
        return _sohbet_prompt_olustur(SISTEM_TALIMATI_ESNEK)
    return _sohbet_prompt_olustur(SISTEM_TALIMATI_KATI)


# ============================================================
# YARDIMCI: Belgeleri tek metne birleştir
# ============================================================
def belgeleri_birlestir(belgeler: list) -> str:
    """
    Retriever'dan gelen Document listesini LLM'e verilecek tek bir metne çevirir.

    İKİ ÖNEMLİ DAVRANIŞ:
    1) Sadece en üstteki LLM_CONTEXT_TOP_N belge kullanılır. Arama daha geniş
       yapılır (yüksek recall) ama küçük modelin "Lost in the Middle" sorununa
       düşmemesi için bağlam kısa tutulur (bkz. app/config.py açıklaması).
    2) Her parça "Passage N:" etiketiyle numaralandırılır. Numaralandırma,
       küçük modellerin uzun metin içinde konum takibi yapmasını kolaylaştırır.
    """
    secilen = belgeler[: settings.LLM_CONTEXT_TOP_N]
    logger.info(
        f"LLM'e gönderilen bağlam: {len(secilen)}/{len(belgeler)} chunk "
        f"(~{sum(len(d.page_content) for d in secilen)} karakter)"
    )
    return "\n\n".join(
        f"Passage {i}:\n{doc.page_content}" for i, doc in enumerate(secilen, 1)
    )


# ============================================================
# YARDIMCI: Bir belgeyi API'nin döndüreceği kaynak sözlüğüne çevir
# ============================================================
def _kaynak_bilgisi_olustur(belge) -> dict:
    """
    Tek bir Document'i kullanıcıya gösterilecek kaynak bilgisine dönüştürür.

    "madde" alanı ingest.py'deki madde_numaralarini_etiketle() tarafından
    yazılır. Eski bir ChromaDB ile çalışılıyorsa bu alan bulunmayabilir;
    o durumda 'belirlenemedi' döner ve `python ingest.py --reset` gerekir.
    """
    metin = belge.page_content
    return {
        "madde": belge.metadata.get("madde", "belirlenemedi"),
        # 300 -> 650: chunk_size 800'e çıktığı için, kaynağın neredeyse
        # tamamını (ve varsa yanlış eşleşmeyi) görünür kılmak amacıyla
        # gösterim uzunluğu da artırıldı.
        "metin": metin[:650] + ("..." if len(metin) > 650 else ""),
        "sayfa": belge.metadata.get("page", 0) + 1,
        "dosya": belge.metadata.get("kaynak_dosya", "bilinmiyor"),
    }


# ============================================================
# EMBEDDİNG MODELİ — TEK SEFER YÜKLE
# ============================================================
@lru_cache(maxsize=1)
def embedding_yukle() -> HuggingFaceEmbeddings:
    """Embedding modelini önbelleğe alır (bkz. app/config.py EMBEDDING_MODEL_NAME)."""
    logger.info(f"Embedding modeli yükleniyor: {settings.EMBEDDING_MODEL_NAME}")
    return HuggingFaceEmbeddings(
        model_name=settings.EMBEDDING_MODEL_NAME,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )


# ============================================================
# CHROMADB BAĞLANTISI — TEK SEFER YÜKLE
# ============================================================
@lru_cache(maxsize=1)
def veritabani_yukle() -> Chroma:
    """Diske kaydedilmiş ChromaDB veritabanını yükler."""
    if not settings.CHROMA_PERSIST_DIR.exists():
        raise RuntimeError(
            f"ChromaDB bulunamadı: {settings.CHROMA_PERSIST_DIR}\n"
            "Lütfen önce 'python ingest.py' komutunu çalıştırın."
        )

    logger.info(f"ChromaDB yükleniyor: {settings.CHROMA_PERSIST_DIR}")

    return Chroma(
        persist_directory=str(settings.CHROMA_PERSIST_DIR),
        embedding_function=embedding_yukle(),
        collection_name=settings.CHROMA_COLLECTION_NAME,
    )


# ============================================================
# BM25 (ANAHTAR KELİME) RETRIEVER — TEK SEFER KUR
# ============================================================
@lru_cache(maxsize=1)
def bm25_retriever_olustur() -> BM25Retriever:
    """
    ChromaDB'de saklı tüm chunk'ları okuyup BM25 retriever'ı kurar.

    BM25, klasik bir anahtar kelime (TF-IDF benzeri) arama algoritmasıdır.
    Vektör aramanın kaçırabileceği "Madde 14", "Dilekçe" gibi kesin
    ifadeleri yakalamakta çok güçlüdür. Ayrı bir depolama gerektirmez —
    ChromaDB'deki dokümanlar üzerinden bellekte kurulur.
    """
    db = veritabani_yukle()
    kayitlar = db.get(include=["documents", "metadatas"])
    metinler = kayitlar.get("documents") or []
    meta_listesi = kayitlar.get("metadatas") or []

    if not metinler:
        raise RuntimeError(
            "ChromaDB'de hiç doküman bulunamadı; BM25 retriever kurulamadı.\n"
            "Lütfen önce 'python ingest.py' komutunu çalıştırın."
        )

    from langchain_core.documents import Document

    belgeler = [
        Document(page_content=metin, metadata=meta or {})
        for metin, meta in zip(metinler, meta_listesi)
    ]

    bm25 = BM25Retriever.from_documents(belgeler)
    bm25.k = settings.RETRIEVER_TOP_K

    logger.success(f"BM25 (anahtar kelime) retriever hazır: {len(belgeler)} chunk indekslendi")
    return bm25


# ============================================================
# HİBRİT RETRIEVER — BM25 + VEKTÖR BİRLEŞİMİ
# ============================================================
@lru_cache(maxsize=1)
def hibrit_retriever_olustur() -> EnsembleRetriever:
    """
    BM25 (anahtar kelime) ve Chroma (vektör/anlamsal) retriever'larını
    EnsembleRetriever ile birleştirir. Ağırlıklar app/config.py'de
    HYBRID_BM25_WEIGHT / HYBRID_VECTOR_WEIGHT ile ayarlanır.
    """
    db = veritabani_yukle()
    vektor_retriever = db.as_retriever(
        search_type="similarity",
        search_kwargs={"k": settings.RETRIEVER_TOP_K},
    )
    bm25_retriever = bm25_retriever_olustur()

    hibrit = EnsembleRetriever(
        retrievers=[bm25_retriever, vektor_retriever],
        weights=[settings.HYBRID_BM25_WEIGHT, settings.HYBRID_VECTOR_WEIGHT],
    )
    logger.success(
        f"Hibrit retriever hazır (BM25 x{settings.HYBRID_BM25_WEIGHT} + "
        f"Vektör x{settings.HYBRID_VECTOR_WEIGHT})"
    )
    return hibrit


# ============================================================
# LLM PIPELINE — TEK SEFER YÜKLE
# ============================================================
DTYPE_HARITASI = {
    "float32": torch.float32,
    "bfloat16": torch.bfloat16,
    "float16": torch.float16,
}


def _ollama_yukle():
    """
    Ollama sunucusundaki 4 bit sıkıştırılmış modele bağlanır.

    Model RAM'e bu süreç tarafından yüklenmez; Ollama servisi yönetir.
    Bu sayede 7B parametreli bir model, 3B modelin bfloat16 halinden
    daha az bellekle çalışabilir.

    temperature=0 ayarı transformers tarafındaki do_sample=False ile
    aynı işi görür: model her adımda en olası kelimeyi seçer, rastgelelik
    kullanmaz.
    """
    try:
        from langchain_ollama import ChatOllama
    except ImportError as e:
        raise RuntimeError(
            "langchain-ollama kurulu değil. Şunu çalıştırın:\n"
            "    pip install langchain-ollama"
        ) from e

    logger.info(
        f"Ollama modeline bağlanılıyor: {settings.OLLAMA_MODEL} "
        f"({settings.OLLAMA_BASE_URL})"
    )

    llm = ChatOllama(
        model=settings.OLLAMA_MODEL,
        base_url=settings.OLLAMA_BASE_URL,
        temperature=0,
        num_predict=200,
        num_ctx=settings.OLLAMA_NUM_CTX,
        
        repeat_penalty=1.0,
        seed=42,
    )
    logger.success("Ollama LLM hazır.")
    return llm


@lru_cache(maxsize=1)
def llm_yukle():
    """
    Yapılandırmada belirtilen LLM'i yükler.

    LLM_BACKEND=ollama ise Ollama sunucusuna bağlanılır, aksi halde
    HuggingFace transformers ile model doğrudan RAM'e yüklenir.
    """
    if settings.LLM_BACKEND.lower() == "ollama":
        return _ollama_yukle()

    logger.info(f"LLM yükleniyor: {settings.LLM_MODEL_NAME}")

    cihaz = "cuda" if torch.cuda.is_available() else "cpu"

    if cihaz == "cuda":
        dtype = torch.float16
    else:
        dtype = DTYPE_HARITASI.get(settings.LLM_DTYPE.lower())
        if dtype is None:
            logger.warning(
                f"Bilinmeyen LLM_DTYPE='{settings.LLM_DTYPE}' — float32'ye düşülüyor. "
                f"Geçerli değerler: {', '.join(DTYPE_HARITASI)}"
            )
            dtype = torch.float32

    logger.info(f"Kullanılan cihaz: {cihaz.upper()} | hassasiyet: {dtype}")

    tokenizer = AutoTokenizer.from_pretrained(
        settings.LLM_MODEL_NAME,
        trust_remote_code=True,
    )

    model = AutoModelForCausalLM.from_pretrained(
        settings.LLM_MODEL_NAME,
        dtype=dtype,
        device_map="auto" if cihaz == "cuda" else None,
        trust_remote_code=True,
    )

    # Modelin gerçekte ne kadar bellek kapladığını raporla — model
    # karşılaştırma deneylerinde RAM sınırını takip etmek için faydalı.
    try:
        bayt = sum(p.numel() * p.element_size() for p in model.parameters())
        logger.info(
            f"Model parametreleri bellekte ~{bayt / (1024 ** 3):.1f} GB yer kaplıyor "
            f"({sum(p.numel() for p in model.parameters()) / 1e9:.2f}B parametre)"
        )
    except Exception:
        pass

    hf_pipeline = pipeline(
        task="text-generation",
        model=model,
        tokenizer=tokenizer,
        max_new_tokens=150,
        do_sample=False,
        return_full_text=False,
        pad_token_id=tokenizer.eos_token_id,
        repetition_penalty=1.15,
    )

    llm = HuggingFacePipeline(pipeline=hf_pipeline)
    logger.success("LLM hazır!")
    return llm


# ============================================================
# RAG ZİNCİRİ — LCEL ile
# ============================================================
@lru_cache(maxsize=1)
def rag_zinciri_olustur():
    """
    LCEL pipe operatörü ile hibrit RAG zincirini kurar.

    Zincir hem CEVABI hem de cevabın üretildiği BELGELERİ birlikte döner.
    Bunun sebebi: eskiden cevap üretildikten sonra kaynakları listelemek için
    retriever ikinci kez çağrılıyordu — hem gereksiz iş yapılıyor hem de
    "kaynaklar" listesinin cevabı gerçekten üretenlerle aynı olduğu garanti
    edilemiyordu. RunnableParallel + assign kullanarak arama TEK KEZ yapılır
    ve aynı belgeler hem prompt'a hem de kaynak listesine gider.
    """
    retriever = hibrit_retriever_olustur()
    llm = llm_yukle()

    # Adım 2: elde edilen belgelerden bağlam kurup LLM'e sor
    cevap_zinciri = (
        RunnableLambda(
            lambda x: {
                "context": belgeleri_birlestir(x["belgeler"]),
                "question": x["soru"],
            }
        )
        | aktif_prompt()
        | llm
        | StrOutputParser()
    )

    # Adım 1: soruyu hibrit retriever'a ver, hem belgeleri hem soruyu taşı
    zincir = RunnableParallel(
        belgeler=retriever,
        soru=RunnablePassthrough(),
    ) | RunnablePassthrough.assign(cevap=cevap_zinciri)

    logger.success(
        f"Hibrit RAG zinciri hazır (BM25 + Vektör, LCEL, "
        f"arka uç: {settings.LLM_BACKEND})"
    )
    return zincir, retriever


# ============================================================
# ANA FONKSİYON: SORU SOR
# ============================================================
def rag_soru_sor(soru: str) -> dict:
    """Kullanıcının sorusunu RAG pipeline'ından geçirir ve cevap döner."""
    logger.info(f"Soru alındı: {soru}")

    zincir, _ = rag_zinciri_olustur()

    try:
        sonuc = zincir.invoke(soru)
        cevap = (sonuc.get("cevap") or "").strip()
        bulunan_belgeler = sonuc.get("belgeler") or []

        
        for kesici in ["<|im_end|>", "<|im_start|>", "\n\n", "Bu soru", "Senaryo"]:
            if kesici in cevap:
                cevap = cevap.split(kesici)[0].strip()

        
        if not cevap or len(cevap) < 3:
            cevap = NOT_FOUND_MESAJI
            logger.warning("Model boş/çok kısa cevap üretti — 'bulunamadı' mesajına düşüldü.")

        
        kullanilan_belgeler = bulunan_belgeler[: settings.LLM_CONTEXT_TOP_N]

        
        if cevap == NOT_FOUND_MESAJI:
            kullanilan_belgeler = []

        kaynaklar = [_kaynak_bilgisi_olustur(belge) for belge in kullanilan_belgeler]

        logger.success(
            f"Cevap üretildi ({len(kaynaklar)} kaynak gösteriliyor / "
            f"{len(bulunan_belgeler)} chunk bulundu — hibrit arama)"
        )
        return {"cevap": cevap, "kaynaklar": kaynaklar}

    except Exception as e:
        logger.error(f"RAG hatası: {e}")
        raise


# ============================================================
# DEBUG: HİBRİT ARAMA SONUÇLARINI DOĞRUDAN DÖN
# ============================================================
def hibrit_ara(sorgu: str, k: int | None = None) -> list[dict]:
    """
    LLM kullanmadan, hibrit retriever'ın (BM25 + vektör) sonuçlarını döner.
    /api/ara-hibrit debug endpoint'i tarafından kullanılır — saf vektör
    aramasıyla (/api/ara) karşılaştırma yapabilmek için idealdir.
    """
    retriever = hibrit_retriever_olustur()

    if k:
        for alt_retriever in retriever.retrievers:
            if hasattr(alt_retriever, "search_kwargs"):
                alt_retriever.search_kwargs["k"] = k
            elif hasattr(alt_retriever, "k"):
                alt_retriever.k = k

    sonuclar = retriever.invoke(sorgu)
    return [
        {
            "sira": i,
            "llm_e_gonderildi": i <= settings.LLM_CONTEXT_TOP_N,
            "madde": belge.metadata.get("madde", "belirlenemedi"),
            "metin": belge.page_content[:400],
            "sayfa": belge.metadata.get("page", "?"),
            "dosya": belge.metadata.get("kaynak_dosya", "?"),
        }
        for i, belge in enumerate(sonuclar, 1)
    ]
