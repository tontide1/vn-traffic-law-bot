"""Kiểm thử API FastAPI, SSE, Router, ngân sách, rate limit, trace và feedback.

Ticket P4-07:
Các ca kiểm thử:
1. Test luồng trọn vẹn: SSE đúng thứ tự, answer một lần sau checking, trace ghi đủ.
2. Hai request song song không lẫn sự kiện (Queue riêng).
3. Vượt trần ngày → từ chối, không gọi LLM.
4. Guest rate limit 20 câu/giờ; cờ Cloudflare tắt thì CF-Connecting-IP giả không đổi IP.
5. Timeout và 429 khi quá N request đồng thời.
6. Lớp 1 (ADR-0025): trần độ dài câu hỏi, ghi chan_boi=1 trong trace, không gọi LLM.
7. Model chính trả 429 → Router chuyển sang dự phòng, trace ghi model dự phòng.
8. Feedback endpoint và Corpus info endpoint.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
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
from traffic_law_chatbot.retrieval.retriever import Evidence, EvidenceChunk

FIXTURE = Path(__file__).parent / "fixtures" / "p4-citation" / "chunks.jsonl"
CORPUS = "2026-10-08@bfc575b04422"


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


class _MockRetriever:
    """Retriever giả nạp fixture chunks thật."""

    corpus_code = CORPUS
    address = None

    def __init__(self, degraded: bool = False, delay: float = 0.0) -> None:
        rows = [json.loads(line) for line in FIXTURE.read_text().splitlines()]
        self.delay = delay
        self.evidence = Evidence(
            chunks=tuple(
                EvidenceChunk(
                    chunk_id=row["chunk_id"],
                    provision_id=row["provision_id"],
                    doc_id=row["doc_id"],
                    address=row["provision_id"],
                    text=row["text"],
                    status=row["status"],
                    via=tuple(row["via"]),
                    step="bm25",
                    rank=i,
                )
                for i, row in enumerate(rows, 1)
            ),
            degraded=degraded,
            degraded_reason="Chế độ hạn chế" if degraded else None,
            trace={"corpus": CORPUS, "variant": "b2s1s3a", "config_hash": "a" * 16},
        )

    def search(self, query: Any, config: Any = None) -> Evidence:
        if self.delay > 0:
            import time

            time.sleep(self.delay)
        return self.evidence


class _MockDBConn:
    """Mock database connection để kiểm tra trace và feedback."""

    def __init__(self) -> None:
        self.traces: list[dict[str, Any]] = []
        self.feedback: list[dict[str, Any]] = []

    def cursor(self, *args: Any, **kwargs: Any):
        class _Cursor:
            def __init__(self, parent: _MockDBConn) -> None:
                self.parent = parent

            def __enter__(self):
                return self

            def __exit__(self, *exc: Any):
                pass

            def execute(self, query: str, params: Any = None):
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
    answer_text: str = "Phạt 4.000.000 đồng đến 6.000.000 đồng [2].",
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
            model=kwargs.get("model", "mock-model"),
            usage={"prompt_tokens": 50, "completion_tokens": 30, "total_tokens": 80},
            _hidden_params={"response_cost": 0.0001},
        )

    monkeypatch.setattr(litellm, "acompletion", fake_acompletion)
    return calls


@pytest.fixture(autouse=True)
def _cleanup_router():
    yield
    restore_original_acompletion()


def test_luong_tron_ven_sse_va_trace(monkeypatch):
    """Test 1: SSE đúng thứ tự, answer một lần sau checking, trace ghi đủ."""

    async def _test():
        _setup_fake_llm(monkeypatch)
        db = _MockDBConn()
        retriever = _MockRetriever()
        app = create_app(retriever=retriever, db_conn=db)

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

        answer_data = events[answer_idx][1]
        assert answer_data["status"] == "answer"
        assert "Phạt 4.000.000 đồng" in answer_data["text"]

        assert len(db.traces) == 1
        tr = db.traces[0]
        assert tr["status"] == "answer"
        assert tr["intent"] == "hoi_luat"
        assert tr["detail"]["corpus"] == CORPUS
        assert tr["detail"]["so_chunk"] > 0
        assert "generations" in tr["detail"]
        assert tr["detail"]["generations"][0]["kiem"]["dat_cong"] is True

    asyncio.run(_test())


def test_hai_request_song_song_khong_lan_su_kien(monkeypatch):
    """Test 2: Hai request song song không lẫn sự kiện (Queue riêng)."""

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
                intent_data = {
                    "y_dinh": "hoi_luat",
                    "cau_viet_lai": "câu hỏi",
                    "cau_hoi_con": [],
                    "loai_phuong_tien": [],
                    "ten_thuong_goi": [],
                }
                content = json.dumps(intent_data)
            else:
                if "REQ_A" in user_content:
                    content = "Đáp án riêng cho REQ_A [2]."
                else:
                    content = "Đáp án riêng cho REQ_B [2]."

            msg = SimpleNamespace(content=content)
            choice = SimpleNamespace(message=msg)
            return SimpleNamespace(
                choices=[choice],
                model="mock-model",
                usage={"total_tokens": 50},
                _hidden_params={"response_cost": 0.0001},
            )

        monkeypatch.setattr(litellm, "acompletion", fake_acompletion)

        retriever = _MockRetriever()
        app = create_app(retriever=retriever)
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
    """Test 3: Vượt trần ngày → từ chối, không gọi LLM."""

    async def _test():
        calls = _setup_fake_llm(monkeypatch)
        budget = BudgetManager()
        budget.reset(initial_spent=1.5)

        db = _MockDBConn()
        retriever = _MockRetriever()
        app = create_app(retriever=retriever, budget_manager=budget, db_conn=db)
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
        assert refusal_data["status"] == "budget"
        assert "ngân sách" in refusal_data["text"]

        assert len(calls) == 0

        assert len(db.traces) == 1
        assert db.traces[0]["status"] == "budget"

    asyncio.run(_test())


def test_guest_rate_limit_va_cloudflare(monkeypatch):
    """Test 4: Rate limit guest và xử lý Cloudflare header."""

    async def _test():
        _setup_fake_llm(monkeypatch)
        rate_limiter = GuestRateLimiter()
        retriever = _MockRetriever()
        app = create_app(retriever=retriever, rate_limiter=rate_limiter)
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
    """Test 5: Trả về 429 khi quá N request đồng thời."""

    async def _test():
        _setup_fake_llm(monkeypatch)
        monkeypatch.setenv("MAX_CONCURRENT_REQUESTS", "2")

        retriever = _MockRetriever(delay=0.3)
        app = create_app(retriever=retriever)
        transport = ASGITransport(app=app)

        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            task1 = asyncio.create_task(
                client.post("/api/chat", json={"question": "1"})
            )
            task2 = asyncio.create_task(
                client.post("/api/chat", json={"question": "2"})
            )
            await asyncio.sleep(0.05)

            res3 = await client.post("/api/chat", json={"question": "3"})
            assert res3.status_code == 429

            await asyncio.gather(task1, task2)

    asyncio.run(_test())


def test_lop_1_chan_do_dai_cau_hoi(monkeypatch):
    """Test 6: Lớp 1 (ADR-0025) trần độ dài câu hỏi, ghi chan_boi=1."""

    async def _test():
        calls = _setup_fake_llm(monkeypatch)
        monkeypatch.setenv("MAX_QUESTION_LENGTH", "100")
        db = _MockDBConn()
        retriever = _MockRetriever()
        app = create_app(retriever=retriever, db_conn=db)
        transport = ASGITransport(app=app)

        long_question = "Q" * 150

        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            resp = await client.post(
                "/api/chat", json={"question": long_question}
            )

        assert resp.status_code == 200
        events = _parse_sse(resp.text)
        event_names = [e[0] for e in events]

        assert "refusal" in event_names
        refusal_data = [e[1] for e in events if e[0] == "refusal"][0]
        assert "Câu hỏi vượt quá giới hạn độ dài" in refusal_data["text"]

        assert len(calls) == 0

        assert len(db.traces) == 1
        tr = db.traces[0]
        assert tr["status"] == "refusal"
        assert tr["detail"]["chan_boi"] == 1
        assert tr["detail"]["error"] == "vuot_tran_do_dai"

    asyncio.run(_test())


def test_model_chinh_tra_429_router_chuyen_sang_du_phong(monkeypatch):
    """Test 7: Model chính trả 429 → Router chuyển sang dự phòng,
    trace ghi model dự phòng.
    """

    async def _test():
        primary = "openrouter/primary-test"
        fallback = "openrouter/fallback-test"

        monkeypatch.setenv("LLM_MODEL", primary)
        monkeypatch.setenv("LLM_FALLBACK_MODELS", fallback)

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
                content = "Phạt 4.000.000 đồng đến 6.000.000 đồng [2]."

            msg = SimpleNamespace(content=content)
            choice = SimpleNamespace(message=msg)
            return SimpleNamespace(
                choices=[choice],
                model=fallback,
                usage={"total_tokens": 40},
                _hidden_params={"response_cost": 0.0002},
            )

        monkeypatch.setattr(litellm, "acompletion", fake_with_fallback)

        db = _MockDBConn()
        retriever = _MockRetriever()
        app = create_app(retriever=retriever, db_conn=db)
        transport = ASGITransport(app=app)

        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            resp = await client.post(
                "/api/chat", json={"question": "vượt đèn đỏ"}
            )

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

    asyncio.run(_test())


def test_feedback_va_corpus_endpoints():
    """Test 8: Feedback endpoint và Corpus endpoint."""

    async def _test():
        db = _MockDBConn()
        retriever = _MockRetriever()
        app = create_app(retriever=retriever, db_conn=db)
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

            res_cp = await client.get("/api/corpus")
            assert res_cp.status_code == 200
            data = res_cp.json()
            assert data["corpus_code"] == CORPUS
            assert data["num_documents"] == 50

    asyncio.run(_test())
