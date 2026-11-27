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
from traffic_law_chatbot.api import auth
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
        assert me["email"] == email
        assert me["is_admin"] is False and me["role"] == "user"
        # Hồ sơ: chưa đặt tên hiển thị thì NULL, có ngày tạo.
        assert me["display_name"] is None and me["created_at"]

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


def test_ho_so_doi_ten_hien_thi(conn, retriever):
    email = _email()

    async def scenario(c: httpx.AsyncClient):
        anon = await c.patch("/api/auth/me", json={"display_name": "Tài"})
        assert anon.status_code == 401

        reg = await c.post("/api/auth/register", json=_creds(email))
        assert reg.status_code == 201

        up = await c.patch("/api/auth/me", json={"display_name": "  Tài  "})
        assert up.status_code == 200
        assert up.json()["display_name"] == "Tài"  # cắt khoảng trắng hai đầu
        assert (await c.get("/api/auth/me")).json()["display_name"] == "Tài"

        # Chuỗi rỗng/toàn khoảng trắng = xoá tên, UI rơi về email.
        blank = await c.patch("/api/auth/me", json={"display_name": "   "})
        assert blank.status_code == 200 and blank.json()["display_name"] is None

        too_long = await c.patch("/api/auth/me", json={"display_name": "x" * 41})
        assert too_long.status_code == 422
        # Email là định danh đăng nhập: không nằm trong hợp đồng của hồ sơ.
        still_res = await c.patch("/api/auth/me", json={"email": "khac@example.vn"})
        assert still_res.json()["email"] == email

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
            body = r.json()
            assert body["email"] == email
            assert body["is_admin"] is True and body["role"] == "super_admin"
            assert body["display_name"] is None and body["created_at"]

        _run(conn, retriever, scenario)
    finally:
        conn.rollback()
        with conn.cursor() as cur:
            cur.execute("DELETE FROM accounts WHERE email = %s", (email,))
        conn.commit()


def test_gioi_han_dang_ky_theo_ip(conn, retriever, monkeypatch):
    """ADR-0008 addendum mục 3: 20 tài khoản/giờ/IP; lượt 21 bị 429, IP khác vẫn 201."""
    monkeypatch.setenv("BEHIND_CLOUDFLARE", "1")

    async def scenario(c: httpx.AsyncClient):
        ip = {"CF-Connecting-IP": "10.20.0.1"}
        for _ in range(20):
            r = await c.post("/api/auth/register", json=_creds(_email()), headers=ip)
            assert r.status_code == 201

        blocked = await c.post("/api/auth/register", json=_creds(_email()), headers=ip)
        assert blocked.status_code == 429
        assert "đăng ký" in blocked.json()["detail"]

        other_ip = await c.post(
            "/api/auth/register",
            json=_creds(_email()),
            headers={"CF-Connecting-IP": "10.20.0.2"},
        )
        assert other_ip.status_code == 201

    _run(conn, retriever, scenario)


def test_gioi_han_dang_ky_theo_x_real_ip_khi_behind_proxy(conn, retriever, monkeypatch):
    """Sau nginx một origin (vé p8/05): bucket tính theo `X-Real-IP` nginx ghi, không
    theo IP container nginx — nếu không cả phòng chung một bucket và một người dò
    mật khẩu khoá đăng nhập của mọi người.
    """
    monkeypatch.delenv("BEHIND_CLOUDFLARE", raising=False)
    monkeypatch.setenv("BEHIND_PROXY", "1")
    monkeypatch.setenv("REGISTER_HOURLY_LIMIT", "2")

    async def scenario(c: httpx.AsyncClient):
        ip = {"X-Real-IP": "10.50.0.1"}
        for _ in range(2):
            r = await c.post("/api/auth/register", json=_creds(_email()), headers=ip)
            assert r.status_code == 201

        blocked = await c.post(
            "/api/auth/register", json=_creds(_email()), headers=ip
        )
        assert blocked.status_code == 429

        # Người ở IP khác không bị bucket của IP trên chặn.
        other = await c.post(
            "/api/auth/register",
            json=_creds(_email()),
            headers={"X-Real-IP": "10.50.0.2"},
        )
        assert other.status_code == 201

    _run(conn, retriever, scenario)


def test_override_han_muc_dang_ky_tu_env(conn, retriever, monkeypatch):
    """`REGISTER_HOURLY_LIMIT` chặn đúng ở lượt thứ 3, không phải ở ngưỡng mặc định."""
    monkeypatch.setenv("BEHIND_CLOUDFLARE", "1")
    monkeypatch.setenv("REGISTER_HOURLY_LIMIT", "2")

    async def scenario(c: httpx.AsyncClient):
        ip = {"CF-Connecting-IP": "10.40.0.1"}
        for _ in range(2):
            r = await c.post("/api/auth/register", json=_creds(_email()), headers=ip)
            assert r.status_code == 201

        blocked = await c.post("/api/auth/register", json=_creds(_email()), headers=ip)
        assert blocked.status_code == 429

    _run(conn, retriever, scenario)


@pytest.mark.parametrize("raw", [None, "abc", "0", "-1", "", "2.5", " "])
def test_han_muc_dang_ky_ve_mac_dinh_khi_env_thieu_hoac_hong(monkeypatch, raw):
    """Thiếu biến, giá trị hỏng hoặc <= 0 đều rơi về 20 — đặt 0 không khoá đăng ký."""
    if raw is None:
        monkeypatch.delenv("REGISTER_HOURLY_LIMIT", raising=False)
    else:
        monkeypatch.setenv("REGISTER_HOURLY_LIMIT", raw)
    assert auth.REGISTER_LIMIT == 20
    assert auth.register_limit() == 20

def test_gioi_han_dang_nhap_theo_ip_khong_khoa_vinh_vien(conn, retriever, monkeypatch):
    """ADR-0008: 10 lượt/phút/IP; hết cửa sổ thì mật khẩu đúng vào lại được."""
    monkeypatch.setenv("BEHIND_CLOUDFLARE", "1")
    email = _email()
    now = [1_000.0]
    monkeypatch.setattr(auth, "_clock", lambda: now[0])
    auth.reset_rate_limits()  # dựng bộ đếm bằng đồng hồ giả ở trên

    async def scenario(c: httpx.AsyncClient):
        ip = {"CF-Connecting-IP": "10.30.0.1"}
        await c.post("/api/auth/register", json=_creds(email), headers=ip)
        await c.post("/api/auth/logout")

        for _ in range(auth.LOGIN_LIMIT):
            wrong = await c.post(
                "/api/auth/login",
                json={"email": email, "password": "sai-mat-khau"},
                headers=ip,
            )
            assert wrong.status_code == 401

        # Trong cửa sổ: chặn cả lượt mật khẩu đúng (chặn theo IP, không theo tài khoản).
        blocked = await c.post("/api/auth/login", json=_creds(email), headers=ip)
        assert blocked.status_code == 429
        assert "đăng nhập" in blocked.json()["detail"]

        other_ip = await c.post(
            "/api/auth/login",
            json=_creds(email),
            headers={"CF-Connecting-IP": "10.30.0.2"},
        )
        assert other_ip.status_code == 200

        now[0] += auth.LOGIN_WINDOW_SECONDS + 1
        again = await c.post("/api/auth/login", json=_creds(email), headers=ip)
        assert again.status_code == 200

    _run(conn, retriever, scenario)


def test_tim_kiem_hoi_thoai_theo_tieu_de_va_noi_dung_khong_dau(conn, retriever):
    """`GET /api/conversations?q=`: khớp tiêu đề + nội dung tin nhắn, bỏ dấu, chỉ trong
    tài khoản của người hỏi (trả kèm `match` để UI dựng snippet và cuộn tới lượt)."""
    email = _email()

    async def scenario(c: httpx.AsyncClient):
        await c.post("/api/auth/register", json=_creds(email))
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM accounts WHERE email = %s", (email,))
            account_id = cur.fetchone()[0]
            cur.execute(
                "INSERT INTO conversations (account_id, title) VALUES (%s, %s)"
                " RETURNING id",
                (account_id, "Phạt nồng độ cồn"),
            )
            conv_question = cur.fetchone()[0]
            cur.execute(
                "INSERT INTO messages (conversation_id, role, content)"
                " VALUES (%s, 'user', %s)",
                (conv_question, "Không đội mũ bảo hiểm bị phạt bao nhiêu tiền?"),
            )
            cur.execute(
                "INSERT INTO messages (conversation_id, role, content)"
                " VALUES (%s, 'assistant', %s)",
                (conv_question, "Người đi mô tô không đội mũ bảo hiểm bị phạt tiền."),
            )
            cur.execute(
                "INSERT INTO conversations (account_id, title) VALUES (%s, %s)"
                " RETURNING id",
                (account_id, "Đăng ký xe lần đầu"),
            )
            conv_title = cur.fetchone()[0]
            # Tài khoản khác có hội thoại trùng từ khoá: không được lộ sang người hỏi.
            cur.execute(
                "INSERT INTO accounts (email, password_hash) VALUES (%s, %s)"
                " RETURNING id",
                (_email(), "khong-dung-de-dang-nhap"),
            )
            other_id = cur.fetchone()[0]
            cur.execute(
                "INSERT INTO conversations (account_id, title) VALUES (%s, %s)",
                (other_id, "Không đội mũ bảo hiểm của người khác"),
            )

        by_content = (
            await c.get("/api/conversations", params={"q": "khong doi mu bao hiem"})
        ).json()
        assert [row["id"] for row in by_content] == [conv_question]
        match = by_content[0]["match"]
        assert match["field"] == "question"
        assert match["trace_id"] is None
        assert "Không đội mũ bảo hiểm" in match["content"]

        by_title = (
            await c.get("/api/conversations", params={"q": "dang ky xe"})
        ).json()
        assert [row["id"] for row in by_title] == [conv_title]
        assert by_title[0]["match"] == {
            "field": "title",
            "content": "Đăng ký xe lần đầu",
            "trace_id": None,
        }

        everything = (await c.get("/api/conversations")).json()
        assert {row["id"] for row in everything} == {conv_question, conv_title}
        assert all(row["match"] is None for row in everything)

    _run(conn, retriever, scenario)
