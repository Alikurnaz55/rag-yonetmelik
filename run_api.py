"""
============================================================
run_api.py — API Sunucusu Başlatma Noktası
------------------------------------------------------------
Bu script, FastAPI uygulamasını Uvicorn ile başlatır.

Kullanım:
    python run_api.py
    python run_api.py --host 0.0.0.0 --port 8000 --reload

Sunucu başladıktan sonra:
    → Swagger UI: http://localhost:8000/swagger
    → ReDoc:      http://localhost:8000/redoc
    → API root:   http://localhost:8000/
============================================================
"""

import argparse
import uvicorn
from pathlib import Path
from loguru import logger

from app.config import settings


def main():
    parser = argparse.ArgumentParser(
        description="RAG Yönetmelik API Sunucusu",
    )
    parser.add_argument("--host", default=settings.API_HOST, help="Sunucu adresi")
    parser.add_argument("--port", type=int, default=settings.API_PORT, help="Port numarası")
    parser.add_argument(
        "--reload",
        action="store_true",
        default=False,
        help="Kod değişikliklerinde otomatik yeniden başlat (geliştirme modu)",
    )
    arglar = parser.parse_args()

    # Önkoşul kontrolü: ChromaDB mevcut mu?
    if not settings.CHROMA_PERSIST_DIR.exists():
        logger.warning(
            "⚠️  ChromaDB dizini bulunamadı!\n"
            "   Önce şunu çalıştırın: python ingest.py\n"
            f"   Beklenen konum: {settings.CHROMA_PERSIST_DIR.resolve()}"
        )
    else:
        logger.info(f"✓ ChromaDB hazır: {settings.CHROMA_PERSIST_DIR.resolve()}")

    # Log dizinini oluştur
    Path("logs").mkdir(exist_ok=True)

    logger.info(f"API başlatılıyor → http://{arglar.host}:{arglar.port}")
    logger.info(f"Swagger UI → http://localhost:{arglar.port}/swagger")

    uvicorn.run(
        "app.api:app",         # "modül:uygulama_nesnesi" formatı
        host=arglar.host,
        port=arglar.port,
        reload=arglar.reload,  # True ise kod değişince sunucu yeniden başlar
        log_level="info",
        access_log=True,
    )


if __name__ == "__main__":
    main()
