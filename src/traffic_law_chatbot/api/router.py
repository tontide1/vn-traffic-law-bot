"""LiteLLM Router theo ADR-0022: model chính + dự phòng theo thứ tự.

- Model chính: model thắng benchmark (LLM_MODEL trong env).
- Model dự phòng: danh sách fallback_models (LLM_FALLBACK_MODELS trong env).
- Chỉ chuyển khi model chính trả 429, timeout, hoặc 5xx.
- Mỗi model dùng prompt riêng (prompts.prompt_for).
- Trace ghi model thực sự đã trả lời (resp.model).

Lưu ý: LiteLLM Router SDK không hỗ trợ nạp prompt riêng theo từng model khi
fallback ngầm bên trong SDK, do đó module này dùng vòng lặp fallback tuần tự
tự viết bọc ngoài litellm.acompletion (ghi nhận trong Comments ticket 07).
"""

from __future__ import annotations

import asyncio
from collections.abc import Sequence
import logging
from typing import Any

import litellm

from traffic_law_chatbot.answer import prompts

__all__ = [
    "LLMRouter",
    "is_fallback_error",
    "restore_original_acompletion",
    "setup_llm_router",
]

logger = logging.getLogger(__name__)


def is_fallback_error(exc: Exception) -> bool:
    """Xác định lỗi có thuộc diện chuyển sang model dự phòng (429, timeout, 5xx).

    Chỉ kiểm tra kiểu exception và status_code cụ thể, không so chuỗi tự do
    để tránh bắt nhầm lỗi 400 (m3).
    """
    status_code = getattr(exc, "status_code", None)
    if status_code is not None:
        if status_code == 429 or status_code == 408 or status_code >= 500:
            return True

    if isinstance(exc, litellm.RateLimitError):
        return True
    if isinstance(exc, (litellm.Timeout, asyncio.TimeoutError, TimeoutError)):
        return True
    if isinstance(
        exc,
        (
            litellm.InternalServerError,
            litellm.ServiceUnavailableError,
            litellm.BadGatewayError,
            litellm.APIConnectionError,
        ),
    ):
        return True

    return False


class LLMRouter:
    """Bộ điều phối gọi LLM có fallback tuần tự và cập nhật prompt riêng từng model."""

    def __init__(
        self,
        primary_model: str,
        fallback_models: Sequence[str] = (),
        underlying_acompletion: Any | None = None,
    ) -> None:
        self.primary_model = primary_model
        self.fallback_models = list(fallback_models)
        self._underlying_acompletion = (
            underlying_acompletion or _original_acompletion
        )

    def _detect_role(self, kwargs: dict[str, Any]) -> str:
        """Nhận diện vai gọi là 'analyzer' hay 'generator'."""
        # ponytail: m4 - _detect_role dựa trên response_format / tin nhắn system,
        # đủ dùng cho analyzer vs generator hiện tại.
        if "response_format" in kwargs:
            return "analyzer"
        messages = kwargs.get("messages", [])
        if messages and isinstance(messages, list):
            sys = messages[0].get("content", "")
            if "y_dinh" in sys or "Phân tích câu hỏi" in sys:
                return "analyzer"
        return "generator"

    async def acompletion(self, **kwargs: Any) -> Any:
        """Gọi LLM với fallback: thử tuần tự từng model, đổi prompt riêng."""
        role = self._detect_role(kwargs)
        messages = list(kwargs.get("messages", []))
        last_exc: Exception | None = None

        # Tôn trọng model được caller truyền vào (B3)
        requested_model = kwargs.get("model")
        if requested_model and requested_model != self.primary_model:
            candidates = [requested_model] + [
                m for m in self.fallback_models if m != requested_model
            ]
        else:
            candidates = [self.primary_model] + [
                m for m in self.fallback_models if m != self.primary_model
            ]

        for idx, model_name in enumerate(candidates):
            call_kwargs = dict(kwargs)
            call_kwargs["model"] = model_name

            # Cập nhật prompt riêng của model này (ADR-0022)
            if messages and messages[0].get("role") == "system":
                prompt_text, _ = prompts.prompt_for(role, model_name)
                call_kwargs["messages"] = [
                    {"role": "system", "content": prompt_text},
                    *messages[1:],
                ]

            # Cập nhật provider extra_body nếu là OpenRouter
            extra = prompts.provider_extra_body(model_name)
            if extra:
                call_kwargs["extra_body"] = extra
            elif "extra_body" in call_kwargs and not model_name.startswith(
                "openrouter/"
            ):
                call_kwargs.pop("extra_body", None)

            try:
                resp = await self._underlying_acompletion(**call_kwargs)
                # Ghi nhận model thực sự đã gọi thành công (M4)
                setattr(resp, "_called_model", model_name)
                if not getattr(resp, "model", None):
                    setattr(resp, "model", model_name)
                return resp
            except Exception as exc:
                last_exc = exc
                is_last_model = idx == len(candidates) - 1
                if not is_last_model and is_fallback_error(exc):
                    logger.warning(
                        "Model %s gặp lỗi %s; chuyển sang dự phòng %s",
                        model_name,
                        exc,
                        candidates[idx + 1],
                    )
                    continue
                raise exc

        if last_exc is not None:
            raise last_exc
        raise RuntimeError("Không có model nào trong Router khả dụng")


_original_acompletion = litellm.acompletion
_current_routed_wrapper: Any | None = None


def setup_llm_router(
    primary_model: str,
    fallback_models: Sequence[str] = (),
    underlying_acompletion: Any | None = None,
) -> LLMRouter:
    """Khởi tạo LLMRouter và cài đặt vào `litellm.acompletion`.

    Luôn bọc quanh hàm acompletion hiệu dụng (hoặc monkeypatch của test)
    để không tạo nhiều lớp bọc lồng nhau (B3).
    """
    global _current_routed_wrapper
    if underlying_acompletion is not None:
        actual_fn = underlying_acompletion
    elif litellm.acompletion is not _current_routed_wrapper:
        actual_fn = litellm.acompletion
    else:
        actual_fn = getattr(
            _current_routed_wrapper, "_underlying", _original_acompletion
        )

    router = LLMRouter(
        primary_model,
        fallback_models,
        underlying_acompletion=actual_fn,
    )

    async def _routed_acompletion(**kwargs: Any) -> Any:
        return await router.acompletion(**kwargs)

    _routed_acompletion._underlying = actual_fn
    _current_routed_wrapper = _routed_acompletion
    litellm.acompletion = _routed_acompletion
    return router


def restore_original_acompletion() -> None:
    """Khôi phục lại litellm.acompletion nguyên bản."""
    global _original_acompletion, _current_routed_wrapper
    litellm.acompletion = _original_acompletion
    _current_routed_wrapper = None
