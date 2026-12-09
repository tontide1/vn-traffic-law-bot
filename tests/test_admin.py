"""Trang admin (ticket P4-10) ở biên HTTP, trên PG thật (marker `pg`).

Như test_auth: rollback cuối test, DB dev không giữ dữ liệu test.
"""

from __future__ import annotations

import asyncio
import re
import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

import httpx
import psycopg
import pytest
from httpx import ASGITransport
from psycopg.types.json import Jsonb

from test_api_sse import TEST_PRIMARY_MODEL, TEST_SECRET
from test_db_corpus import _connect
from traffic_law_chatbot.api import auth
from traffic_law_chatbot.api.app import create_app
from traffic_law_chatbot.db import app as db_app
from traffic_law_chatbot.db import migrate
from traffic_law_chatbot.retrieval.retriever import Retriever

pytestmark = pytest.mark.pg

PASSWORD = "mat-khau-1"
# Mọi lệnh ghi của trang admin phải kèm header này (vé p8/04).
CSRF = {"X-Requested-With": "XMLHttpRequest"}

# Hai endpoint phiên là ngoại lệ có chủ đích: `POST` là đường đăng nhập (401 khi sai mật
# khẩu) và `DELETE` idempotent để đăng xuất được cả khi phiên đã hết hạn (xem
# `test_dang_xuat_khi_khong_co_phien_van_200`).
OPEN_SESSION_ROUTES = {("POST", "/api/admin/session"), ("DELETE", "/api/admin/session")}


def admin_routes(app) -> list[tuple[str, str]]:
    """Mọi (method, path) dưới `/api/admin`, **sinh từ app** thay vì viết tay.

    Danh sách viết tay từng chỉ phủ 7/15 route, nên một endpoint quản trị mới đăng ký
    trên router không mang `require_admin` sẽ lọt mà test vẫn xanh. FastAPI 0.143 gói
    router con trong `_IncludedRouter` (không phẳng ở `app.routes`), nên phải đi vào
    `original_router`.
    """
    found: set[tuple[str, str]] = set()

    def walk(routes) -> None:
        for route in routes:
            inner = getattr(route, "original_router", None)
            if inner is not None:
                walk(inner.routes)
                continue
            path = getattr(route, "path", "")
            if not path.startswith("/api/admin"):
                continue
            found.update(
                (method, path)
                for method in getattr(route, "methods", ()) or ()
                if method not in {"HEAD", "OPTIONS"}
            )

    walk(app.routes)
    return sorted(found)


def concrete(path: str) -> str:
    """`/accounts/{account_id}` → `/accounts/1`: guard chạy trước tay xử lý nên id nào
    cũng được."""
    return re.sub(r"\{[^}]+\}", "1", path)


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


async def _admin_login(client: httpx.AsyncClient, email: str) -> None:
    """Đăng nhập phiên quản trị (vé p9/01); cookie chat không mở quyền quản trị."""
    r = await client.post("/api/admin/session", json=_creds(email), headers=CSRF)
    assert r.status_code == 200, r.text


def _admin(conn, email: str) -> None:
    db_app.upsert_admin(conn, email, auth.hash_password(PASSWORD))


def test_khong_phai_admin_bi_chan_o_moi_endpoint(conn, retriever):
    app = _app(conn, retriever)
    admin_email, user_email = _email(), _email()
    _admin(conn, admin_email)
    db_app.create_account(conn, user_email, auth.hash_password(PASSWORD))

    async def _go():
        async with _client(app) as guest, _client(app) as user, _client(app) as admin:
            # Hợp đồng: **mọi** route quản trị (trừ hai endpoint phiên) từ chối khách.
            guarded = [r for r in admin_routes(app) if r not in OPEN_SESSION_ROUTES]
            # Danh sách rỗng/chỉ vài route là test vô nghĩa.
            assert len(guarded) > 10, guarded
            for method, path in guarded:
                r = await guest.request(method, concrete(path))
                assert r.status_code == 401, (method, path, r.text)
            await user.post("/api/auth/login", json=_creds(user_email))
            # Cookie chat — của tài khoản thường lẫn của admin — không mở quyền
            # quản trị (vé p9/01 bỏ fallback `tlc_session`).
            for method, path in guarded:
                r = await user.request(method, concrete(path))
                assert r.status_code == 401, (method, path, r.text)
            await _admin_login(admin, admin_email)
            accounts = (await admin.get("/api/admin/accounts")).json()
            admin_id = next(a["id"] for a in accounts if a["email"] == admin_email)
            assert (await admin.get("/api/admin/accounts")).status_code == 200
            # Bị thu quyền giữa phiên: còn cookie quản trị nhưng không còn quyền ⇒ 403.
            db_app.set_admin(conn, admin_id, False)
            revoked = await admin.get("/api/admin/accounts")
            assert revoked.status_code == 403, revoked.text

    asyncio.run(_go())


def test_khoa_va_mat_khau_tam_co_hieu_luc_ngay(conn, retriever):
    app = _app(conn, retriever)
    admin_email, user_email = _email(), _email()
    _admin(conn, admin_email)

    async def _go():
        async with _client(app) as admin, _client(app) as user:
            await _admin_login(admin, admin_email)
            await user.post("/api/auth/register", json=_creds(user_email))
            accounts = (await admin.get("/api/admin/accounts")).json()
            ids = {a["email"]: a["id"] for a in accounts}
            admin_id, user_id = ids[admin_email], ids[user_email]
            lock_url = f"/api/admin/accounts/{user_id}/lock"

            self_lock = await admin.post(
                f"/api/admin/accounts/{admin_id}/lock",
                json={"locked": True},
                headers=CSRF,
            )
            assert self_lock.status_code == 400

            lock = await admin.post(lock_url, json={"locked": True}, headers=CSRF)
            assert lock.status_code == 200
            assert (await user.get("/api/auth/me")).status_code == 401
            locked_login = await user.post("/api/auth/login", json=_creds(user_email))
            assert locked_login.status_code == 403

            unlock = await admin.post(lock_url, json={"locked": False}, headers=CSRF)
            assert unlock.status_code == 200
            relogin = await user.post("/api/auth/login", json=_creds(user_email))
            assert relogin.status_code == 200

            temp = "tam-12345"
            reset_url = f"/api/admin/accounts/{user_id}/password"
            reset = await admin.post(reset_url, json={"password": temp}, headers=CSRF)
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
            await _admin_login(admin, admin_email)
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
            await _admin_login(admin, admin_email)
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


def test_cap_va_thu_quyen_admin(conn, retriever):
    """Cấp quyền ⇒ vào được `/api/admin`; thu ⇒ 403; không tự thu, không thu admin cuối.

    Đầu test hạ mọi admin có sẵn: test dùng connection autocommit (test_settings) để
    lại dữ liệu thật, đếm "admin cuối cùng" phải tất định.
    """
    conn.execute("UPDATE accounts SET is_admin = FALSE WHERE is_admin")
    app = _app(conn, retriever)
    admin_email, user_email = _email(), _email()
    _admin(conn, admin_email)

    async def _go():
        async with _client(app) as admin, _client(app) as user:
            await _admin_login(admin, admin_email)
            await user.post("/api/auth/register", json=_creds(user_email))
            accounts = (await admin.get("/api/admin/accounts")).json()
            ids = {a["email"]: a["id"] for a in accounts}
            admin_id, user_id = ids[admin_email], ids[user_email]
            my_flag = f"/api/admin/accounts/{admin_id}/admin"
            grant_url = f"/api/admin/accounts/{user_id}/admin"

            # Chưa có quyền: phiên quản trị bị từ chối (cookie chat không tính).
            denied = await user.post(
                "/api/admin/session", json=_creds(user_email), headers=CSRF
            )
            assert denied.status_code == 403
            assert (await user.get("/api/admin/accounts")).status_code == 401

            grant = await admin.post(grant_url, json={"is_admin": True}, headers=CSRF)
            assert grant.status_code == 200 and grant.json()["is_admin"] is True
            await _admin_login(user, user_email)
            assert (await user.get("/api/admin/accounts")).status_code == 200

            revoke = await admin.post(grant_url, json={"is_admin": False}, headers=CSRF)
            assert revoke.status_code == 200 and revoke.json()["is_admin"] is False
            # Còn cookie quản trị nhưng đã bị thu quyền ⇒ 403.
            assert (await user.get("/api/admin/accounts")).status_code == 403

            # Chỉ còn một admin và đó là chính mình: chặn vì "admin cuối cùng".
            last = await admin.post(my_flag, json={"is_admin": False}, headers=CSRF)
            assert last.status_code == 400, last.text
            assert "cuối cùng" in last.json()["detail"]

            # Có admin thứ hai: vẫn 400, nhưng vì lý do tự thu quyền.
            db_app.set_admin(conn, user_id, True)
            assert db_app.account_by_id(conn, user_id)["role"] == "admin"
            mine = await admin.post(my_flag, json={"is_admin": False}, headers=CSRF)
            assert mine.status_code == 400, mine.text
            assert "tự thu" in mine.json()["detail"]

    asyncio.run(_go())


def test_xoa_tai_khoan_mot_transaction(conn, retriever):
    """Xoá account: trace giữ + ẩn danh, hội thoại/tin nhắn mất, audit có dòng.

    `?purge_questions=true` xoá thêm câu hỏi thô trong trace của account đó.
    """
    app = _app(conn, retriever)
    admin_email = _email()
    _admin(conn, admin_email)
    user_email = _email()
    user_id = db_app.create_account(conn, user_email, auth.hash_password(PASSWORD))
    conversation = db_app.create_conversation(conn, user_id, "Phạt nguội")
    kept_trace = db_app.insert_trace(
        conn,
        status="answer",
        latency_ms=1,
        account_id=user_id,
        detail={"cau_hoi_tho": "Vượt đèn đỏ phạt bao nhiêu?", "chan_boi": 0},
    )
    db_app.add_turn(
        conn,
        conversation,
        "Vượt đèn đỏ phạt bao nhiêu?",
        "Phạt 4-6 triệu [1].",
        trace_id=kept_trace,
        payload={"events": []},
    )
    purge_id = db_app.create_account(conn, _email(), auth.hash_password(PASSWORD))
    purged_trace = db_app.insert_trace(
        conn,
        status="refusal",
        latency_ms=1,
        account_id=purge_id,
        detail={"cau_hoi_tho": "câu riêng tư", "chan_boi": 1},
    )

    async def _go():
        async with _client(app) as admin:
            await _admin_login(admin, admin_email)
            accounts = (await admin.get("/api/admin/accounts")).json()
            admin_id = next(a["id"] for a in accounts if a["email"] == admin_email)

            # Thiếu CSRF: 403 và chưa xoá gì.
            blocked = await admin.delete(f"/api/admin/accounts/{user_id}")
            assert blocked.status_code == 403
            assert db_app.account_by_id(conn, user_id) is not None

            self_delete = await admin.delete(
                f"/api/admin/accounts/{admin_id}", headers=CSRF
            )
            assert self_delete.status_code == 400

            gone = await admin.delete(f"/api/admin/accounts/{user_id}", headers=CSRF)
            assert gone.status_code == 200, gone.text
            assert gone.json()["conversations_deleted"] == 1
            assert gone.json()["traces_anonymised"] == 1

            purged = await admin.delete(
                f"/api/admin/accounts/{purge_id}",
                params={"purge_questions": "true"},
                headers=CSRF,
            )
            assert purged.status_code == 200, purged.text

    asyncio.run(_go())

    kept = db_app.trace_by_id(conn, kept_trace)
    assert kept is not None and kept["account_id"] is None
    # Không purge: trace giữ nguyên câu hỏi thô.
    assert kept["detail"]["cau_hoi_tho"] == "Vượt đèn đỏ phạt bao nhiêu?"
    assert db_app.account_by_id(conn, user_id) is None
    left = conn.execute(
        "SELECT (SELECT COUNT(*) FROM conversations WHERE account_id = %s),"
        " (SELECT COUNT(*) FROM messages WHERE conversation_id = %s)",
        (user_id, conversation),
    ).fetchone()
    assert left == (0, 0)

    purged = db_app.trace_by_id(conn, purged_trace)
    assert purged is not None and purged["account_id"] is None
    assert "cau_hoi_tho" not in purged["detail"] and purged["detail"]["chan_boi"] == 1

    audited = conn.execute(
        "SELECT target_id FROM admin_audit WHERE action = 'delete_account'"
        " AND target_id IN (%s, %s)",
        (user_id, purge_id),
    ).fetchall()
    assert {row[0] for row in audited} == {user_id, purge_id}


def test_usage_30_ngay_theo_tai_khoan(conn, retriever):
    """Usage theo account: số lượt + tổng chi phí trong 30 ngày, trạng thái và lần
    hoạt động cuối; account không có trace ⇒ 0/0."""
    app = _app(conn, retriever)
    admin_email = _email()
    _admin(conn, admin_email)
    used_id = db_app.create_account(conn, _email(), auth.hash_password(PASSWORD))
    blank_id = db_app.create_account(conn, _email(), auth.hash_password(PASSWORD))
    db_app.insert_trace(
        conn, status="answer", latency_ms=1, account_id=used_id, cost_usd=0.25
    )
    db_app.insert_trace(
        conn, status="refusal", latency_ms=1, account_id=used_id, cost_usd=0.5
    )
    stale = db_app.insert_trace(
        conn, status="error", latency_ms=1, account_id=used_id, cost_usd=9.0
    )
    conn.execute(
        "UPDATE traces SET created_at = now() - interval '31 days' WHERE id = %s",
        (stale,),
    )

    async def _go():
        async with _client(app) as admin:
            await _admin_login(admin, admin_email)
            rows = (await admin.get("/api/admin/usage")).json()
            by_id = {r["account_id"]: r for r in rows}

            used = by_id[used_id]
            assert used["turns"] == 2  # trace 31 ngày trước nằm ngoài cửa sổ
            assert isinstance(used["cost_usd"], float)
            assert used["cost_usd"] == 0.75
            assert used["last_status"] == "refusal"
            assert used["last_active_at"] is not None

            blank = by_id[blank_id]
            assert (blank["turns"], blank["cost_usd"]) == (0, 0.0)
            assert blank["last_active_at"] is None and blank["last_status"] is None

    asyncio.run(_go())


def test_moi_lenh_ghi_cua_admin_doi_header_csrf(conn, retriever):
    """Khoá / mật khẩu tạm / cấp quyền / xoá: thiếu `X-Requested-With` ⇒ 403."""
    app = _app(conn, retriever)
    admin_email, user_email = _email(), _email()
    _admin(conn, admin_email)
    user_id = db_app.create_account(conn, user_email, auth.hash_password(PASSWORD))

    async def _go():
        async with _client(app) as admin:
            await _admin_login(admin, admin_email)
            base = f"/api/admin/accounts/{user_id}"

            blocked = await admin.post(f"{base}/lock", json={"locked": True})
            assert blocked.status_code == 403
            assert db_app.account_by_id(conn, user_id)["locked"] is False

            writes = [
                ("POST", f"{base}/lock", {"locked": True}),
                ("POST", f"{base}/password", {"password": "moi-12345"}),
                ("POST", f"{base}/admin", {"is_admin": True}),
                ("DELETE", base, None),
            ]
            for method, url, body in writes:
                r = await admin.request(method, url, json=body)
                assert r.status_code == 403, url
                ok = await admin.request(method, url, json=body, headers=CSRF)
                assert ok.status_code == 200, f"{url}: {ok.text}"

    asyncio.run(_go())
    assert db_app.account_by_id(conn, user_id) is None


def test_admin_chi_doc_bi_chan_403_o_5_endpoint_ghi(conn, retriever):
    """Admin vai `admin`: 403 ở đúng 5 endpoint ghi; mọi endpoint GET đều 200."""
    app = _app(conn, retriever)
    super_email, reader_email, user_email = _email(), _email(), _email()
    _admin(conn, super_email)
    reader_id = db_app.create_account(
        conn, reader_email, auth.hash_password(PASSWORD)
    )
    db_app.set_admin(conn, reader_id, True, role="admin")
    user_id = db_app.create_account(
        conn, user_email, auth.hash_password(PASSWORD)
    )

    async def _go():
        async with _client(app) as reader, _client(app) as super_cli:
            await _admin_login(reader, reader_email)
            # Phiên của admin chỉ đọc trả đúng role='admin'
            sess = (await reader.get("/api/admin/session")).json()
            assert (sess["email"], sess["is_admin"], sess["role"]) == (
                reader_email,
                True,
                "admin",
            )
            assert "display_name" in sess and "created_at" in sess
            # Phiên của super_admin trả đúng role='super_admin'
            await _admin_login(super_cli, super_email)
            super_sess = (await super_cli.get("/api/admin/session")).json()
            assert (
                super_sess["email"],
                super_sess["is_admin"],
                super_sess["role"],
            ) == (
                super_email,
                True,
                "super_admin",
            )
            accounts = (await reader.get("/api/admin/accounts")).json()
            reader_acc = next(a for a in accounts if a["email"] == reader_email)
            assert reader_acc["role"] == "admin" and reader_acc["is_admin"] is True

            base = f"/api/admin/accounts/{user_id}"
            writes = [
                ("POST", f"{base}/admin", {"role": "super_admin"}),
                ("DELETE", base, None),
                ("POST", f"{base}/lock", {"locked": True}),
                ("POST", f"{base}/password", {"password": "temp-password-123"}),
                (
                    "PUT",
                    "/api/admin/settings/openrouter-key",
                    {"key": "sk-or-v1-" + "0" * 26},
                ),
            ]
            for method, url, body in writes:
                r = await reader.request(method, url, json=body, headers=CSRF)
                msg = f"Reader phải nhận 403 ở {method} {url}, nhận: {r.status_code}"
                assert r.status_code == 403, msg
                assert "super_admin" in r.json()["detail"]

            # Mọi endpoint đọc vẫn 200 với admin chỉ đọc
            assert (await reader.get("/api/admin/accounts")).status_code == 200
            assert (await reader.get("/api/admin/usage")).status_code == 200
            assert (await reader.get("/api/admin/traces")).status_code == 200
            assert (await reader.get("/api/admin/feedback")).status_code == 200
            assert (await reader.get("/api/admin/cost/daily")).status_code == 200
            assert (
                await reader.get("/api/admin/settings/openrouter-key")
            ).status_code == 200

            # Đối chứng: super_admin thực hiện ghi thành công
            await _admin_login(super_cli, super_email)
            lock = await super_cli.post(
                f"{base}/lock", json={"locked": True}, headers=CSRF
            )
            assert lock.status_code == 200
            assert db_app.account_by_id(conn, user_id)["locked"] is True

    asyncio.run(_go())


def test_tu_bao_ve_super_admin_va_chuyen_doi_vai_tro(conn, retriever):
    """Không tự hạ vai; không hạ/khoá/xoá super_admin cuối cùng; đổi vai trò."""
    conn.execute("UPDATE accounts SET is_admin = FALSE WHERE is_admin")
    app = _app(conn, retriever)
    super1_email, super2_email, user_email = _email(), _email(), _email()
    _admin(conn, super1_email)
    s1_id = db_app.account_by_email(conn, super1_email)["id"]
    s2_id = db_app.create_account(
        conn, super2_email, auth.hash_password(PASSWORD)
    )
    db_app.set_admin(conn, s2_id, True, role="super_admin")
    user_id = db_app.create_account(
        conn, user_email, auth.hash_password(PASSWORD)
    )

    async def _go():
        async with _client(app) as cli:
            await _admin_login(cli, super1_email)

            # 1. Khi còn 2 super_admin:
            # - Tự hạ vai chính mình ⇒ 400 (lý do tự hạ vai)
            self_demote = await cli.post(
                f"/api/admin/accounts/{s1_id}/admin",
                json={"role": "admin"},
                headers=CSRF,
            )
            assert self_demote.status_code == 400
            det = self_demote.json()["detail"]
            assert "tự hạ vai" in det or "tự thu" in det

            # - Tự khoá / tự xoá chính mình ⇒ 400 (lý do tài khoản đang đăng nhập)
            self_lock = await cli.post(
                f"/api/admin/accounts/{s1_id}/lock",
                json={"locked": True},
                headers=CSRF,
            )
            assert self_lock.status_code == 400
            assert "đang đăng nhập" in self_lock.json()["detail"]

            self_del = await cli.delete(
                f"/api/admin/accounts/{s1_id}", headers=CSRF
            )
            assert self_del.status_code == 400
            assert "đang đăng nhập" in self_del.json()["detail"]

            # 2. Đổi vai tài khoản khác: super_admin → admin
            demote_s2 = await cli.post(
                f"/api/admin/accounts/{s2_id}/admin",
                json={"role": "admin"},
                headers=CSRF,
            )
            assert demote_s2.status_code == 200
            assert demote_s2.json()["role"] == "admin"
            assert db_app.account_by_id(conn, s2_id)["role"] == "admin"

            # 3. Giờ chỉ còn s1 là super_admin duy nhất:
            # Thu quyền/hạ vai super_admin cuối cùng ⇒ 400
            last_demote = await cli.post(
                f"/api/admin/accounts/{s1_id}/admin",
                json={"role": "admin"},
                headers=CSRF,
            )
            assert last_demote.status_code == 400
            assert "cuối cùng" in last_demote.json()["detail"]

            # Khoá super_admin cuối cùng ⇒ 400 (bắt bởi guard cuối cùng)
            last_lock = await cli.post(
                f"/api/admin/accounts/{s1_id}/lock",
                json={"locked": True},
                headers=CSRF,
            )
            assert last_lock.status_code == 400
            assert "cuối cùng" in last_lock.json()["detail"]

            # Xoá super_admin cuối cùng ⇒ 400 (bắt bởi guard cuối cùng)
            last_del = await cli.delete(
                f"/api/admin/accounts/{s1_id}", headers=CSRF
            )
            assert last_del.status_code == 400
            assert "cuối cùng" in last_del.json()["detail"]

            # 4. Nâng user lên admin rồi nâng lên super_admin
            grant_admin = await cli.post(
                f"/api/admin/accounts/{user_id}/admin",
                json={"role": "admin"},
                headers=CSRF,
            )
            assert grant_admin.status_code == 200
            assert grant_admin.json()["role"] == "admin"

            promote_super = await cli.post(
                f"/api/admin/accounts/{user_id}/admin",
                json={"role": "super_admin"},
                headers=CSRF,
            )
            assert promote_super.status_code == 200
            assert promote_super.json()["role"] == "super_admin"

    asyncio.run(_go())


def test_stats_daily_gop_theo_ngay_cho_bieu_do(conn, retriever):
    """Số liệu biểu đồ: seed lùi 300 ngày rồi khẳng định số tuyệt đối của dòng ngày đó.

    Ngày lùi xa nằm ngoài mọi dữ liệu thật, nên dòng đó chỉ chứa dữ liệu test ⇒ kiểm
    được cả percentile và token, thứ không thể khẳng định bằng "lớn hơn 0" trên dòng
    hôm nay.
    """
    app = _app(conn, retriever)
    admin_email = _email()
    _admin(conn, admin_email)

    with conn.cursor() as cur:
        cur.execute(
            "SELECT ((now() - interval '300 days')"
            " AT TIME ZONE 'Asia/Ho_Chi_Minh')::date"
        )
        day = cur.fetchone()[0].isoformat()
        # Một lượt đủ dữ liệu: analyzer + một lần sinh có token cache/reasoning.
        cur.execute(
            "INSERT INTO traces (created_at, status, latency_ms, cost_usd, detail)"
            " VALUES (now() - interval '300 days', 'answer', 1000, 0.5, %s)"
            " RETURNING id",
            (
                Jsonb(
                    {
                        "analyzer": {
                            "usage": {"prompt_tokens": 100, "completion_tokens": 10}
                        },
                        "generations": [
                            {
                                "usage": {
                                    "prompt_tokens": 900,
                                    "completion_tokens": 90,
                                    "prompt_tokens_details": {"cached_tokens": 400},
                                    "completion_tokens_details": {
                                        "reasoning_tokens": 50
                                    },
                                }
                            }
                        ],
                        "chi_phi": {"cost_unknown": False},
                    }
                ),
            ),
        )
        answered_with_account = cur.fetchone()[0]
        # Ba lượt còn lại: guest, một refusal báo chi phí không xác định, một error
        # `latency_ms = 0` để chứng minh percentile bỏ nó.
        cur.execute(
            "INSERT INTO traces (created_at, status, latency_ms, cost_usd, detail)"
            " VALUES (now() - interval '300 days', 'answer', 3000, 0.25, '{}'),"
            " (now() - interval '300 days', 'refusal', 500, 0.125, %s),"
            " (now() - interval '300 days', 'error', 0, 0, '{}')",
            (Jsonb({"chi_phi": {"cost_unknown": True}}),),
        )
        cur.execute(
            "UPDATE traces SET account_id = (SELECT id FROM accounts WHERE email = %s)"
            " WHERE id = %s",
            (admin_email, answered_with_account),
        )
    db_app.add_feedback(conn, answered_with_account, 1)

    async def _go():
        async with _client(app) as admin:
            # Chưa đăng nhập: quyền chạy trước mọi thứ khác.
            assert (await admin.get("/api/admin/stats/daily")).status_code == 401
            await _admin_login(admin, admin_email)
            r = await admin.get("/api/admin/stats/daily", params={"days": 365})
            assert r.status_code == 200, r.text
            body = r.json()
            days, totals = body["days"], body["totals"]

            assert len(days) == 365
            assert [d["day"] for d in days] == sorted(d["day"] for d in days)
            assert days[-1]["day"] == datetime.now(
                ZoneInfo("Asia/Ho_Chi_Minh")
            ).date().isoformat()
            # Ngày không có lượt vẫn có dòng 0 (biểu đồ không nối tắt lỗ hổng).
            assert any(d["turns"] == 0 for d in days)

            [row] = [d for d in days if d["day"] == day]
            assert row["turns"] == 4
            assert row["cost_usd"] == pytest.approx(0.875)
            assert row["guests"] == 3 and row["accounts"] == 1
            assert row["by_status"] == {
                "answer": 2,
                "answer_warning": 0,
                "refusal": 1,
                "xa_giao": 0,
                "error": 1,
                "budget": 0,
            }
            # Token = analyzer + generations; `error` không có detail nên không góp.
            assert row["tokens"] == {
                "prompt": 1000,
                "completion": 100,
                "cached": 400,
                "reasoning": 50,
            }
            # p50/p95 bỏ lượt `latency_ms = 0`; 0.95 của [500, 1000, 3000] = 2800.
            assert row["latency_p50_ms"] == 1000
            assert row["latency_p95_ms"] == 2800
            assert row["cost_unknown"] == 1
            # Feedback tính theo ngày NGƯỜI DÙNG BẤM ĐÁNH GIÁ (`feedback.created_at`),
            # không theo ngày của trace: đánh giá hôm nay về lượt cũ là tín hiệu hôm nay
            # (và vì vậy mới đọc được ngay khi người dùng bấm).
            assert row["feedback_up"] == 0 and row["feedback_down"] == 0
            assert days[-1]["feedback_up"] == 1

            # Tổng kỳ là tổng thật của các ngày, không phải trung bình của từng ngày.
            assert totals["turns"] == sum(d["turns"] for d in days)
            assert totals["cost_usd"] == pytest.approx(
                sum(d["cost_usd"] for d in days)
            )
            assert totals["by_status"] == {
                s: sum(d["by_status"][s] for d in days)
                for s in totals["by_status"]
            }
            assert totals["feedback_up"] == 1

            for bad in (0, 366):
                bad_res = await admin.get(
                    "/api/admin/stats/daily", params={"days": bad}
                )
                assert bad_res.status_code == 422, bad

    asyncio.run(_go())


def test_migration_006_backfill_role_va_default_user():
    """Kiểm migration 006 bằng migrate() thật: cột role, CHECK và backfill."""
    conn = _connect()
    admin_test_email = _email()
    user_test_email = _email()
    try:
        with conn.cursor() as cur:
            # 1. Giả lập trạng thái trước migration 006:
            cur.execute(
                "DELETE FROM schema_migrations WHERE version = '006_admin_roles'"
            )
            # Giả định chạy tuần tự; đột biến schema DB chung sẽ phá nhau nếu
            # bật pytest-xdist.
            cur.execute("ALTER TABLE accounts DROP COLUMN IF EXISTS role")
            cur.execute(
                "INSERT INTO accounts (email, password_hash, is_admin)"
                " VALUES (%s, %s, TRUE)",
                (admin_test_email, "hash1"),
            )
            cur.execute(
                "INSERT INTO accounts (email, password_hash, is_admin)"
                " VALUES (%s, %s, FALSE)",
                (user_test_email, "hash2"),
            )
        conn.commit()

        # 2. Gọi migrate() thật trên DB test
        applied = migrate(conn)
        assert "006_admin_roles" in applied

        # 3. Assert backfill: is_admin = True thành super_admin, thường thành user
        a1 = db_app.account_by_email(conn, admin_test_email)
        a2 = db_app.account_by_email(conn, user_test_email)
        assert a1["is_admin"] is True and a1["role"] == "super_admin"
        assert a2["is_admin"] is False and a2["role"] == "user"

        # 4. Assert CHECK constraint chỉ nhận ('user', 'admin', 'super_admin')
        with pytest.raises(psycopg.errors.CheckViolation):
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE accounts SET role = 'hacker' WHERE email = %s",
                    (user_test_email,),
                )
    finally:
        conn.rollback()
        with conn.cursor() as cur:
            cur.execute(
                "DELETE FROM accounts WHERE email IN (%s, %s)",
                (admin_test_email, user_test_email),
            )
        conn.commit()
        migrate(conn)
        conn.close()

