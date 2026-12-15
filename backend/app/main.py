"""Điểm khởi chạy ứng dụng FastAPI cho SciQ RAG Chatbot."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router as api_router
from app.config import get_settings
from app.db.database import init_db
from app.service import chatbot_service

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    init_db()
    if settings.LOAD_MODELS_ON_STARTUP:
        chatbot_service.start_background_load()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.APP_NAME,
        description="API hỏi đáp khoa học SciQ sử dụng Hybrid RAG (Qdrant + BM25 + Reranker) + Gemini + NLI Self-Reflection.",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=settings.cors_origins != ["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router)

    @app.get("/", tags=["root"])
    def root():
        return {
            "app": settings.APP_NAME,
            "status": chatbot_service.status,
            "docs": "/docs",
            "health": "/api/health",
        }

    return app


app = create_app()
