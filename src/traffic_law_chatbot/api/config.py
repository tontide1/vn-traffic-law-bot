"""Cấu hình API từ môi trường (chỉ đọc os.environ, KHÔNG đọc .env).

Các giá trị nhạy cảm hoặc phụ thuộc benchmark (LLM_MODEL, GUEST_IP_SECRET)
bắt buộc phải có trong môi trường, không có giá trị mặc định (B4, B5).
"""

from __future__ import annotations

import logging
import os
import secrets

__all__ = [
    "ACCOUNT_DAILY_LIMIT",
    "DAILY_BUDGET_USD",
    "GUEST_HOURLY_LIMIT",
    "MAX_CONCURRENT_REQUESTS",
    "MAX_QUESTION_LENGTH",
    "REQUEST_TIMEOUT_SECONDS",
    "RETRIEVAL_PROFILE",
    "SSE_HEARTBEAT_SECONDS",
    "cookie_secure",
    "get_account_limit",
    "get_daily_budget",
    "get_fallback_models",
    "get_guest_ip_secret",
    "get_guest_limit",
    "get_jwt_secret",
    "get_llm_model",
    "get_max_concurrent",
    "get_max_question_length",
    "get_request_timeout",
    "get_sse_heartbeat",
    "is_behind_cloudflare",
    "is_behind_proxy",
]

logger = logging.getLogger(__name__)

_TRUE_VALUES = {"1", "true", "yes", "on"}

MAX_CONCURRENT_REQUESTS = 6
REQUEST_TIMEOUT_SECONDS = 180.0
MAX_QUESTION_LENGTH = 500  # ADR-0025 lớp 1
SSE_HEARTBEAT_SECONDS = 15.0  # edge Cloudflare cắt stream im lặng > 125 s
GUEST_HOURLY_LIMIT = 20
ACCOUNT_DAILY_LIMIT = 100
DAILY_BUDGET_USD = 1.0
RETRIEVAL_PROFILE = "jev"  # ADR-0030: xếp lại bằng Jev là mặc định


def get_max_concurrent() -> int:
    try:
        val = os.environ.get("MAX_CONCURRENT_REQUESTS")
        return int(val) if val is not None else MAX_CONCURRENT_REQUESTS
    except ValueError:
        return MAX_CONCURRENT_REQUESTS


def get_request_timeout() -> float:
    try:
        val = os.environ.get("REQUEST_TIMEOUT_SECONDS")
        return float(val) if val is not None else REQUEST_TIMEOUT_SECONDS
    except ValueError:
        return REQUEST_TIMEOUT_SECONDS


def get_sse_heartbeat() -> float:
    """Chu kỳ (giây) của comment keep-alive `: ping` trong stream `/api/chat`.

    Giá trị hỏng hoặc <= 0 rơi về mặc định: `asyncio.wait_for(queue.get(), 0)` sẽ
    timeout ngay và biến stream thành vòng lặp ping vô hạn.
    """
    try:
        val = float(os.environ.get("SSE_HEARTBEAT_SECONDS", ""))
    except ValueError:
        return SSE_HEARTBEAT_SECONDS
    return val if val > 0 else SSE_HEARTBEAT_SECONDS


def get_max_question_length() -> int:
    try:
        val = os.environ.get("MAX_QUESTION_LENGTH")
        return int(val) if val is not None else MAX_QUESTION_LENGTH
    except ValueError:
        return MAX_QUESTION_LENGTH


def get_guest_limit() -> int:
    try:
        val = os.environ.get("GUEST_HOURLY_LIMIT")
        return int(val) if val is not None else GUEST_HOURLY_LIMIT
    except ValueError:
        return GUEST_HOURLY_LIMIT


def get_account_limit() -> int:
    try:
        val = os.environ.get("ACCOUNT_DAILY_LIMIT")
        return int(val) if val is not None else ACCOUNT_DAILY_LIMIT
    except ValueError:
        return ACCOUNT_DAILY_LIMIT


def cookie_secure() -> bool:
    """Cookie phiên chỉ gửi qua HTTPS; `localhost` được trình duyệt coi là an toàn nên
    dev vẫn chạy. Tắt (`COOKIE_SECURE=0`) chỉ khi thử qua http với host khác."""
    return os.environ.get("COOKIE_SECURE", "1").strip().lower() in _TRUE_VALUES


def get_jwt_secret(explicit: bytes | None = None) -> bytes:
    """Khoá ký JWT. Thiếu `JWT_SECRET` thì sinh ngẫu nhiên theo tiến trình: phiên đăng
    nhập mất khi restart, nhưng không bao giờ ký bằng khoá đoán được."""
    if explicit is not None:
        return explicit
    val = os.environ.get("JWT_SECRET")
    if val:
        return val.encode("utf-8")
    logger.warning("Thiếu JWT_SECRET: dùng khoá ngẫu nhiên, đăng nhập mất khi restart")
    return secrets.token_bytes(32)


def is_behind_cloudflare() -> bool:
    return os.environ.get("BEHIND_CLOUDFLARE", "").strip().lower() in _TRUE_VALUES


def is_behind_proxy() -> bool:
    """Sau reverse proxy một origin (nginx của compose, vé p8/05).

    Khi bật, `get_client_ip` đọc `X-Real-IP`; nginx ghi đè header đó bằng `$remote_addr`
    nên client không tự đặt được. Tắt cờ thì peer host (container nginx) là IP thật.
    """
    return os.environ.get("BEHIND_PROXY", "").strip().lower() in _TRUE_VALUES


def get_daily_budget() -> float:
    try:
        val = os.environ.get("DAILY_BUDGET_USD")
        return float(val) if val is not None else DAILY_BUDGET_USD
    except ValueError:
        return DAILY_BUDGET_USD


def get_guest_ip_secret(explicit: bytes | None = None) -> bytes:
    """Secret băm HMAC IP guest.
    
    Bắt buộc có GUEST_IP_SECRET trong môi trường, không hardcode giá trị
    mặc định để tránh rủi ro giải mã IP khi public repo (B5).
    """
    if explicit is not None:
        return explicit
    val = os.environ.get("GUEST_IP_SECRET")
    if not val:
        raise ValueError(
            "Thiếu biến môi trường GUEST_IP_SECRET (bắt buộc để băm HMAC IP)"
        )
    return val.encode("utf-8")


def get_llm_model(explicit: str | None = None) -> str:
    """Model LLM chính.

    Bắt buộc phải có LLM_MODEL trong env hoặc truyền tường minh (B4),
    vì model chính do benchmark ticket 06 quyết định, không được tự bịa.
    """
    if explicit:
        return explicit
    val = os.environ.get("LLM_MODEL")
    if not val:
        raise ValueError(
            "Thiếu biến môi trường LLM_MODEL (ADR-0022: model do benchmark quyết định)"
        )
    return val.strip()


def get_fallback_models(explicit: list[str] | None = None) -> list[str]:
    """Danh sách model dự phòng (ADR-0022)."""
    if explicit is not None:
        return list(explicit)
    raw = os.environ.get("LLM_FALLBACK_MODELS")
    if raw is not None:
        return [m.strip() for m in raw.split(",") if m.strip()]
    return []
