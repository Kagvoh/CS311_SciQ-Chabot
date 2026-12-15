"""Các endpoint REST API cho SciQ RAG Chatbot."""

import logging
import uuid
from typing import List

from fastapi import APIRouter, HTTPException, Query, status

from app.config import get_settings
from app.db.crud import get_history, save_message
from app.schemas import ChatRequest, ChatResponse, HealthResponse, HistoryItem
from app.service import ServiceBusyError, ServiceNotReadyError, chatbot_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["chatbot"])


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status=chatbot_service.status,
        error=chatbot_service.error,
        model=settings.GEMINI_MODEL,
    )


@router.post("/chat", response_model=ChatResponse)
def chat_endpoint(payload: ChatRequest) -> ChatResponse:
    session_id = payload.session_id or str(uuid.uuid4())
    try:
        result = chatbot_service.chat(
            question=payload.question,
            options=payload.options,
            lang=payload.lang,
        )
    except ServiceNotReadyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except ServiceBusyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        logger.exception("Lỗi không mong muốn khi xử lý /api/chat: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Đã xảy ra lỗi trong quá trình suy luận. Vui lòng thử lại sau.",
        ) from exc

    save_message(session_id=session_id, options=payload.options, result=result)
    return ChatResponse(session_id=session_id, **result)


@router.get("/history/{session_id}", response_model=List[HistoryItem])
def history_endpoint(
    session_id: str,
    limit: int = Query(default=50, ge=1, le=200),
) -> List[HistoryItem]:
    rows = get_history(session_id=session_id, limit=limit)
    return [HistoryItem(**row) for row in rows]
