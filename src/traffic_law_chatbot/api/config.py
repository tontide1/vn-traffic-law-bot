"""Cấu hình API từ môi trường (chỉ đọc os.environ, KHÔNG đọc .env).

Mọi thông số (ngân sách, hạn mức, timeout, trần câu hỏi...) đều có giá trị mặc định
và cho phép ghi đè qua biến môi trường.
"""

from __future__ import annotations

import os

__all__ = [
    "DAILY_BUDGET_USD",
    "GUEST_HOURLY_LIMIT",
    "GUEST_IP_SECRET",
    "LLM_FALLBACK_MODELS",
    "LLM_MODEL",
    "MAX_CONCURRENT_REQUESTS",
    "MAX_QUESTION_LENGTH",
    "REQUEST_TIMEOUT_SECONDS",
    "RETRIEVAL_PROFILE",
    "get_daily_budget",
    "get_fallback_models",
    "get_guest_ip_secret",
    "get_guest_limit",
    "get_llm_model",
    "get_max_concurrent",
    "get_max_question_length",
    "get_request_timeout",
    "is_behind_cloudflare",
]

_TRUE_VALUES = {"1", "true", "yes", "on"}

MAX_CONCURRENT_REQUESTS = 6
REQUEST_TIMEOUT_SECONDS = 60.0
MAX_QUESTION_LENGTH = 500  # ADR-0025 lớp 1
GUEST_HOURLY_LIMIT = 20
DAILY_BUDGET_USD = 1.0
RETRIEVAL_PROFILE = "mac_dinh"

LLM_MODEL = "openrouter/google/gemini-2.0-flash-lite-001"
LLM_FALLBACK_MODELS = [
    "openrouter/qwen/qwen-2.5-72b-instruct",
    "openrouter/deepseek/deepseek-chat",
]
GUEST_IP_SECRET = b"traffic-law-chatbot-ip-salt"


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


def is_behind_cloudflare() -> bool:
    return os.environ.get("BEHIND_CLOUDFLARE", "").strip().lower() in _TRUE_VALUES


def get_daily_budget() -> float:
    try:
        val = os.environ.get("DAILY_BUDGET_USD")
        return float(val) if val is not None else DAILY_BUDGET_USD
    except ValueError:
        return DAILY_BUDGET_USD


def get_guest_ip_secret() -> bytes:
    val = os.environ.get("GUEST_IP_SECRET")
    return val.encode("utf-8") if val else GUEST_IP_SECRET


def get_llm_model() -> str:
    return os.environ.get("LLM_MODEL", LLM_MODEL)


def get_fallback_models() -> list[str]:
    raw = os.environ.get("LLM_FALLBACK_MODELS")
    if raw is not None:
        return [m.strip() for m in raw.split(",") if m.strip()]
    return list(LLM_FALLBACK_MODELS)
