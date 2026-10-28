"""Tài khoản (ticket P4-09) ở biên HTTP, trên PG thật (marker `pg`).

App dùng chung một kết nối không autocommit, rollback cuối test: DB dev không giữ
dữ liệu test. Riêng seed admin tự commit nên tự dọn.
"""

from __future__ import annotations

import asyncio
import importlib.util
import uuid

import httpx
import pytest
from httpx import ASGITransport

from test_api_sse import (
    TEST_PRIMARY_MODEL,
    TEST_SECRET,
    _parse_sse,
    _setup_fake_llm,
)
from test_db_corpus import _connect
from traffic_law_chatbot.api.app import create_app
from traffic_law_chatbot.db import migrate
from traffic_law_chatbot.retrieval.retriever import Retriever

pytestmark = pytest.mark.pg

PASSWORD = "mat-khau-1"


@pytest.fixture(scope="module")
def retriever() -> Retriever:
    return Retriever.build(sources={})


@pytest.fixture
def conn():
    conn = _connect()
    migrate(conn)
    # migrate đã commit: mở sẵn transaction ngoài để `conn.transaction()` trong app
    # thành savepoint, nếu không nó COMMIT thật và rollback cuối test không dọn được.
    conn.execute("SELECT 1")
    try:
        yield conn
    finally:
        conn.rollback()
        conn.close()


def _creds(email: str) -> dict:
    return {"email": email, "password": PASSWORD}


def _email() -> str:
    return f"t-{uuid.uuid4().hex[:10]}@example.vn"


def _run(conn, retriever, scenario):
    app = create_app(
        retriever=retriever,
        db_conn=conn,
        guest_ip_secret=TEST_SECRET,
        llm_model=TEST_PRIMARY_MODEL,
        jwt_secret=b"k" * 32,
    )

    async def _go():
        # https: cookie phiên mặc định `Secure`, httpx chỉ gửi lại qua https.
        async with httpx.AsyncClient(
            transport=ASGITransport(app=app), base_url="https://test"
        ) as client:
            await scenario(client)

    asyncio.run(_go())


def test_dang_ky_dang_nhap_doi_mat_khau_dang_xuat(conn, retriever):
    email = _email()

    async def scenario(c: httpx.AsyncClient):
        r = await c.post("/api/auth/register", json=_creds(email))
        assert r.status_code == 201
        cookie = r.headers["set-cookie"]
        assert "HttpOnly" in cookie and "Secure" in cookie and "SameSite=lax" in cookie
        me = (await c.get("/api/auth/me")).json()
        assert me == {"email": email, "is_admin": False}

        dup = await c.post(
            "/api/auth/register", json=_creds(email.upper())
        )
        assert dup.status_code == 409

        wrong = await c.post(
            "/api/auth/password",
            json={"old_password": "sai-mat-khau", "new_password": "moi-12345"},
        )
        assert wrong.status_code == 400
        ok = await c.post(
            "/api/auth/password",
            json={"old_password": PASSWORD, "new_password": "moi-12345"},
        )
        assert ok.status_code == 200

        await c.post("/api/auth/logout")
        assert (await c.get("/api/auth/me")).status_code == 401
        old = await c.post("/api/auth/login", json=_creds(email))
        assert old.status_code == 401
        new = await c.post(
            "/api/auth/login", json={"email": email, "password": "moi-12345"}
        )
        assert new.status_code == 200
        assert (await c.get("/api/auth/me")).status_code == 200

    _run(conn, retriever, scenario)


def test_tai_khoan_bi_khoa_khong_dang_nhap_va_mat_phien(conn, retriever):
    email = _email()

    async def scenario(c: httpx.AsyncClient):
        await c.post("/api/auth/register", json=_creds(email))
        with conn.cursor() as cur:
            cur.execute("UPDATE accounts SET locked = TRUE WHERE email = %s", (email,))
        assert (await c.get("/api/auth/me")).status_code == 401
        r = await c.post("/api/auth/login", json=_creds(email))
        assert r.status_code == 403

    _run(conn, retriever, scenario)


def test_lich_su_tai_khoan_lay_tu_pg_va_han_muc_ngay(conn, retriever, monkeypatch):
    calls = _setup_fake_llm(monkeypatch)
    monkeypatch.setenv("ACCOUNT_DAILY_LIMIT", "2")

    async def scenario(c: httpx.AsyncClient):
        await c.post("/api/auth/register", json=_creds(_email()))
        first = _parse_sse(
            (await c.post("/api/chat", json={"question": "vượt đèn đỏ xe máy"})).text
        )
        done = first[-1][1]
        assert done["status"] == "answer"
        cid = done["conversation_id"]

        calls.clear()
        # `history` client gửi bị bỏ qua: tài khoản lấy lịch sử từ PG.
        second = await c.post(
            "/api/chat",
            json={
                "question": "còn ô tô thì sao",
                "conversation_id": cid,
                "history": [["CÂU GIẢ TỪ CLIENT", "ĐÁP GIẢ"]],
            },
        )
        assert _parse_sse(second.text)[-1][1]["conversation_id"] == cid
        analyzer_input = calls[0]["messages"][1]["content"]
        assert "vượt đèn đỏ xe máy" in analyzer_input
        assert "CÂU GIẢ TỪ CLIENT" not in analyzer_input

        third = await c.post("/api/chat", json={"question": "câu thứ ba"})
        assert third.status_code == 429
        assert third.json()["code"] == "vuot_han_muc"

        [conv] = (await c.get("/api/conversations")).json()
        assert conv["id"] == cid
        turns = (await c.get(f"/api/conversations/{cid}")).json()
        assert [t["question"] for t in turns] == [
            "vượt đèn đỏ xe máy",
            "còn ô tô thì sao",
        ]
        events = [name for name, _ in turns[0]["payload"]["events"]]
        assert events == ["evidence", "answer", "done"]

        await c.post("/api/auth/logout")
        assert (await c.get(f"/api/conversations/{cid}")).status_code == 401
        await c.post("/api/auth/register", json=_creds(_email()))
        assert (await c.get(f"/api/conversations/{cid}")).status_code == 404

    _run(conn, retriever, scenario)


def test_seed_admin_tao_admin_dang_nhap_duoc(conn, retriever, monkeypatch):
    spec = importlib.util.spec_from_file_location("seed_admin", "scripts/seed_admin.py")
    seed = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(seed)
    email = _email()
    monkeypatch.setenv("ADMIN_PASSWORD", PASSWORD)
    try:
        assert seed.main(["--email", email]) == 0

        async def scenario(c: httpx.AsyncClient):
            r = await c.post("/api/auth/login", json=_creds(email))
            assert r.json() == {"email": email, "is_admin": True}

        _run(conn, retriever, scenario)
    finally:
        conn.rollback()
        with conn.cursor() as cur:
            cur.execute("DELETE FROM accounts WHERE email = %s", (email,))
        conn.commit()
