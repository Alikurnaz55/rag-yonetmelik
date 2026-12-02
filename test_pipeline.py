"""
============================================================
test_pipeline.py — Hızlı Test Scripti
------------------------------------------------------------
API sunucusu başlatmadan, RAG pipeline'ını terminalden
doğrudan test etmek için kullanılır.

Kullanım:
    python test_pipeline.py
    python test_pipeline.py --soru "Mazeret sınavı için kaç günde başvurmalıyım?"

NOT: Bu script LLM modelini de yükler, yavaş başlayabilir.
     Sadece veritabanını test etmek için --sadece-retrieval kullanın.
============================================================
"""

import argparse
from loguru import logger
from app.rag_engine import rag_soru_sor, veritabani_yukle

# Yönetmelikle ilgili örnek test soruları
ORNEK_SORULAR = [
    "Derslere devam zorunluluğu yüzde kaçtır?",
    "Mazeret sınavı için kaç gün içinde başvurmalıyım?",
    "GNO'mu nasıl yükseltebilirim?",
    "Tek ders sınavına kimler girebilir?",
    "Yaz okulunda bütünleme sınavı yapılır mı?",
    "Kopya çekersem ne olur?",
    "Lisans programını kaç yılda tamamlamalıyım?",
    "Başarı notu CC ne demek?",
]


def retrieval_test(soru: str):
    """LLM olmadan sadece ChromaDB retrieval'ı test eder."""
    logger.info("=== SADECE RETRIEVAL TESTİ ===")
    db = veritabani_yukle()
    sonuclar = db.similarity_search_with_score(soru, k=3)

    logger.info(f"Soru: {soru}")
    logger.info(f"Bulunan chunk sayısı: {len(sonuclar)}")

    for i, (doc, skor) in enumerate(sonuclar, 1):
        benzerlik = round(1 - float(skor), 4)
        logger.info(f"\n--- Chunk {i} (Benzerlik: {benzerlik}) ---")
        logger.info(f"Sayfa: {doc.metadata.get('page', '?') + 1}")
        logger.info(f"İçerik: {doc.page_content[:300]}...")


def tam_rag_test(soru: str):
    """Tam RAG pipeline testı: retrieval + LLM generation."""
    logger.info("=== TAM RAG TESTİ (LLM dahil) ===")
    logger.warning("LLM ilk kez yükleniyorsa bu uzun sürebilir...")

    sonuc = rag_soru_sor(soru)

    logger.info(f"\nSoru: {soru}")
    logger.info(f"\n{'='*50}")
    logger.info(f"CEVAP:\n{sonuc['cevap']}")
    logger.info(f"{'='*50}")
    logger.info(f"Kullanılan kaynak sayısı: {len(sonuc['kaynaklar'])}")

    for i, kaynak in enumerate(sonuc["kaynaklar"], 1):
        logger.info(f"\nKaynak {i}: Sayfa {kaynak['sayfa']} — {kaynak['dosya']}")
        logger.info(f"  {kaynak['metin'][:200]}...")


def main():
    parser = argparse.ArgumentParser(description="RAG Pipeline Test Aracı")
    parser.add_argument("--soru", type=str, default=None, help="Test edilecek soru")
    parser.add_argument("--sadece-retrieval", action="store_true",
                        help="Sadece ChromaDB retrieval testini çalıştır (LLM olmadan)")
    parser.add_argument("--hepsi", action="store_true",
                        help="Tüm örnek soruları sırayla test et")
    arglar = parser.parse_args()

    if arglar.hepsi:
        for soru in ORNEK_SORULAR:
            retrieval_test(soru)
            print()
    elif arglar.soru:
        if arglar.sadece_retrieval:
            retrieval_test(arglar.soru)
        else:
            tam_rag_test(arglar.soru)
    else:
        # Varsayılan: ilk örnek soruyu retrieval ile test et
        logger.info("Soru belirtilmedi. Varsayılan test sorusu kullanılıyor.")
        logger.info("Kullanım: python test_pipeline.py --soru 'Sorunuz...'")
        retrieval_test(ORNEK_SORULAR[0])


if __name__ == "__main__":
    main()
