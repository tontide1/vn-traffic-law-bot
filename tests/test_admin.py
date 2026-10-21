"""Trang admin (ticket P4-10) ở biên HTTP, trên PG thật (marker `pg`).

Như test_auth: rollback cuối test, DB dev không giữ dữ liệu test.
"""

from __future__ import annotations

import asyncio
import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

import httpx
import pytest
from httpx import ASGITransport

from test_api_sse import TEST_PRIMARY_MODEL, TEST_SECRET
from test_db_corpus import _connect
from traffic_law_chatbot.api import auth
from traffic_law_chatbot.api.app import create_app
from traffic_law_chatbot.db import app as db_app
from traffic_law_chatbot.db import migrate
from traffic_law_chatbot.retrieval.retriever import Retriever

pytestmark = pytest.mark.pg

PASSWORD = "mat-khau-1"
ADMIN_ROUTES = [
    ("GET", "/api/admin/accounts", None),
    ("POST", "/api/admin/accounts/1/lock", {"locked": True}),
    ("POST", "/api/admin/accounts/1/password", {"password": "moi-12345"}),
    ("GET", "/api/admin/traces", None),
    ("GET", "/api/admin/traces/1", None),
    ("GET", "/api/admin/feedback", None),
    ("GET", "/api/admin/cost/daily", None),
]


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


def _email() -> str:
    return f"t-{uuid.uuid4().hex[:10]}@example.vn"


def _creds(email: str, password: str = PASSWORD) -> dict:
    return {"email": email, "password": password}


def _app(conn, retriever):
    return create_app(
        retriever=retriever,
        db_conn=conn,
        guest_ip_secret=TEST_SECRET,
        llm_model=TEST_PRIMARY_MODEL,
        jwt_secret=b"k" * 32,
    )


def _client(app) -> httpx.AsyncClient:
    # https: cookie phiên mặc định `Secure`, httpx chỉ gửi lại qua https.
    return httpx.AsyncClient(transport=ASGITransport(app=app), base_url="https://test")


def _admin(conn, email: str) -> None:
    db_app.upsert_admin(conn, email, auth.hash_password(PASSWORD))


def test_khong_phai_admin_bi_chan_o_moi_endpoint(conn, retriever):
    app = _app(conn, retriever)
    admin_email, user_email = _email(), _email()
    _admin(conn, admin_email)
    db_app.create_account(conn, user_email, auth.hash_password(PASSWORD))

    async def _go():
        async with _client(app) as guest, _client(app) as user, _client(app) as admin:
            for method, path, body in ADMIN_ROUTES:
                r = await guest.request(method, path, json=body)
                assert r.status_code == 401, path
            await user.post("/api/auth/login", json=_creds(user_email))
            for method, path, body in ADMIN_ROUTES:
                r = await user.request(method, path, json=body)
                assert r.status_code == 403, path
            await admin.post("/api/auth/login", json=_creds(admin_email))
            assert (await admin.get("/api/admin/accounts")).status_code == 200

    asyncio.run(_go())


def test_khoa_va_mat_khau_tam_co_hieu_luc_ngay(conn, retriever):
    app = _app(conn, retriever)
    admin_email, user_email = _email(), _email()
    _admin(conn, admin_email)

    async def _go():
        async with _client(app) as admin, _client(app) as user:
            await admin.post("/api/auth/login", json=_creds(admin_email))
            await user.post("/api/auth/register", json=_creds(user_email))
            accounts = (await admin.get("/api/admin/accounts")).json()
            ids = {a["email"]: a["id"] for a in accounts}
            admin_id, user_id = ids[admin_email], ids[user_email]
            lock_url = f"/api/admin/accounts/{user_id}/lock"

            self_lock = await admin.post(
                f"/api/admin/accounts/{admin_id}/lock", json={"locked": True}
            )
            assert self_lock.status_code == 400

            lock = await admin.post(lock_url, json={"locked": True})
            assert lock.status_code == 200
            assert (await user.get("/api/auth/me")).status_code == 401
            locked_login = await user.post("/api/auth/login", json=_creds(user_email))
            assert locked_login.status_code == 403

            unlock = await admin.post(lock_url, json={"locked": False})
            assert unlock.status_code == 200
            relogin = await user.post("/api/auth/login", json=_creds(user_email))
            assert relogin.status_code == 200

            temp = "tam-12345"
            reset_url = f"/api/admin/accounts/{user_id}/password"
            reset = await admin.post(reset_url, json={"password": temp})
            assert reset.status_code == 200
            old = await user.post("/api/auth/login", json=_creds(user_email))
            assert old.status_code == 401
            new = await user.post("/api/auth/login", json=_creds(user_email, temp))
            assert new.status_code == 200

    asyncio.run(_go())


def test_loc_trace_theo_trang_thai_va_chi_tiet_jsonb(conn, retriever):
    app = _app(conn, retriever)
    admin_email = _email()
    _admin(conn, admin_email)
    detail = {"cau_hoi_tho": "cau-admin-test", "chan_boi": 1}
    refusal_id = db_app.insert_trace(
        conn, status="refusal", latency_ms=1, detail=detail
    )
    answer_id = db_app.insert_trace(conn, status="answer", latency_ms=1, detail={})

    async def _go():
        async with _client(app) as admin:
            await admin.post("/api/auth/login", json=_creds(admin_email))
            rows = (
                await admin.get(
                    "/api/admin/traces", params={"status": "refusal", "limit": 100}
                )
            ).json()
            ids = {t["id"] for t in rows}
            assert refusal_id in ids and answer_id not in ids
            assert {t["status"] for t in rows} == {"refusal"}
            # NUMERIC ra JSON thành chuỗi, UI gọi toFixed sẽ crash.
            assert all(isinstance(t["cost_usd"], float) for t in rows)
            too_big = await admin.get("/api/admin/traces", params={"limit": 101})
            assert too_big.status_code == 422

            one = (await admin.get(f"/api/admin/traces/{refusal_id}")).json()
            assert one["detail"] == detail
            assert "ip_hmac" not in one

    asyncio.run(_go())


def test_feedback_va_chi_phi_theo_ngay(conn, retriever):
    app = _app(conn, retriever)
    admin_email = _email()
    _admin(conn, admin_email)
    answer_id = db_app.insert_trace(
        conn, status="answer", latency_ms=1, cost_usd=0.25, detail={}
    )
    feedback_id = db_app.add_feedback(conn, answer_id, -1, "ghi-chu-test")

    async def _go():
        async with _client(app) as admin:
            await admin.post("/api/auth/login", json=_creds(admin_email))
            feedback = (
                await admin.get("/api/admin/feedback", params={"limit": 100})
            ).json()
            [mine] = [f for f in feedback if f["id"] == feedback_id]
            assert mine["trace_id"] == answer_id and mine["rating"] == -1
            assert mine["status"] == "answer"

            today = datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).date().isoformat()
            days = (await admin.get("/api/admin/cost/daily")).json()
            row = next(d for d in days if d["day"] == today)
            assert row["cost_usd"] >= 0.25

    asyncio.run(_go())
