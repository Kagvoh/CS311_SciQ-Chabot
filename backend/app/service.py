"""Quản lý vòng đời nạp mô hình và giới hạn đồng thời cho RAGChatbot."""

import logging
import threading
from typing import Any, Dict, List, Optional

from app.config import Settings, get_settings

logger = logging.getLogger(__name__)


class ServiceNotReadyError(RuntimeError):
    """Ném ra khi mô hình chưa sẵn sàng (đang tải hoặc lỗi)."""


class ServiceBusyError(RuntimeError):
    """Ném ra khi hệ thống quá tải / hết thời gian chờ hàng đợi."""


class ChatbotService:
    def __init__(self, settings: Optional[Settings] = None):
        self._settings = settings
        self.status: str = "idle"  # idle | loading | ready | error
        self.error: Optional[str] = None
        self.bot: Any = None
        self._lock = threading.Lock()
        self._semaphore: Optional[threading.BoundedSemaphore] = None

    @property
    def settings(self) -> Settings:
        return self._settings or get_settings()

    def _get_semaphore(self) -> threading.BoundedSemaphore:
        if self._semaphore is None:
            self._semaphore = threading.BoundedSemaphore(self.settings.MAX_CONCURRENT_REQUESTS)
        return self._semaphore

    def set_bot(self, bot: Any) -> None:
        """Cho phép inject bot giả trong unit test."""
        with self._lock:
            self.bot = bot
            self.status = "ready"
            self.error = None

    def reset(self) -> None:
        """Đưa service về trạng thái ban đầu (dùng cho test)."""
        with self._lock:
            self.bot = None
            self.status = "idle"
            self.error = None
            self._semaphore = None

    def load(self) -> None:
        with self._lock:
            if self.status in ("loading", "ready"):
                return
            self.status = "loading"
            self.error = None

        try:
            # Lazy import để tránh kéo torch/transformers/langchain khi chạy test nhẹ
            from app.rag.pipeline import RAGChatbot

            bot = RAGChatbot(self.settings)
            with self._lock:
                self.bot = bot
                self.status = "ready"
                self.error = None
            logger.info("RAGChatbot đã sẵn sàng phục vụ.")
        except Exception as exc:
            logger.exception("Lỗi khi tải RAGChatbot: %s", exc)
            with self._lock:
                self.bot = None
                self.status = "error"
                self.error = str(exc)

    def start_background_load(self) -> None:
        thread = threading.Thread(target=self.load, name="rag-loader", daemon=True)
        thread.start()

    def chat(
        self,
        question: str,
        options: Optional[List[str]] = None,
        lang: str = "auto",
    ) -> Dict[str, Any]:
        if self.status != "ready" or self.bot is None:
            if self.status == "error":
                raise ServiceNotReadyError(f"Hệ thống gặp lỗi khi tải mô hình: {self.error}")
            raise ServiceNotReadyError("Hệ thống đang tải mô hình AI, vui lòng thử lại sau ít phút.")

        sem = self._get_semaphore()
        acquired = sem.acquire(timeout=self.settings.REQUEST_QUEUE_TIMEOUT)
        if not acquired:
            raise ServiceBusyError("Hệ thống đang xử lý quá nhiều yêu cầu, vui lòng thử lại sau.")

        try:
            return self.bot.chat(question=question, options=options, lang=lang)
        finally:
            sem.release()


chatbot_service = ChatbotService()
