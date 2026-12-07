"""Hợp đồng preflight demo: quyết định credit/ngân sách và event SSE.

Không gọi mạng thật: mọi response HTTP đi qua `httpx.MockTransport`, SSE là chuỗi giả.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import Any

import httpx
import pytest

REPO = Path(__file__).resolve().parents[1]


def _load_module():
    spec = importlib.util.spec_from_file_location(
        "preflight_demo", REPO / "scripts" / "preflight_demo.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


preflight = _load_module()


def _event(name: str, data: dict[str, Any] | None = None) -> dict:
    return {"name": name, "data": data or {}, "at": 0.0}


def _client(status: int, body: dict) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status, json=body)

    return httpx.Client(transport=httpx.MockTransport(handler))


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (
            {
                "limit_remaining": 4.9,
                "effective_budget": None,
                "is_free_tier": False,
            },
            "PASS",
        ),
        (
            {
                "limit_remaining": 0.49,
                "effective_budget": None,
                "is_free_tier": False,
            },
            "FAIL",
        ),
        (
            {
                "limit_remaining": None,
                "effective_budget": {"remaining_usd": 0.49, "scope": "key_limit"},
                "is_free_tier": False,
            },
            "FAIL",
        ),
        (
            {
                "limit_remaining": None,
                "effective_budget": None,
                "is_free_tier": False,
            },
            "WARN",
        ),
        (
            {
                "limit_remaining": 5.0,
                "effective_budget": {"remaining_usd": 0.4},
                "is_free_tier": False,
            },
            "FAIL",
        ),
        (
            {
                "limit_remaining": 5.0,
                "effective_budget": None,
                "is_free_tier": True,
            },
            "WARN",
        ),
    ],
)
def test_credit_quyet_dinh_theo_nguong_va_null(data: dict, expected: str) -> None:
    assert preflight.evaluate_credit(data, 0.50)[0] == expected


@pytest.mark.parametrize("status", [401, 402])
def test_credit_http_error_la_fail(status: int) -> None:
    level, _, _ = preflight.check_credit(
        _client(status, {"error": {"message": "không dùng được"}}),
        "sk-or-test",
        0.50,
    )
    assert level == "FAIL"


@pytest.mark.parametrize(
    ("spent", "budget", "expected"),
    [(0.69, 1.0, "PASS"), (0.70, 1.0, "WARN"), (1.0, 1.0, "FAIL")],
)
def test_budget_nguong_70_100(spent: float, budget: float, expected: str) -> None:
    assert preflight.evaluate_budget(spent, budget)[0] == expected


def test_health_503_la_fail() -> None:
    client = _client(503, {"status": "degraded", "qdrant": "ok", "pg": "down"})
    level, _, _ = preflight.check_health(client, "http://test")
    assert level == "FAIL"


def test_parse_sse_bo_comment_va_gop_data() -> None:
    lines = [
        "event: evidence",
        'data: {"chunks": []}',
        "",
        ": ping",
        "",
        "event: done",
        'data: {"status": "answer"}',
        "",
    ]
    events = list(preflight.parse_sse(lines, started=0.0))
    assert [event["name"] for event in events] == ["evidence", "done"]
    assert events[1]["data"]["status"] == "answer"


def test_turn_du_event_la_pass() -> None:
    events = [
        _event("analyzing"),
        _event("retrieving"),
        _event("evidence", {"chunks": []}),
        _event("answer", {"text": "..."}),
        _event("done", {"status": "answer"}),
    ]
    assert preflight.validate_events(events)[0] == "PASS"


@pytest.mark.parametrize(
    "events",
    [
        [_event("evidence"), _event("done", {"status": "answer"})],
        [
            _event("evidence"),
            _event("answer", {"text": "..."}),
            _event("error", {"reason": "loi_sinh"}),
            _event("done", {"status": "error"}),
        ],
        [
            _event("refusal", {"reason": "ngoai_pham_vi"}),
            _event("done", {"status": "refusal"}),
        ],
        [
            _event("evidence"),
            _event("answer", {"text": "..."}),
            _event("done", {"status": "error"}),
        ],
    ],
    ids=["thieu-answer", "co-error", "bi-refusal", "done-error"],
)
def test_turn_thieu_hoac_loi_la_fail(events: list[dict]) -> None:
    assert preflight.validate_events(events)[0] == "FAIL"
