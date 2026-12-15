"""Pydantic schemas cho request/response của API."""

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field, field_validator


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000, description="Câu hỏi khoa học")
    options: Optional[List[str]] = Field(
        default=None,
        description="Danh sách đúng 4 phương án trả lời nếu hỏi dạng trắc nghiệm",
    )
    lang: Literal["auto", "en", "vi"] = Field(
        default="auto",
        description="Ngôn ngữ trả lời: auto, en hoặc vi",
    )
    session_id: Optional[str] = Field(
        default=None,
        max_length=64,
        description="Mã phiên hội thoại để lưu và truy vấn lịch sử",
    )

    @field_validator("question")
    @classmethod
    def validate_question(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Câu hỏi không được để trống.")
        if len(cleaned) > 1000:
            raise ValueError("Câu hỏi không được vượt quá 1000 ký tự.")
        return cleaned

    @field_validator("options")
    @classmethod
    def validate_options(cls, value: Optional[List[str]]) -> Optional[List[str]]:
        if value is None:
            return None
        if len(value) != 4:
            raise ValueError("Câu hỏi trắc nghiệm cần đúng 4 đáp án.")
        cleaned = [opt.strip() for opt in value]
        if any(not opt for opt in cleaned):
            raise ValueError("Cả 4 đáp án trắc nghiệm đều không được để trống.")
        return cleaned

    @field_validator("session_id")
    @classmethod
    def validate_session_id(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class SupportItem(BaseModel):
    support_id: str
    text: str
    score: Optional[float] = None


class TraceItem(BaseModel):
    iteration: int
    query: str
    label: str
    answer: Optional[str] = None


class TokenUsage(BaseModel):
    input_tokens: int = 0
    output_tokens: int = 0


class ChatResponse(BaseModel):
    session_id: str
    mode: Literal["qa", "mc"]
    question: str
    lang: Literal["en", "vi"]
    answer: Optional[str] = None
    explanation: str = ""
    refused: bool
    message: Optional[str] = None
    verified: bool
    n_loops: int
    support: List[SupportItem] = Field(default_factory=list)
    trace: List[TraceItem] = Field(default_factory=list)
    latency_s: float
    tokens: TokenUsage = Field(default_factory=TokenUsage)


class HealthResponse(BaseModel):
    status: Literal["idle", "loading", "ready", "error"]
    error: Optional[str] = None
    model: str


class HistoryItem(BaseModel):
    id: int
    session_id: str
    created_at: datetime
    question: str
    options: Optional[List[str]] = None
    mode: str
    lang: str
    answer: Optional[str] = None
    explanation: str = ""
    message: Optional[str] = None
    refused: bool
    verified: bool
    n_loops: int
    support_ids: List[str] = Field(default_factory=list)
    latency_s: float
    input_tokens: int
    output_tokens: int
    metadata: Optional[Dict[str, Any]] = None
