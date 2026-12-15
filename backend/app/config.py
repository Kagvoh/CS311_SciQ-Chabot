"""Cấu hình ứng dụng đọc từ biến môi trường / file .env."""

import os
from functools import lru_cache
from pathlib import Path
from typing import List, Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[1]


def _resolve_backend_path(raw_path: str) -> str:
    p = Path(raw_path).expanduser()
    if p.is_absolute():
        return str(p)
    return str((BACKEND_DIR / p).resolve())


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ---- Ứng dụng & CORS ----
    APP_NAME: str = "SciQ Chatbot API"
    ALLOWED_ORIGINS: str = "*"

    # ---- Gemini LLM ----
    GEMINI_API_KEY: Optional[str] = None
    GOOGLE_API_KEY: Optional[str] = None
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"
    LLM_TEMPERATURE: float = 0.0
    LLM_RETRIES: int = 5
    LLM_MIN_CALL_INTERVAL: float = 0.0

    # ---- Qdrant & Knowledge Base ----
    QDRANT_URL: Optional[str] = None
    QDRANT_API_KEY: Optional[str] = None
    QDRANT_PATH: str = "./data/qdrant_sciq"
    QDRANT_COLLECTION: str = "Sciq_kb"
    KB_DOCS_PATH: str = "./data/kb_docs.jsonl"

    # ---- Mô hình cục bộ (HuggingFace) ----
    EMBED_MODEL: str = "BAAI/bge-m3"
    RERANK_MODEL: str = "BAAI/bge-reranker-v2-m3"
    NLI_MODEL: str = "cross-encoder/nli-deberta-v3-base"
    DEVICE: str = "auto"
    NLI_DEVICE: str = "auto"
    EMBED_MAX_SEQ_LENGTH: int = 512
    HF_HOME: Optional[str] = None

    # ---- Retrieval & Self-Reflection ----
    K_DENSE: int = 20
    K_BM25: int = 20
    RRF_K: int = 60
    TOP_K_CONTEXT: int = 3
    MAX_LOOPS: int = 2
    ENTAIL_THR: float = 0.5
    CONTRA_THR: float = 0.5
    SUPPORT_RATIO_THR: float = 0.5
    EXPAND_K_PER_ITER: int = 10
    MIN_RERANK_SCORE: float = 0.01

    # ---- Dữ liệu SciQ & Chunking ----
    DATASET_NAME: str = "allenai/sciq"
    KB_MODE: str = "open"
    CHUNK_THRESHOLD: int = 1000
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 50
    SEED: int = 42

    # ---- Cơ sở dữ liệu & Vận hành ----
    DATABASE_URL: str = "sqlite:///./data/chat.db"
    MAX_CONCURRENT_REQUESTS: int = Field(default=2, ge=1)
    REQUEST_QUEUE_TIMEOUT: int = Field(default=120, ge=1)
    LOAD_MODELS_ON_STARTUP: bool = True
    TORCH_NUM_THREADS: int = Field(default=0, ge=0)

    @property
    def effective_gemini_api_key(self) -> Optional[str]:
        return self.GEMINI_API_KEY or self.GOOGLE_API_KEY

    @property
    def cors_origins(self) -> List[str]:
        raw = (self.ALLOWED_ORIGINS or "*").strip()
        if raw == "*":
            return ["*"]
        return [o.strip() for o in raw.split(",") if o.strip()]

    @property
    def resolved_kb_docs_path(self) -> str:
        return _resolve_backend_path(self.KB_DOCS_PATH)

    @property
    def resolved_qdrant_path(self) -> str:
        return _resolve_backend_path(self.QDRANT_PATH)

    @property
    def database_url_sqlalchemy(self) -> str:
        url = self.DATABASE_URL.strip()
        if url.startswith("postgres://"):
            return "postgresql://" + url[len("postgres://"):]
        if url.startswith("sqlite:///"):
            db_part = url[len("sqlite:///"):]
            if db_part and db_part != ":memory:" and not Path(db_part).is_absolute():
                resolved = (BACKEND_DIR / db_part).resolve().as_posix()
                return f"sqlite:///{resolved}"
        return url


@lru_cache
def get_settings() -> Settings:
    return Settings()


def _apply_hf_home() -> None:
    """Đặt HF_HOME (thư mục cache mô hình HuggingFace) trước khi import transformers/huggingface_hub."""
    try:
        hf_home = Settings().HF_HOME
    except Exception:
        return
    if hf_home:
        os.environ.setdefault("HF_HOME", _resolve_backend_path(hf_home))


_apply_hf_home()
