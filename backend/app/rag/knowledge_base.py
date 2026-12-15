"""Xây dựng, lưu và nạp Knowledge Base SciQ (jsonl hoặc scroll từ Qdrant)."""

import json
import logging
import os
import re
from pathlib import Path
from typing import List

from langchain_core.documents import Document

from app.config import Settings

logger = logging.getLogger(__name__)


def _norm_ws(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip())


def _word_count(text: str) -> int:
    return len(text.split())


def build_kb_docs(settings: Settings) -> List[Document]:
    """Dựng danh sách Document từ bộ dữ liệu SciQ giống hệt notebook."""
    from datasets import load_dataset
    from langchain_text_splitters import RecursiveCharacterTextSplitter

    logger.info("Đang nạp dataset %s...", settings.DATASET_NAME)
    ds = load_dataset(settings.DATASET_NAME)

    all_rows = []
    for split in ("train", "validation", "test"):
        for idx, ex in enumerate(ds[split]):
            support = _norm_ws(ex.get("support") or "")
            if support:
                all_rows.append(
                    {"qid": f"{split}-{idx}", "split": split, "support": support}
                )

    # Gán support_id duy nhất giữ thứ tự xuất hiện
    seen_texts = {}
    unique_texts: List[str] = []
    for row in all_rows:
        t = row["support"]
        if t not in seen_texts:
            seen_texts[t] = True
            unique_texts.append(t)

    id_width = max(2, len(str(len(unique_texts))))
    support2id = {
        t: f"Sciq_{i:0{id_width}d}" for i, t in enumerate(unique_texts, start=1)
    }

    kb_splits = (
        {"train", "validation", "test"}
        if settings.KB_MODE == "open"
        else {"train", "validation"}
    )
    added_ids = set()
    kb_items = []
    for row in all_rows:
        if row["split"] not in kb_splits:
            continue
        sid = support2id[row["support"]]
        if sid in added_ids:
            continue
        added_ids.add(sid)
        kb_items.append((sid, row["support"]))

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.CHUNK_SIZE,
        chunk_overlap=settings.CHUNK_OVERLAP,
        length_function=_word_count,
    )

    docs: List[Document] = []
    n_chunked = 0
    for sid, text in kb_items:
        if _word_count(text) > settings.CHUNK_THRESHOLD:
            pieces = splitter.split_text(text)
            n_chunked += 1
        else:
            pieces = [text]
        for j, piece in enumerate(pieces):
            docs.append(
                Document(page_content=piece, metadata={"support_id": sid, "chunk": j})
            )

    logger.info(
        "KB mode=%s | %d support duy nhất -> %d chunk (số support bị chunk: %d)",
        settings.KB_MODE,
        len(kb_items),
        len(docs),
        n_chunked,
    )
    return docs


def save_jsonl(docs: List[Document], path: str) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8") as f:
        for d in docs:
            f.write(
                json.dumps(
                    {"page_content": d.page_content, "metadata": d.metadata},
                    ensure_ascii=False,
                )
                + "\n"
            )
    logger.info("Đã lưu %d tài liệu KB vào %s", len(docs), target)


def load_jsonl(path: str) -> List[Document]:
    docs: List[Document] = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            obj = json.loads(line)
            docs.append(
                Document(
                    page_content=obj["page_content"], metadata=obj.get("metadata") or {}
                )
            )
    logger.info("Đã nạp %d tài liệu KB từ %s", len(docs), path)
    return docs


def load_docs_from_qdrant(client, collection: str) -> List[Document]:
    """Đọc toàn bộ tài liệu (payload) từ Qdrant collection để dựng chỉ mục BM25."""
    logger.info("Đang tải tài liệu KB từ Qdrant collection '%s'...", collection)
    docs: List[Document] = []
    offset = None
    while True:
        points, offset = client.scroll(
            collection_name=collection,
            limit=1000,
            offset=offset,
            with_payload=True,
            with_vectors=False,
        )
        for pt in points:
            payload = pt.payload or {}
            content = payload.get("page_content")
            if not content:
                continue
            metadata = payload.get("metadata") or {}
            docs.append(Document(page_content=content, metadata=metadata))
        if offset is None:
            break
    logger.info("Đã đọc %d tài liệu từ Qdrant collection '%s'", len(docs), collection)
    return docs


def load_kb(settings: Settings, client) -> List[Document]:
    """Ưu tiên đọc KB từ file jsonl cục bộ; nếu chưa có thì scroll từ Qdrant và cache lại."""
    kb_path = settings.resolved_kb_docs_path if settings.KB_DOCS_PATH else ""
    if kb_path and os.path.exists(kb_path):
        docs = load_jsonl(kb_path)
    else:
        docs = load_docs_from_qdrant(client, settings.QDRANT_COLLECTION)
        if docs and kb_path:
            try:
                save_jsonl(docs, kb_path)
            except Exception as exc:
                logger.warning("Không thể ghi cache KB ra %s: %s", kb_path, exc)

    if not docs:
        raise RuntimeError(
            f"Knowledge Base rỗng (không tìm thấy file '{kb_path}' và collection "
            f"'{settings.QDRANT_COLLECTION}' không có tài liệu). Hãy chạy scripts/build_index.py trước."
        )
    return docs
