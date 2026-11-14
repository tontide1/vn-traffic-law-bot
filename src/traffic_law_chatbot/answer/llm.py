"""Một lần gọi LLM cho một vai (`analyzer` | `generator`) — ADR-0022.

Mọi quyết định của một lần gọi nằm ở đây: model hiệu dụng, prompt theo model, chuyển
model dự phòng tuần tự, usage và chi phí.
Đổi model thì đổi luôn prompt (chỉ app biết prompt theo model, ADR-0022), nên không có
router tự chọn model.

`fallbacks` rỗng (mặc định) = single-model: harness đo RQ1–RQ3 gọi đúng một model; chỉ
API truyền `LLM_FALLBACK_MODELS`.

Mọi model đi thẳng OpenRouter (`https://openrouter.ai/api/v1`) bằng httpx, không qua SDK
trung gian (ADR-0028). Ghim nhà cung cấp chỉ dùng cho lượt đo RQ (harness truyền
`pin_providers`), sản phẩm để OpenRouter tự chọn.

Khoá OpenRouter **không** đọc trực tiếp ở đây: đi qua
`api.settings.resolve_openrouter_key()` (DB thắng env, đổi từ trang admin không cần
restart — vé p8/03).

Env (chỉ đọc `os.environ`, không tự đọc `.env`): `LLM_MODEL` (khi `model` để trống),
`LLM_BASE_URL` (mặc định endpoint OpenRouter), `LLM_<VAI>_EFFORT`
(`reasoning.effort`, để trống = không gửi), `APP_PROFILE` + `LLM_RESPONSE_CACHE_TTL`
(bộ đệm phản hồi OpenRouter, chỉ bật ở profile `demo`).
"""

from __future__ import annotations

import asyncio
import logging
import os
from collections.abc import Sequence
from dataclasses import dataclass

import httpx

from traffic_law_chatbot.answer import prompts
from traffic_law_chatbot.api import settings

__all__ = [
    "Completion",
    "LLMHTTPError",
    "chat_completion",
    "complete",
    "is_fallback_error",
    "resolve_model",
    "response_cache_headers",
]

logger = logging.getLogger(__name__)

# Trần an toàn, không phải độ dài câu trả lời (prompt lo việc đó). Gemini/DeepSeek
# tính cả token thinking vào trần nên đặt rộng; thiếu trần thì OpenRouter giữ chỗ credit
# theo max của model (ADR-0027 addendum 21/10/2026). Đo 31/10/2026 trên dev 20 câu
# (thinking low): analyzer reasoning_tokens trung bình 576–760, đỉnh **2048** = chạm
# đúng trần ⇒ 1–2/20 JSON bị cắt giữa chừng và rơi fallback; generator đỉnh 3598/4096.
# Nâng cả hai lên 8192 (`MAX_TOKENS` chỉ là trần, không phải chi phí): analyzer còn ~4×
# headroom, generator ~2×.
MAX_TOKENS = {"analyzer": 8192, "generator": 8192}


# Ngang mặc định 600 s; API tự cắt lượt theo REQUEST_TIMEOUT_SECONDS.
_HTTP_TIMEOUT = httpx.Timeout(600.0, connect=10.0)

DEFAULT_BASE_URL = "https://openrouter.ai/api/v1"

# Profile chạy app thật/demo. Chỉ profile này bật bộ đệm phản hồi của OpenRouter.
CACHE_PROFILE = "demo"
CACHE_TTL_ENV = "LLM_RESPONSE_CACHE_TTL"
_CACHE_TTL = "3600"


def response_cache_headers() -> dict[str, str]:
    """Header bộ đệm phản hồi OpenRouter (replay nguyên request, không tính tiền).

    Chỉ bật khi `APP_PROFILE=demo`: câu gợi ý và câu lặp của khách trả lại từ bộ đệm.
    Profile benchmark (hoặc biến trống) phải tắt — lượt `HIT` trả `usage` = 0 nên số đo
    chi phí và latency sẽ sai. TTL mặc định 3600 s (OpenRouter nhận 1–86400).
    """
    if os.environ.get("APP_PROFILE", "").strip().lower() != CACHE_PROFILE:
        return {}
    ttl = os.environ.get(CACHE_TTL_ENV, "").strip() or _CACHE_TTL
    return {"X-OpenRouter-Cache": "true", "X-OpenRouter-Cache-TTL": ttl}


class LLMHTTPError(RuntimeError):
    """Nguồn trả mã HTTP lỗi; `status_code` quyết định có chuyển model hay không."""

    def __init__(self, status_code: int, body: str) -> None:
        super().__init__(f"HTTP {status_code}: {body[:500]}")
        self.status_code = status_code


async def chat_completion(
    *, base_url: str | None = None, api_key: str | None = None, **payload
) -> dict:
    """`POST /chat/completions` của OpenRouter; trả JSON dạng OpenAI.

    `api_key` để trống thì hỏi `api.settings` (PG thắng env, vé p8/03). Khoá đi qua
    tham số, không gán vào `os.environ`.
    """
    base = (base_url or os.environ.get("LLM_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
    key = api_key if api_key is not None else settings.resolve_openrouter_key()
    headers = {
        "Authorization": f"Bearer {key or ''}",
        **response_cache_headers(),
    }
    async with httpx.AsyncClient(timeout=_HTTP_TIMEOUT) as http:
        resp = await http.post(
            f"{base}/chat/completions", json=payload, headers=headers
        )
    if resp.status_code >= 400:
        raise LLMHTTPError(resp.status_code, resp.text)
    return resp.json()


@dataclass(frozen=True)
class Completion:
    """Kết quả một lần gọi.

    `model`: `resp.model` — model THẬT đã trả lời (vd bản snapshot theo ngày, RQ3 cần);
    `None` khi provider không trả. Prompt chọn theo tên đã gọi, không theo trường này
    (OpenRouter trả slug upstream, vd `qwen/qwen3.7-flash`).
    """

    text: str
    model: str | None
    prompt_sha256: str  # mã băm của đúng prompt đã gửi
    cost: float | None = None  # None = nguồn không trả `usage.cost`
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
    return isinstance(exc, (httpx.TransportError, asyncio.TimeoutError, TimeoutError))


def _usage(resp: dict) -> dict | None:
    """Token provider trả về kèm `finish_reason` (`length` = chạm `MAX_TOKENS`);
    `None` khi provider không trả usage."""
    usage = resp.get("usage")
    if not usage:
        return None
    return {**usage, "finish_reason": resp["choices"][0].get("finish_reason")}


async def complete(
    role: str,
    user_content: str,
    *,
    model: str | None = None,
    fallbacks: Sequence[str] = (),
    response_format: dict | None = None,
    pin_providers: Sequence[str] = (),
) -> Completion:
    """Gọi LLM với prompt hệ thống của `role`; thử `model` rồi từng `fallbacks`.

    `pin_providers`: ghim thứ tự nhà cung cấp và tắt fallback của OpenRouter — chỉ dùng
    cho lượt đo RQ (số phải tái lập được).
    Lỗi không thuộc `is_fallback_error`, hoặc lỗi ở model cuối, thì ném ra ngoài.
    """
    primary = resolve_model(model)
    candidates = [primary, *(m for m in fallbacks if m != primary)]
    effort = os.environ.get(f"LLM_{role.upper()}_EFFORT", "").strip()
    for idx, name in enumerate(candidates):
        prompt, prompt_sha256 = prompts.prompt_for(role, name)
        kwargs: dict = {
            "model": name,
            "max_tokens": MAX_TOKENS[role],
            "messages": [
                {"role": "system", "content": prompt},
                {"role": "user", "content": user_content},
            ],
        }
        if response_format is not None:
            kwargs["response_format"] = response_format
        if effort:
            kwargs["reasoning"] = {"effort": effort}
        if pin_providers:
            kwargs["provider"] = {
                "order": list(pin_providers),
                "allow_fallbacks": False,
            }
        try:
            resp = await chat_completion(**kwargs)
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
            text=resp["choices"][0]["message"].get("content") or "",
            model=resp.get("model"),
            prompt_sha256=prompt_sha256,
            # Chỉ OpenRouter trả `usage.cost` (số tính tiền thật); OAuth/free thì không.
            cost=(resp.get("usage") or {}).get("cost"),
            usage=_usage(resp),
        )
    raise AssertionError("unreachable")  # candidates luôn có ít nhất một phần tử
