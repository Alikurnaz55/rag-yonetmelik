# RAG Tabanlı Akıllı Yönetmelik Soru-Cevap Sistemi

> **Staj Projesi** — Gaziantep İslam Bilim ve Teknoloji Üniversitesi yönetmeliğine dayalı, tamamen ücretsiz ve yerel çalışan AI asistan.

---

## 📁 Klasör Yapısı

```
rag-yonetmelik/
├── app/
│   ├── __init__.py       ← Python paketi tanımı
│   ├── config.py         ← Merkezi yapılandırma (.env okur)
│   ├── rag_engine.py     ← RAG motoru (Retrieval + Generation)
│   └── api.py            ← FastAPI endpoint'leri
│
├── data/
│   ├── pdfs/             ← PDF dosyalarını buraya koy (birden fazla olabilir)
│   │   └── lisans_yonetmeligi.pdf
│   └── chroma_db/        ← ingest.py tarafından oluşturulur (git'e ekleme)
│
├── logs/                 ← Otomatik oluşturulur
│
├── tests/
│   └── test_sorulari.json   ← 28 soruluk doğrulanmış test seti
│
├── ingest.py             ← PDF → ChromaDB (bir kez çalıştır)
├── run_api.py            ← API sunucusunu başlat
├── evaluate.py           ← Sistematik doğruluk testi + rapor üretici
├── test_pipeline.py      ← Tek soruluk hızlı test
├── requirements.txt      ← Python bağımlılıkları
├── .env.example          ← Yapılandırma şablonu
└── .gitignore
```

---

## 🚀 Kurulum Adımları

### 1. Sanal Ortam Oluştur

```bash
python -m venv .venv
.venv\Scripts\activate      # Windows
# source .venv/bin/activate  # Linux/Mac
```

### 2. Bağımlılıkları Yükle

```bash
pip install -r requirements.txt
```

> ⏱️ İlk kurulum ~5–10 dakika sürebilir (PyTorch dahil).

### 3. Ortam Değişkenlerini Ayarla

```bash
copy .env.example .env
# .env dosyasını düzenle (varsayılanlar çoğu zaman yeterli)
```

### 4. PDF'leri Yerleştir

```
data/pdfs/   ← yönetmelik PDF'lerinin tümünü buraya koy (istediğin kadar dosya olabilir)
```

### 5. Veri İndeksleme (Bir Kez Çalıştır)

```bash
python ingest.py            # data/pdfs içindeki TÜM PDF'leri işler
python ingest.py --reset    # veritabanını sıfırdan kurar (embedding modeli değiştiğinde şart)
```

Bu komut:
- `data/pdfs/` klasöründeki tüm PDF'leri okur
- 500 karakterlik chunk'lara böler
- HuggingFace embedding modeli ile vektöre çevirir
- ChromaDB'ye kaydeder (`data/chroma_db/`)

### 6. API'yi Başlat

```bash
python run_api.py
```

---

## 🔌 API Endpoint'leri

| Method | URL | Açıklama |
|--------|-----|----------|
| `GET` | `/` | Sağlık kontrolü |
| `GET` | `/api/health` | Detaylı sistem durumu |
| `POST` | `/api/soru` | **Soru sor, cevap al (hibrit RAG)** |
| `GET` | `/api/ara?sorgu=...` | Debug: sadece vektör araması |
| `GET` | `/api/ara-hibrit?sorgu=...` | Debug: hibrit arama (BM25 + vektör) |
| `GET` | `/swagger` | Swagger UI |

### Örnek İstek (POST /api/soru)

```json
{
  "soru": "Mazeret sınavı için kaç gün içinde başvurmalıyım?",
  "kaynak_goster": true
}
```

### Örnek Cevap

```json
{
  "cevap": "Öğrenci, mazeretinin bitiminden itibaren yedi gün içerisinde mazeret belgesi ile ilgili dekanlığa/müdürlüğe yazılı başvuruda bulunur.",
  "kaynaklar": [
    {
      "madde": "MADDE 27",
      "metin": "Öğrenci, mazeretinin bitiminden itibaren yedi gün içerisinde...",
      "sayfa": 9,
      "dosya": "lisans_yonetmeligi.pdf"
    }
  ],
  "istek_suresi_ms": 21907.04,
  "zaman": "2026-08-14T12:00:00"
}
```

> **`kaynaklar` listesi hakkında:** Burada sadece cevabı **gerçekten üreten** parçalar yer alır
> (`LLM_CONTEXT_TOP_N` kadar). Arama daha geniş yapılır ama cevaba katkısı olmayan arama
> sonuçları kaynak olarak gösterilmez — aksi halde kullanıcı, cevapla ilgisi olmayan maddeleri
> de "dayanak" sanardı. Aramanın tamamını görmek için `GET /api/ara-hibrit` kullanın.
> Cevap yönetmelikte bulunamazsa `kaynaklar` boş döner.

### Yönetmelikte olmayan bir soru sorulursa

```json
{
  "cevap": "Bu konuda yönetmelikte bilgi bulunmamaktadır.",
  "kaynaklar": [],
  "istek_suresi_ms": 21907.04,
  "zaman": "2026-08-14T12:00:00"
}
```

### .NET MVC'den Çağırma (C#)

```csharp
var client = new HttpClient { BaseAddress = new Uri("http://localhost:8000") };
var payload = new { soru = "Derslere devam zorunluluğu nedir?", kaynak_goster = true };
var content = new StringContent(JsonSerializer.Serialize(payload), Encoding.UTF8, "application/json");
var response = await client.PostAsync("/api/soru", content);
var result = await response.Content.ReadAsStringAsync();
```

---

## 🧪 Test

### A) Sistematik Doğruluk Testi (`evaluate.py`) — **asıl ölçüm aracı**

`tests/test_sorulari.json` içinde, yönetmelik metninden **birebir doğrulanmış** 28 soru bulunur:

- **20 soru** yönetmelikte cevabı OLAN sorular (devam zorunluluğu, mazeret süresi, harf notları…)
- **8 soru** yönetmelikte cevabı OLMAYAN sorular (yemekhane, kütüphane, wifi…) → sistemin **uydurmaması** beklenir

```bash
# Sadece arama başarısını ölç (LLM çalışmaz, ~1 dakika)
python evaluate.py --sadece-retrieval

# İlk 5 soruyla hızlı deneme
python evaluate.py --limit 5

# Tam test (LLM dahil, ~15 dakika)
python evaluate.py
```

Sonuç hem terminale yazılır hem de **`logs/test_sonuclari.md`** dosyasına kaydedilir.

#### Ölçülen metrikler

| Metrik | Ne anlama gelir |
|--------|-----------------|
| **Arama isabeti** | Doğru yönetmelik maddesi arama sonuçlarında bulundu mu? |
| **İlk N'de mi** | Doğru madde, LLM'e gönderilen ilk `LLM_CONTEXT_TOP_N` parça arasında mıydı? |
| **DOĞRU** | Cevap doğru bilgiyi içeriyor |
| **YANLIŞ** ⚠️ | Yönetmelikte var ama sistem **yanlış bilgi** verdi — *kritik hata* |
| **KAÇIRDI** | Yönetmelikte var ama sistem "bulunamadı" dedi — *güvenli hata* |
| **HALÜSİNASYON** ⚠️ | Yönetmelikte YOK ama sistem bir şey **uydurdu** — *kritik hata* |

Arama ve cevap metriklerinin ayrı ölçülmesi, bir hata çıktığında sorunun **aramada mı yoksa
dil modelinde mi** olduğunu gösterir. Rapor, her hata için otomatik bir *teşhis* satırı da üretir
(örn. *"Doğru metin LLM'e gönderildi ama model doğru cümleyi çıkaramadı → prompt iyileştirmesi
veya daha büyük model gerekir"*).

### B) Tek Soruluk Hızlı Test (`test_pipeline.py`)

```bash
# Sadece ChromaDB retrieval testi (LLM olmadan, hızlı)
python test_pipeline.py --sadece-retrieval --soru "Derslere devam zorunluluğu nedir?"

# Tam RAG testi (LLM dahil, yavaş)
python test_pipeline.py --soru "Mazeret sınavı için kaç günde başvurmalıyım?"
```

### C) Swagger UI üzerinden elle test

`python run_api.py` → http://localhost:8000/swagger

---

## 🤖 Kullanılan Modeller

| Görev | Model | Hassasiyet | RAM | Açıklama |
|-------|-------|-----------|-----|----------|
| Embedding | `paraphrase-multilingual-MiniLM-L12-v2` | — | ~470MB | Metni vektöre çevirir, 50+ dil (Türkçe dahil) |
| LLM | `Qwen/Qwen2.5-3B-Instruct` | `bfloat16` | ~5.7GB | Cevap üretir (ChatML formatı) |

> **Embedding modeli neden değişti?** `all-MiniLM-L6-v2` İngilizce odaklıydı ve Türkçe sorularda semantik eşleşme zayıftı
> (bkz. staj raporu 3.5). Çok dilli modele geçiş bu sorunu doğrudan hedefler.
> Embedding modelini değiştirdikten sonra **mutlaka** `python ingest.py --reset` çalıştırın —
> vektör boyutları ve uzayı değişir, eski index'le uyumsuz olur.
> LLM değiştirmek ise indeksi etkilemez, `ingest.py` gerekmez.

---

## 📊 Model Karşılaştırma Deneyi

Sistem, 28 soruluk test setiyle farklı yapılandırmalarda ölçüldü. Arama (retrieval)
başarısı **tüm yapılandırmalarda %100** olduğu için aşağıdaki farkların tamamı
**cevap üretme (generation)** aşamasından kaynaklanmaktadır.

| Yapılandırma | Doğru | Yanlış bilgi ⚠️ | Halüsinasyon ⚠️ | Bulamadı | **Kritik hata** | Ort. süre |
|---|---|---|---|---|---|---|
| Qwen2.5-**1.5B**, float32 | 21/28 (%75) | 6 | 1 | 0 | **7** | 17 sn |
| Qwen2.5-**3B**, bfloat16 | 19/28 (%68) | 1 | 0 | 8 | **1** | 95 sn |
| Qwen2.5-**3B**, float32 | *(aynı cevaplar)* | — | — | — | — | 220 sn |

### Deneylerden çıkan üç bulgu

**1. Model büyütmek "doğruluğu" düşürdü ama sistemi güvenli hale getirdi.**
Genel doğruluk %75'ten %68'e düştü; buna karşılık **kritik hata sayısı 7'den 1'e indi.**
3B model, "yanlış cevap verme"yi "cevap verememe" ile takas etti. Bir yönetmelik
asistanında bu doğru yöndeki bir takastır: öğrenciyi yanlış yönlendirmek, cevap
verememekten çok daha zararlıdır. Bu nedenle **genel doğruluk oranı tek başına
yanıltıcı bir metriktir**; kritik hata sayısı esas alınmalıdır.

**2. Sayısal hassasiyet (bfloat16 → float32) hiçbir fark yaratmadı — hipotez çürütüldü.**
3B modelin yanlış cümle seçmesinin sebebinin `bfloat16`'nın düşük mantis hassasiyeti
olabileceği düşünüldü. float32 ile tekrarlanan testte **cevaplar birebir aynı çıktı**,
üstelik süre 95 sn'den 220 sn'ye yükseldi (11.5 GB model, 15.7 GB RAM'de bellek
baskısı yarattı). Sonuç: hata kaynağı sayısal hassasiyet değil, modelin bağlam
içinden doğru cümleyi seçme kapasitesidir. `bfloat16` bu donanımda hem hızlı hem
eşit kalitede olduğu için nihai yapılandırmada tercih edilmiştir.

**3. Prompt katılığı, "reddetme" ile "yanlış cevap" arasındaki dengeyi belirliyor.**
Prompt'taki `"strict"` ifadesi kaldırılıp reddetme kuralı yumuşatıldığında reddetme
oranı sıfırlandı — ancak reddedilen soruların çoğu doğru cevaba değil **yanlış cevaba**
dönüştü. Yani güvenli hata, tehlikeli hataya dönüştü. Bu nedenle nihai sürümde
**katı prompt bilinçli olarak korunmuştur.**

---

### Ölçümlerin tekrarlanabilirliği hakkında önemli not

Aynı model, aynı prompt ve aynı ayarlarla tekrarlanan testlerde **bazı soruların
sonucu değişebilmektedir.** Örneğin "Derslere devam zorunluluğu yüzde kaçtır?"
sorusu bir çalıştırmada KAÇIRDI, sonraki çalıştırmada DOĞRU sonucunu vermiştir.

Bu bir hata değildir; nedeni şudur: `do_sample=False` ayarı modelin rastgele
kelime seçmesini engeller, ancak PyTorch'un CPU üzerindeki çok iş parçacıklı
(multi-threaded) toplama işlemleri her çalıştırmada aynı sırayla gerçekleşmez.
Kayan noktalı aritmetikte toplama birleşme özelliği taşımadığından
(`(a+b)+c ≠ a+(b+c)`) sonuçlar arasında çok küçük sapmalar oluşur. `bfloat16`
hassasiyetinde mantis yalnızca 8 bit olduğu için, iki kelimenin olasılığı
birbirine yakın olduğunda bu küçük sapma seçimi değiştirebilir.

**Sonuç olarak yukarıdaki yüzdeler kesin değerler değil, örneklem sonuçlarıdır.**
Kesin bir doğruluk oranı ifade etmek için testin birden fazla kez çalıştırılıp
ortalamasının alınması gerekir. Buna karşılık **kritik hata sayısının düşüklüğü**
(yanlış bilgi ve halüsinasyon) tüm çalıştırmalarda tutarlı biçimde gözlenmiştir.

---

## ⚠️ Bilinen Sınırlar

- **Cevaplanabilir soruların yaklaşık %40'ında sistem "Bu konuda yönetmelikte bilgi
  bulunmamaktadır" der.** Doğru yönetmelik maddesi aramada bulunmuş ve modele
  gönderilmiş olmasına rağmen, 3B parametreli model bağlam içinden doğru cümleyi
  çıkaramamaktadır. Bu, bilinçli olarak kabul edilmiş bir maliyettir (bkz. prompt
  tasarım notu, `app/rag_engine.py`).
- **Cevap süresi CPU'da 60–120 saniyedir.** Gerçek zamanlı bir öğrenci arayüzü için
  yüksektir; GPU ile saniyeler mertebesine iner.
- **Kaynak atıfı madde seviyesindedir, fıkra seviyesinde değildir.** Bir chunk iki
  maddeye yayıldığında etiket `MADDE 26-27` biçiminde aralık olarak verilir.
- **Sistem tek bir yönetmelik üzerinde ölçülmüştür.** Çoklu PDF desteği kodda mevcuttur
  ancak birden fazla yönetmelikle doğruluk ölçümü yapılmamıştır.

### Gelecek çalışma önerileri

| Öneri | Beklenen etki |
|---|---|
| 8B+ parametreli model (Llama-3-8B, Qwen2.5-7B) | %40'lık kaçırma oranının belirgin düşmesi |
| GPU üzerinde çalıştırma | Cevap süresinin saniyeler mertebesine inmesi |
| Madde/fıkra bazlı chunk'lama | "MADDE 27/1" düzeyinde hassas kaynak atıfı |
| Yeniden sıralama (re-ranking) modeli | Doğru maddenin bağlamda ilk sıraya yerleşmesi |

---

## 🔀 Hibrit Arama (BM25 + Vektör)

Mimari dokümanında planlanan hibrit arama stratejisi artık `app/rag_engine.py` içinde uygulanıyor:

- **BM25** (`langchain_community.retrievers.BM25Retriever`): klasik anahtar kelime araması. "Madde 14", "yaz okulu" gibi kesin ifadeleri kaçırmaz.
- **Vektör** (`Chroma.as_retriever`): anlamsal (semantic) arama. Farklı kelimelerle sorulan ama anlamca yakın soruları yakalar.
- İkisi `langchain.retrievers.EnsembleRetriever` ile **reciprocal rank fusion** kullanılarak birleştirilir (ağırlıklar `.env`'de `HYBRID_BM25_WEIGHT` / `HYBRID_VECTOR_WEIGHT`, varsayılan 0.5/0.5).
- `POST /api/soru` artık bu hibrit retriever'ı kullanır. `/api/ara` (sadece vektör) ve `/api/ara-hibrit` (hibrit) endpoint'lerini Swagger'dan karşılaştırarak farkı doğrudan gözlemleyebilirsin.

---

## 📋 Geliştirme Günlüğü

| Gün | Yapılan |
|-----|---------|
| 1 | Proje mimarisi, `ingest.py`, `config.py` |
| 2 | `rag_engine.py`, `api.py`, `run_api.py` |
| 3 | Hibrit arama (BM25+vektör), çok dilli embedding modeli, çoklu PDF desteği |
| 4 | Test ve düzeltmeler: chunk boyutu, "bulunamadı" davranışı, Lost in the Middle, madde bazlı kaynak gösterme |
| 5+ | .NET MVC frontend entegrasyonu |

---

## 🐞 Test Sürecinde Tespit Edilen ve Çözülen Sorunlar

Sistem gerçek yönetmelik sorularıyla test edilirken tespit edilen hatalar ve uygulanan çözümler:

| # | Belirti | Kök Sebep | Çözüm |
|---|---------|-----------|-------|
| 1 | "Yabancı dil muafiyet sınavı kaç puan?" sorusuna **yanlış** cevap ("50 puan") | Cevap cümlesi (Madde 8/2, "70 ve daha yukarı") chunk sınırında bölünmüştü; model başka maddeden benzer bir cümle almıştı | `CHUNK_SIZE` 500→800, `CHUNK_OVERLAP` 100→150 |
| 2 | Bazı sorularda **boş cevap** (`""`) dönmesi | Prompt'ta "cevabı bulamazsan ne yapacaksın" talimatı yoktu | Prompt'a `NOT_FOUND` talimatı + kodda boş cevap güvenlik ağı |
| 3 | Cevap kaynaklarda **açıkça dururken** "bilgi bulunmamaktadır" denmesi | Hibrit birleşim sonrası 11 chunk (~8000 karakter) LLM'e gidiyordu; 1.5B model uzun bağlamda kayboluyordu (*Lost in the Middle*, bkz. rapor 3.6) | Retrieval geniş (`RETRIEVER_TOP_K=8`), LLM bağlamı dar (`LLM_CONTEXT_TOP_N=4`) + parçaların numaralandırılması |
| 4 | `kaynaklar` listesinde cevaba katkısı olmayan maddelerin de görünmesi | Kaynaklar için retriever **ikinci kez** çağrılıyor, tüm sonuçlar kaynak sanılıyordu | LCEL zinciri `RunnableParallel` ile yeniden kuruldu: arama tek kez yapılıyor, yalnızca LLM'e giden parçalar kaynak olarak dönüyor |
| 5 | Kaynakta sadece sayfa numarası vardı, madde numarası yoktu | Chunk metadata'sında madde bilgisi tutulmuyordu | `ingest.py` içinde `madde_numaralarini_etiketle()` — her chunk'a `MADDE N` etiketi yazılıyor |
