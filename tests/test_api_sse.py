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
from types import SimpleNamespace
from typing import Any

import httpx
from httpx import ASGITransport
import litellm
import pytest

from traffic_law_chatbot.api.app import create_app
from traffic_law_chatbot.api.budget import BudgetManager
from traffic_law_chatbot.api.rate_limit import GuestRateLimiter
from traffic_law_chatbot.api.router import restore_original_acompletion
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
    """Mock database connection để kiểm tra trace và feedback."""

    def __init__(self, *, raise_on_insert: bool = False) -> None:
        self.traces: list[dict[str, Any]] = []
        self.feedback: list[dict[str, Any]] = []
        self.raise_on_insert = raise_on_insert

    def cursor(self, *args: Any, **kwargs: Any):
        class _Cursor:
            def __init__(self, parent: _MockDBConn) -> None:
                self.parent = parent

            def __enter__(self):
                return self

            def __exit__(self, *exc: Any):
                pass

            def execute(self, query: str, params: Any = None):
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
                elif "INSERT INTO feedback" in query:
                    self.parent.feedback.append(
                        {
                            "id": len(self.parent.feedback) + 1,
                            "trace_id": params[0],
                            "rating": params[1],
                            "note": params[2],
                        }
                    )

            def fetchone(self):
                return (len(self.parent.traces) or 1,)

        return _Cursor(self)


def _setup_fake_llm(
    monkeypatch,
    *,
    answer_text: str = (
        "Người tham gia giao thông phải tuân thủ tín hiệu đèn giao thông [1]."
    ),
):
    """Thiết lập LLM giả trả JSON analyzer và văn bản generator."""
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

        msg = SimpleNamespace(content=content)
        choice = SimpleNamespace(message=msg)
        return SimpleNamespace(
            choices=[choice],
            model=kwargs.get("model", TEST_PRIMARY_MODEL),
            usage={"prompt_tokens": 50, "completion_tokens": 30, "total_tokens": 80},
            _hidden_params={"response_cost": 0.0001},
        )

    monkeypatch.setattr(litellm, "acompletion", fake_acompletion)
    monkeypatch.setattr(
        litellm,
        "completion_cost",
        lambda completion_response=None, **kwargs: 0.0001,
    )
    return calls


@pytest.fixture(autouse=True)
def _cleanup_router():
    yield
    restore_original_acompletion()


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
        assert "Timeout" in error_event["message"]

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

            msg = SimpleNamespace(content=content)
            choice = SimpleNamespace(message=msg)
            return SimpleNamespace(
                choices=[choice],
                model=TEST_PRIMARY_MODEL,
                usage={"total_tokens": 50},
                _hidden_params={"response_cost": 0.0001},
            )

        monkeypatch.setattr(litellm, "acompletion", fake_acompletion)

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

            res_b_ok = await client.post(
                "/api/chat",
                json={"question": "hỏi"},
                headers={"CF-Connecting-IP": "2.2.2.2"},
            )
            assert res_b_ok.status_code == 200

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
            msg = SimpleNamespace(
                content=(
                    "Người tham gia giao thông phải tuân thủ tín hiệu đèn"
                    " giao thông [1]."
                )
            )
            return SimpleNamespace(
                choices=[SimpleNamespace(message=msg)],
                model=TEST_PRIMARY_MODEL,
                usage={"total_tokens": 50},
                _hidden_params={"response_cost": 0.0001},
            )

        monkeypatch.setattr(litellm, "acompletion", slow_acompletion)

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
                raise litellm.RateLimitError(
                    message="Rate limit exceeded",
                    model=primary,
                    llm_provider="openrouter",
                )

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

            msg = SimpleNamespace(content=content)
            choice = SimpleNamespace(message=msg)
            return SimpleNamespace(
                choices=[choice],
                model="provider-returned-internal-model",
                usage={"total_tokens": 40},
                _hidden_params={"response_cost": 0.0002},
            )

        monkeypatch.setattr(litellm, "acompletion", fake_with_fallback)
        monkeypatch.setattr(
            litellm,
            "completion_cost",
            lambda completion_response=None, **kwargs: 0.0002,
        )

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
        # 1. Có DB và feedback hợp lệ ⇒ 200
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

            # Rating sai ⇒ 400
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
            # Rỗng
            res1 = await client.post("/api/chat", json={"question": ""})
            assert res1.status_code == 422

            # Chỉ khoảng trắng
            res2 = await client.post("/api/chat", json={"question": "   \n  "})
            assert res2.status_code == 422

    asyncio.run(_test())
