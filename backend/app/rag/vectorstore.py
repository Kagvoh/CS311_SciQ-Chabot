"""Kết nối Qdrant (Cloud hoặc cục bộ) và khởi tạo QdrantVectorStore."""

import logging
from pathlib import Path

from langchain_qdrant import QdrantVectorStore
from qdrant_client import QdrantClient

from app.config import Settings

logger = logging.getLogger(__name__)


def get_qdrant_client(settings: Settings) -> QdrantClient:
    if settings.QDRANT_URL:
        logger.info("Kết nối Qdrant Cloud/Server tại %s", settings.QDRANT_URL)
        return QdrantClient(
            url=settings.QDRANT_URL,
            api_key=settings.QDRANT_API_KEY,
            timeout=60,
        )
    qdrant_path = settings.resolved_qdrant_path
    Path(qdrant_path).mkdir(parents=True, exist_ok=True)
    logger.info("Sử dụng Qdrant cục bộ tại %s", qdrant_path)
    return QdrantClient(path=qdrant_path)


def get_vectorstore(client: QdrantClient, settings: Settings, embeddings) -> QdrantVectorStore:
    if not client.collection_exists(settings.QDRANT_COLLECTION):
        raise RuntimeError(
            f"Chưa có collection '{settings.QDRANT_COLLECTION}' trong Qdrant. "
            "Hãy chạy 'python scripts/build_index.py' (hoặc chạy notebook với QDRANT_URL) để tạo chỉ mục trước."
        )
    return QdrantVectorStore(
        client=client,
        collection_name=settings.QDRANT_COLLECTION,
        embedding=embeddings,
    )
