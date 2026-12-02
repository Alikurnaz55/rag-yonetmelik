"""
============================================================
api.py — FastAPI Endpoint Tanımları
------------------------------------------------------------
Bu modül, .NET MVC frontend'inin bağlanacağı REST API'yi tanımlar.

Endpoint'ler:
    GET  /                 → Sağlık kontrolü (health check)
    GET  /api/health       → Detaylı sistem durumu
    POST /api/soru         → Soru gönder, cevap al (hibrit RAG)
    GET  /api/ara          → Debug: sadece vektör arama
    GET  /api/ara-hibrit   → Debug: hibrit arama (BM25 + vektör)
    GET  /swagger          → Swagger UI (otomatik)

.NET tarafında bu URL'lere HttpClient ile istek atılacak.
============================================================
"""

import asyncio
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from loguru import logger

from app.config import settings
from app.rag_engine import veritabani_yukle, embedding_yukle


# ============================================================
# REQUEST / RESPONSE MODELLERİ (Pydantic)
# ============================================================

class SoruIstegi(BaseModel):
    """
    POST /api/soru endpoint'ine gönderilecek JSON gövdesi.

    Örnek:
        {
            "soru": "Mazeret sınavı için kaç günde başvurmalıyım?",
            "kaynak_goster": true
        }
    """
    soru: str = Field(
        ...,
        min_length=5,
        max_length=500,
        description="Yönetmelik hakkındaki sorunuz",
        example="Mazeret sınavı için kaç günde başvurmalıyım?",
    )
    kaynak_goster: bool = Field(
        default=True,
        description="Cevabın dayandığı yönetmelik maddelerini göster",
    )


class KaynakBilgisi(BaseModel):
    """
    Cevabın üretildiği yönetmelik parçasının bilgisi.

    NOT: Bu listede SADECE cevabı gerçekten üreten parçalar yer alır.
    Arama daha geniş yapılır ama LLM'e yalnızca en alakalı ilk birkaç parça
    gönderilir; cevaba katkısı olmayan arama sonuçları burada gösterilmez.
    Aramanın tamamını görmek için: GET /api/ara-hibrit
    """
    madde: str = Field(
        default="belirlenemedi",
        description="Yönetmelik madde numarası (örn. 'MADDE 8')",
        examples=["MADDE 8"],
    )
    metin: str = Field(description="İlgili yönetmelik metni (kısaltılmış)")
    sayfa: int | str = Field(description="PDF sayfa numarası")
    dosya: str = Field(description="Kaynak PDF dosya adı")


class SoruCevabi(BaseModel):
    """
    POST /api/soru endpoint'inden dönen JSON cevabı.

    Örnek:
        {
            "cevap": "Mazeret belgesi ile 7 gün içinde başvurmalısınız.",
            "kaynaklar": [...],
            "istek_suresi_ms": 1234,
            "zaman": "2025-01-01T12:00:00"
        }
    """
    cevap: str
    kaynaklar: list[KaynakBilgisi] = []
    istek_suresi_ms: float = Field(description="Yanıt üretme süresi (ms)")
    zaman: str = Field(description="ISO 8601 formatında istek zamanı")


class SistemDurumu(BaseModel):
    """GET /api/health endpoint'inden dönen sistem durumu."""
    durum: str
    veritabani_hazir: bool
    koleksiyon_adi: str
    belge_sayisi: int
    model: str
    versiyon: str
    zaman: str


# ============================================================
# UYGULAMA BAŞLATMA / KAPATMA (Lifespan)
# ============================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Uygulama başlarken embedding, veritabanı ve LLM'i önceden yükler.
    Bu sayede ilk istekteki bekleme süresi tamamen sıfırlanır.
    """
    from app.rag_engine import llm_yukle, hibrit_retriever_olustur
    logger.info("API başlatılıyor — bileşenler yükleniyor...")
    try:
        embedding_yukle()    # Embedding modelini önbellekle
        veritabani_yukle()   # ChromaDB'yi önbellekle
        await asyncio.to_thread(hibrit_retriever_olustur)  # BM25 + Vektör hibrit retriever'ı kur
        logger.info("LLM modeli önceden RAM'e yükleniyor (böylece ilk istek beklemez)...")
        await asyncio.to_thread(llm_yukle)  # LLM'i RAM'e yükle
        logger.success("Tüm bileşenler (Embedding + ChromaDB + Hibrit Retriever + LLM) hazır! API istekleri kabul ediliyor.")
    except Exception as e:
        logger.error(f"Başlatma hatası: {e}")
        logger.warning("ingest.py çalıştırıldı mı? ChromaDB dizini mevcut mu?")
    yield
    logger.info("API kapatılıyor...")


# ============================================================
# FASTAPI UYGULAMA TANIMI
# ============================================================

app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "Gaziantep İslam Bilim ve Teknoloji Üniversitesi yönetmeliğine dayalı "
        "RAG tabanlı soru-cevap API'si. "
        "Sorularınızı Türkçe olarak gönderin, yönetmeliğe dayalı cevap alın."
    ),
    version=settings.APP_VERSION,
    docs_url="/swagger",        # Swagger UI → /swagger
    redoc_url="/redoc",         # ReDoc UI → /redoc
    lifespan=lifespan,
)

# ============================================================
# CORS — .NET MVC Frontend İçin İzin Ver
# ============================================================
# .NET tarafı farklı bir port veya domain'den istek atacaksa
# bu ayarın origins listesini genişlet.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],          # Geliştirme ortamı için herkese açık
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# ENDPOINT 1: ANA SAYFA / SAĞLIK KONTROLÜ
# ============================================================

@app.get("/", tags=["Genel"], summary="Ana sayfa")
async def ana_sayfa():
    """
    API'nin çalışıp çalışmadığını basitçe kontrol eder.
    .NET tarafından ping atarak servisin ayakta olduğunu doğrulamak için kullanılır.
    """
    return {
        "mesaj": f"{settings.APP_NAME} API'si çalışıyor!",
        "swagger": "/swagger",
        "versiyon": settings.APP_VERSION,
    }


@app.get("/api/health", response_model=SistemDurumu, tags=["Genel"], summary="Sistem durumu")
async def sistem_durumu():
    """
    ChromaDB ve embedding modelinin durumunu döner.
    .NET tarafı bu endpoint ile sistem sağlığını izleyebilir.
    """
    try:
        db = veritabani_yukle()
        koleksiyon = db.get()
        belge_sayisi = len(koleksiyon.get("ids", []))
        db_hazir = True
    except Exception as e:
        logger.warning(f"Sağlık kontrolü hatası: {e}")
        belge_sayisi = 0
        db_hazir = False

    return SistemDurumu(
        durum="hazir" if db_hazir else "hata",
        veritabani_hazir=db_hazir,
        koleksiyon_adi=settings.CHROMA_COLLECTION_NAME,
        belge_sayisi=belge_sayisi,
        model=settings.EMBEDDING_MODEL_NAME,
        versiyon=settings.APP_VERSION,
        zaman=datetime.now().isoformat(),
    )


# ============================================================
# ENDPOINT 2: SORU SOR (ANA ENDPOINT)
# ============================================================

@app.post("/api/soru", response_model=SoruCevabi, tags=["RAG"], summary="Yönetmelik sorusu sor")
async def soru_sor(istek: SoruIstegi):
    """
    ## Yönetmelik Soru-Cevap Endpoint'i

    Kullanıcının doğal dil sorusunu alır, yönetmelik vektör veritabanında
    ilgili bölümleri bulur ve yerel LLM ile Türkçe cevap üretir.
    """
    from time import perf_counter
    from app.rag_engine import rag_soru_sor

    if not istek.soru.strip():
        raise HTTPException(status_code=400, detail="Soru boş olamaz.")

    logger.info(f"[API] Yeni soru: {istek.soru[:80]}...")
    baslangic = perf_counter()

    try:
        # Bloklayıcı senkron RAG sürecini ayrı bir thread'de çalıştır
        sonuc = await asyncio.to_thread(rag_soru_sor, istek.soru)
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        logger.error(f"Soru işleme hatası: {e}")
        raise HTTPException(status_code=500, detail=f"Cevap üretilemedi: {str(e)}")

    sure_ms = (perf_counter() - baslangic) * 1000

    kaynaklar = sonuc["kaynaklar"] if istek.kaynak_goster else []

    return SoruCevabi(
        cevap=sonuc["cevap"],
        kaynaklar=[KaynakBilgisi(**k) for k in kaynaklar],
        istek_suresi_ms=round(sure_ms, 2),
        zaman=datetime.now().isoformat(),
    )


# ============================================================
# ENDPOINT 3: BENZER CHUNK'LARI LISTELE (Debug/Test Amaçlı)
# ============================================================

def _veritabaninda_ara_sync(sorgu: str, k: int):
    db = veritabani_yukle()
    return db.similarity_search_with_score(sorgu, k=k)


@app.get("/api/ara", tags=["RAG"], summary="Vektör veritabanında ara (debug)")
async def veritabaninda_ara(sorgu: str, k: int = 3):
    """
    LLM kullanmadan sadece ChromaDB'de benzer chunk'ları listeler.
    """
    if not sorgu.strip():
        raise HTTPException(status_code=400, detail="Sorgu boş olamaz.")

    try:
        sonuclar = await asyncio.to_thread(_veritabaninda_ara_sync, sorgu, k)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return {
        "sorgu": sorgu,
        "yontem": "sadece vektör (anlamsal) arama",
        "sonuclar": [
            {
                "metin": doc.page_content[:400],
                "benzerlik_skoru": round(1 - float(skor), 4),
                "sayfa": doc.metadata.get("page", "?"),
                "dosya": doc.metadata.get("kaynak_dosya", "?"),
            }
            for doc, skor in sonuclar
        ],
    }


# ============================================================
# ENDPOINT 4: HİBRİT ARAMA (BM25 + Vektör) — Debug/Karşılaştırma
# ============================================================

def _hibrit_ara_sync(sorgu: str, k: int):
    from app.rag_engine import hibrit_ara
    return hibrit_ara(sorgu, k)


@app.get("/api/ara-hibrit", tags=["RAG"], summary="Hibrit arama (BM25 + Vektör) - debug")
async def veritabaninda_hibrit_ara(sorgu: str, k: int = 5):
    """
    LLM kullanmadan hibrit retriever'ın (BM25 anahtar kelime + vektör
    anlamsal arama, reciprocal rank fusion ile harmanlanmış) sonuçlarını
    döner. `/api/ara` (sadece vektör) ile karşılaştırarak hibrit aramanın
    kesin ifadeleri (örn. "Madde 14") ne kadar daha iyi yakaladığını
    gözlemleyebilirsin.
    """
    if not sorgu.strip():
        raise HTTPException(status_code=400, detail="Sorgu boş olamaz.")

    try:
        sonuclar = await asyncio.to_thread(_hibrit_ara_sync, sorgu, k)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return {
        "sorgu": sorgu,
        "yontem": "hibrit (BM25 + vektör, reciprocal rank fusion)",
        "sonuclar": sonuclar,
    }


# ============================================================
# HATA YÖNETİMİ
# ============================================================

@app.exception_handler(Exception)
async def genel_hata_yoneticisi(request: Request, exc: Exception):
    """Yakalanmamış tüm hataları temiz bir JSON formatında döner."""
    logger.error(f"Beklenmeyen hata [{request.url}]: {exc}")
    return JSONResponse(
        status_code=500,
        content={"hata": "Sunucu hatası", "detay": str(exc)},
    )
