"""FastAPI Application: SSE chat, ngân sách, trace, feedback.

Ticket P4-07:
- Endpoint POST /api/chat: SSE hỏi–đáp qua Queue riêng từng request
  (ADR-0005, ADR-0011).
- run_turn_task quản lý trọn vẹn vòng đời: semaphore, timeout, ghi trace, cộng chi phí,
  và tự phát sự kiện `done` kèm `trace_id` (B1, B2, M1, M2).
- Truy hồi trong threadpool với khoá toàn cục quanh suy luận model (ADR-0005).
- Chuyển model dự phòng (`LLM_FALLBACK_MODELS`) nằm ở `answer/llm.py` (ADR-0022).
- Lớp 1 phòng thủ injection (ADR-0025): trần độ dài câu hỏi, chan_boi=1.
- Trần ngân sách toàn cục theo ngày ($1/ngày, env).
- Giới hạn guest: 20 câu/giờ/IP; chỉ tin CF-Connecting-IP khi bật BEHIND_CLOUDFLARE.
- Endpoint POST /api/feedback: ghi 👍/👎 và ghi chú vào DB.

Ticket P4-09: tài khoản (router `api/auth.py`) thay hạn mức IP bằng hạn mức theo ngày,
lấy lịch sử từ PG (bỏ `history` client gửi) và lưu từng lượt vào hội thoại.
"""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
import json
import logging
import threading
import time
from typing import Any

from fastapi import FastAPI, HTTPException, Request, Response, status
from fastapi.responses import StreamingResponse
import psycopg

from traffic_law_chatbot.answer import jev
from traffic_law_chatbot.answer.turn import SAMPLE_LOI, TurnResult, answer_turn
from traffic_law_chatbot.api import (
    admin,
    admin_session,
    auth,
    config,
    documents,
    health,
    settings,
)
from traffic_law_chatbot.api.budget import BudgetManager
from traffic_law_chatbot.api.rate_limit import GuestRateLimiter, get_client_ip, hmac_ip
from traffic_law_chatbot.api.schemas import (
    ChatRequest,
    CitationReportRequest,
    FeedbackRequest,
)
from traffic_law_chatbot.db import app as db_app
from traffic_law_chatbot.db import migrate
from traffic_law_chatbot.db.dsn import dsn_from_env
from traffic_law_chatbot.retrieval import startup
from traffic_law_chatbot.retrieval.retriever import Retriever

logger = logging.getLogger(__name__)

HISTORY_TURNS = 6
_HISTORY_STATUSES = ("answer", "answer_warning")
# Câu báo lỗi cấu hình (thiếu khoá OpenRouter) — UI hiển thị nguyên văn thay câu lỗi
# hệ thống chung, để admin biết phải vào tab Cấu hình.
THIEU_KHOA_OPENROUTER = (
    "Hệ thống chưa có khoá OpenRouter. Quản trị viên vào tab Cấu hình để nhập khoá."
)


def _format_sse(event_name: str, payload: dict[str, Any]) -> str:
    """Format một sự kiện Server-Sent Events."""
    return f"event: {event_name}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"


# Comment SSE: client bỏ qua (frontend/src/lib/sse.ts), nên không đổi hợp đồng event
# và không lọt saved_events. Dùng làm keep-alive khi stream im (vé p8/09).
SSE_PING = ": ping\n\n"

_SSE_HEADERS = {
    "Cache-Control": "no-cache",
    "Connection": "keep-alive",
    "X-Accel-Buffering": "no",
}


def create_app(
    *,
    retriever: Retriever | None = None,
    budget_manager: BudgetManager | None = None,
    rate_limiter: GuestRateLimiter | None = None,
    guest_ip_secret: bytes | None = None,
    db_conn: Any | None = None,
    llm_model: str | None = None,
    fallback_models: list[str] | None = None,
    jev_gate: jev.JevGate | None = None,
    jwt_secret: bytes | None = None,
) -> FastAPI:
    """Factory tạo FastAPI application (B3: không tạo app ở cấp module)."""

    _budget_manager = budget_manager or BudgetManager()
    _rate_limiter = rate_limiter or GuestRateLimiter()
    _semaphore: asyncio.Semaphore | None = None

    # Kiểm tra cấu hình bắt buộc (B4, B5)
    _secret = config.get_guest_ip_secret(explicit=guest_ip_secret)
    _primary_model = config.get_llm_model(explicit=llm_model)
    _fallbacks = config.get_fallback_models(explicit=fallback_models)

    # Seam cấu hình (vé p8/03): khoá OpenRouter trong PG. `bind` để `answer/llm.py` +
    # `answer/jev.py` resolve được mà không nhận `conn` xuyên qua mọi lời gọi;
    # lifespan bind lại khi connection mở muộn.
    settings.bind(db_conn)

    retriever_thread_lock = threading.Lock()

    def _wrap_search_with_lock(target_retriever: Retriever) -> None:
        raw_search = target_retriever.search

        def _locked_search(*args: Any, **kwargs: Any) -> Any:
            # Khoá suy luận model khi truy hồi trong threadpool (ADR-0005)
            with retriever_thread_lock:
                return raw_search(*args, **kwargs)

        target_retriever.search = _locked_search

    if retriever is not None:
        _wrap_search_with_lock(retriever)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        nonlocal retriever, db_conn, _semaphore
        max_concurrent = config.get_max_concurrent()
        _semaphore = asyncio.Semaphore(max_concurrent)
        app.state.semaphore = _semaphore

        # Khởi tạo bộ truy hồi nếu chưa được truyền (M3: không nuốt lỗi kiểm Bản corpus)
        if retriever is None:
            retriever = Retriever.build(sources=startup.LIVE_SOURCES)
            _wrap_search_with_lock(retriever)

        app.state.retriever = retriever

        if db_conn is None:
            try:
                db_conn = psycopg.connect(dsn_from_env(), autocommit=True)
                migrate(db_conn)
                _budget_manager.sync_from_db(db_conn)
            except Exception as exc:
                logger.warning("PostgreSQL không khả dụng: %s", exc)
                db_conn = None

        app.state.db_conn = db_conn
        settings.bind(db_conn)
        _current_gate()  # dựng lại nếu khoá trong PG khác bản đã đọc lúc create_app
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
    app.state.guest_ip_secret = _secret
    app.state.jwt_secret = config.get_jwt_secret(explicit=jwt_secret)
    app.state.llm_model = _primary_model
    app.state.llm_fallbacks = _fallbacks
    # Cổng Jev dựng một lần (nạp bộ dựng sẵn + BM25 một lần); tắt mặc định (ADR-0024).
    app.state.jev_gate = jev_gate or jev.from_env()
    # Version của khoá lúc dựng gate; khác version trong DB ⇒ lượt sau dựng lại.
    app.state.jev_gate_version = (
        None if jev_gate is not None else settings.current_version()
    )
    app.state.background_tasks = set()
    app.include_router(auth.router)
    app.include_router(admin_session.router)
    app.include_router(admin.router)
    app.include_router(documents.router)
    app.include_router(health.router)

    def _get_semaphore() -> asyncio.Semaphore:
        sem = getattr(app.state, "semaphore", None)
        if sem is None:
            sem = asyncio.Semaphore(config.get_max_concurrent())
            app.state.semaphore = sem
        return sem

    def _current_gate() -> jev.JevGate | None:
        """Cổng Jev, dựng lại khi `version` của khoá trong PG đổi (không cần restart).

        Cổng nạp bộ câu dựng sẵn + BM25 nên dựng lại mỗi lượt là quá đắt: chỉ so
        `version` (một truy vấn khoá chính) rồi dựng lại khi admin vừa đổi khoá.
        Cổng tiêm từ ngoài (test) thì không bao giờ bị thay.
        """
        if jev_gate is not None:
            return jev_gate
        version = settings.current_version()
        if version != app.state.jev_gate_version:
            app.state.jev_gate = jev.from_env()
            app.state.jev_gate_version = version
            logger.info("Dựng lại cổng Jev: version khoá = %s", version)
        return app.state.jev_gate

    def _try_insert_trace(
        status_str: str,
        latency_ms: int,
        intent: str | None,
        ip_hmac_bytes: bytes,
        degraded: bool,
        cost_usd: float,
        detail: dict,
        account_id: int | None = None,
    ) -> int | None:
        # ponytail: m5 - gọi DB đồng bộ trong handler async, chấp nhận cho v1
        conn = app.state.db_conn
        if conn is None:
            return None
        try:
            return db_app.insert_trace(
                conn,
                status=status_str,
                latency_ms=latency_ms,
                intent=intent,
                account_id=account_id,
                ip_hmac=ip_hmac_bytes,
                degraded=degraded,
                cost_usd=cost_usd,
                detail=detail,
            )
        except Exception as exc:
            logger.warning("Ghi trace vào DB thất bại: %s", exc)
            return None

    def _try_save_turn(
        conversation_id: int | None,
        question: str,
        status_str: str,
        trace_id: int | None,
        events: list[tuple[str, dict[str, Any]]],
    ) -> None:
        """Lưu lượt của tài khoản; `events` là các sự kiện SSE để UI dựng lại lượt."""
        conn = app.state.db_conn
        if conversation_id is None or conn is None:
            return
        answer = next((d.get("text", "") for n, d in events if n == "answer"), "")
        events = [*events, ("done", {"status": status_str, "trace_id": trace_id})]
        try:
            db_app.add_turn(
                conn,
                conversation_id,
                question,
                answer,
                trace_id=trace_id,
                payload={"status": status_str, "events": events},
            )
        except Exception as exc:
            logger.warning("Ghi lượt vào hội thoại thất bại: %s", exc)

    def _account_history(conversation_id: int) -> list[tuple[str, str]]:
        turns = db_app.turns_of(app.state.db_conn, conversation_id)
        return [
            (t["question"], t["answer"])
            for t in turns
            if t.get("answer")
            and (t.get("payload") or {}).get("status") in _HISTORY_STATUSES
        ][-HISTORY_TURNS:]

    def _sse_response(
        sse_queue: asyncio.Queue[tuple[str, dict[str, Any]]],
    ) -> StreamingResponse:
        """Bọc queue sự kiện thành SSE, chèn comment `: ping` khi queue im quá ngưỡng.

        Edge Cloudflare cắt stream khi origin im > 125 s, còn khoảng lặng dài nhất
        của một lượt là độ trễ generator (tới `REQUEST_TIMEOUT_SECONDS`). Ngưỡng đọc
        từ `SSE_HEARTBEAT_SECONDS`. Dùng chung cho mọi nhánh stream (lượt thường,
        blocked, budget, thiếu khoá) để nhánh nào chậm cũng được giữ sống.
        """
        heartbeat = config.get_sse_heartbeat()

        async def stream():
            while True:
                try:
                    event_name, payload = await asyncio.wait_for(
                        sse_queue.get(), timeout=heartbeat
                    )
                except asyncio.TimeoutError:
                    yield SSE_PING
                    continue
                yield _format_sse(event_name, payload)
                if event_name == "done":
                    return

        return StreamingResponse(
            stream(),
            media_type="text/event-stream",
            headers=_SSE_HEADERS,
        )

    def _json_error(code: int, detail: str, err_code: str | None = None) -> Response:
        body: dict[str, Any] = {"detail": detail}
        if err_code:
            body["code"] = err_code
        return Response(
            status_code=code,
            content=json.dumps(body, ensure_ascii=False),
            media_type="application/json",
        )

    @app.post("/api/chat")
    async def chat_sse(chat_req: ChatRequest, request: Request) -> Response:
        sem = _get_semaphore()

        if sem.locked():
            return Response(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content=json.dumps(
                    {"detail": "Hệ thống đang bận", "code": "he_thong_ban"},
                    ensure_ascii=False,
                ),
                media_type="application/json",
            )
        await sem.acquire()

        acquired = True
        try:
            client_ip = get_client_ip(
                request.headers,
                request.client.host if request.client else None,
                behind_cloudflare=config.is_behind_cloudflare(),
                behind_proxy=config.is_behind_proxy(),
            )
            question = chat_req.question.strip()
            account = auth.current_account(request)
            account_id = account["id"] if account else None
            conversation_id: int | None = None

            # 2. Hạn mức: tài khoản theo ngày (PG), guest theo giờ/IP
            # (chỉ tin CF-Connecting-IP khi bật cờ)
            if account is not None:
                conn = app.state.db_conn
                wanted = chat_req.conversation_id
                if wanted is not None and not db_app.owns_conversation(
                    conn, account_id, wanted
                ):
                    sem.release()
                    acquired = False
                    return _json_error(
                        status.HTTP_404_NOT_FOUND, "Không tìm thấy hội thoại"
                    )
                over = db_app.account_turns_today(conn, account_id) >= (
                    config.get_account_limit()
                )
            else:
                over = not app.state.rate_limiter.check_and_record(
                    client_ip, limit=config.get_guest_limit()
                )
            if over:
                sem.release()
                acquired = False
                return _json_error(
                    status.HTTP_429_TOO_MANY_REQUESTS,
                    "Vượt quá giới hạn câu hỏi",
                    "vuot_han_muc",
                )
            if account is not None:
                title = question if len(question) <= 48 else question[:47] + "…"
                conversation_id = chat_req.conversation_id or (
                    db_app.create_conversation(app.state.db_conn, account_id, title)
                )

            ip_hmac_bytes = hmac_ip(client_ip, app.state.guest_ip_secret)

            # 3. Lớp 1: Trần độ dài câu hỏi (ADR-0025, chan_boi=1)
            max_q_len = config.get_max_question_length()
            if len(question) > max_q_len:
                sem.release()
                acquired = False
                detail = {
                    "chan_boi": 1,
                    "cau_hoi_tho": question,
                    "error": "vuot_tran_do_dai",
                }
                # m2: intent=None (analyzer chưa chạy), text="" UI render
                trace_id = _try_insert_trace(
                    status_str="refusal",
                    latency_ms=0,
                    intent=None,
                    ip_hmac_bytes=ip_hmac_bytes,
                    degraded=False,
                    cost_usd=0.0,
                    detail=detail,
                    account_id=account_id,
                )
                refusal = {
                    "text": "",
                    "status": "refusal",
                    "reason": "vuot_tran_do_dai",
                }
                _try_save_turn(
                    conversation_id,
                    question,
                    "refusal",
                    trace_id,
                    [("refusal", refusal)],
                )

                async def stream_blocked():
                    yield _format_sse("refusal", refusal)
                    yield _format_sse(
                        "done",
                        {
                            "status": "refusal",
                            "trace_id": trace_id,
                            "conversation_id": conversation_id,
                        },
                    )

                blocked_events: asyncio.Queue[tuple[str, dict[str, Any]]] = (
                    asyncio.Queue()
                )
                blocked_events.put_nowait(("refusal", refusal))
                blocked_events.put_nowait(
                    (
                        "done",
                        {
                            "status": "refusal",
                            "trace_id": trace_id,
                            "conversation_id": conversation_id,
                        },
                    )
                )
                return _sse_response(blocked_events)

            # 4. Kiểm tra trần ngân sách toàn cục theo ngày ($1/ngày)
            if app.state.budget_manager.is_exceeded(config.get_daily_budget()):
                sem.release()
                acquired = False
                detail = {
                    "cau_hoi_tho": question,
                    "budget_exceeded": True,
                }
                # m2: intent=None, text="" UI render
                trace_id = _try_insert_trace(
                    status_str="budget",
                    latency_ms=0,
                    intent=None,
                    ip_hmac_bytes=ip_hmac_bytes,
                    degraded=False,
                    cost_usd=0.0,
                    detail=detail,
                    account_id=account_id,
                )
                refusal = {"text": "", "status": "budget", "reason": "het_ngan_sach"}
                _try_save_turn(
                    conversation_id,
                    question,
                    "budget",
                    trace_id,
                    [("refusal", refusal)],
                )

                budget_events: asyncio.Queue[tuple[str, dict[str, Any]]] = (
                    asyncio.Queue()
                )
                budget_events.put_nowait(("refusal", refusal))
                budget_events.put_nowait(
                    (
                        "done",
                        {
                            "status": "budget",
                            "trace_id": trace_id,
                            "conversation_id": conversation_id,
                        },
                    )
                )
                return _sse_response(budget_events)

            # Không có khoá OpenRouter ở đâu: báo lỗi cấu hình rõ cho UI, đừng để
            # lượt chết ở tầng LLM với thông báo chung (spec P8 §1).
            if settings.resolve_openrouter_key() is None:
                sem.release()
                acquired = False
                detail = {"cau_hoi_tho": question, "error": "thieu_cau_hinh_khoa"}
                trace_id = _try_insert_trace(
                    status_str="error",
                    latency_ms=0,
                    intent=None,
                    ip_hmac_bytes=ip_hmac_bytes,
                    degraded=False,
                    cost_usd=0.0,
                    detail=detail,
                    account_id=account_id,
                )
                err = {
                    "message": THIEU_KHOA_OPENROUTER,
                    "reason": "thieu_cau_hinh_khoa",
                }
                _try_save_turn(
                    conversation_id, question, "error", trace_id, [("error", err)]
                )

                missing_key_events: asyncio.Queue[tuple[str, dict[str, Any]]] = (
                    asyncio.Queue()
                )
                missing_key_events.put_nowait(("error", err))
                missing_key_events.put_nowait(
                    (
                        "done",
                        {
                            "status": "error",
                            "trace_id": trace_id,
                            "conversation_id": conversation_id,
                        },
                    )
                )
                return _sse_response(missing_key_events)

            parsed_history: list[tuple[str, str]] = []
            if conversation_id is not None and chat_req.conversation_id is not None:
                parsed_history = _account_history(conversation_id)
            elif account is None:
                for item in chat_req.history:
                    if len(item) >= 2:
                        parsed_history.append((str(item[0]), str(item[1])))

            queue: asyncio.Queue[tuple[str, dict[str, Any]]] = asyncio.Queue()
            # Sự kiện có nội dung (không phải tiến trình) để lưu lượt của tài khoản.
            saved_events: list[tuple[str, dict[str, Any]]] = []

            # on_event KHÔNG chuyển tiếp done của lõi;
            # task tự đẩy done kèm trace_id sau khi insert_trace (B1, B2, M1)
            def on_event(name: str, payload: dict[str, Any]) -> None:
                if name in ("evidence", "answer", "refusal"):
                    saved_events.append((name, payload))
                if name != "done":
                    queue.put_nowait((name, payload))

            current_retriever = app.state.retriever
            if current_retriever is None:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Retriever chưa sẵn sàng",
                )

            timeout_sec = config.get_request_timeout()

            # B1, B2, M1, M2: run_turn_task quản lý semaphore, timeout, trace và cost
            async def run_turn_task() -> None:
                try:
                    started = time.perf_counter()
                    turn_res: TurnResult | None = None
                    error_msg: str | None = None
                    is_timeout = False

                    try:
                        turn_res = await asyncio.wait_for(
                            answer_turn(
                                question,
                                parsed_history,
                                retriever=current_retriever,
                                on_event=on_event,
                                model=app.state.llm_model,
                                fallbacks=app.state.llm_fallbacks,
                                jev_gate=_current_gate(),
                            ),
                            timeout=timeout_sec,
                        )
                    except asyncio.TimeoutError:
                        is_timeout = True
                        error_msg = f"Timeout {timeout_sec} s"
                        err = {"message": SAMPLE_LOI, "reason": "timeout"}
                        saved_events.append(("error", err))
                        queue.put_nowait(("error", err))
                    except Exception as exc:
                        error_msg = f"{type(exc).__name__}: {exc}"
                        err = {"message": SAMPLE_LOI, "reason": "loi_he_thong"}
                        saved_events.append(("error", err))
                        queue.put_nowait(("error", err))

                    latency_ms = int((time.perf_counter() - started) * 1000)

                    if turn_res is not None:
                        cost = (
                            turn_res.trace.get("chi_phi", {}).get("total_usd", 0.0)
                        )
                        app.state.budget_manager.record_cost(cost)
                        status_str = turn_res.status
                        intent = turn_res.trace.get("y_dinh")
                        degraded = (
                            turn_res.evidence.degraded
                            if turn_res.evidence
                            else False
                        )
                        detail = turn_res.trace
                    else:
                        status_str = "error"
                        intent = None
                        degraded = False
                        detail = {
                            "error": error_msg,
                            "cau_hoi_tho": question,
                            "timeout": is_timeout,
                            "ms": {"total": latency_ms},
                        }
                        # ponytail: Khi timeout/lỗi giữa chừng, turn_res=None nên
                        # chi phí LLM đã phát sinh tạm thời ghi nhận 0.0; chấp nhận
                        # giới hạn này để giữ cơ chế xử lý lỗi đơn giản.
                        cost = 0.0

                    trace_id = _try_insert_trace(
                        status_str=status_str,
                        latency_ms=latency_ms,
                        intent=intent,
                        ip_hmac_bytes=ip_hmac_bytes,
                        degraded=degraded,
                        cost_usd=cost or 0.0,
                        detail=detail,
                        account_id=account_id,
                    )
                    _try_save_turn(
                        conversation_id, question, status_str, trace_id, saved_events
                    )

                    queue.put_nowait(
                        (
                            "done",
                            {
                                "status": status_str,
                                "trace_id": trace_id,
                                "conversation_id": conversation_id,
                            },
                        )
                    )
                finally:
                    sem.release()

            # Chạy task độc lập trong event loop; giữ tham chiếu tránh GC
            turn_task = asyncio.create_task(run_turn_task())
            app.state.background_tasks.add(turn_task)
            turn_task.add_done_callback(app.state.background_tasks.discard)
            acquired = False

            return _sse_response(queue)
        except Exception:
            if acquired:
                sem.release()
            raise

    @app.post("/api/citation-reports")
    async def submit_citation_report(report: CitationReportRequest) -> dict[str, Any]:
        """Báo lỗi một trích dẫn: ghi vào `feedback` với `kind = 'citation'`.

        Cột `kind` thêm ở migration 007.

        Không cần đăng nhập (như `/api/feedback`): guest cũng có trace_id của lượt mình
        vừa hỏi. `chunk_id` phải nằm trong evidence **đã lưu của trace** — đây là chỗ
        chặn báo lỗi bịa hoặc báo lỗi trích dẫn của lượt người khác.
        """
        conn = app.state.db_conn
        if conn is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Dịch vụ cơ sở dữ liệu không khả dụng",
            )
        trace = db_app.trace_by_id(conn, report.trace_id)
        if trace is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Không tìm thấy lượt hỏi để báo lỗi",
            )
        chunks = (trace.get("detail") or {}).get("chunks") or []
        cited = next(
            (c for c in chunks if c.get("chunk_id") == report.chunk_id), None
        )
        if cited is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Trích dẫn không thuộc lượt hỏi này",
            )
        try:
            feedback_id = db_app.add_citation_report(
                conn,
                report.trace_id,
                report.chunk_id,
                report.reason,
                report.note,
                cited.get("dia_chi"),
            )
        except psycopg.errors.UniqueViolation as exc:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Bạn đã báo lỗi cho trích dẫn này rồi",
            ) from exc
        except Exception as exc:
            logger.warning("Ghi báo lỗi trích dẫn vào DB thất bại: %s", exc)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Không thể lưu báo lỗi trích dẫn",
            ) from exc
        return {"status": "ok", "feedback_id": feedback_id}

    @app.post("/api/feedback")
    async def submit_feedback(fb_req: FeedbackRequest) -> dict[str, Any]:
        if fb_req.rating not in (-1, 1):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Rating phải là 1 (hài lòng) hoặc -1 (không hài lòng)",
            )
        conn = app.state.db_conn
        if conn is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Dịch vụ cơ sở dữ liệu không khả dụng",
            )
        try:
            feedback_id = db_app.add_feedback(
                conn, fb_req.trace_id, fb_req.rating, fb_req.note
            )
            return {"status": "ok", "feedback_id": feedback_id}
        except Exception as exc:
            logger.warning("Ghi feedback vào DB thất bại: %s", exc)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Không thể lưu feedback (trace_id không hợp lệ hoặc lỗi DB)",
            )

    return app
