"""Kiểm thử API FastAPI, SSE, Router, ngân sách, rate limit, trace và feedback.

Ticket P4-07 (sửa theo review):
1. Test luồng trọn vẹn dùng Retriever.build() thật trên artifact (chế độ hạn chế),
   done mang trace_id, answer một lần sau checking.
2. Test timeout: retriever chậm + REQUEST_TIMEOUT_SECONDS nhỏ ⇒ nhận sự kiện
   error và done kèm trace_id, trace ghi status error (B1).
3. Test client ngắt stream giữa chừng mà chi phí vẫn được cộng
   và trace vẫn được ghi (M1).
4. Hai request song song không lẫn sự kiện (Queue riêng).
5. Vượt trần ngày → từ chối (text=""), trace ghi status budget, không gọi LLM (m2).
6. Guest rate limit 20 câu/giờ; cờ Cloudflare tắt thì CF-Connecting-IP giả không đổi IP.
7. Đồng thời: trả về 429 khi quá N request (dùng Event đồng bộ chắc chắn, m6).
8. Lớp 1 (ADR-0025): trần độ dài câu hỏi, trace ghi chan_boi=1, intent=None (m2).
9. Router: model chính trả 429 → chuyển sang dự phòng, trace ghi model dự phòng.
10. Feedback endpoint: thành công khi có DB, 503 khi không có DB, 400 khi lỗi (B2).
11. Validation: câu hỏi rỗng hoặc chỉ có khoảng trắng trả về 422 (m7).
"""

from __future__ import annotations

import asyncio
import json
from typing import Any
import uuid

import httpx
from httpx import ASGITransport
from llm_fake import llm_json
import psycopg
import pytest

from test_db_corpus import _connect
from traffic_law_chatbot.answer import llm
from traffic_law_chatbot.api import config
from traffic_law_chatbot.api.app import SSE_PING, create_app
from traffic_law_chatbot.api.budget import BudgetManager
from traffic_law_chatbot.api.rate_limit import GuestRateLimiter
from traffic_law_chatbot.answer.turn import SAMPLE_LOI
from traffic_law_chatbot.db import migrate
from traffic_law_chatbot.retrieval.retriever import Retriever

TEST_SECRET = b"test-secret-salt-12345"
TEST_PRIMARY_MODEL = "openrouter/google/gemini-3.5-flash-lite"
TEST_FALLBACK_MODELS = [
    "openrouter/qwen/qwen3.7-flash",
    "openrouter/deepseek/deepseek-v4.1-flash",
]


def _parse_sse(text: str) -> list[tuple[str, dict[str, Any]]]:
    """Parse phản hồi Server-Sent Events thành danh sách (event_name, data_dict)."""
    events: list[tuple[str, dict[str, Any]]] = []
    blocks = [b.strip() for b in text.split("\n\n") if b.strip()]
    for block in blocks:
        event_name = "message"
        data_str = ""
        for line in block.splitlines():
            if line.startswith("event:"):
                event_name = line[len("event:") :].strip()
            elif line.startswith("data:"):
                data_str = line[len("data:") :].strip()
        if data_str:
            try:
                data_val = json.loads(data_str)
            except Exception:
                data_val = {"raw": data_str}
            events.append((event_name, data_val))
    return events


class _MockDBConn:
    """Mock database connection để kiểm tra trace, feedback và báo lỗi trích dẫn."""

    def __init__(
        self, *, raise_on_insert: bool = False, unique_on_citation: bool = False
    ) -> None:
        self.traces: list[dict[str, Any]] = []
        self.feedback: list[dict[str, Any]] = []
        self.raise_on_insert = raise_on_insert
        self.unique_on_citation = unique_on_citation
        self._row: Any = None
        self._has_row = False

    def cursor(self, *args: Any, **kwargs: Any):
        class _Cursor:
            def __init__(self, parent: _MockDBConn) -> None:
                self.parent = parent

            def __enter__(self):
                return self

            def __exit__(self, *exc: Any):
                pass

            def execute(self, query: str, params: Any = None):
                self.parent._has_row = False
                if self.parent.raise_on_insert:
                    raise RuntimeError("Lỗi mô phỏng ghi CSDL")

                if "INSERT INTO traces" in query:
                    self.parent.traces.append(
                        {
                            "id": len(self.parent.traces) + 1,
                            "status": params[0],
                            "latency_ms": params[1],
                            "intent": params[2],
                            "ip_hmac": params[4],
                            "degraded": params[5],
                            "cost_usd": params[6],
                            "detail": params[7].obj
                            if hasattr(params[7], "obj")
                            else params[7],
                        }
                    )
                elif "INSERT INTO feedback (trace_id, kind" in query:
                    duplicate = any(
                        row.get("trace_id") == params[0]
                        and row.get("chunk_id") == params[1]
                        for row in self.parent.feedback
                    )
                    if duplicate and self.parent.unique_on_citation:
                        raise psycopg.errors.UniqueViolation("trùng báo lỗi")
                    self.parent.feedback.append(
                        {
                            "id": len(self.parent.feedback) + 1,
                            "trace_id": params[0],
                            "kind": "citation",
                            "chunk_id": params[1],
                            "reason": params[2],
                            "note": params[3],
                            "address": params[4],
                        }
                    )
                elif "INSERT INTO feedback" in query:
                    self.parent.feedback.append(
                        {
                            "id": len(self.parent.feedback) + 1,
                            "trace_id": params[0],
                            "rating": params[1],
                            "note": params[2],
                        }
                    )
                elif "FROM traces WHERE id" in query:
                    self.parent._has_row = True
                    self.parent._row = next(
                        (t for t in self.parent.traces if t["id"] == params[0]), None
                    )

            def fetchone(self):
                if self.parent._has_row:
                    return self.parent._row
                return (len(self.parent.traces) or 1,)

        return _Cursor(self)


def _setup_fake_llm(
    monkeypatch,
    *,
    answer_text: str = (
        "Người tham gia giao thông phải tuân thủ tín hiệu đèn giao thông [1]."
    ),
    generator_delay: float = 0.0,
):
    """Thiết lập LLM giả trả JSON analyzer và văn bản generator.

    `generator_delay` giả lập generator chậm (khoảng lặng dài nhất của một lượt).
    """
    calls: list[dict[str, Any]] = []

    async def fake_acompletion(**kwargs: Any) -> Any:
        calls.append(kwargs)
        messages = kwargs.get("messages", [])
        system = messages[0]["content"] if messages else ""
        if "analyzer" in str(kwargs.get("response_format", "")) or "y_dinh" in system:
            content = json.dumps(
                {
                    "y_dinh": "hoi_luat",
                    "cau_viet_lai": "Vượt đèn đỏ xe máy phạt bao nhiêu?",
                    "cau_hoi_con": [],
                    "loai_phuong_tien": ["xe máy"],
                    "ten_thuong_goi": [],
                },
                ensure_ascii=False,
            )
        else:
            content = answer_text
            if generator_delay:
                await asyncio.sleep(generator_delay)

        return llm_json(
            content,
            model=kwargs.get("model", TEST_PRIMARY_MODEL),
            usage={"prompt_tokens": 50, "completion_tokens": 30, "total_tokens": 80},
            cost=0.0001,
        )

    monkeypatch.setattr(llm, "chat_completion", fake_acompletion)
    return calls


def test_luong_tron_ven_sse_va_trace_retriever_that(monkeypatch):
    """Test 1: Luồng trọn vẹn với Retriever.build(sources={}) thật (chế độ hạn chế),
    answer một lần sau checking, done mang trace_id, trace ghi đủ.
    """

    async def _test():
        _setup_fake_llm(monkeypatch)
        db = _MockDBConn()
        # Dùng Retriever thật trên artifact với sources={} (chế độ hạn chế)
        retriever = Retriever.build(sources={})
        app = create_app(
            retriever=retriever,
            db_conn=db,
            guest_ip_secret=TEST_SECRET,
            llm_model=TEST_PRIMARY_MODEL,
        )

        transport = ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            resp = await client.post(
                "/api/chat",
                json={
                    "question": "vượt đèn đỏ xe máy phạt bao nhiêu",
                    "history": [],
                },
            )

        assert resp.status_code == 200
        assert "text/event-stream" in resp.headers["content-type"]

        events = _parse_sse(resp.text)
        event_names = [e[0] for e in events]

        expected_order = [
            "analyzing",
            "retrieving",
            "evidence",
            "generating",
            "checking",
            "answer",
            "done",
        ]
        assert event_names == expected_order

        checking_idx = event_names.index("checking")
        answer_idx = event_names.index("answer")
        assert answer_idx > checking_idx
        assert event_names.count("answer") == 1

        done_event = [e[1] for e in events if e[0] == "done"][0]
        assert done_event["status"] == "answer"
        assert "trace_id" in done_event
        assert done_event["trace_id"] == 1

        assert len(db.traces) == 1
        tr = db.traces[0]
        assert tr["status"] == "answer"
        assert tr["intent"] == "hoi_luat"
        assert tr["detail"]["corpus"] == retriever.corpus_code
        assert tr["detail"]["so_chunk"] > 0
        assert "generations" in tr["detail"]

    asyncio.run(_test())


def test_heartbeat_chen_ping_khi_generator_im(monkeypatch):
    """Vé p8/09: generator chậm 0,5 s + heartbeat 0,05 s ⇒ ≥ 3 comment `: ping`
    trước `answer`, `done` sau cùng, danh sách event không đổi (ping là comment).
    """

    async def _test():
        _setup_fake_llm(monkeypatch, generator_delay=0.5)
        monkeypatch.setenv("SSE_HEARTBEAT_SECONDS", "0.05")
        db = _MockDBConn()
        app = create_app(
            retriever=Retriever.build(sources={}),
            db_conn=db,
            guest_ip_secret=TEST_SECRET,
            llm_model=TEST_PRIMARY_MODEL,
        )

        transport = ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            resp = await client.post(
                "/api/chat",
                json={
                    "question": "vượt đèn đỏ xe máy phạt bao nhiêu",
                    "history": [],
                },
            )

        assert resp.status_code == 200
        body = resp.text

        events = _parse_sse(body)
        assert [name for name, _ in events] == [
            "analyzing",
            "retrieving",
            "evidence",
            "generating",
            "checking",
            "answer",
            "done",
        ]

        answer_at = body.index("event: answer")
        assert body.count(SSE_PING, 0, answer_at) >= 3
        # Ping là khối riêng, không chen vào giữa `event:`/`data:` của sự kiện.
        for block in body.split("\n\n"):
            if ": ping" in block:
                assert block == ": ping"
        # Ping không thành event và không lọt vào dữ liệu lưu trace.
        assert all(": ping" not in json.dumps(d, ensure_ascii=False) for _, d in events)
        assert len(db.traces) == 1

    asyncio.run(_test())


@pytest.mark.parametrize("raw", ["khong-phai-so", "0", "-2"])
def test_heartbeat_env_hong_ve_mac_dinh(monkeypatch, raw):
    """Vé p8/09: `SSE_HEARTBEAT_SECONDS` hỏng hoặc <= 0 ⇒ mặc định 15 s, không có
    ping trong một lượt ngắn và stream vẫn trọn vẹn (không vòng lặp ping vô hạn).
    """

    async def _test():
        _setup_fake_llm(monkeypatch, generator_delay=0.3)
        monkeypatch.setenv("SSE_HEARTBEAT_SECONDS", raw)
        app = create_app(
            retriever=Retriever.build(sources={}),
            db_conn=_MockDBConn(),
            guest_ip_secret=TEST_SECRET,
            llm_model=TEST_PRIMARY_MODEL,
        )

        transport = ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            # Chặn treo: nếu ngưỡng 0 lọt xuống stream thì generator ping vô hạn.
            resp = await asyncio.wait_for(
                client.post("/api/chat", json={"question": "hỏi luật"}), timeout=10
            )

        assert resp.status_code == 200
        assert ": ping" not in resp.text
        assert [name for name, _ in _parse_sse(resp.text)][-1] == "done"

    asyncio.run(_test())


def test_heartbeat_khong_chen_ping_vao_luong_tra_loi_tuc_thi(monkeypatch):
    """Vé p8/09: nhánh `stream_budget_exceeded` dựng stream qua đúng đường có heartbeat
    (ngưỡng được đọc cho nhánh này) và vì không có khoảng lặng nên không có ping.
    """

    async def _test():
        _setup_fake_llm(monkeypatch)
        seen: list[float] = []

        def spy_heartbeat() -> float:
            seen.append(0.05)
            return 0.05

        monkeypatch.setattr(config, "get_sse_heartbeat", spy_heartbeat)
        budget = BudgetManager()
        budget.reset(initial_spent=1.5)
        app = create_app(
            retriever=Retriever.build(sources={}),
            budget_manager=budget,
            db_conn=_MockDBConn(),
            guest_ip_secret=TEST_SECRET,
            llm_model=TEST_PRIMARY_MODEL,
        )

        transport = ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            resp = await client.post("/api/chat", json={"question": "hỏi luật"})

        assert resp.status_code == 200
        assert seen == [0.05]
        assert ": ping" not in resp.text
        assert [name for name, _ in _parse_sse(resp.text)] == ["refusal", "done"]

    asyncio.run(_test())


@pytest.mark.pg
def test_heartbeat_khong_lot_vao_payload_luot_tai_khoan(monkeypatch):
    """Vé p8/09: `: ping` không lọt `saved_events` ⇒ lượt của tài khoản phát lại từ
    `payload` vẫn đúng (PG thật, rollback cuối test).
    """
    _setup_fake_llm(monkeypatch, generator_delay=0.3)
    monkeypatch.setenv("SSE_HEARTBEAT_SECONDS", "0.05")
    email = f"hb-{uuid.uuid4().hex[:10]}@example.vn"

    conn = _connect()
    migrate(conn)
    # migrate đã commit: mở sẵn transaction ngoài để rollback cuối test dọn sạch.
    conn.execute("SELECT 1")
    try:
        app = create_app(
            retriever=Retriever.build(sources={}),
            db_conn=conn,
            guest_ip_secret=TEST_SECRET,
            llm_model=TEST_PRIMARY_MODEL,
            jwt_secret=b"k" * 32,
        )

        async def _go():
            async with httpx.AsyncClient(
                transport=ASGITransport(app=app), base_url="https://test"
            ) as client:
                reg = await client.post(
                    "/api/auth/register",
                    json={"email": email, "password": "mat-khau-1"},
                )
                assert reg.status_code == 201
                resp = await client.post(
                    "/api/chat",
                    json={"question": "vượt đèn đỏ xe máy phạt bao nhiêu"},
                )
                assert resp.status_code == 200
                body = resp.text
                assert body.count(SSE_PING, 0, body.index("event: answer")) >= 3
                done_name, done = _parse_sse(body)[-1]
                assert done_name == "done"
                return (
                    await client.get(f"/api/conversations/{done['conversation_id']}")
                ).json()

        turns = asyncio.run(_go())

        assert len(turns) == 1
        payload = turns[0]["payload"]
        assert [name for name, _ in payload["events"]] == [
            "evidence",
            "answer",
            "done",
        ]
        assert ": ping" not in json.dumps(payload, ensure_ascii=False)
        assert turns[0]["answer"].startswith("Người tham gia giao thông")
    finally:
        conn.rollback()
        conn.close()


def test_timeout_ghi_trace_error_va_done_kem_trace_id(monkeypatch):
    """Test 2: Retriever chậm + timeout nhỏ ⇒ sự kiện error, done mang trace_id,
    trace ghi status error (B1).
    """

    async def _test():
        _setup_fake_llm(monkeypatch)
        monkeypatch.setenv("REQUEST_TIMEOUT_SECONDS", "0.1")

        db = _MockDBConn()
        retriever = Retriever.build(sources={})
        original_search = retriever.search

        def slow_search(*args, **kwargs):
            import time

            time.sleep(0.3)
            return original_search(*args, **kwargs)

        retriever.search = slow_search

        app = create_app(
            retriever=retriever,
            db_conn=db,
            guest_ip_secret=TEST_SECRET,
            llm_model=TEST_PRIMARY_MODEL,
        )
        transport = ASGITransport(app=app)

        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            resp = await client.post("/api/chat", json={"question": "câu hỏi chậm"})

        assert resp.status_code == 200
        events = _parse_sse(resp.text)
        event_names = [e[0] for e in events]

        assert "error" in event_names
        assert "done" in event_names

        error_event = [e[1] for e in events if e[0] == "error"][0]
        assert error_event["reason"] == "timeout"
        assert "Timeout" not in error_event["message"]
        done_event = [e[1] for e in events if e[0] == "done"][0]
        assert done_event["status"] == "error"
        assert "trace_id" in done_event
        assert done_event["trace_id"] == 1

        assert len(db.traces) == 1
        tr = db.traces[0]
        assert tr["status"] == "error"
        assert tr["detail"]["timeout"] is True

    asyncio.run(_test())


def test_client_ngat_stream_giua_chung_van_ghi_trace_va_cong_chi_phi(monkeypatch):
    """Test 3: Client ngắt stream giữa chừng mà chi phí vẫn cộng
    và trace vẫn được ghi (M1).
    """

    async def _test():
        _setup_fake_llm(monkeypatch)
        db = _MockDBConn()
        budget = BudgetManager()
        retriever = Retriever.build(sources={})

        app = create_app(
            retriever=retriever,
            budget_manager=budget,
            db_conn=db,
            guest_ip_secret=TEST_SECRET,
            llm_model=TEST_PRIMARY_MODEL,
        )
        transport = ASGITransport(app=app)

        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            async with client.stream(
                "POST", "/api/chat", json={"question": "vượt đèn đỏ"}
            ) as resp:
                assert resp.status_code == 200
                # Đọc 1 dòng rồi chủ động ngắt stream ngay (client disconnect)
                async for line in resp.aiter_lines():
                    if "analyzing" in line:
                        break

        # Chờ một khoảng ngắn cho background task hoàn thành
        await asyncio.sleep(0.3)

        assert len(db.traces) == 1
        assert budget.get_spent_today() > 0

    asyncio.run(_test())


def test_hai_request_song_song_khong_lan_su_kien(monkeypatch):
    """Test 4: Hai request song song không lẫn sự kiện (Queue riêng)."""

    async def _test():
        calls: list[dict[str, Any]] = []

        async def fake_acompletion(**kwargs: Any) -> Any:
            calls.append(kwargs)
            messages = kwargs.get("messages", [])
            system = messages[0]["content"] if messages else ""
            user_content = messages[1]["content"] if len(messages) > 1 else ""

            if (
                "analyzer" in str(kwargs.get("response_format", ""))
                or "y_dinh" in system
            ):
                content = json.dumps(
                    {
                        "y_dinh": "hoi_luat",
                        "cau_viet_lai": "câu hỏi",
                        "cau_hoi_con": [],
                        "loai_phuong_tien": [],
                        "ten_thuong_goi": [],
                    }
                )
            else:
                if "REQ_A" in user_content:
                    content = "Đáp án riêng cho REQ_A [1]."
                else:
                    content = "Đáp án riêng cho REQ_B [1]."

            return llm_json(
                content,
                model=TEST_PRIMARY_MODEL,
                usage={"total_tokens": 50},
                cost=0.0001,
            )

        monkeypatch.setattr(llm, "chat_completion", fake_acompletion)

        retriever = Retriever.build(sources={})
        app = create_app(
            retriever=retriever,
            guest_ip_secret=TEST_SECRET,
            llm_model=TEST_PRIMARY_MODEL,
        )
        transport = ASGITransport(app=app)

        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            res_a, res_b = await asyncio.gather(
                client.post("/api/chat", json={"question": "Câu hỏi REQ_A"}),
                client.post("/api/chat", json={"question": "Câu hỏi REQ_B"}),
            )

        events_a = _parse_sse(res_a.text)
        events_b = _parse_sse(res_b.text)

        ans_a = [e[1]["text"] for e in events_a if e[0] == "answer"][0]
        ans_b = [e[1]["text"] for e in events_b if e[0] == "answer"][0]

        assert "REQ_A" in ans_a and "REQ_B" not in ans_a
        assert "REQ_B" in ans_b and "REQ_A" not in ans_b

    asyncio.run(_test())


def test_vuot_tran_ngan_sach_ngay(monkeypatch):
    """Test 5: Vượt trần ngày → từ chối (text=""), trace ghi status budget,
    không gọi LLM (m2).
    """

    async def _test():
        calls = _setup_fake_llm(monkeypatch)
        budget = BudgetManager()
        budget.reset(initial_spent=1.5)

        db = _MockDBConn()
        retriever = Retriever.build(sources={})
        app = create_app(
            retriever=retriever,
            budget_manager=budget,
            db_conn=db,
            guest_ip_secret=TEST_SECRET,
            llm_model=TEST_PRIMARY_MODEL,
        )
        transport = ASGITransport(app=app)

        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            resp = await client.post("/api/chat", json={"question": "hỏi luật"})

        assert resp.status_code == 200
        events = _parse_sse(resp.text)
        event_names = [e[0] for e in events]

        assert "refusal" in event_names
        refusal_data = [e[1] for e in events if e[0] == "refusal"][0]
        # m2: UI render câu chữ, server trả text="" kèm reason
        assert refusal_data["text"] == ""
        assert refusal_data["status"] == "budget"
        assert refusal_data["reason"] == "het_ngan_sach"

        done_event = [e[1] for e in events if e[0] == "done"][0]
        assert done_event["status"] == "budget"
        assert done_event["trace_id"] == 1

        assert len(calls) == 0
        assert len(db.traces) == 1
        assert db.traces[0]["status"] == "budget"

    asyncio.run(_test())


def test_guest_rate_limit_va_cloudflare(monkeypatch):
    """Test 6: Rate limit guest và cờ BEHIND_CLOUDFLARE."""

    async def _test():
        _setup_fake_llm(monkeypatch)
        rate_limiter = GuestRateLimiter()
        retriever = Retriever.build(sources={})
        app = create_app(
            retriever=retriever,
            rate_limiter=rate_limiter,
            guest_ip_secret=TEST_SECRET,
            llm_model=TEST_PRIMARY_MODEL,
        )
        transport = ASGITransport(app=app)

        monkeypatch.delenv("BEHIND_CLOUDFLARE", raising=False)

        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            for i in range(20):
                res = await client.post(
                    "/api/chat",
                    json={"question": "hỏi"},
                    headers={"CF-Connecting-IP": f"192.168.1.{i}"},
                )
                assert res.status_code == 200

            res_limit = await client.post(
                "/api/chat",
                json={"question": "hỏi lần 21"},
                headers={"CF-Connecting-IP": "10.0.0.99"},
            )
            assert res_limit.status_code == 429
            assert res_limit.json()["code"] == "vuot_han_muc"

        monkeypatch.setenv("BEHIND_CLOUDFLARE", "1")
        rate_limiter.reset()

        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            for _ in range(20):
                res = await client.post(
                    "/api/chat",
                    json={"question": "hỏi"},
                    headers={"CF-Connecting-IP": "1.1.1.1"},
                )
                assert res.status_code == 200

            res_a_blocked = await client.post(
                "/api/chat",
                json={"question": "hỏi"},
                headers={"CF-Connecting-IP": "1.1.1.1"},
            )
            assert res_a_blocked.status_code == 429
            assert res_a_blocked.json()["code"] == "vuot_han_muc"

            res_b_ok = await client.post(
                "/api/chat",
                json={"question": "hỏi"},
                headers={"CF-Connecting-IP": "2.2.2.2"},
            )
            assert res_b_ok.status_code == 200

    asyncio.run(_test())


def test_guest_limit_theo_x_real_ip_khi_behind_proxy(monkeypatch):
    """Sau nginx một origin (vé p8/05): bucket guest tính theo `X-Real-IP` của nginx.

    Mutation để thấy test canh thật: bỏ `behind_proxy=config.is_behind_proxy()` ở
    `api/app.py` thì mọi lượt rơi về cùng peer host ⇒ lượt của IP thứ hai cũng 429.
    """

    async def _test():
        _setup_fake_llm(monkeypatch)
        monkeypatch.delenv("BEHIND_CLOUDFLARE", raising=False)
        monkeypatch.setenv("BEHIND_PROXY", "1")
        monkeypatch.setenv("GUEST_HOURLY_LIMIT", "2")
        rate_limiter = GuestRateLimiter()
        app = create_app(
            retriever=Retriever.build(sources={}),
            rate_limiter=rate_limiter,
            guest_ip_secret=TEST_SECRET,
            llm_model=TEST_PRIMARY_MODEL,
        )

        async with httpx.AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            ip = {"X-Real-IP": "10.60.0.1"}
            for _ in range(2):
                ok = await client.post(
                    "/api/chat", json={"question": "hỏi"}, headers=ip
                )
                assert ok.status_code == 200

            blocked = await client.post(
                "/api/chat", json={"question": "hỏi"}, headers=ip
            )
            assert blocked.status_code == 429
            assert blocked.json()["code"] == "vuot_han_muc"

            other = await client.post(
                "/api/chat",
                json={"question": "hỏi"},
                headers={"X-Real-IP": "10.60.0.2"},
            )
            assert other.status_code == 200

    asyncio.run(_test())


def test_qua_n_request_dong_thoi_tra_429(monkeypatch):
    """Test 7: Trả về 429 khi quá N request đồng thời.

    N+2 request bắn cùng lúc bằng gather ⇒ đúng 2 request bị 429, không dùng sleep.
    """

    async def _test():
        _setup_fake_llm(monkeypatch)
        monkeypatch.setenv("MAX_CONCURRENT_REQUESTS", "2")

        hold_event = asyncio.Event()
        entered_count = 0

        # Mock acompletion giữ N request đầu tiên chờ hold_event để giữ semaphore
        async def slow_acompletion(**kwargs):
            nonlocal entered_count
            entered_count += 1
            if entered_count >= 2:
                # Đã có đủ N request vào xử lý, unblock để hoàn thành sau
                hold_event.set()
            await hold_event.wait()
            return llm_json(
                (
                    "Người tham gia giao thông phải tuân thủ tín hiệu đèn"
                    " giao thông [1]."
                ),
                model=TEST_PRIMARY_MODEL,
                usage={"total_tokens": 50},
                cost=0.0001,
            )

        monkeypatch.setattr(llm, "chat_completion", slow_acompletion)

        retriever = Retriever.build(sources={})
        app = create_app(
            retriever=retriever,
            guest_ip_secret=TEST_SECRET,
            llm_model=TEST_PRIMARY_MODEL,
        )
        transport = ASGITransport(app=app)

        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            # N+2 = 4 request bắn cùng lúc bằng asyncio.gather, không dùng sleep
            tasks = [
                client.post("/api/chat", json={"question": f"cau hoi {i}"})
                for i in range(4)
            ]
            responses = await asyncio.gather(*tasks)

            statuses = [r.status_code for r in responses]
            assert statuses.count(429) == 2
            assert {r.json()["code"] for r in responses if r.status_code == 429} == {
                "he_thong_ban"
            }
            assert statuses.count(200) == 2

    asyncio.run(_test())


def test_lop_1_chan_do_dai_cau_hoi(monkeypatch):
    """Test 8: Lớp 1 (ADR-0025) trần độ dài câu hỏi, ghi chan_boi=1, intent=None."""

    async def _test():
        calls = _setup_fake_llm(monkeypatch)
        monkeypatch.setenv("MAX_QUESTION_LENGTH", "100")
        db = _MockDBConn()
        retriever = Retriever.build(sources={})
        app = create_app(
            retriever=retriever,
            db_conn=db,
            guest_ip_secret=TEST_SECRET,
            llm_model=TEST_PRIMARY_MODEL,
        )
        transport = ASGITransport(app=app)

        long_question = "Q" * 150

        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            resp = await client.post("/api/chat", json={"question": long_question})

        assert resp.status_code == 200
        events = _parse_sse(resp.text)
        event_names = [e[0] for e in events]

        assert "refusal" in event_names
        refusal_data = [e[1] for e in events if e[0] == "refusal"][0]
        # m2: text="" câu chữ do UI render
        assert refusal_data["text"] == ""
        assert refusal_data["reason"] == "vuot_tran_do_dai"

        done_event = [e[1] for e in events if e[0] == "done"][0]
        assert done_event["status"] == "refusal"
        assert done_event["trace_id"] == 1

        assert len(calls) == 0

        assert len(db.traces) == 1
        tr = db.traces[0]
        assert tr["status"] == "refusal"
        assert tr["intent"] is None  # m2: intent=None
        assert tr["detail"]["chan_boi"] == 1
        assert tr["detail"]["error"] == "vuot_tran_do_dai"

    asyncio.run(_test())


def test_model_chinh_tra_429_router_chuyen_sang_du_phong(monkeypatch):
    """Test 9: Model chính trả 429 → Router chuyển sang dự phòng,
    trace ghi model dự phòng.
    """

    async def _test():
        primary = "openrouter/primary-test"
        fallback = "openrouter/fallback-test"

        calls: list[dict[str, Any]] = []

        async def fake_with_fallback(**kwargs: Any) -> Any:
            calls.append(kwargs)
            called_model = kwargs.get("model")
            if called_model == primary:
                raise llm.LLMHTTPError(429, "Rate limit exceeded")

            messages = kwargs.get("messages", [])
            system = messages[0]["content"] if messages else ""
            if (
                "analyzer" in str(kwargs.get("response_format", ""))
                or "y_dinh" in system
            ):
                content = json.dumps(
                    {
                        "y_dinh": "hoi_luat",
                        "cau_viet_lai": "Vượt đèn đỏ?",
                        "cau_hoi_con": [],
                        "loai_phuong_tien": [],
                        "ten_thuong_goi": [],
                    }
                )
            else:
                content = (
                    "Người tham gia giao thông phải tuân thủ tín hiệu đèn"
                    " giao thông [1]."
                )

            return llm_json(
                content,
                model=kwargs["model"],  # provider trả lại tên model đã gọi
                usage={"total_tokens": 40},
                cost=0.0002,
            )

        monkeypatch.setattr(llm, "chat_completion", fake_with_fallback)

        db = _MockDBConn()
        retriever = Retriever.build(sources={})
        app = create_app(
            retriever=retriever,
            db_conn=db,
            guest_ip_secret=TEST_SECRET,
            llm_model=primary,
            fallback_models=[fallback],
        )
        transport = ASGITransport(app=app)

        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            resp = await client.post("/api/chat", json={"question": "vượt đèn đỏ"})

        assert resp.status_code == 200
        events = _parse_sse(resp.text)
        assert any(e[0] == "answer" for e in events)

        models_called = [c.get("model") for c in calls]
        assert primary in models_called
        assert fallback in models_called

        assert len(db.traces) == 1
        tr = db.traces[0]
        detail = tr["detail"]
        assert detail["model"]["generator"] == fallback
        assert detail["model"]["analyzer"] == fallback

        from traffic_law_chatbot.answer import prompts

        _, expected_gen_sha256 = prompts.prompt_for("generator", fallback)
        assert detail["prompt_sha256"]["generator"] == expected_gen_sha256

        _, expected_ana_sha256 = prompts.prompt_for("analyzer", fallback)
        assert detail["prompt_sha256"]["analyzer"] == expected_ana_sha256

    asyncio.run(_test())


def test_feedback_endpoint_va_loi():
    """Test 10: Feedback endpoint thành công, 503 khi thiếu DB, 400 khi lỗi (B2)."""

    async def _test():
        db = _MockDBConn()
        retriever = Retriever.build(sources={})
        app = create_app(
            retriever=retriever,
            db_conn=db,
            guest_ip_secret=TEST_SECRET,
            llm_model=TEST_PRIMARY_MODEL,
        )
        transport = ASGITransport(app=app)

        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            res_fb = await client.post(
                "/api/feedback",
                json={"trace_id": 1, "rating": 1, "note": "Hữu ích"},
            )
            assert res_fb.status_code == 200
            assert res_fb.json()["status"] == "ok"
            assert len(db.feedback) == 1
            assert db.feedback[0]["rating"] == 1

            res_bad = await client.post(
                "/api/feedback",
                json={"trace_id": 1, "rating": 0},
            )
            assert res_bad.status_code == 400

        # 2. Không có DB ⇒ 503 Service Unavailable (B2)
        app_no_db = create_app(
            retriever=retriever,
            db_conn=None,
            guest_ip_secret=TEST_SECRET,
            llm_model=TEST_PRIMARY_MODEL,
        )
        transport_no_db = ASGITransport(app=app_no_db)

        async with httpx.AsyncClient(
            transport=transport_no_db, base_url="http://test"
        ) as client:
            res_no_db = await client.post(
                "/api/feedback",
                json={"trace_id": 1, "rating": 1},
            )
            assert res_no_db.status_code == 503

        # 3. Ghi DB thất bại (ví dụ FK sai) ⇒ 400 Bad Request (B2)
        db_err = _MockDBConn(raise_on_insert=True)
        app_err = create_app(
            retriever=retriever,
            db_conn=db_err,
            guest_ip_secret=TEST_SECRET,
            llm_model=TEST_PRIMARY_MODEL,
        )
        transport_err = ASGITransport(app=app_err)

        async with httpx.AsyncClient(
            transport=transport_err, base_url="http://test"
        ) as client:
            res_err = await client.post(
                "/api/feedback",
                json={"trace_id": 999999, "rating": 1},
            )
            assert res_err.status_code == 400

    asyncio.run(_test())


def test_bao_loi_trich_dan_chi_nhan_chunk_cua_dung_trace():
    """Báo lỗi trích dẫn: chunk phải thuộc evidence của trace, trùng thì 409."""

    cited = {
        "chunk_id": "c-1",
        "step": "bm25",
        "rank": 1,
        "dia_chi": "Khoản 4 Điều 9 Nghị định 168/2024/NĐ-CP",
    }

    async def _test():
        db = _MockDBConn(unique_on_citation=True)
        db.traces.append({"id": 4, "detail": {"chunks": [dict(cited)]}})
        retriever = Retriever.build(sources={})
        app = create_app(
            retriever=retriever,
            db_conn=db,
            guest_ip_secret=TEST_SECRET,
            llm_model=TEST_PRIMARY_MODEL,
        )

        async with httpx.AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            body = {
                "trace_id": 4,
                "chunk_id": "c-1",
                "reason": "sai_dieu_khoan",
                "note": "sai khoản",
            }
            ok = await client.post("/api/citation-reports", json=body)
            assert ok.status_code == 200, ok.text
            [row] = db.feedback
            assert row["kind"] == "citation"
            assert row["reason"] == "sai_dieu_khoan"
            # Địa chỉ do server chép từ trace, không lấy từ client.
            assert row["address"] == cited["dia_chi"]

            # Bấm lại: unique (trace_id, chunk_id) ⇒ 409, không sinh dòng thứ hai.
            dup = await client.post("/api/citation-reports", json=body)
            assert dup.status_code == 409
            assert dup.json()["detail"] == "Bạn đã báo lỗi cho trích dẫn này rồi"
            assert len(db.feedback) == 1

            # Chunk không nằm trong evidence của lượt ⇒ 400, nói rõ lý do
            # (không được rơi
            # vào nhánh lỗi ghi DB chung, nếu không test sẽ xanh nhờ lỗi khác).
            not_cited = {**body, "chunk_id": "c-999"}
            refused = await client.post("/api/citation-reports", json=not_cited)
            assert refused.status_code == 400
            assert refused.json()["detail"] == "Trích dẫn không thuộc lượt hỏi này"

            # Trace không tồn tại ⇒ 400.
            missing = {**body, "trace_id": 99}
            gone = await client.post("/api/citation-reports", json=missing)
            assert gone.status_code == 400
            assert gone.json()["detail"] == "Không tìm thấy lượt hỏi để báo lỗi"
            assert len(db.feedback) == 1

            # Lý do ngoài danh sách ⇒ 422 (Pydantic), không ghi gì thêm.
            bad = {**body, "reason": "bi_xao"}
            assert (
                await client.post("/api/citation-reports", json=bad)
            ).status_code == 422
            assert len(db.feedback) == 1

        # Không có DB ⇒ 503 (như /api/feedback).
        no_db = create_app(
            retriever=retriever,
            db_conn=None,
            guest_ip_secret=TEST_SECRET,
            llm_model=TEST_PRIMARY_MODEL,
        )
        async with httpx.AsyncClient(
            transport=ASGITransport(app=no_db), base_url="http://test"
        ) as client:
            assert (
                await client.post("/api/citation-reports", json=body)
            ).status_code == 503

    asyncio.run(_test())


def test_cau_hoi_rong_tra_422():
    """Test 11: Validation chặn câu hỏi rỗng hoặc chỉ có khoảng trắng (m7)."""

    async def _test():
        retriever = Retriever.build(sources={})
        app = create_app(
            retriever=retriever,
            guest_ip_secret=TEST_SECRET,
            llm_model=TEST_PRIMARY_MODEL,
        )
        transport = ASGITransport(app=app)

        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            res1 = await client.post("/api/chat", json={"question": ""})
            assert res1.status_code == 422

            res2 = await client.post("/api/chat", json={"question": "   \n  "})
            assert res2.status_code == 422


def test_hop_dong_su_kien_sse_khoa_khoa_payload(monkeypatch):
    """Test 12 (P4-16): Test owner khoá đúng tập khoá payload từng sự kiện SSE.

    Đổi hợp đồng (thêm/bớt/đổi tên khoá) mà không sửa spec + test ⇒ đỏ.
    """
    EXPECTED_EVENT_KEYS = {
        "analyzing": set(),
        "retrieving": set(),
        "evidence": {"chunks", "ghi_chu", "degraded", "degraded_reason"},
        "generating": {"lan", "retry", "loi"},
        "checking": {"lan"},
        "answer": {"text", "status", "degraded", "loi"},
        "refusal": {"text", "status", "reason"},
        "error": {"message", "reason"},
        "done": {"status", "trace_id", "conversation_id"},
    }
    EXPECTED_CHUNK_KEYS = {
        "n",
        "chunk_id",
        "dia_chi",
        "noi_dung",
        "doc_id",
        "so_hieu",
        "loai_van_ban",
        "nhan",
        "dieu",
        "khoan",
        "diem",
        "hieu_luc",
        "ngay_hieu_luc",
        "ghi_chu",
    }

    async def _test():
        calls_count = 0

        async def fake_acompletion(**kwargs: Any) -> Any:
            nonlocal calls_count
            calls_count += 1
            messages = kwargs.get("messages", [])
            system = messages[0]["content"] if messages else ""
            is_analyzer = (
                "analyzer" in str(kwargs.get("response_format", ""))
                or "y_dinh" in system
            )
            if is_analyzer:
                content = json.dumps(
                    {
                        "y_dinh": "hoi_luat",
                        "cau_viet_lai": "Vượt đèn đỏ xe máy phạt bao nhiêu?",
                        "cau_hoi_con": [],
                        "loai_phuong_tien": ["xe máy"],
                        "ten_thuong_goi": [],
                    },
                    ensure_ascii=False,
                )
            elif calls_count == 2:
                # Lần sinh 1: con số không có trong trích dẫn để trượt kiểm
                content = "Người vi phạm bị phạt 99.000.000 đồng [1]."
            else:
                # Lần sinh 2: đạt cổng
                content = "Người tham gia giao thông tuân thủ đèn tín hiệu [1]."

            return llm_json(
                content,
                model=kwargs.get("model", TEST_PRIMARY_MODEL),
                usage={
                    "prompt_tokens": 50,
                    "completion_tokens": 30,
                    "total_tokens": 80,
                },
                cost=0.0001,
            )

        monkeypatch.setattr(llm, "chat_completion", fake_acompletion)

        db = _MockDBConn()
        retriever = Retriever.build(sources={})
        app = create_app(
            retriever=retriever,
            db_conn=db,
            guest_ip_secret=TEST_SECRET,
            llm_model=TEST_PRIMARY_MODEL,
        )
        transport = ASGITransport(app=app)

        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            resp = await client.post("/api/chat", json={"question": "vượt đèn đỏ"})
        assert resp.status_code == 200
        events = _parse_sse(resp.text)

        event_names = [e[0] for e in events]
        assert "analyzing" in event_names
        assert "retrieving" in event_names
        assert "evidence" in event_names
        assert "generating" in event_names
        assert "checking" in event_names
        assert "answer" in event_names
        assert "done" in event_names

        for ev_name, payload in events:
            msg = f"Sự kiện {ev_name} sai tập khoá: {set(payload.keys())}"
            assert set(payload.keys()) == EXPECTED_EVENT_KEYS[ev_name], msg
            if ev_name == "evidence":
                assert len(payload["chunks"]) > 0
                for chunk in payload["chunks"]:
                    msg = f"Chunk trong evidence sai khoá: {set(chunk.keys())}"
                    assert set(chunk.keys()) == EXPECTED_CHUNK_KEYS, msg

        async def fake_xa_giao(**kwargs: Any) -> Any:
            content = json.dumps(
                {
                    "y_dinh": "xa_giao",
                    "cau_viet_lai": "chào bạn",
                    "cau_hoi_con": [],
                    "loai_phuong_tien": [],
                    "ten_thuong_goi": [],
                },
                ensure_ascii=False,
            )
            return llm_json(
                content,
                model=TEST_PRIMARY_MODEL,
                usage={
                    "prompt_tokens": 10,
                    "completion_tokens": 10,
                    "total_tokens": 20,
                },
                cost=0.0001,
            )

        monkeypatch.setattr(llm, "chat_completion", fake_xa_giao)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            resp_xg = await client.post("/api/chat", json={"question": "chào bạn"})
        assert resp_xg.status_code == 200
        events_xg = _parse_sse(resp_xg.text)
        for ev_name, payload in events_xg:
            assert set(payload.keys()) == EXPECTED_EVENT_KEYS[ev_name]

        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            resp_ref = await client.post("/api/chat", json={"question": "a" * 600})
        assert resp_ref.status_code == 200
        events_ref = _parse_sse(resp_ref.text)
        assert [e[0] for e in events_ref] == ["refusal", "done"]
        for ev_name, payload in events_ref:
            assert set(payload.keys()) == EXPECTED_EVENT_KEYS[ev_name]
        assert events_ref[0][1]["reason"] == "vuot_tran_do_dai"

        budget_mgr = BudgetManager()
        budget_mgr.record_cost(2.0)
        app_budget = create_app(
            retriever=retriever,
            budget_manager=budget_mgr,
            guest_ip_secret=TEST_SECRET,
            llm_model=TEST_PRIMARY_MODEL,
        )
        transport_budget = ASGITransport(app=app_budget)
        async with httpx.AsyncClient(
            transport=transport_budget, base_url="http://test"
        ) as client:
            resp_bg = await client.post("/api/chat", json={"question": "vượt đèn đỏ"})
        assert resp_bg.status_code == 200
        events_bg = _parse_sse(resp_bg.text)
        assert [e[0] for e in events_bg] == ["refusal", "done"]
        for ev_name, payload in events_bg:
            assert set(payload.keys()) == EXPECTED_EVENT_KEYS[ev_name]
        assert events_bg[0][1]["status"] == "budget"
        assert events_bg[0][1]["reason"] == "het_ngan_sach"

    asyncio.run(_test())


def test_evidence_bang_chung_co_cau_truc_tren_artifact_that(monkeypatch):
    """Test 13 (P4-16): evidence có đủ trường cấu trúc trên artifact thật.

    - Một chunk có effective ⇒ có ngày (151/2024/NĐ-CP có 2025-01-01).
    - Chunk có Ghi chú hiệu lực ⇒ ghi chú nằm ở đúng chunk đó (Điều 17).
    - Địa chỉ tách trường Điều/Khoản/Điểm khớp logic display.py.
    - Thiếu dữ liệu thì để null, không bịa.
    """

    async def _test():
        _setup_fake_llm(monkeypatch)
        db = _MockDBConn()
        retriever = Retriever.build(sources={})
        app = create_app(
            retriever=retriever,
            db_conn=db,
            guest_ip_secret=TEST_SECRET,
            llm_model=TEST_PRIMARY_MODEL,
        )
        transport = ASGITransport(app=app)

        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            resp = await client.post("/api/chat", json={"question": "vượt đèn đỏ"})
        assert resp.status_code == 200
        events = _parse_sse(resp.text)
        evidence_event = [e[1] for e in events if e[0] == "evidence"][0]

        chunks = evidence_event["chunks"]
        assert len(chunks) > 0

        # Kiểm tra chunk 151/2024/NĐ-CP:Điều17 (có ngày hiệu lực và có ghi chú sửa đổi)
        chunk_151 = next(
            (c for c in chunks if c["chunk_id"] == "151/2024/NĐ-CP:Điều17"), None
        )
        assert chunk_151 is not None, "Phải tìm thấy chunk 151 Điều 17"
        assert chunk_151["ngay_hieu_luc"] == "2025-01-01"
        assert chunk_151["doc_id"] == "151/2024/NĐ-CP"
        assert chunk_151["so_hieu"] == "151/2024/NĐ-CP"
        assert chunk_151["loai_van_ban"] == "Nghị định"
        assert chunk_151["nhan"] == "Nghị định 151/2024/NĐ-CP"
        assert chunk_151["dieu"] == "Điều 17"
        assert chunk_151["khoan"] is None
        assert chunk_151["diem"] is None
        assert chunk_151["hieu_luc"] == "bi_sua_doi"
        assert len(chunk_151["ghi_chu"]) > 0
        assert any("sửa đổi" in msg for msg in chunk_151["ghi_chu"])

        # Kiểm tra chunk không có ghi chú (ví dụ 236/2026/NĐ-CP:Điều6)
        chunk_236 = next(
            (c for c in chunks if c["chunk_id"] == "236/2026/NĐ-CP:Điều6"), None
        )
        if chunk_236 is not None:
            assert chunk_236["ghi_chu"] == []
            assert chunk_236["ngay_hieu_luc"] == "2026-07-01"
            assert chunk_236["dieu"] == "Điều 6"
            assert chunk_236["khoan"] is None

    asyncio.run(_test())


def test_error_khong_lo_chi_tiet_noi_bo_va_trace_giu_nguyen(monkeypatch):
    """Test 14 (P4-16): error không lộ exception gốc; trace giữ chi tiết."""

    async def _test():
        _setup_fake_llm(monkeypatch)
        db = _MockDBConn()

        retriever = Retriever.build(sources={})
        secret_error_retrieval = "SecretInternalDatabaseConnectionFailure_4048"

        def failing_search(*args: Any, **kwargs: Any) -> Any:
            raise ConnectionError(secret_error_retrieval)

        retriever.search = failing_search

        app = create_app(
            retriever=retriever,
            db_conn=db,
            guest_ip_secret=TEST_SECRET,
            llm_model=TEST_PRIMARY_MODEL,
        )
        transport = ASGITransport(app=app)

        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            resp = await client.post("/api/chat", json={"question": "hỏi luật"})
        assert resp.status_code == 200
        events = _parse_sse(resp.text)
        error_event = [e[1] for e in events if e[0] == "error"][0]

        assert error_event["message"] == SAMPLE_LOI
        assert error_event["reason"] == "loi_truy_hoi"
        assert secret_error_retrieval not in error_event["message"]
        assert "ConnectionError" not in error_event["message"]

        # Trace trong DB giữ nguyên tên exception và thông điệp lỗi gốc
        assert len(db.traces) == 1
        tr = db.traces[0]
        assert tr["status"] == "error"
        assert secret_error_retrieval in tr["detail"]["error"]
        assert "ConnectionError" in tr["detail"]["error"]

        retriever_ok = Retriever.build(sources={})
        secret_error_llm = "SecretLLMAPIKeyQuotaExhausted_9988"

        async def fake_llm_failing(**kwargs: Any) -> Any:
            messages = kwargs.get("messages", [])
            system = messages[0]["content"] if messages else ""
            is_analyzer = (
                "analyzer" in str(kwargs.get("response_format", ""))
                or "y_dinh" in system
            )
            if is_analyzer:
                content = json.dumps(
                    {
                        "y_dinh": "hoi_luat",
                        "cau_viet_lai": "câu viết lại",
                        "cau_hoi_con": [],
                        "loai_phuong_tien": [],
                        "ten_thuong_goi": [],
                    },
                    ensure_ascii=False,
                )
                return llm_json(
                    content,
                    model=TEST_PRIMARY_MODEL,
                    usage={
                        "prompt_tokens": 10,
                        "completion_tokens": 10,
                        "total_tokens": 20,
                    },
                    cost=0.0001,
                )
            raise RuntimeError(secret_error_llm)

        monkeypatch.setattr(llm, "chat_completion", fake_llm_failing)
        db2 = _MockDBConn()
        app2 = create_app(
            retriever=retriever_ok,
            db_conn=db2,
            guest_ip_secret=TEST_SECRET,
            llm_model=TEST_PRIMARY_MODEL,
        )
        transport2 = ASGITransport(app=app2)

        async with httpx.AsyncClient(
            transport=transport2, base_url="http://test"
        ) as client:
            resp2 = await client.post("/api/chat", json={"question": "hỏi luật"})
        assert resp2.status_code == 200
        events2 = _parse_sse(resp2.text)
        error_event2 = [e[1] for e in events2 if e[0] == "error"][0]

        assert error_event2["message"] == SAMPLE_LOI
        assert error_event2["reason"] == "loi_sinh"
        assert secret_error_llm not in error_event2["message"]
        assert "RuntimeError" not in error_event2["message"]

        # Trace trong DB giữ nguyên tên exception và thông điệp lỗi gốc
        assert len(db2.traces) == 1
        tr2 = db2.traces[0]
        assert tr2["status"] == "error"
        assert secret_error_llm in tr2["detail"]["error"]
        assert "RuntimeError" in tr2["detail"]["error"]

    asyncio.run(_test())
