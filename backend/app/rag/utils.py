"""Các hàm tiện ích thuần Python cho RAG pipeline (không import thư viện nặng ở cấp module)."""

import re
from functools import lru_cache
from typing import Any, Callable, Dict, Iterable, List, Sequence, Tuple, TypeVar

T = TypeVar("T")

_FALLBACK_STOP_WORDS = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has",
        "he", "in", "is", "it", "its", "of", "on", "or", "that", "the", "to",
        "was", "were", "will", "with", "this", "these", "those", "which", "who",
        "what", "where", "when", "why", "how",
    }
)

_VI_DIACRITIC_RE = re.compile(
    r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]",
    re.IGNORECASE,
)

_MISSING_EVIDENCE_RE = re.compile(
    r"(?:"
    r"\b(?:context|passages?|provided\s+text)\b[^.?!]{0,80}\b(?:does\s+not|do\s+not|doesn't|don't|cannot|can't|did\s+not)\s+"
    r"(?:mention|contain|support|provide|state|include|discuss|specify|address|have|give|explain|describe)\b"
    r"|\b(?:context|passages?|provided\s+text)\b[^.?!]{0,50}\b(?:is\s+missing|are\s+missing|lacks?|missing\s+the\s+fact)\b"
    r"|\b(?:not\s+(?:mentioned|stated|provided|supported|found|included|discussed|specified))\s+(?:in|by)\s+the\s+(?:context|passages?|text)\b"
    r"|\bno\s+(?:mention|information|evidence)\b[^.?!]{0,50}\b(?:in\s+the\s+(?:context|passages?|text)|provided)\b"
    r"|\bnone\s+of\s+the\s+(?:context|passages?)\b"
    r"|\boutside\s+knowledge\b"
    r"|\bmost\s+plausible\s+(?:option|choice|answer)\b"
    r"|\bmissing\s+the\s+fact\b"
    r")",
    re.IGNORECASE,
)


def is_insufficient_evidence_text(text: str) -> bool:
    """Phát hiện câu giải thích tự nhận ngữ cảnh thiếu bằng chứng / dùng kiến thức ngoài."""
    cleaned = (text or "").strip()
    if not cleaned or cleaned == "-":
        return True
    return bool(_MISSING_EVIDENCE_RE.search(cleaned))


_META_ATTR_PREFIX_RE = re.compile(
    r"^\s*(?:according\s+to|based\s+on|as\s+(?:stated|mentioned|described|noted|shown)\s+in|in)\s+"
    r"the\s+(?:provided\s+|given\s+)?(?:context|passages?|text)(?:\s+\[\d+\])?\s*,\s*",
    re.IGNORECASE,
)

_META_ATTR_SUFFIX_RE = re.compile(
    r",?\s*(?:according\s+to|based\s+on|as\s+(?:stated|mentioned|described|noted|shown)\s+in)\s+"
    r"the\s+(?:provided\s+|given\s+)?(?:context|passages?|text)(?:\s+\[\d+\])?(?=\s*[.!?]?\s*$)",
    re.IGNORECASE,
)


def strip_meta_attribution(claim: str) -> str:
    """Loại bỏ cụm dẫn nguồn dư thừa ('according to the text', 'as stated in the text') trước khi chấm NLI."""
    cleaned = (claim or "").strip()
    cleaned = _META_ATTR_PREFIX_RE.sub("", cleaned)
    cleaned = _META_ATTR_SUFFIX_RE.sub("", cleaned)
    cleaned = re.sub(r"\s+([,.!?])", r"\1", cleaned).strip()
    return cleaned or (claim or "").strip()


@lru_cache(maxsize=1)
def _get_stop_words() -> frozenset:
    try:
        from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

        return ENGLISH_STOP_WORDS
    except Exception:
        return _FALLBACK_STOP_WORDS


def bm25_tokenize(text: str) -> List[str]:
    """Tách từ tiếng Anh và bỏ stop words cho BM25 (giống notebook)."""
    stop_words = _get_stop_words()
    toks = re.findall(r"[a-z0-9]+(?:[-'][a-z0-9]+)*", (text or "").lower())
    return [t for t in toks if t not in stop_words]


def split_claims(text: str) -> List[str]:
    """Tách đoạn giải thích thành các câu claim để kiểm chứng NLI."""
    cleaned = (text or "").strip()
    if not cleaned:
        return []
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", cleaned) if s.strip()]
    long_ = [s for s in sents if len(s.split()) >= 4]
    return long_ or [cleaned]


def parse_output(raw: str, mode: str) -> Dict[str, Any]:
    """Phân tích đầu ra chuẩn hóa từ Gemini theo chế độ 'qa' hoặc 'mc'."""
    raw_text = (raw or "").strip()
    e = re.search(r"EXPLANATION:\s*(.*)", raw_text, re.I | re.S)
    explanation = e.group(1).strip() if e else ""
    if mode == "mc":
        m = re.search(r"CHOICE:\s*\(?([ABCD])\b", raw_text, re.I)
        choice = m.group(1).upper() if m else None
        no_evidence = choice is None or is_insufficient_evidence_text(explanation)
        return {
            "answer": None if no_evidence else choice,
            "explanation": "" if no_evidence else explanation,
            "unknown": no_evidence,
        }
    a = re.search(r"ANSWER:\s*(.*?)(?:\n|$)", raw_text, re.I)
    answer = a.group(1).strip() if a else raw_text
    no_evidence = answer.upper().startswith("UNKNOWN") or is_insufficient_evidence_text(explanation)
    return {
        "answer": None if no_evidence else answer,
        "explanation": "" if no_evidence else explanation,
        "unknown": no_evidence,
    }


def format_context(texts: Sequence[str]) -> str:
    """Định dạng danh sách đoạn evidence thành chuỗi Context đánh số [1], [2], ..."""
    return "\n\n".join(f"[{i}] {t}" for i, t in enumerate(texts, 1))


def format_options(options: Sequence[str]) -> str:
    """Định dạng 4 phương án A, B, C, D."""
    return "\n".join(f"{letter}. {opt}" for letter, opt in zip("ABCD", options))


def rrf_fuse(
    ranked_lists: Iterable[Sequence[T]],
    key_fn: Callable[[T], Any],
    rrf_k: int = 60,
) -> List[Tuple[T, float]]:
    """Reciprocal Rank Fusion (RRF): score(d) = sum(1 / (rrf_k + rank_i(d)))."""
    scores: Dict[Any, float] = {}
    pool: Dict[Any, T] = {}
    for ranked in ranked_lists:
        for rank, item in enumerate(ranked, start=1):
            key = key_fn(item)
            if key not in pool:
                pool[key] = item
            scores[key] = scores.get(key, 0.0) + 1.0 / (rrf_k + rank)
    return sorted(((pool[k], s) for k, s in scores.items()), key=lambda x: x[1], reverse=True)


def detect_lang(text: str) -> str:
    """Phát hiện nhanh tiếng Việt dựa trên ký tự có dấu; mặc định trả 'en'."""
    return "vi" if _VI_DIACRITIC_RE.search(text or "") else "en"
