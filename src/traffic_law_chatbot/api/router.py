"""LiteLLM Router theo ADR-0022: model chính + dự phòng theo thứ tự.

- Model chính: model thắng benchmark (LLM_MODEL trong env).
- Model dự phòng: danh sách fallback_models (LLM_FALLBACK_MODELS trong env).
- Chỉ chuyển khi model chính trả 429, timeout, hoặc 5xx.
- Mỗi model dùng prompt riêng (prompts.prompt_for).
- Trace ghi model thực sự đã trả lời (resp.model).
"""

from __future__ import annotations

import asyncio
from collections.abc import Sequence
import logging
import os
from typing import Any

import litellm
from litellm import Router

from traffic_law_chatbot.answer import prompts

__all__ = [
    "LLMRouter",
    "build_litellm_router",
    "is_fallback_error",
    "restore_original_acompletion",
    "setup_llm_router",
]

logger = logging.getLogger(__name__)


def is_fallback_error(exc: Exception) -> bool:
    """Xác định lỗi có thuộc diện chuyển sang model dự phòng (429, timeout, 5xx)."""
    status_code = getattr(exc, "status_code", None)
    if status_code is not None:
        if status_code == 429 or status_code >= 500:
            return True

    timeout_types = (
        litellm.Timeout,
        asyncio.TimeoutError,
        TimeoutError,
    )
    if isinstance(exc, (litellm.RateLimitError, *timeout_types)):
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

    text = str(exc).lower()
    if "429" in text or "rate limit" in text or "rate_limit" in text:
        return True
    if "timeout" in text or "timed out" in text:
        return True
    if any(code in text for code in ("500", "502", "503", "504")):
        return True

    return False


def build_litellm_router(primary_model: str, fallback_models: Sequence[str]) -> Router:
    """Tạo instance LiteLLM Router chuẩn của SDK LiteLLM 1.104.0."""
    all_models = [primary_model, *fallback_models]
    model_list: list[dict[str, Any]] = []
    api_key = (
        os.environ.get("OPENROUTER_API_KEY", "")
        or os.environ.get("LLM_API_KEY", "")
    )

    for m in all_models:
        params: dict[str, Any] = {"model": m}
        if api_key:
            params["api_key"] = api_key
        if api_base := os.environ.get("LLM_API_BASE"):
            params["api_base"] = api_base
        model_list.append({"model_name": m, "litellm_params": params})

    fallbacks = [{primary_model: list(fallback_models)}] if fallback_models else []
    return Router(model_list=model_list, fallbacks=fallbacks)


class LLMRouter:
    """Bộ điều phối gọi LLM có fallback tuần tự và cập nhật prompt riêng từng model."""

    def __init__(
        self,
        primary_model: str,
        fallback_models: Sequence[str] = (),
        raw_router: Router | None = None,
        underlying_acompletion: Any | None = None,
    ) -> None:
        self.primary_model = primary_model
        self.fallback_models = list(fallback_models)
        self.raw_router = raw_router or build_litellm_router(
            primary_model, self.fallback_models
        )
        self._models = [primary_model, *self.fallback_models]
        self._underlying_acompletion = (
            underlying_acompletion or _original_acompletion
        )

    def _detect_role(self, kwargs: dict[str, Any]) -> str:
        """Nhận diện vai gọi là 'analyzer' hay 'generator'."""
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

        for idx, model_name in enumerate(self._models):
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
                if not getattr(resp, "model", None):
                    setattr(resp, "model", model_name)
                return resp
            except Exception as exc:
                last_exc = exc
                is_last_model = idx == len(self._models) - 1
                if not is_last_model and is_fallback_error(exc):
                    logger.warning(
                        "Model %s gặp lỗi %s; chuyển sang dự phòng %s",
                        model_name,
                        exc,
                        self._models[idx + 1],
                    )
                    continue
                raise exc

        if last_exc is not None:
            raise last_exc
        raise RuntimeError("Không có model nào trong Router khả dụng")


_original_acompletion = litellm.acompletion


def setup_llm_router(
    primary_model: str,
    fallback_models: Sequence[str] = (),
    underlying_acompletion: Any | None = None,
) -> LLMRouter:
    """Khởi tạo LLMRouter và cài đặt vào `litellm.acompletion`."""
    actual_fn = underlying_acompletion or litellm.acompletion
    router = LLMRouter(
        primary_model,
        fallback_models,
        underlying_acompletion=actual_fn,
    )

    async def _routed_acompletion(**kwargs: Any) -> Any:
        return await router.acompletion(**kwargs)

    litellm.acompletion = _routed_acompletion
    return router


def restore_original_acompletion() -> None:
    """Khôi phục lại litellm.acompletion nguyên bản."""
    global _original_acompletion
    litellm.acompletion = _original_acompletion

