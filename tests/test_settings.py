"""Seam cấu hình + khoá OpenRouter trong PG (vé p8/03), ở biên HTTP và biên resolver.

Hợp đồng đã chốt: DB thắng env; khoá đi qua tham số (không mutate `os.environ`);
`JevGate` dựng lại khi `version` đổi; GET chỉ trả bản che; PUT đòi CSRF, thiếu
`SETTINGS_KEY` thì 503; khoá không lọt vào trace/response; đường **đọc** khoá không mở
transaction trên connection dùng chung với event loop.

Như test_admin: PG thật (marker `pg`), rollback cuối test để DB dev không giữ dữ liệu.
"""

from __future__ import annotations

import asyncio
import logging
import threading
import uuid

import httpx
import pytest
from psycopg.pq import TransactionStatus
from cryptography.fernet import Fernet
from httpx import ASGITransport
from llm_fake import llm_json

from test_api_sse import TEST_PRIMARY_MODEL, TEST_SECRET, _parse_sse
from test_db_corpus import _connect
from traffic_law_chatbot.answer import jev, llm, turn
from traffic_law_chatbot.answer.turn import TurnResult
from traffic_law_chatbot.api import app as api_app
from traffic_law_chatbot.api import auth, settings
from traffic_law_chatbot.api.app import create_app
from traffic_law_chatbot.db import app as db_app
from traffic_law_chatbot.db import migrate
from traffic_law_chatbot.retrieval.retriever import Retriever

pytestmark = pytest.mark.pg

PASSWORD = "mat-khau-1"
DB_KEY = "sk-or-v1-" + "b" * 30 + "-dbdb"
ENV_KEY = "sk-or-v1-" + "a" * 30 + "-enva"
NEW_KEY = "sk-or-v1-" + "c" * 30 + "-moim"
QUESTION = "Vượt đèn đỏ xe máy phạt bao nhiêu?"


@pytest.fixture(scope="module")
def retriever() -> Retriever:
    return Retriever.build(sources={})


@pytest.fixture
def conn():
    conn = _connect()
    migrate(conn)
    # migrate đã commit: mở sẵn transaction ngoài để `conn.transaction()` là savepoint.
    conn.execute("SELECT 1")
    settings.bind(conn)
    try:
        yield conn
    finally:
        settings.bind(None)
        conn.rollback()
        conn.close()


@pytest.fixture
def conn_autocommit():
    """Connection như app thật (`autocommit=True`): mỗi câu lệnh là một transaction.

    Khác fixture `conn` ở trên (mở transaction ngoài để rollback cuối test): ở đây dữ
    liệu **commit thật**, nên test phải tự xoá dòng mình tạo.
    """
    conn = _connect()
    conn.autocommit = True
    migrate(conn)
    settings.bind(conn)
    try:
        yield conn
    finally:
        settings.bind(None)
        conn.close()


@pytest.fixture(autouse=True)
def _khong_env(monkeypatch):
    """Mặc định không có khoá OpenRouter trong env để test tự quyết định nguồn khoá."""
    monkeypatch.delenv(settings.ENV_KEY, raising=False)
    monkeypatch.delenv("RETRIEVAL_PROFILE", raising=False)


@pytest.fixture(autouse=True)
def _khoa_chu_sinh_tai_cho(monkeypatch):
    """Sinh `SETTINGS_KEY` cho mỗi test: tệp này không phụ thuộc `.env` của shell.

    Test nào cần nhánh "thiếu khoá chủ" thì tự `monkeypatch.delenv`.
    """
    monkeypatch.setenv(settings.SETTINGS_KEY_ENV, Fernet.generate_key().decode())


def _email() -> str:
    return f"t-{uuid.uuid4().hex[:10]}@example.vn"


def _app(conn, retriever):
    return create_app(
        retriever=retriever,
        db_conn=conn,
        guest_ip_secret=TEST_SECRET,
        llm_model=TEST_PRIMARY_MODEL,
        jwt_secret=b"k" * 32,
    )


def _client(app) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=ASGITransport(app=app), base_url="https://test")


def _admin(conn, email: str) -> int:
    db_app.upsert_admin(conn, email, auth.hash_password(PASSWORD))
    with conn.cursor() as cur:
        cur.execute("SELECT id FROM accounts WHERE email = %s", (email,))
        return cur.fetchone()[0]


async def _login(client, email: str) -> None:
    """Đăng nhập phiên quản trị (vé p9/01): cookie chat không mở `/api/admin`."""
    r = await client.post(
        "/api/admin/session",
        json={"email": email, "password": PASSWORD},
        headers={"X-Requested-With": "XMLHttpRequest"},
    )
    assert r.status_code == 200, r.text


async def _chat(client, question: str = QUESTION) -> str:
    """Gửi một câu hỏi; trả nguyên văn phản hồi SSE."""
    r = await client.post("/api/chat", json={"question": question})
    assert r.status_code == 200
    return r.text


def _headers() -> dict[str, str]:
    return {"X-Requested-With": "XMLHttpRequest"}


def _audit_rows(conn) -> list[tuple]:
    with conn.cursor() as cur:
        cur.execute(
            "SELECT key, actor_id, action, version FROM settings_audit"
            " WHERE key = %s ORDER BY id",
            (settings.SECRET,),
        )
        return cur.fetchall()


def _ghi_khoa(conn, key: str) -> None:
    """Ghi khoá thẳng vào PG bằng seam, không qua HTTP.

    Truyền `conn` để bản ghi nằm trong transaction/savepoint của test (rollback dọn
    sạch); để trống thì seam mở connection riêng và dòng ở lại DB.
    """
    settings.set_openrouter_key(key, actor_id=None, conn=conn)


def test_db_thang_env_va_xoa_db_thi_quay_lai_env(conn, monkeypatch):
    """DB thắng env ở **cả** hai chỗ đọc khoá: resolver và header `Authorization`."""
    monkeypatch.setenv(settings.ENV_KEY, ENV_KEY)
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.headers["authorization"])
        return httpx.Response(200, json=llm_json("ok", model="m"))

    real_client = httpx.AsyncClient
    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kw: real_client(transport=httpx.MockTransport(handler), **kw),
    )
    payload = {"model": "m", "messages": [{"role": "user", "content": "x"}]}

    assert settings.resolve_openrouter_key() == ENV_KEY
    asyncio.run(llm.chat_completion(**payload))

    _ghi_khoa(conn, DB_KEY)
    assert settings.resolve_openrouter_key() == DB_KEY
    asyncio.run(llm.chat_completion(**payload))

    with conn.cursor() as cur:
        cur.execute("DELETE FROM app_settings WHERE key = %s", (settings.SECRET,))
    assert settings.resolve_openrouter_key() == ENV_KEY

    assert seen == [f"Bearer {ENV_KEY}", f"Bearer {DB_KEY}"]


def test_env_trong_khoa_trong_db_giu_bien_the_jev(conn, monkeypatch):
    """Không có khoá ở env mà có trong DB ⇒ biến thể mặc định vẫn là `jev` (`rjs3a`).

    Trước seam này `default_config()` rơi về `none_rerank` vì chỉ nhìn env.
    """
    assert turn.default_config().name == "b2s1s3a"

    _ghi_khoa(conn, DB_KEY)

    assert jev.co_khoa() is True
    assert turn.default_config().name == "rjs3a"


def test_admin_get_chi_tra_ban_che_va_put_ghi_audit(
    conn_autocommit, retriever, monkeypatch
):
    """GET chỉ bản che; PUT thiếu CSRF ⇒ 403, khoá xấu ⇒ 422, hợp lệ ⇒ audit.

    Dùng connection `autocommit` như production: đường ghi của seam mở connection
    **riêng**, nên tài khoản admin phải đã commit mới thoả khoá ngoại
    `app_settings.updated_by`.
    """
    conn = conn_autocommit
    email = _email()
    admin_id = _admin(conn, email)
    app = _app(conn, retriever)

    async def _go():
        async with _client(app) as admin:
            await _login(admin, email)

            empty = (await admin.get("/api/admin/settings/openrouter-key")).json()
            assert empty["configured"] is False
            assert empty["masked"] is None
            # conftest tắt Jev: lý do phải nói đúng cờ, không phải "thiếu khoá".
            jev_state = empty["jev"]
            assert jev_state["enabled"] is False
            assert jev_state["reason"] == "JEV_ENABLED đang tắt"
            # Chưa ghim `JEV_MODEL` ⇒ phải cảnh báo alias trượt (AGENTS.md).
            assert jev_state["model"] == "jev-latest"
            assert jev_state["warning"] and "chưa ghim" in jev_state["warning"]

            monkeypatch.setenv("JEV_ENABLED", "true")
            bat = (await admin.get("/api/admin/settings/openrouter-key")).json()
            assert bat["jev"]["enabled"] is False
            assert bat["jev"]["reason"] == "chưa có khoá OpenRouter"

            no_csrf = await admin.put(
                "/api/admin/settings/openrouter-key", json={"key": NEW_KEY}
            )
            assert no_csrf.status_code == 403

            short = await admin.put(
                "/api/admin/settings/openrouter-key",
                json={"key": "sk-or-ngan"},
                headers=_headers(),
            )
            assert short.status_code == 422
            with_space = await admin.put(
                "/api/admin/settings/openrouter-key",
                json={"key": "sk-or-v1-abc def " + "x" * 20},
                headers=_headers(),
            )
            assert with_space.status_code == 422
            # Ký tự ngoài ASCII bị httpx từ chối khi gắn header ⇒ phải chặn từ 422.
            for bad in ("sk-or-v1-khoá" + "x" * 20, "sk-or-v1-a\x00b" + "x" * 20):
                r = await admin.put(
                    "/api/admin/settings/openrouter-key",
                    json={"key": bad},
                    headers=_headers(),
                )
                assert r.status_code == 422, bad

            saved = await admin.put(
                "/api/admin/settings/openrouter-key",
                json={"key": NEW_KEY},
                headers=_headers(),
            )
            assert saved.status_code == 200
            body = saved.json()
            assert body["configured"] is True
            assert body["version"] == 1
            assert body["masked"] == f"{NEW_KEY[:6]}…{NEW_KEY[-4:]}"

            # Ghim model ⇒ hết cảnh báo alias trượt.
            monkeypatch.setenv("JEV_MODEL", "typesafe/jev-1.14-20261014")
            status = (await admin.get("/api/admin/settings/openrouter-key")).json()
            assert status["configured"] is True
            assert status["source"] == "db"
            assert status["version"] == 1
            assert status["updated_by"] == email
            assert status["env_fallback"] is False
            assert status["jev"] == {
                "enabled": True,
                "reason": "đang bật",
                "model": "typesafe/jev-1.14-20261014",
                "warning": None,
            }
            # Không response nào được chứa khoá đầy đủ.
            assert NEW_KEY not in saved.text and NEW_KEY not in str(status)

            again = await admin.put(
                "/api/admin/settings/openrouter-key",
                json={"key": DB_KEY},
                headers=_headers(),
            )
            assert again.json()["version"] == 2

    try:
        asyncio.run(_go())
        assert _audit_rows(conn) == [
            (settings.SECRET, admin_id, "set", 1),
            (settings.SECRET, admin_id, "set", 2),
        ]
    finally:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM settings_audit WHERE key = %s", (settings.SECRET,))
            cur.execute("DELETE FROM app_settings WHERE key = %s", (settings.SECRET,))
            cur.execute("DELETE FROM accounts WHERE email = %s", (email,))


def test_thieu_settings_key_thi_put_503_va_get_bao_chua_cau_hinh(
    conn, retriever, monkeypatch
):
    """Thiếu khoá chủ `SETTINGS_KEY`: không quản lý được khoá trong PG ⇒ PUT 503."""
    monkeypatch.delenv(settings.SETTINGS_KEY_ENV, raising=False)
    email = _email()
    _admin(conn, email)
    app = _app(conn, retriever)

    async def _go():
        async with _client(app) as admin:
            await _login(admin, email)
            put = await admin.put(
                "/api/admin/settings/openrouter-key",
                json={"key": NEW_KEY},
                headers=_headers(),
            )
            assert put.status_code == 503
            status = (await admin.get("/api/admin/settings/openrouter-key")).json()
            assert status["configured"] is False
            assert status["settings_ready"] is False
            assert settings.SETTINGS_KEY_ENV in status["reason"]

    asyncio.run(_go())
    assert _audit_rows(conn) == []


def test_doi_settings_key_thi_bao_khong_giai_ma_duoc(conn, retriever, monkeypatch):
    """Khoá chủ đổi sau khi đã lưu: PG vẫn có dòng nhưng không giải mã được.

    Lý do phải riêng, không được báo "chưa cấu hình" (dễ khiến admin tưởng mất dữ
    liệu), và không được dùng bản giải mã hỏng.
    """
    email = _email()
    _admin(conn, email)
    _ghi_khoa(conn, DB_KEY)
    app = _app(conn, retriever)

    monkeypatch.setenv(settings.SETTINGS_KEY_ENV, Fernet.generate_key().decode())

    async def _go():
        async with _client(app) as admin:
            await _login(admin, email)
            status = (await admin.get("/api/admin/settings/openrouter-key")).json()
            assert status["configured"] is False
            assert status["decrypt_failed"] is True
            assert status["version"] == 1  # dòng vẫn còn, chỉ không mở được
            assert "giải mã" in status["reason"]
            assert settings.SETTINGS_KEY_ENV in status["reason"]

    asyncio.run(_go())
    assert settings.resolve_openrouter_key() is None


def test_bump_version_thi_luot_sau_dung_lai_gate(conn, retriever, monkeypatch):
    """Đổi khoá làm tăng `version` ⇒ lượt sau dựng lại `JevGate` với khoá mới."""
    builds: list[jev.JevGate] = []
    that = jev.from_env

    def counting(bank=None):
        gate = that(bank)
        builds.append(gate)
        return gate

    monkeypatch.setenv("JEV_ENABLED", "true")
    monkeypatch.setenv("JEV_MODEL", "typesafe/jev-1.14-20261014")
    monkeypatch.setattr(jev, "from_env", counting)
    _ghi_khoa(conn, DB_KEY)

    seen: list[jev.JevGate | None] = []

    async def fake_turn(question, history, **kwargs):
        seen.append(kwargs["jev_gate"])
        return TurnResult(
            status="answer", text="ok [1]", trace={"chi_phi": {"total_usd": 0.0}}
        )

    monkeypatch.setattr(api_app, "answer_turn", fake_turn)
    app = _app(conn, retriever)

    async def _go():
        async with _client(app) as guest:
            first = await _chat(guest)
            assert "done" in [n for n, _ in _parse_sse(first)]
            _ghi_khoa(conn, NEW_KEY)
            second = await _chat(guest)
            assert "done" in [n for n, _ in _parse_sse(second)]

    asyncio.run(_go())

    # 1 lần lúc dựng app + 1 lần sau khi version đổi (lượt giữa không dựng lại).
    assert len(builds) == 2
    assert [g.api_key for g in builds] == [DB_KEY, NEW_KEY]
    assert [g.api_key if g else None for g in seen] == [DB_KEY, NEW_KEY]
    assert app.state.jev_gate.api_key == NEW_KEY


def test_khong_khoa_o_dau_thi_boot_ok_va_chat_bao_loi_cau_hinh(conn, retriever):
    """Không có khoá ở đâu: app vẫn dựng, chat trả lỗi cấu hình rõ, không gọi LLM."""
    calls: list[dict] = []

    async def fake_completion(**kwargs):
        calls.append(kwargs)
        return llm_json("khong-duoc-goi", model="m")

    app = _app(conn, retriever)

    async def _go():
        async with _client(app) as guest:
            events = _parse_sse(await _chat(guest))
            names = [n for n, _ in events]
            assert names == ["error", "done"]
            error = dict(events)["error"]
            assert error["reason"] == "thieu_cau_hinh_khoa"
            assert "khoá OpenRouter" in error["message"]
            assert dict(events)["done"]["status"] == "error"

    import traffic_law_chatbot.answer.llm as llm_mod

    original = llm_mod.chat_completion
    llm_mod.chat_completion = fake_completion
    try:
        asyncio.run(_go())
    finally:
        llm_mod.chat_completion = original
    assert calls == []


def test_khoa_khong_lot_vao_trace_hay_log(conn, retriever, monkeypatch, caplog):
    """Lượt chat dùng khoá DB: khoá không lọt `traces.detail`, SSE hay log."""
    _ghi_khoa(conn, DB_KEY)
    seen: list[dict] = []

    async def fake_turn(question, history, **kwargs):
        # Trace giả lập có model + prompt để chắc chắn không có khoá lẫn vào.
        seen.append(kwargs)
        return TurnResult(
            status="answer",
            text="Kết luận: phạt tiền [1]",
            trace={"model": {"generator": "m"}, "chi_phi": {"total_usd": 0.0}},
        )

    monkeypatch.setattr(api_app, "answer_turn", fake_turn)
    app = _app(conn, retriever)

    async def _go():
        async with _client(app) as guest:
            assert DB_KEY not in await _chat(guest)

    with caplog.at_level(logging.DEBUG):
        asyncio.run(_go())
    assert seen  # lượt chat thật sự chạy qua answer_turn

    with conn.cursor() as cur:
        cur.execute("SELECT detail::text FROM traces ORDER BY id DESC LIMIT 20")
        details = [row[0] for row in cur.fetchall()]
    assert details
    assert all(DB_KEY not in d for d in details)
    assert DB_KEY not in caplog.text


class _DemTransaction:
    """Bọc connection để đếm số lần mở transaction (`conn.transaction()`).

    Connection của app là autocommit và **dùng chung** cho event loop (ghi trace) lẫn
    worker thread (`retriever.search` → `noul_config` → resolve khoá). Đường đọc chỉ
    được phép chạy SELECT trần; mở `transaction()` ở đó sẽ phát BEGIN/COMMIT thật và
    nuốt lệnh của thread kia.
    """

    def __init__(self, inner) -> None:
        self._inner = inner
        self.transactions = 0

    def transaction(self):
        self.transactions += 1
        return self._inner.transaction()

    def cursor(self, **kwargs):
        return self._inner.cursor(**kwargs)


def test_doc_khoa_khong_mo_transaction_du_ghi_khoa_thi_co(conn_autocommit):
    """Đọc khoá = SELECT trần (không transaction); ghi khoá vẫn đúng một transaction."""
    proxy = _DemTransaction(conn_autocommit)
    try:
        settings.bind(proxy)
        settings.set_openrouter_key(DB_KEY, actor_id=None, conn=proxy)
        assert proxy.transactions == 1  # upsert + audit nguyên tử

        settings.resolve_openrouter_key()
        settings.key_status()
        settings.current_version()
        assert proxy.transactions == 1  # ba lần đọc không mở thêm transaction nào
        assert settings.resolve_openrouter_key() == DB_KEY
    finally:
        settings.bind(None)
        with conn_autocommit.cursor() as cur:
            cur.execute("DELETE FROM settings_audit WHERE key = %s", (settings.SECRET,))
            cur.execute("DELETE FROM app_settings WHERE key = %s", (settings.SECRET,))


class _TheoDoiCursor:
    """Cursor bọc: ghi lại trạng thái transaction **ngay sau** câu lệnh của seam đọc.

    Đường đọc đúng thì connection (autocommit) trở về IDLE; nếu ai đó chèn
    `conn.transaction()` vào `_row()` thì lúc này connection còn INTRANS ⇒ test đỏ,
    không phụ thuộc may rủi của việc hai thread có chồng nhau đúng lúc hay không.
    """

    def __init__(self, inner, conn, states: list) -> None:
        self._inner = inner
        self._conn = conn
        self._states = states

    def __enter__(self):
        return self

    def __exit__(self, *exc: object) -> None:
        self._inner.__exit__(*exc)

    def execute(self, query: str, params: object = None) -> None:
        self._inner.execute(query, params)

    def fetchone(self):
        row = self._inner.fetchone()
        self._states.append(self._conn.info.transaction_status)
        return row


class _TheoDoiTransaction:
    def __init__(self, inner) -> None:
        self._inner = inner
        self.states: list = []

    def cursor(self, **kwargs):
        return _TheoDoiCursor(self._inner.cursor(**kwargs), self._inner, self.states)

    def transaction(self):
        # Chỉ để test đỏ đúng chỗ (INTRANS) khi ai đó chèn transaction vào đường đọc.
        return self._inner.transaction()


def test_doc_khoa_giu_connection_dung_chung_o_trang_thai_idle(conn_autocommit):
    """Đọc khoá xong, connection dùng chung phải IDLE (không còn transaction mở).

    Đây là điều kiện để event loop ghi trace ngay sau đó không bị cuốn vào
    transaction của đường đọc (connection app là autocommit, `transaction()` phát
    BEGIN).
    """
    conn = conn_autocommit
    settings.set_openrouter_key(DB_KEY, actor_id=None, conn=conn)
    proxy = _TheoDoiTransaction(conn)
    try:
        settings.bind(proxy)
        assert settings.resolve_openrouter_key() == DB_KEY
    finally:
        settings.bind(None)
        with conn.cursor() as cur:
            cur.execute("DELETE FROM settings_audit WHERE key = %s", (settings.SECRET,))
            cur.execute("DELETE FROM app_settings WHERE key = %s", (settings.SECRET,))
    assert proxy.states == [TransactionStatus.IDLE]


def test_doc_khoa_tu_nhieu_thread_trong_luc_ghi_trace_van_dung_khoa_db(
    conn_autocommit, monkeypatch
):
    """2 thread đọc khoá chạy trong lúc 1 thread ghi trace: không lỗi transaction.

    Đồng thời lượt gọi LLM vẫn nhận `Authorization: Bearer <khoá trong DB>` (transport
    giả).
    """
    conn = conn_autocommit
    settings.set_openrouter_key(DB_KEY, actor_id=None, conn=conn)
    errors: list[BaseException] = []
    reads: list[str | None] = []
    headers: list[str] = []
    trace_ids: list[int] = []

    def reader() -> None:
        try:
            for _ in range(40):
                reads.append(settings.resolve_openrouter_key())
        except BaseException as exc:  # noqa: BLE001 - gom lỗi của thread để assert sau
            errors.append(exc)

    def writer() -> None:
        try:
            for i in range(40):
                trace_ids.append(
                    db_app.insert_trace(
                        conn, status="answer", latency_ms=1, detail={"i": i}
                    )
                )
        except BaseException as exc:  # noqa: BLE001
            errors.append(exc)

    def handler(request: httpx.Request) -> httpx.Response:
        headers.append(request.headers["authorization"])
        return httpx.Response(200, json=llm_json("ok", model="m"))

    real_client = httpx.AsyncClient
    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kw: real_client(transport=httpx.MockTransport(handler), **kw),
    )
    payload = {"model": "m", "messages": [{"role": "user", "content": "x"}]}

    threads = [
        threading.Thread(target=reader),
        threading.Thread(target=reader),
        threading.Thread(target=writer),
    ]
    try:
        for t in threads:
            t.start()
        asyncio.run(llm.chat_completion(**payload))
        asyncio.run(llm.chat_completion(**payload))
        for t in threads:
            t.join(60)

        assert errors == []
        assert headers == [f"Bearer {DB_KEY}", f"Bearer {DB_KEY}"]
        assert len(reads) == 80
        assert set(reads) == {DB_KEY}
        # Đếm đúng 40 dòng **của thread ghi**: nếu trace bị cuốn vào transaction của
        # lượt đọc rồi rollback thì count < 40 (`count(*) >= 40` bỏ lọt lỗi đó).
        assert len(trace_ids) == 40
        with conn.cursor() as cur:
            cur.execute(
                "SELECT count(*) FROM traces WHERE id = ANY(%s)", (trace_ids,)
            )
            assert cur.fetchone()[0] == 40
    finally:
        settings.bind(None)
        with conn.cursor() as cur:
            cur.execute("DELETE FROM settings_audit WHERE key = %s", (settings.SECRET,))
            cur.execute("DELETE FROM app_settings WHERE key = %s", (settings.SECRET,))
            # `conn` autocommit ⇒ trace của thread ghi đã commit thật, phải xoá tay.
            cur.execute("DELETE FROM traces WHERE id = ANY(%s)", (trace_ids,))
