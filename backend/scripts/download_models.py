"""Tải trước các mô hình HuggingFace (Embedding, Reranker, NLI) vào cache khi build Docker."""

import logging
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.config import get_settings
from huggingface_hub import snapshot_download

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("download_models")


def main() -> None:
    settings = get_settings()
    models = [settings.EMBED_MODEL, settings.RERANK_MODEL, settings.NLI_MODEL]
    for repo_id in models:
        logger.info("Đang tải trước mô hình HuggingFace: %s", repo_id)
        snapshot_download(repo_id=repo_id)
    logger.info("Đã tải xong toàn bộ %d mô hình.", len(models))


if __name__ == "__main__":
    main()
