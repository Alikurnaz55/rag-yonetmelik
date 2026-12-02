"""
============================================================
evaluate.py — Sistematik Doğruluk Testi (Evaluation)
------------------------------------------------------------
tests/test_sorulari.json içindeki soruları sırayla sisteme sorar,
cevapları beklenen sonuçlarla karşılaştırır ve bir doğruluk raporu
üretir. Rapor hem terminale yazılır hem de Markdown olarak
logs/test_sonuclari.md dosyasına kaydedilir (staj raporuna doğrudan
kopyalanabilir).

ÖLÇÜLEN İKİ AYRI ŞEY:
  1) RETRIEVAL (Arama) başarısı — doğru yönetmelik maddesi bulunabildi mi?
  2) GENERATION (Cevap) başarısı — LLM doğru bilgiyi çıkarabildi mi?
Bu ayrım önemlidir: sistem yanlış cevap verdiğinde hatanın aramada mı
yoksa dil modelinde mi olduğunu gösterir.

KULLANIM:
    python evaluate.py                    # Tam test (LLM dahil, yavaş ~15 dk)
    python evaluate.py --sadece-retrieval # Sadece arama testi (hızlı ~1 dk)
    python evaluate.py --limit 5          # İlk 5 soruyu test et (deneme)
============================================================
"""

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from time import perf_counter

from loguru import logger

from app.config import settings


TEST_DOSYASI = Path("tests/test_sorulari.json")
RAPOR_DOSYASI = Path("logs/test_sonuclari.md")


# ============================================================
# SONUÇ ETİKETLERİ
# ============================================================
DOGRU = "DOĞRU"
YANLIS = "YANLIŞ"            # Yönetmelikte var ama sistem yanlış bilgi verdi (EN TEHLİKELİ)
KACIRDI = "KAÇIRDI"          # Yönetmelikte var ama sistem "bulunamadı" dedi (güvenli hata)
HALUSINASYON = "HALÜSİNASYON"  # Yönetmelikte YOK ama sistem bir şey uydurdu (EN TEHLİKELİ)


# ============================================================
# YARDIMCI: Madde etiketi beklenen maddeyi kapsıyor mu?
# ============================================================
def madde_eslesir(etiket: str, beklenen: str) -> bool:
    """
    Chunk'ın madde etiketi, beklenen maddeyi içeriyor mu?

    Etiketler "MADDE 19" veya "MADDE 18-19" (chunk iki maddeye yayılmış)
    biçiminde olabilir. Aralık durumunda beklenen madde aralığın içindeyse
    eşleşme sayılır.
    """
    if not etiket or not beklenen:
        return False

    beklenen_no = re.search(r"(\d+)", beklenen)
    if not beklenen_no:
        return False
    hedef = int(beklenen_no.group(1))

    numaralar = [int(n) for n in re.findall(r"\d+", etiket)]
    if not numaralar:
        return False

    return min(numaralar) <= hedef <= max(numaralar)


# ============================================================
# YARDIMCI: Cevap beklenen anahtar kelimelerden birini içeriyor mu?
# ============================================================
def cevap_dogru_mu(cevap: str, anahtarlar: list) -> bool:
    """
    Cevabın doğruluğu anahtar kelime eşleşmesi ile ölçülür.

    Neden kelime eşleşmesi? Dil modeli aynı bilgiyi farklı cümlelerle
    ifade edebilir ("yedi gün içinde" / "7 gün içerisinde"). Kritik olan,
    cevabın DOĞRU SAYIYI/BİLGİYİ içermesidir. Bu yüzden her soru için
    birden fazla kabul edilebilir anahtar tanımlanmıştır; herhangi birinin
    bulunması yeterlidir.
    """
    cevap_kucuk = cevap.lower()
    return any(anahtar.lower() in cevap_kucuk for anahtar in anahtarlar)


# ============================================================
# TEK BİR SORUYU DEĞERLENDİR
# ============================================================
def soruyu_degerlendir(test: dict, sadece_retrieval: bool) -> dict:
    """Bir test sorusunu çalıştırır ve sonucunu sınıflandırır."""
    from app.rag_engine import hibrit_ara, NOT_FOUND_MESAJI

    soru = test["soru"]
    kategori = test["kategori"]
    beklenen_madde = test.get("beklenen_madde")

    baslangic = perf_counter()

    # --- RETRIEVAL ÖLÇÜMÜ ---
    # Aramanın TAMAMI incelenir; ayrıca doğru maddenin LLM'e gönderilen
    # ilk N parça arasına girip girmediği ayrıca raporlanır.
    arama_sonuclari = hibrit_ara(soru)
    retrieval_isabet = None
    retrieval_llm_icinde = None

    if beklenen_madde:
        retrieval_isabet = any(
            madde_eslesir(s.get("madde", ""), beklenen_madde) for s in arama_sonuclari
        )
        retrieval_llm_icinde = any(
            madde_eslesir(s.get("madde", ""), beklenen_madde)
            for s in arama_sonuclari[: settings.LLM_CONTEXT_TOP_N]
        )

    # --- GENERATION ÖLÇÜMÜ ---
    if sadece_retrieval:
        cevap = "(LLM çalıştırılmadı)"
        sonuc = "-"
    else:
        from app.rag_engine import rag_soru_sor

        cikti = rag_soru_sor(soru)
        cevap = cikti["cevap"]
        bulunamadi_dedi = cevap.strip() == NOT_FOUND_MESAJI

        if kategori == "yonetmelikte_var":
            if cevap_dogru_mu(cevap, test.get("beklenen_anahtar", [])):
                sonuc = DOGRU
            elif bulunamadi_dedi:
                sonuc = KACIRDI
            else:
                sonuc = YANLIS
        else:  # yonetmelikte_yok
            sonuc = DOGRU if bulunamadi_dedi else HALUSINASYON

    sure = perf_counter() - baslangic

    return {
        "soru": soru,
        "kategori": kategori,
        "beklenen_madde": beklenen_madde,
        "dogru_cevap": test.get("dogru_cevap", ""),
        "uretilen_cevap": cevap,
        "sonuc": sonuc,
        "retrieval_isabet": retrieval_isabet,
        "retrieval_llm_icinde": retrieval_llm_icinde,
        "sure_sn": round(sure, 1),
    }


# ============================================================
# RAPOR ÜRETİMİ
# ============================================================
def rapor_olustur(sonuclar: list, sadece_retrieval: bool) -> str:
    """Sonuçlardan Markdown formatında bir doğruluk raporu üretir."""
    var_olanlar = [s for s in sonuclar if s["kategori"] == "yonetmelikte_var"]
    yok_olanlar = [s for s in sonuclar if s["kategori"] == "yonetmelikte_yok"]

    satirlar = []
    ekle = satirlar.append

    ekle("# RAG Yönetmelik Asistanı — Sistematik Doğruluk Testi")
    ekle("")
    ekle(f"**Test tarihi:** {datetime.now().strftime('%d.%m.%Y %H:%M')}  ")
    ekle(f"**Toplam soru:** {len(sonuclar)} "
         f"({len(var_olanlar)} yönetmelikte var, {len(yok_olanlar)} yönetmelikte yok)  ")
    ekle(f"**Embedding modeli:** `{settings.EMBEDDING_MODEL_NAME}`  ")
    ekle(f"**Dil modeli:** `{settings.AKTIF_LLM}`  ")
    ekle(f"**Arama:** Hibrit (BM25 x{settings.HYBRID_BM25_WEIGHT} + "
         f"Vektör x{settings.HYBRID_VECTOR_WEIGHT}), "
         f"top_k={settings.RETRIEVER_TOP_K}, LLM bağlamı={settings.LLM_CONTEXT_TOP_N}  ")
    ekle(f"**Chunk:** {settings.CHUNK_SIZE} karakter / {settings.CHUNK_OVERLAP} örtüşme")
    ekle("")

    # ---- ÖZET ----
    ekle("## 1. Özet Sonuçlar")
    ekle("")

    # Retrieval metrikleri
    olculebilir = [s for s in var_olanlar if s["retrieval_isabet"] is not None]
    if olculebilir:
        isabet = sum(1 for s in olculebilir if s["retrieval_isabet"])
        llm_icinde = sum(1 for s in olculebilir if s["retrieval_llm_icinde"])
        ekle("### Arama (Retrieval) Başarısı")
        ekle("")
        ekle("| Metrik | Sonuç | Oran |")
        ekle("|--------|-------|------|")
        ekle(f"| Doğru madde arama sonuçlarında bulundu | {isabet}/{len(olculebilir)} | "
             f"%{100 * isabet / len(olculebilir):.1f} |")
        ekle(f"| Doğru madde LLM'e gönderilen ilk {settings.LLM_CONTEXT_TOP_N} parçada | "
             f"{llm_icinde}/{len(olculebilir)} | %{100 * llm_icinde / len(olculebilir):.1f} |")
        ekle("")

    if not sadece_retrieval:
        d_var = sum(1 for s in var_olanlar if s["sonuc"] == DOGRU)
        y_var = sum(1 for s in var_olanlar if s["sonuc"] == YANLIS)
        k_var = sum(1 for s in var_olanlar if s["sonuc"] == KACIRDI)
        d_yok = sum(1 for s in yok_olanlar if s["sonuc"] == DOGRU)
        h_yok = sum(1 for s in yok_olanlar if s["sonuc"] == HALUSINASYON)

        ekle("### Cevap (Generation) Başarısı")
        ekle("")
        ekle("| Kategori | Metrik | Sonuç | Oran |")
        ekle("|----------|--------|-------|------|")
        if var_olanlar:
            ekle(f"| Yönetmelikte VAR | Doğru cevap | {d_var}/{len(var_olanlar)} | "
                 f"%{100 * d_var / len(var_olanlar):.1f} |")
            ekle(f"| Yönetmelikte VAR | Yanlış bilgi verdi ⚠️ | {y_var}/{len(var_olanlar)} | "
                 f"%{100 * y_var / len(var_olanlar):.1f} |")
            ekle(f"| Yönetmelikte VAR | Bilgi var ama bulamadı | {k_var}/{len(var_olanlar)} | "
                 f"%{100 * k_var / len(var_olanlar):.1f} |")
        if yok_olanlar:
            ekle(f"| Yönetmelikte YOK | Doğru şekilde reddetti | {d_yok}/{len(yok_olanlar)} | "
                 f"%{100 * d_yok / len(yok_olanlar):.1f} |")
            ekle(f"| Yönetmelikte YOK | Halüsinasyon ⚠️ | {h_yok}/{len(yok_olanlar)} | "
                 f"%{100 * h_yok / len(yok_olanlar):.1f} |")
        ekle("")

        toplam_dogru = d_var + d_yok
        ekle(f"**Genel doğruluk: {toplam_dogru}/{len(sonuclar)} "
             f"(%{100 * toplam_dogru / len(sonuclar):.1f})**")
        ekle("")
        ekle("> **Not:** *Yanlış bilgi* ve *Halüsinasyon* kritik hatalardır — öğrenciyi yanlış "
             "yönlendirir. *Bulamadı* ise güvenli hatadır: sistem bilmediğini söyler, "
             "kullanıcı yönetmeliğe kendisi bakar.")
        ekle("")

        sureler = [s["sure_sn"] for s in sonuclar]
        ekle(f"**Ortalama cevap süresi:** {sum(sureler) / len(sureler):.1f} saniye "
             f"(en hızlı {min(sureler):.1f} sn, en yavaş {max(sureler):.1f} sn)")
        ekle("")

    # ---- DETAY TABLOSU ----
    ekle("## 2. Soru Bazında Detay")
    ekle("")
    ekle("| # | Soru | Beklenen Madde | Arama | Üretilen Cevap | Sonuç |")
    ekle("|---|------|----------------|-------|----------------|-------|")

    for i, s in enumerate(sonuclar, 1):
        if s["retrieval_isabet"] is None:
            arama = "—"
        elif s["retrieval_llm_icinde"]:
            arama = "✅ ilk N'de"
        elif s["retrieval_isabet"]:
            arama = "⚠️ bulundu ama alt sırada"
        else:
            arama = "❌ bulunamadı"

        madde = s["beklenen_madde"] or "—"
        cevap_kisa = s["uretilen_cevap"].replace("\n", " ").replace("|", "/")
        if len(cevap_kisa) > 90:
            cevap_kisa = cevap_kisa[:90] + "..."

        isaret = {
            DOGRU: "✅",
            YANLIS: "❌",
            KACIRDI: "⚠️",
            HALUSINASYON: "❌",
            "-": "—",
        }.get(s["sonuc"], "")

        soru_kisa = s["soru"].replace("|", "/")
        ekle(f"| {i} | {soru_kisa} | {madde} | {arama} | {cevap_kisa} | {isaret} {s['sonuc']} |")

    ekle("")

    # ---- HATALARIN İNCELENMESİ ----
    hatalar = [s for s in sonuclar if s["sonuc"] in (YANLIS, KACIRDI, HALUSINASYON)]
    if hatalar:
        ekle("## 3. Hatalı Sonuçların İncelenmesi")
        ekle("")
        for s in hatalar:
            ekle(f"### {s['sonuc']}: {s['soru']}")
            ekle("")
            ekle(f"- **Beklenen:** {s['dogru_cevap']}")
            ekle(f"- **Üretilen:** {s['uretilen_cevap']}")
            if s["beklenen_madde"]:
                ekle(f"- **Beklenen madde:** {s['beklenen_madde']}")
                ekle(f"- **Arama doğru maddeyi buldu mu:** "
                     f"{'Evet' if s['retrieval_isabet'] else 'Hayır'}")
                ekle(f"- **LLM'e gönderilen parçalar arasında mıydı:** "
                     f"{'Evet' if s['retrieval_llm_icinde'] else 'Hayır'}")
                if s["retrieval_isabet"] and not s["retrieval_llm_icinde"]:
                    ekle("- **Teşhis:** Arama doğru maddeyi buldu ama alt sıralarda kaldığı için "
                         "LLM'e gönderilmedi → `LLM_CONTEXT_TOP_N` artırılabilir veya "
                         "sıralama (re-ranking) iyileştirilebilir.")
                elif s["retrieval_llm_icinde"]:
                    ekle("- **Teşhis:** Doğru metin LLM'e gönderildi ama model doğru cümleyi "
                         "çıkaramadı → prompt iyileştirmesi veya daha büyük model gerekir.")
                elif s["retrieval_isabet"] is False:
                    ekle("- **Teşhis:** Arama doğru maddeyi hiç bulamadı → embedding modeli, "
                         "chunk boyutu veya hibrit ağırlıklar gözden geçirilmelidir.")
            ekle("")

    return "\n".join(satirlar)


# ============================================================
# ANA AKIŞ
# ============================================================
def main():
    parser = argparse.ArgumentParser(
        description="RAG Yönetmelik Asistanı sistematik doğruluk testi",
    )
    parser.add_argument(
        "--sadece-retrieval",
        action="store_true",
        help="Sadece arama başarısını ölç, LLM'i çalıştırma (çok daha hızlı)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Sadece ilk N soruyu test et (hızlı deneme için)",
    )
    arglar = parser.parse_args()

    if not TEST_DOSYASI.exists():
        logger.error(f"Test dosyası bulunamadı: {TEST_DOSYASI}")
        sys.exit(1)

    with open(TEST_DOSYASI, encoding="utf-8") as f:
        veri = json.load(f)

    sorular = veri["sorular"]
    if arglar.limit:
        sorular = sorular[: arglar.limit]

    logger.info("=" * 60)
    logger.info(f"  SİSTEMATİK DOĞRULUK TESTİ — {len(sorular)} soru")
    if arglar.sadece_retrieval:
        logger.info("  MOD: Sadece arama (LLM çalıştırılmayacak)")
    else:
        logger.warning("  MOD: Tam test — her soru ~20-45 sn sürebilir")
        logger.warning(f"  Tahmini süre: ~{len(sorular) * 30 // 60} dakika")
    logger.info("=" * 60)

    sonuclar = []
    for i, test in enumerate(sorular, 1):
        logger.info(f"[{i}/{len(sorular)}] {test['soru']}")
        try:
            sonuc = soruyu_degerlendir(test, arglar.sadece_retrieval)
        except Exception as e:
            logger.error(f"Test hatası: {e}")
            sonuc = {
                "soru": test["soru"],
                "kategori": test["kategori"],
                "beklenen_madde": test.get("beklenen_madde"),
                "dogru_cevap": test.get("dogru_cevap", ""),
                "uretilen_cevap": f"HATA: {e}",
                "sonuc": YANLIS,
                "retrieval_isabet": None,
                "retrieval_llm_icinde": None,
                "sure_sn": 0.0,
            }
        sonuclar.append(sonuc)
        logger.info(f"     → {sonuc['sonuc']}  ({sonuc['sure_sn']} sn)")

    rapor = rapor_olustur(sonuclar, arglar.sadece_retrieval)

    RAPOR_DOSYASI.parent.mkdir(exist_ok=True)
    RAPOR_DOSYASI.write_text(rapor, encoding="utf-8")

    print()
    print(rapor)
    print()
    logger.success(f"Rapor kaydedildi: {RAPOR_DOSYASI.resolve()}")


if __name__ == "__main__":
    main()
