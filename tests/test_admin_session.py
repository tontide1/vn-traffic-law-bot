"""Phiên quản trị độc lập (vé p9/01) ở biên HTTP, trên PG thật (marker `pg`).

Hợp đồng: `POST`/`GET`/`DELETE /api/admin/session`, cookie riêng `path=/api/admin` sống
8 giờ, và cookie chat **không** mở được đường quản trị.

Như test_admin: rollback cuối test, DB dev không giữ dữ liệu test.
"""

from __future__ import annotations

import asyncio
import uuid

import httpx
import pytest

from test_admin import CSRF, PASSWORD, _admin, _app, _client, _creds, _email
from test_db_corpus import _connect
from traffic_law_chatbot.api import auth
from traffic_law_chatbot.db import app as db_app
from traffic_law_chatbot.db import migrate
from traffic_law_chatbot.retrieval.retriever import Retriever

pytestmark = pytest.mark.pg

SESSION_URL = "/api/admin/session"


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


def _email_missing() -> str:
    return f"t-{uuid.uuid4().hex[:10]}@example.vn"


def test_dang_nhap_admin_dat_cookie_rieng_8_gio(conn, retriever):
    app = _app(conn, retriever)
    admin_email = _email()
    _admin(conn, admin_email)

    async def _go():
        async with _client(app) as admin:
            r = await admin.post(SESSION_URL, json=_creds(admin_email), headers=CSRF)
            assert r.status_code == 200, r.text
            body = r.json()
            assert (body["email"], body["is_admin"], body["role"]) == (
                admin_email,
                True,
                "super_admin",
            )

            cookie = r.headers["set-cookie"]
            assert cookie.startswith(f"{auth.ADMIN_COOKIE_NAME}=")
            assert "Path=/api/admin" in cookie
            assert "Max-Age=28800" in cookie
            assert "HttpOnly" in cookie and "Secure" in cookie
            assert "SameSite=lax" in cookie

            assert (await admin.get(SESSION_URL)).json() == r.json()
            assert (await admin.get("/api/admin/accounts")).status_code == 200

    asyncio.run(_go())


def test_sai_mat_khau_401_va_tai_khoan_thuong_403(conn, retriever):
    """Hai ca sai không tiết lộ tài khoản có tồn tại: cùng thông điệp, không cookie."""
    app = _app(conn, retriever)
    admin_email, plain_email = _email(), _email()
    _admin(conn, admin_email)
    db_app.create_account(conn, plain_email, auth.hash_password(PASSWORD))

    async def _go():
        async with _client(app) as c:
            wrong = await c.post(
                SESSION_URL, json=_creds(admin_email, "sai-mat-khau"), headers=CSRF
            )
            assert wrong.status_code == 401
            missing = await c.post(
                SESSION_URL, json=_creds(_email_missing()), headers=CSRF
            )
            assert missing.status_code == 401
            assert missing.json()["detail"] == wrong.json()["detail"]
            assert "set-cookie" not in wrong.headers and "set-cookie" not in (
                missing.headers
            )
            assert not list(c.cookies.jar)

            plain = await c.post(SESSION_URL, json=_creds(plain_email), headers=CSRF)
            assert plain.status_code == 403
            assert "set-cookie" not in plain.headers
            assert not list(c.cookies.jar)
            # Tài khoản thường vẫn dùng phiên chat bình thường.
            assert (
                await c.post("/api/auth/login", json=_creds(plain_email))
            ).status_code == 200

    asyncio.run(_go())


def test_ba_endpoint_phien_di_qua_csrf(conn, retriever):
    """Thiếu `X-Requested-With`: đăng nhập và đăng xuất đều 403, không đặt/xoá cookie.
    """
    app = _app(conn, retriever)
    admin_email = _email()
    _admin(conn, admin_email)

    async def _go():
        async with _client(app) as admin:
            blocked = await admin.post(SESSION_URL, json=_creds(admin_email))
            assert blocked.status_code == 403, blocked.text
            assert not list(admin.cookies.jar)

            login = await admin.post(
                SESSION_URL, json=_creds(admin_email), headers=CSRF
            )
            assert login.status_code == 200, login.text
            assert (await admin.get(SESSION_URL)).status_code == 200

            logout = await admin.delete(SESSION_URL)
            assert logout.status_code == 403
            # Lệnh đăng xuất bị chặn chưa xoá gì.
            assert (await admin.get(SESSION_URL)).status_code == 200
            assert (await admin.delete(SESSION_URL, headers=CSRF)).status_code == 200

    asyncio.run(_go())


def test_dang_xuat_khi_khong_co_phien_van_200(conn, retriever):
    """Hành vi **có chủ đích**: `DELETE /api/admin/session` idempotent, không đòi phiên.

    Phiên hết hạn (8 giờ) hoặc đã bị thu quyền thì `require_admin` sẽ 401, và cookie cũ
    ở lại máy; đăng xuất vẫn phải xoá được. Rủi ro tối đa là logout CSRF
    (`X-Requested-With` chặn cross-site trước), không lộ dữ liệu, không nâng quyền — xem
    docstring endpoint.
    """
    app = _app(conn, retriever)

    async def _go():
        async with _client(app) as guest:
            out = await guest.delete(SESSION_URL, headers=CSRF)
            assert out.status_code == 200, out.text
            assert out.json() == {"status": "ok"}
            # Cookie bị xoá (Max-Age=0) chứ không phải đặt mới.
            assert out.headers["set-cookie"].startswith(f"{auth.ADMIN_COOKIE_NAME}=")
            assert "Max-Age=0" in out.headers["set-cookie"]

    asyncio.run(_go())


def test_cookie_chat_khong_mo_duong_quan_tri(conn, retriever):
    """Blocker B1 của review: bỏ fallback `tlc_session` trong `require_admin`."""
    app = _app(conn, retriever)
    admin_email = _email()
    _admin(conn, admin_email)

    async def _go():
        async with _client(app) as admin:
            assert (await admin.get(SESSION_URL)).status_code == 401
            chat = await admin.post("/api/auth/login", json=_creds(admin_email))
            assert chat.status_code == 200
            assert chat.headers["set-cookie"].startswith(f"{auth.COOKIE_NAME}=")

            assert (await admin.get(SESSION_URL)).status_code == 401
            assert (await admin.get("/api/admin/accounts")).status_code == 401

    asyncio.run(_go())


def test_dang_xuat_xoa_cookie_va_cach_ly_path(conn, retriever):
    app = _app(conn, retriever)
    admin_email = _email()
    _admin(conn, admin_email)

    async def _go():
        async with _client(app) as admin, _client(app) as both:
            await admin.post(SESSION_URL, json=_creds(admin_email), headers=CSRF)
            # Cookie quản trị chỉ gắn với `/api/admin`: request chat không mang nó.
            for url, sent in (("https://test/api/admin/accounts", True), (
                "https://test/api/auth/me",
                False,
            )):
                probe = httpx.Request("GET", url)
                admin.cookies.set_cookie_header(probe)
                header = probe.headers.get("cookie", "")
                assert (auth.ADMIN_COOKIE_NAME in header) is sent, url
            assert (await admin.get("/api/auth/me")).status_code == 401

            await both.post("/api/auth/login", json=_creds(admin_email))
            await both.post(SESSION_URL, json=_creds(admin_email), headers=CSRF)
            out = await both.delete(SESSION_URL, headers=CSRF)
            assert out.status_code == 200
            assert (await both.get(SESSION_URL)).status_code == 401
            # Đăng xuất quản trị không xoá phiên chat trong cùng trình duyệt.
            me = await both.get("/api/auth/me")
            assert me.status_code == 200 and me.json()["email"] == admin_email

    asyncio.run(_go())


def test_token_cua_phien_khac_loai_bi_tu_choi(conn, retriever):
    """JWT chat và JWT quản trị dùng chung secret: claim `typ` chặn đổi tên cookie.

    Không có `typ`, token chat 7 ngày đặt vào `tlc_admin` là mở được cả đường quản trị.
    """
    app = _app(conn, retriever)
    admin_email = _email()
    _admin(conn, admin_email)

    async def _go():
        async with _client(app) as c:
            await c.post("/api/auth/login", json=_creds(admin_email))
            await c.post(SESSION_URL, json=_creds(admin_email), headers=CSRF)
            chat_token = c.cookies.get(auth.COOKIE_NAME)
            admin_token = c.cookies.get(auth.ADMIN_COOKIE_NAME)
            assert chat_token and admin_token and chat_token != admin_token

            # Token chat đội lốt cookie quản trị ⇒ 401, không mở được endpoint nào.
            c.cookies.set(auth.ADMIN_COOKIE_NAME, chat_token, path="/api/admin")
            assert (await c.get(SESSION_URL)).status_code == 401
            assert (await c.get("/api/admin/accounts")).status_code == 401

            # Trả lại token quản trị thật: 200, chứng minh chỉ claim `typ` chặn.
            c.cookies.set(auth.ADMIN_COOKIE_NAME, admin_token, path="/api/admin")
            assert (await c.get("/api/admin/accounts")).status_code == 200

        async with _client(app) as guest:
            # Chiều ngược: token quản trị trong cookie chat ⇒ là guest.
            guest.cookies.set(auth.COOKIE_NAME, admin_token, path="/")
            assert (await guest.get("/api/auth/me")).status_code == 401
            assert (await guest.get("/api/conversations")).status_code == 401

    asyncio.run(_go())


def test_bucket_dang_nhap_quan_tri_rieng(conn, retriever, monkeypatch):
    """10 lượt/phút/IP cho `/api/admin/session`; bucket chat không bị ảnh hưởng."""
    monkeypatch.setenv("BEHIND_CLOUDFLARE", "1")
    app = _app(conn, retriever)
    admin_email = _email()
    _admin(conn, admin_email)

    async def _go():
        async with _client(app) as c:
            ip = {"CF-Connecting-IP": "10.31.0.1"}
            for _ in range(auth.ADMIN_LOGIN_LIMIT):
                wrong = await c.post(
                    SESSION_URL,
                    json=_creds(admin_email, "sai-mat-khau"),
                    headers={**CSRF, **ip},
                )
                assert wrong.status_code == 401

            blocked = await c.post(
                SESSION_URL, json=_creds(admin_email), headers={**CSRF, **ip}
            )
            assert blocked.status_code == 429
            assert "quản trị" in blocked.json()["detail"]

            other_ip = await c.post(
                SESSION_URL,
                json=_creds(admin_email),
                headers={**CSRF, "CF-Connecting-IP": "10.31.0.2"},
            )
            assert other_ip.status_code == 200

            chat = await c.post("/api/auth/login", json=_creds(admin_email), headers=ip)
            assert chat.status_code == 200

    asyncio.run(_go())
