"""Các thao tác CRUD lưu và đọc lịch sử hội thoại (lỗi DB không làm hỏng request chat)."""

import logging
from typing import Any, Dict, List, Optional

from app.db.database import get_session
from app.db.models import ChatMessage

logger = logging.getLogger(__name__)


def save_message(
    session_id: str,
    options: Optional[List[str]],
    result: Dict[str, Any],
) -> None:
    try:
        tokens = result.get("tokens") or {}
        support_ids = [s.get("support_id", "") for s in (result.get("support") or []) if s.get("support_id")]
        record = ChatMessage(
            session_id=session_id,
            question=result["question"],
            options=options,
            mode=result["mode"],
            lang=result["lang"],
            answer=result.get("answer"),
            explanation=result.get("explanation") or "",
            message=result.get("message"),
            refused=bool(result.get("refused", False)),
            verified=bool(result.get("verified", False)),
            n_loops=int(result.get("n_loops", 1)),
            support_ids=support_ids,
            latency_s=float(result.get("latency_s", 0.0)),
            input_tokens=int(tokens.get("input_tokens", 0)),
            output_tokens=int(tokens.get("output_tokens", 0)),
        )
        with get_session() as db:
            db.add(record)
            db.commit()
    except Exception as exc:
        logger.warning("Không thể lưu lịch sử chat cho phiên %s: %s", session_id, exc)


def get_history(session_id: str, limit: int = 50) -> List[Dict[str, Any]]:
    try:
        with get_session() as db:
            rows = (
                db.query(ChatMessage)
                .filter(ChatMessage.session_id == session_id)
                .order_by(ChatMessage.created_at.asc(), ChatMessage.id.asc())
                .limit(limit)
                .all()
            )
            return [
                {
                    "id": r.id,
                    "session_id": r.session_id,
                    "created_at": r.created_at,
                    "question": r.question,
                    "options": r.options,
                    "mode": r.mode,
                    "lang": r.lang,
                    "answer": r.answer,
                    "explanation": r.explanation,
                    "message": r.message,
                    "refused": r.refused,
                    "verified": r.verified,
                    "n_loops": r.n_loops,
                    "support_ids": r.support_ids or [],
                    "latency_s": r.latency_s,
                    "input_tokens": r.input_tokens,
                    "output_tokens": r.output_tokens,
                }
                for r in rows
            ]
    except Exception as exc:
        logger.warning("Không thể đọc lịch sử chat cho phiên %s: %s", session_id, exc)
        return []
