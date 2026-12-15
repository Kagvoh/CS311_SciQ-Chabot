"""Script dựng Knowledge Base SciQ, xuất kb_docs.jsonl và đẩy vector lên Qdrant."""

import argparse
import logging
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.config import get_settings
from app.rag.knowledge_base import build_kb_docs, save_jsonl
from app.rag.models import load_embeddings, resolve_devices
from app.rag.vectorstore import get_qdrant_client

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("build_index")


def main() -> None:
    parser = argparse.ArgumentParser(description="Dựng KB SciQ và lập chỉ mục lên Qdrant.")
    parser.add_argument(
        "--recreate",
        action="store_true",
        help="Xóa và tạo lại collection Qdrant nếu đã tồn tại.",
    )
    parser.add_argument(
        "--export-only",
        action="store_true",
        help="Chỉ xuất file kb_docs.jsonl, không embed hay ghi lên Qdrant.",
    )
    args = parser.parse_args()

    settings = get_settings()
    docs = build_kb_docs(settings)
    save_jsonl(docs, settings.resolved_kb_docs_path)

    if args.export_only:
        logger.info("Hoàn tất chế độ --export-only (%d tài liệu).", len(docs))
        return

    from langchain_qdrant import QdrantVectorStore
    from qdrant_client.models import Distance, VectorParams

    dev_a, _ = resolve_devices(settings)
    embeddings = load_embeddings(settings, dev_a)
    dim = len(embeddings.embed_query("test"))
    logger.info("Kích thước vector embedding: %d", dim)

    client = get_qdrant_client(settings)
    exists = client.collection_exists(settings.QDRANT_COLLECTION)
    if exists and args.recreate:
        logger.warning("Xóa collection cũ '%s' theo cờ --recreate...", settings.QDRANT_COLLECTION)
        client.delete_collection(settings.QDRANT_COLLECTION)
        exists = False

    if not exists:
        logger.info("Tạo mới collection '%s' (dim=%d, COSINE)...", settings.QDRANT_COLLECTION, dim)
        client.create_collection(
            collection_name=settings.QDRANT_COLLECTION,
            vectors_config=VectorParams(size=dim, distance=Distance.COSINE),
        )
        vectorstore = QdrantVectorStore(
            client=client,
            collection_name=settings.QDRANT_COLLECTION,
            embedding=embeddings,
        )
        logger.info("Đang đẩy %d tài liệu lên Qdrant (batch_size=32)...", len(docs))
        vectorstore.add_documents(docs, batch_size=32)
    else:
        logger.info(
            "Collection '%s' đã tồn tại (dùng --recreate để xây lại từ đầu).",
            settings.QDRANT_COLLECTION,
        )

    total = client.count(settings.QDRANT_COLLECTION).count
    logger.info("Tổng số vector hiện có trong Qdrant collection '%s': %d", settings.QDRANT_COLLECTION, total)


if __name__ == "__main__":
    main()
