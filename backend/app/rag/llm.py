"""Wrapper gọi Gemini API qua LangChain, kèm retry và đếm token."""

import logging
import threading
import time
from typing import Any, Dict, Tuple

from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI

from app.config import Settings

logger = logging.getLogger(__name__)


def _msg_text(msg) -> str:
    content = msg.content
    if isinstance(content, str):
        return content
    return "".join(p if isinstance(p, str) else p.get("text", "") for p in content)


class GeminiLLM:
    def __init__(self, settings: Settings):
        api_key = settings.effective_gemini_api_key
        if not api_key:
            raise RuntimeError(
                "Thiếu GEMINI_API_KEY (hoặc GOOGLE_API_KEY). Hãy cấu hình biến môi trường trước khi chạy server."
            )
        self.settings = settings
        self.llm = ChatGoogleGenerativeAI(
            model=settings.GEMINI_MODEL,
            temperature=settings.LLM_TEMPERATURE,
            google_api_key=api_key,
        )
        self._usage_warned = False
        self._lock = threading.Lock()
        self._last_ts = 0.0

    def _respect_rpm_limit(self) -> None:
        interval = max(0.0, float(self.settings.LLM_MIN_CALL_INTERVAL))
        if interval <= 0.0:
            return
        with self._lock:
            elapsed = time.perf_counter() - self._last_ts
            if self._last_ts > 0.0 and elapsed < interval:
                time.sleep(interval - elapsed)

    def _mark_call_ts(self) -> None:
        with self._lock:
            self._last_ts = time.perf_counter()

    def call(
        self,
        system: str,
        human: str,
        inputs: Dict[str, Any],
    ) -> Tuple[str, Dict[str, int]]:
        prompt = ChatPromptTemplate.from_messages([("system", system), ("human", human)])
        retries = max(1, self.settings.LLM_RETRIES)
        last_exc: Exception | None = None

        for i in range(retries):
            self._respect_rpm_limit()
            try:
                msg = (prompt | self.llm).invoke(inputs)
                self._mark_call_ts()
                usage = getattr(msg, "usage_metadata", None) or {}
                if not usage and not self._usage_warned:
                    logger.warning("Phản hồi Gemini không có usage_metadata, token sẽ được tính là 0.")
                    self._usage_warned = True
                t_in = int(usage.get("input_tokens", 0))
                t_out = int(usage.get("output_tokens", 0))
                t_out = max(t_out, int(usage.get("total_tokens", 0)) - t_in)
                return _msg_text(msg).strip(), {"input_tokens": t_in, "output_tokens": t_out}
            except Exception as exc:
                self._mark_call_ts()
                last_exc = exc
                err_str = str(exc)
                if "PerDay" in err_str or "per_day" in err_str.lower():
                    raise RuntimeError(f"Đã chạm giới hạn quota ngày của Gemini API: {err_str[:150]}") from exc
                is_quota = (
                    "429" in err_str
                    or "ResourceExhausted" in type(exc).__name__
                    or "quota" in err_str.lower()
                )
                if i + 1 < retries:
                    wait = 20 * (i + 1) if is_quota else 2 ** (i + 1)
                    logger.warning(
                        "[Gemini] %s: %s -> thử lại sau %ds (%d/%d)",
                        type(exc).__name__,
                        err_str[:150],
                        wait,
                        i + 1,
                        retries,
                    )
                    time.sleep(wait)

        raise RuntimeError(f"Gọi Gemini API thất bại sau {retries} lần thử: {last_exc}") from last_exc
