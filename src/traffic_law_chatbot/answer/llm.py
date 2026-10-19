"""Một lần gọi LLM cho một vai (`analyzer` | `generator`) — ADR-0022.

Mọi quyết định của một lần gọi nằm ở đây: model hiệu dụng, prompt theo model, ghim nhà
cung cấp (`extra_body`), `api_base`, chuyển model dự phòng tuần tự, usage và chi phí.
Đổi model thì đổi luôn prompt (chỉ app biết prompt theo model, ADR-0022), nên không dùng
fallback ngầm của LiteLLM Router.

`fallbacks` rỗng (mặc định) = single-model: harness đo RQ1–RQ3 gọi đúng một model; chỉ
API truyền `LLM_FALLBACK_MODELS`.

Env (chỉ đọc `os.environ`, không tự đọc `.env`): `LLM_MODEL` (khi `model` để trống),
`LLM_API_BASE` (chỉ áp cho model chính — endpoint riêng của nó, không phải của model dự
phòng), `LLM_PROVIDER_ORDER`/`LLM_ALLOW_FALLBACKS` (qua `prompts.provider_extra_body`).
"""

from __future__ import annotations

import asyncio
import logging
import os
from collections.abc import Sequence
from dataclasses import dataclass

import litellm

from traffic_law_chatbot.answer import prompts

__all__ = ["Completion", "complete", "is_fallback_error", "resolve_model"]

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Completion:
    """Kết quả một lần gọi.

    `model`: `resp.model` — model THẬT đã trả lời (vd bản snapshot theo ngày, RQ3 cần);
    `None` khi provider không trả. Prompt chọn theo tên đã gọi, không theo trường này
    (qua gateway, `resp.model` có thể bị ghi đè).
    """

    text: str
    model: str | None
    prompt_sha256: str  # mã băm của đúng prompt đã gửi
    cost: float | None = None  # None = không có bảng giá
    usage: dict | None = None


def resolve_model(model: str | None) -> str:
    """Model hiệu dụng: tham số, rỗng thì `LLM_MODEL` trong env."""
    return model or os.environ.get("LLM_MODEL", "")


def is_fallback_error(exc: Exception) -> bool:
    """Lỗi do nguồn (không phải do yêu cầu) ⇒ đáng thử model dự phòng.

    429/408/≥500, timeout, mất kết nối; thêm 401/402/403 (khoá hỏng, hết credit —
    vd OpenRouter hết tiền) vì model dự phòng đi nguồn khác. 400 không chuyển: yêu cầu
    sai thì model khác cũng sai.
    """
    status_code = getattr(exc, "status_code", None)
    if isinstance(status_code, int) and (
        status_code in (401, 402, 403, 408, 429) or status_code >= 500
    ):
        return True
    return isinstance(
        exc,
        (
            litellm.RateLimitError,
            litellm.Timeout,
            asyncio.TimeoutError,
            TimeoutError,
            litellm.AuthenticationError,
            litellm.PermissionDeniedError,
            litellm.InternalServerError,
            litellm.ServiceUnavailableError,
            litellm.BadGatewayError,
            litellm.APIConnectionError,
        ),
    )


def _usage(resp) -> dict | None:
    """Token provider trả về; `None` khi provider không trả."""
    usage = getattr(resp, "usage", None)
    if not usage:
        return None
    return usage.model_dump() if hasattr(usage, "model_dump") else dict(usage)


def _cost(resp) -> float | None:
    try:
        return litellm.completion_cost(completion_response=resp)
    except Exception:  # model local / không có bảng giá
        return None


async def complete(
    role: str,
    user_content: str,
    *,
    model: str | None = None,
    fallbacks: Sequence[str] = (),
    extra_body: dict | None = None,
    response_format: dict | None = None,
) -> Completion:
    """Gọi LLM với prompt hệ thống của `role`; thử `model` rồi từng `fallbacks`.

    `extra_body`/`api_base` tường minh chỉ áp cho model chính; model dự phòng lấy ghim
    nhà cung cấp từ env. `extra_body`: `None` = từ env, `{}` = không ghim. Lỗi không
    thuộc `is_fallback_error`, hoặc lỗi ở model cuối, thì ném ra ngoài.
    """
    primary = resolve_model(model)
    candidates = [primary, *(m for m in fallbacks if m != primary)]
    for idx, name in enumerate(candidates):
        prompt, prompt_sha256 = prompts.prompt_for(role, name)
        kwargs: dict = {
            "model": name,
            "messages": [
                {"role": "system", "content": prompt},
                {"role": "user", "content": user_content},
            ],
        }
        if response_format is not None:
            kwargs["response_format"] = response_format
        extra = extra_body if idx == 0 and extra_body is not None else None
        if extra is None:
            extra = prompts.provider_extra_body(name)
        if extra:
            kwargs["extra_body"] = extra
        if idx == 0 and (api_base := os.environ.get("LLM_API_BASE")):
            kwargs["api_base"] = api_base
        try:
            resp = await litellm.acompletion(**kwargs)
        except Exception as exc:
            if idx == len(candidates) - 1 or not is_fallback_error(exc):
                raise
            logger.warning(
                "Model %s lỗi %s; chuyển sang dự phòng %s",
                name,
                exc,
                candidates[idx + 1],
            )
            continue
        return Completion(
            text=resp.choices[0].message.content or "",
            model=getattr(resp, "model", None),
            prompt_sha256=prompt_sha256,
            cost=_cost(resp),
            usage=_usage(resp),
        )
    raise AssertionError("unreachable")  # candidates luôn có ít nhất một phần tử
