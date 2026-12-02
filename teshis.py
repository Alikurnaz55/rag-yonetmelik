"""
============================================================
teshis.py — Ollama Cevap Üretme Teşhisi
------------------------------------------------------------
Bir soru için modele TAM OLARAK ne gönderildiğini ve modelin
HAM cevabını gösterir. Ayrıca aynı bağlamı farklı biçimlerde
sorup hangisinin çalıştığını karşılaştırır.

Amaç şu: sistem "bilgi bulunmamaktadır" dediğinde bunun sebebi
modelin metni görememesi mi, yoksa görüp de cevap vermekten
kaçınması mı, bunu kesin olarak ayırt etmek.

Kullanım:
    python teshis.py
    python teshis.py --soru "Yarıyıl sonu sınavından en az kaç puan almak zorunludur?"
============================================================
"""

import argparse
from loguru import logger

from app.config import settings
from app.rag_engine import (
    hibrit_retriever_olustur,
    belgeleri_birlestir,
    aktif_prompt,
    llm_yukle,
    NOT_FOUND_MESAJI,
)

VARSAYILAN_SORU = "Yarıyıl sonu sınavından en az kaç puan almak zorunludur?"


def cizgi(baslik):
    print()
    print("=" * 70)
    print(f"  {baslik}")
    print("=" * 70)


def ham_cagir(llm, mesajlar):
    """LLM'i çağırıp ham çıktıyı string olarak döner."""
    sonuc = llm.invoke(mesajlar)
    return getattr(sonuc, "content", sonuc)


def main():
    parser = argparse.ArgumentParser(description="Ollama cevap üretme teşhisi")
    parser.add_argument("--soru", default=VARSAYILAN_SORU)
    arglar = parser.parse_args()
    soru = arglar.soru

    logger.info(f"Arka uç: {settings.LLM_BACKEND} | Model: {settings.AKTIF_LLM}")
    logger.info(f"Prompt modu: {settings.PROMPT_MODU}")

    # --- 1. Arama ---
    retriever = hibrit_retriever_olustur()
    belgeler = retriever.invoke(soru)
    baglam = belgeleri_birlestir(belgeler)

    cizgi("1. MODELE GONDERILEN BAGLAM")
    print(baglam)
    print()
    print(f"[bağlam uzunluğu: {len(baglam)} karakter]")

    # Cevabın bağlamda gerçekten olup olmadığını kontrol et
    cizgi("2. CEVAP BAGLAMDA VAR MI")
    print("Aşağıdaki anahtarlar bağlam içinde aranıyor.")
    for anahtar in ["50 puan", "70 ve daha yukarı", "%40", "yedi gün", "%70"]:
        print(f"  {anahtar!r:22} -> {'VAR' if anahtar in baglam else 'yok'}")

    # --- 3. Gerçek prompt ---
    prompt = aktif_prompt()
    try:
        mesajlar = prompt.format_messages(context=baglam, question=soru)
        cizgi("3. MODELE GIDEN MESAJLAR")
        for m in mesajlar:
            print(f"--- [{m.type.upper()}] ---")
            print(m.content)
            print()
        girdi = mesajlar
    except AttributeError:
        metin = prompt.format(context=baglam, question=soru)
        cizgi("3. MODELE GIDEN METIN")
        print(metin)
        girdi = metin

    # --- 4. Ham cevap ---
    llm = llm_yukle()
    cizgi("4. MODELIN HAM CEVABI")
    cevap = ham_cagir(llm, girdi)
    print(repr(cevap))
    print()
    print(f"[uzunluk: {len(cevap)} karakter]")
    print(f"[bulunamadı mesajı mı: {cevap.strip() == NOT_FOUND_MESAJI}]")

    # --- 5. Kontrol denemeleri ---
    # Aynı bağlam, farklı sorma biçimleri. Amaç, sorunun bağlamda mı
    # yoksa talimatta mı olduğunu ayırt etmek.
    cizgi("5. KONTROL DENEMELERI")

    denemeler = [
        (
            "A. Talimatsiz, sadece baglam ve soru",
            [("human", f"{baglam}\n\nSoru: {soru}\nCevap:")],
        ),
        (
            "B. Kisa Turkce talimat",
            [
                ("system", "Aşağıdaki yönetmelik metnine bakarak soruyu cevapla. "
                           "Cevabı metinden aynen alıntıla."),
                ("human", f"{baglam}\n\nSoru: {soru}"),
            ],
        ),
        (
            "C. Reddetme secenegi hic sunulmadan",
            [
                ("system", "You are a text extraction assistant. "
                           "Find and quote the sentence that answers the question."),
                ("human", f"{baglam}\n\nQuestion: {soru}"),
            ],
        ),
    ]

    from langchain_core.prompts import ChatPromptTemplate

    for ad, mesaj_tanimi in denemeler:
        print(f"\n--- {ad} ---")
        try:
            sablon = ChatPromptTemplate.from_messages(mesaj_tanimi)
            msgs = sablon.format_messages()
            c = ham_cagir(llm, msgs)
            print(repr(c[:400]))
        except Exception as e:
            print(f"HATA: {type(e).__name__}: {e}")

    cizgi("YORUM")
    print("A, B veya C denemelerinden biri doğru cevabı veriyorsa sorun")
    print("bağlamda değil, kullandığımız talimattadır.")
    print("Hiçbiri veremiyorsa sorun modelin kendisindedir veya bağlam")
    print("modele düzgün ulaşmıyordur.")


if __name__ == "__main__":
    main()
