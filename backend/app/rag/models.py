"""Khởi tạo các mô hình HuggingFace cục bộ (Embedding, Reranker, NLI)."""

import logging
from typing import Dict, Tuple

import torch
from langchain_huggingface import HuggingFaceEmbeddings
from sentence_transformers import CrossEncoder
from transformers import AutoModelForSequenceClassification, AutoTokenizer

from app.config import Settings

logger = logging.getLogger(__name__)


def resolve_devices(settings: Settings) -> Tuple[str, str]:
    """Xác định thiết bị cho embedding/reranker (dev_a) và NLI (dev_b)."""
    if settings.TORCH_NUM_THREADS > 0:
        torch.set_num_threads(settings.TORCH_NUM_THREADS)
        logger.info("Đã đặt torch.set_num_threads(%d)", settings.TORCH_NUM_THREADS)

    n_gpu = torch.cuda.device_count() if torch.cuda.is_available() else 0

    if settings.DEVICE == "auto":
        dev_a = "cuda:0" if n_gpu > 0 else "cpu"
    else:
        dev_a = settings.DEVICE

    if settings.NLI_DEVICE == "auto":
        dev_b = "cuda:1" if n_gpu > 1 else dev_a
    else:
        dev_b = settings.NLI_DEVICE

    logger.info("GPU=%d | DEV_A=%s | DEV_B=%s", n_gpu, dev_a, dev_b)
    return dev_a, dev_b


def load_embeddings(settings: Settings, device: str) -> HuggingFaceEmbeddings:
    logger.info("Đang tải mô hình embedding %s trên %s...", settings.EMBED_MODEL, device)
    embeddings = HuggingFaceEmbeddings(
        model_name=settings.EMBED_MODEL,
        model_kwargs={"device": device},
        encode_kwargs={"normalize_embeddings": True, "batch_size": 64},
    )
    try:
        embeddings.client.max_seq_length = settings.EMBED_MAX_SEQ_LENGTH
    except Exception:
        pass
    return embeddings


def load_reranker(settings: Settings, device: str) -> CrossEncoder:
    logger.info("Đang tải mô hình reranker %s trên %s...", settings.RERANK_MODEL, device)
    reranker = CrossEncoder(settings.RERANK_MODEL, device=device, max_length=512)
    if device.startswith("cuda"):
        reranker.model.half()
    return reranker


def load_nli(settings: Settings, device: str) -> Tuple[AutoTokenizer, AutoModelForSequenceClassification, Dict[int, str], int, int]:
    logger.info("Đang tải mô hình NLI %s trên %s...", settings.NLI_MODEL, device)
    tok = AutoTokenizer.from_pretrained(settings.NLI_MODEL)
    model = AutoModelForSequenceClassification.from_pretrained(settings.NLI_MODEL).to(device).eval()
    id2label = {int(i): lbl.lower() for i, lbl in model.config.id2label.items()}
    idx_ent = next(i for i, lbl in id2label.items() if lbl.startswith("entail"))
    idx_con = next(i for i, lbl in id2label.items() if lbl.startswith("contra"))
    logger.info("NLI labels: %s", id2label)
    return tok, model, id2label, idx_ent, idx_con
