"""FastAPI Application: SSE chat endpoint, LiteLLM Router, ngân sách, trace, feedback.

- Endpoint POST /api/chat: SSE hỏi–đáp qua Queue riêng từng request
  (ADR-0005, ADR-0011).
- Truy hồi trong threadpool với khoá toàn cục quanh suy luận model.
- LiteLLM Router (ADR-0022): model chính + fallback theo thứ tự khi 429/timeout/5xx.
- Lớp 1 phòng thủ injection (ADR-0025): trần độ dài câu hỏi (mặc định 500 ký tự),
  ghi nhận chan_boi=1.
- Trần ngân sách toàn cục/ngày ($1/ngày, env).
- Giới hạn guest: 20 câu/giờ/IP; chỉ tin CF-Connecting-IP khi bật BEHIND_CLOUDFLARE.
- Endpoint POST /api/feedback: ghi 👍/👎 và ghi chú vào DB.
- Endpoint GET /api/corpus: thông tin Bản corpus cho badge.
"""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
import json
import logging
import os
import threading
import time
from typing import Any

from fastapi import FastAPI, HTTPException, Request, Response, status
from fastapi.responses import StreamingResponse
import psycopg

from traffic_law_chatbot.answer.turn import TurnResult, answer_turn
from traffic_law_chatbot.api import config
from traffic_law_chatbot.api.budget import BudgetManager
from traffic_law_chatbot.api.rate_limit import GuestRateLimiter, get_client_ip, hmac_ip
from traffic_law_chatbot.api.router import setup_llm_router
from traffic_law_chatbot.api.schemas import (
    ChatRequest,
    CorpusInfoResponse,
    FeedbackRequest,
)
from traffic_law_chatbot.db import app as db_app
from traffic_law_chatbot.db.dsn import dsn_from_env
from traffic_law_chatbot.retrieval import startup
from traffic_law_chatbot.retrieval.retriever import Retriever

logger = logging.getLogger(__name__)

THONG_BAO_LOP_1 = (
    "Câu hỏi vượt quá giới hạn độ dài cho phép (tối đa 500 ký tự). "
    "Bạn vui lòng rút ngắn câu hỏi nhé."
)
THONG_BAO_HET_NGAN_SACH = (
    "Hệ thống đã đạt giới hạn ngân sách sử dụng hôm nay. Bạn vui lòng quay lại sau nhé."
)


def _format_sse(event_name: str, payload: dict[str, Any]) -> str:
    """Format một sự kiện Server-Sent Events."""
    return f"event: {event_name}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"


def create_app(
    *,
    retriever: Retriever | None = None,
    budget_manager: BudgetManager | None = None,
    rate_limiter: GuestRateLimiter | None = None,
    db_conn: Any | None = None,
) -> FastAPI:
    """Factory tạo FastAPI application."""

    _budget_manager = budget_manager or BudgetManager()
    _rate_limiter = rate_limiter or GuestRateLimiter()
    _model_inference_lock = threading.Lock()
    _semaphore: asyncio.Semaphore | None = None

    primary_model = config.get_llm_model()
    fallback_models = config.get_fallback_models()
    setup_llm_router(primary_model, fallback_models)

    if retriever is not None:
        original_search = retriever.search

        def _locked_search(*args: Any, **kwargs: Any) -> Any:
            with _model_inference_lock:
                return original_search(*args, **kwargs)

        retriever.search = _locked_search

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        nonlocal retriever, db_conn, _semaphore
        setup_llm_router(config.get_llm_model(), config.get_fallback_models())

        max_concurrent = config.get_max_concurrent()
        _semaphore = asyncio.Semaphore(max_concurrent)
        app.state.semaphore = _semaphore

        if retriever is None:
            _profile = os.environ.get("RETRIEVAL_PROFILE", "mac_dinh")
            try:
                retriever = Retriever.build(sources=startup.LIVE_SOURCES)
            except Exception as e:
                logger.warning("Không thể khởi tạo Retriever với LIVE_SOURCES: %s", e)
                retriever = Retriever.build(sources={})

            original_search = retriever.search

            def _locked_search_live(*args: Any, **kwargs: Any) -> Any:
                with _model_inference_lock:
                    return original_search(*args, **kwargs)

            retriever.search = _locked_search_live

        app.state.retriever = retriever

        if db_conn is None:
            try:
                db_conn = psycopg.connect(dsn_from_env(), autocommit=True)
                _budget_manager.sync_from_db(db_conn)
            except Exception as exc:
                logger.warning("PostgreSQL không khả dụng: %s", exc)
                db_conn = None

        app.state.db_conn = db_conn
        yield

        if db_conn is not None:
            try:
                db_conn.close()
            except Exception:
                pass

    app = FastAPI(
        title="Traffic Law Chatbot API",
        description="Chatbot hỏi–đáp pháp luật giao thông đường bộ Việt Nam",
        lifespan=lifespan,
    )

    app.state.budget_manager = _budget_manager
    app.state.rate_limiter = _rate_limiter
    app.state.retriever = retriever
    app.state.db_conn = db_conn

    def _get_semaphore() -> asyncio.Semaphore:
        sem = getattr(app.state, "semaphore", None)
        if sem is None:
            sem = asyncio.Semaphore(config.get_max_concurrent())
            app.state.semaphore = sem
        return sem

    def _try_insert_trace(
        status_str: str,
        latency_ms: int,
        intent: str | None,
        ip_hmac_bytes: bytes,
        degraded: bool,
        cost_usd: float,
        detail: dict,
    ) -> int | None:
        conn = app.state.db_conn
        if conn is None:
            return None
        try:
            return db_app.insert_trace(
                conn,
                status=status_str,
                latency_ms=latency_ms,
                intent=intent,
                account_id=None,
                ip_hmac=ip_hmac_bytes,
                degraded=degraded,
                cost_usd=cost_usd,
                detail=detail,
            )
        except Exception as exc:
            logger.warning("Ghi trace vào DB thất bại: %s", exc)
            return None

    @app.post("/api/chat")
    @app.post("/api/v1/chat")
    async def chat_sse(chat_req: ChatRequest, request: Request) -> Response:
        sem = _get_semaphore()

        # 1. Giới hạn tối đa N request đồng thời (mặc định 6). Nếu hết chỗ ⇒ 429
        if sem.locked():
            return Response(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content=json.dumps({"detail": "Hệ thống đang bận"}),
                media_type="application/json",
            )

        # 2. Xác định IP và kiểm tra hạn mức guest (20 câu/giờ/IP)
        client_ip = get_client_ip(
            request.headers,
            request.client.host if request.client else None,
            behind_cloudflare=config.is_behind_cloudflare(),
        )
        if not app.state.rate_limiter.check_and_record(
            client_ip, limit=config.get_guest_limit()
        ):
            return Response(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content=json.dumps({"detail": "Vượt quá giới hạn câu hỏi"}),
                media_type="application/json",
            )

        question = chat_req.question
        ip_hmac_bytes = hmac_ip(client_ip, config.get_guest_ip_secret())

        # 3. Lớp 1 phòng thủ injection: trần độ dài câu hỏi (ADR-0025, trần 500 ký tự)
        max_q_len = config.get_max_question_length()
        if len(question) > max_q_len:
            detail = {
                "chan_boi": 1,
                "cau_hoi_tho": question,
                "error": "vuot_tran_do_dai",
            }
            _try_insert_trace(
                status_str="refusal",
                latency_ms=0,
                intent="ngoai_pham_vi",
                ip_hmac_bytes=ip_hmac_bytes,
                degraded=False,
                cost_usd=0.0,
                detail=detail,
            )

            async def stream_blocked():
                yield _format_sse(
                    "refusal", {"text": THONG_BAO_LOP_1, "status": "refusal"}
                )
                yield _format_sse("done", {"status": "refusal"})

            return StreamingResponse(
                stream_blocked(),
                media_type="text/event-stream",
                headers={
                    "Cache-Control": "no-cache",
                    "Connection": "keep-alive",
                    "X-Accel-Buffering": "no",
                },
            )

        # 4. Kiểm tra trần ngân sách toàn cục theo ngày ($1/ngày)
        if app.state.budget_manager.is_exceeded(config.get_daily_budget()):
            detail = {
                "cau_hoi_tho": question,
                "budget_exceeded": True,
            }
            _try_insert_trace(
                status_str="budget",
                latency_ms=0,
                intent=None,
                ip_hmac_bytes=ip_hmac_bytes,
                degraded=False,
                cost_usd=0.0,
                detail=detail,
            )

            async def stream_budget_exceeded():
                yield _format_sse(
                    "refusal", {"text": THONG_BAO_HET_NGAN_SACH, "status": "budget"}
                )
                yield _format_sse("done", {"status": "budget"})

            return StreamingResponse(
                stream_budget_exceeded(),
                media_type="text/event-stream",
                headers={
                    "Cache-Control": "no-cache",
                    "Connection": "keep-alive",
                    "X-Accel-Buffering": "no",
                },
            )

        # 5. Xử lý hỏi đáp SSE với Queue riêng mỗi request
        parsed_history: list[tuple[str, str]] = []
        for item in chat_req.history:
            if len(item) >= 2:
                parsed_history.append((str(item[0]), str(item[1])))

        queue: asyncio.Queue[tuple[str, dict[str, Any]]] = asyncio.Queue()

        def on_event(name: str, payload: dict[str, Any]) -> None:
            queue.put_nowait((name, payload))

        current_retriever = app.state.retriever
        if current_retriever is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Retriever chưa sẵn sàng",
            )

        await sem.acquire()

        async def run_turn_task() -> TurnResult:
            try:
                return await answer_turn(
                    question,
                    parsed_history,
                    retriever=current_retriever,
                    on_event=on_event,
                )
            except Exception as exc:
                logger.exception("Lỗi khi xử lý answer_turn: %s", exc)
                on_event("error", {"message": f"{type(exc).__name__}: {exc}"})
                on_event("done", {"status": "error"})
                raise exc

        task = asyncio.create_task(run_turn_task())
        timeout_sec = config.get_request_timeout()

        async def sse_event_stream():
            started_at = time.perf_counter()
            try:
                while True:
                    elapsed = time.perf_counter() - started_at
                    remaining = max(0.1, timeout_sec - elapsed)
                    try:
                        event_name, payload = await asyncio.wait_for(
                            queue.get(), timeout=remaining
                        )
                    except asyncio.TimeoutError:
                        on_event("error", {"message": f"Timeout {timeout_sec} s"})
                        on_event("done", {"status": "error"})
                        msg = f"Timeout {timeout_sec} s"
                        yield _format_sse("error", {"message": msg})
                        yield _format_sse("done", {"status": "error"})
                        task.cancel()
                        break

                    yield _format_sse(event_name, payload)
                    if event_name == "done":
                        break

                try:
                    turn_res = await asyncio.wait_for(task, timeout=2.0)
                    cost = turn_res.trace.get("chi_phi", {}).get("total_usd", 0.0)
                    app.state.budget_manager.record_cost(cost)
                    _try_insert_trace(
                        status_str=turn_res.status,
                        latency_ms=int(turn_res.trace.get("ms", {}).get("total", 0)),
                        intent=turn_res.trace.get("y_dinh"),
                        ip_hmac_bytes=ip_hmac_bytes,
                        degraded=(
                            turn_res.evidence.degraded
                            if turn_res.evidence
                            else False
                        ),
                        cost_usd=cost or 0.0,
                        detail=turn_res.trace,
                    )
                except Exception as e:
                    logger.debug("Không thể lấy TurnResult để ghi trace: %s", e)

            finally:
                sem.release()

        return StreamingResponse(
            sse_event_stream(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    @app.post("/api/feedback")
    async def submit_feedback(fb_req: FeedbackRequest) -> dict[str, Any]:
        if fb_req.rating not in (-1, 1):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Rating phải là 1 (hài lòng) hoặc -1 (không hài lòng)",
            )
        conn = app.state.db_conn
        feedback_id = 1
        if conn is not None:
            try:
                feedback_id = db_app.add_feedback(
                    conn, fb_req.trace_id, fb_req.rating, fb_req.note
                )
            except Exception as exc:
                logger.warning("Ghi feedback vào DB thất bại: %s", exc)
        return {"status": "ok", "feedback_id": feedback_id}

    @app.get("/api/corpus", response_model=CorpusInfoResponse)
    @app.get("/api/corpus/info", response_model=CorpusInfoResponse)
    async def get_corpus_info() -> CorpusInfoResponse:
        retriever_obj = app.state.retriever
        corpus_code = (
            retriever_obj.corpus_code
            if retriever_obj
            else "2026-10-08@bfc575b04422"
        )
        return CorpusInfoResponse(
            corpus_code=corpus_code,
            num_documents=50,
            date="2026-10-08",
        )

    return app


app = create_app()
