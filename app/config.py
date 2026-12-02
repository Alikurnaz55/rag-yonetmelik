"""
============================================================
config.py — Merkezi Yapılandırma Modülü
------------------------------------------------------------
Tüm uygulama ayarları burada toplanır.
pydantic-settings sayesinde .env dosyasından otomatik okunur.
Başka modüllerde `from app.config import settings` ile çağrılır.
============================================================
"""

from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    """
    Uygulama genelindeki tüm yapılandırma değerleri.
    .env dosyasındaki değerleri otomatik olarak okur.
    """

    # --- Uygulama Genel ---
    APP_NAME: str = "RAG Yönetmelik Asistanı"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # --- Dosya Yolları ---
    DATA_DIR: Path = Path("./data/pdfs")
    CHROMA_PERSIST_DIR: Path = Path("./data/chroma_db")

    
    EMBEDDING_MODEL_NAME: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

    
    LLM_BACKEND: str = "transformers"

   
    LLM_MODEL_NAME: str = "Qwen/Qwen2.5-1.5B-Instruct"

    
    OLLAMA_MODEL: str = "qwen2.5:7b"
    OLLAMA_BASE_URL: str = "http://localhost:11434"

   
    PROMPT_MODU: str = "kati"
   
    OLLAMA_NUM_CTX: int = 4096

  
    LLM_DTYPE: str = "float32"

    # --- ChromaDB ---
    CHROMA_COLLECTION_NAME: str = "yonetmelik_collection"
    
    RETRIEVER_TOP_K: int = 8

    
    LLM_CONTEXT_TOP_N: int = 4

    
    HYBRID_BM25_WEIGHT: float = 0.5
    HYBRID_VECTOR_WEIGHT: float = 0.5

    
    CHUNK_SIZE: int = 800
    CHUNK_OVERLAP: int = 150

    # --- API Sunucusu ---
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000

    @property
    def AKTIF_LLM(self) -> str:
        """
        O an gerçekten kullanılan dil modelinin adı.

        Test raporlarında bunu kullanmak önemli. Aksi halde arka uç ollama
        iken bile rapora transformers modelinin adı yazılır ve hangi
        ölçümün hangi modele ait olduğu karışır.
        """
        if self.LLM_BACKEND.lower() == "ollama":
            return f"{self.OLLAMA_MODEL} (Ollama, 4 bit)"
        return f"{self.LLM_MODEL_NAME} ({self.LLM_DTYPE})"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"  # .env'de fazladan alan olursa hata verme


# Singleton nesne — diğer modüller bunu import eder
settings = Settings()
