"""`GET /api/health` ở biên HTTP (vé p8/05).

Hợp đồng: 200 + `{status, corpus, qdrant, pg, model, version}` khi Qdrant/PG sống;
**503** khi một trong hai chết (healthcheck compose và `make smoke` dựa vào mã này).
Qdrant kiểm bằng một lần gọi HTTP nên thay được ở đây; PG kiểm bằng `SELECT 1` trên
connection đang mở của app.
"""

from __future__ import annotations

import asyncio

import httpx
import pytest
from httpx import ASGITransport

from test_api_sse import TEST_PRIMARY_MODEL, TEST_SECRET
from traffic_law_chatbot.api import health, settings
from traffic_law_chatbot.api.app import create_app

CORPUS_CODE = "2026-11-14@abc123def456"


class _FakeRetriever:
    """Bộ truy hồi giả: health chỉ đọc `corpus_code` (không chạy truy hồi)."""

    corpus_code = CORPUS_CODE

    def search(self, *_args, **_kwargs):  # create_app bọc lại `search`
        raise AssertionError("health không được truy hồi")


class _FakePG:
    def __init__(self, *, broken: bool = False) -> None:
        self.broken = broken
        self.closed = False

    def execute(self, sql: str, *_args):
        assert sql == "SELECT 1"
        if self.broken:
            raise RuntimeError("connection đã đóng")
        return None

    def close(self) -> None:
        self.closed = True


def _client(app) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


def _always(value: bool):
    async def _check(_url: str) -> bool:
        return value

    return _check


async def _get(app) -> httpx.Response:
    async with _client(app) as client:
        return await client.get("/api/health")


def test_health_200_va_du_truong(monkeypatch):
    monkeypatch.setattr(health, "_check_qdrant", _always(True))
    app = create_app(
        retriever=_FakeRetriever(),
        db_conn=_FakePG(),
        guest_ip_secret=TEST_SECRET,
        llm_model=TEST_PRIMARY_MODEL,
    )

    resp = asyncio.run(_get(app))

    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["corpus"] == CORPUS_CODE
    assert body["qdrant"] == "ok"
    assert body["pg"] == "ok"
    assert body["model"] == TEST_PRIMARY_MODEL
    assert body["version"]


@pytest.mark.parametrize("qdrant_ok,pg_broken", [(False, False), (True, True)])
def test_health_503_khi_qdrant_hoac_pg_chet(monkeypatch, qdrant_ok, pg_broken):
    monkeypatch.setattr(health, "_check_qdrant", _always(qdrant_ok))
    # PG chết: connection của app hỏng **và** không mở được connection mới.
    monkeypatch.setattr(health, "_fresh_pg", lambda: None)
    app = create_app(
        retriever=_FakeRetriever(),
        db_conn=_FakePG(broken=pg_broken),
        guest_ip_secret=TEST_SECRET,
        llm_model=TEST_PRIMARY_MODEL,
    )

    resp = asyncio.run(_get(app))

    assert resp.status_code == 503
    body = resp.json()
    assert body["status"] == "degraded"
    assert body["qdrant"] == ("ok" if qdrant_ok else "down")
    assert body["pg"] == ("down" if pg_broken else "ok")


def test_health_thay_connection_pg_da_chet_va_gan_lai_cho_app(monkeypatch):
    """PG sống nhưng connection giữ từ lúc khởi động đã chết (PG bị tạo lại container):
    health phải thay bằng connection mới **và gán lại cho app** — nếu chỉ kiểm rồi đóng
    thì health xanh trong khi chat/admin vẫn dùng connection chết và trả 500.
    """
    monkeypatch.setattr(health, "_check_qdrant", _always(True))
    old = _FakePG(broken=True)
    fresh = _FakePG()
    monkeypatch.setattr(health, "_fresh_pg", lambda: fresh)
    bound: list[object] = []
    monkeypatch.setattr(settings, "bind", bound.append)
    app = create_app(
        retriever=_FakeRetriever(),
        db_conn=old,
        guest_ip_secret=TEST_SECRET,
        llm_model=TEST_PRIMARY_MODEL,
    )

    resp = asyncio.run(_get(app))

    assert resp.status_code == 200
    assert resp.json()["pg"] == "ok"
    assert app.state.db_conn is fresh
    # `create_app` cũng `settings.bind` cho connection lúc khởi động ⇒ xét lần gọi cuối.
    assert bound[-1] is fresh
    assert old.closed is True
    assert fresh.closed is False
