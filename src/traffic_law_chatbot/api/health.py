"""`GET /api/health` — trạng thái sống của API và các nguồn dữ liệu (vé p8/05).

Hợp đồng: `{status, corpus, qdrant, pg, model, version}`; **503** khi Qdrant hoặc PG
không truy cập được (healthcheck của compose và `make smoke` dựa vào mã này). Không
auth, không đọc gì nặng: `corpus` lấy từ bộ truy hồi đã dựng lúc khởi động, `qdrant`
chỉ kiểm một lần gọi HTTP, `pg` chỉ `SELECT 1` trên connection đang mở.

Qdrant/PG chết **không** làm app từ chối khởi động (chế độ hạn chế BM25, ADR-0008
addendum) — vì vậy trạng thái đó phải quan sát được ở đây thay vì suy từ việc app sống.
"""

from __future__ import annotations

import importlib.metadata
import logging
from typing import Any

import httpx
import psycopg
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from traffic_law_chatbot.api import settings
from traffic_law_chatbot.db.dsn import dsn_from_env
from traffic_law_chatbot.retrieval import startup

__all__ = ["router"]

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api")

_QDRANT_TIMEOUT_SECONDS = 3.0
_PG_CONNECT_TIMEOUT_SECONDS = 3


def _version() -> str:
    try:
        return importlib.metadata.version("traffic-law-chatbot")
    except importlib.metadata.PackageNotFoundError:
        return "unknown"


async def _check_qdrant(url: str) -> bool:
    try:
        async with httpx.AsyncClient(timeout=_QDRANT_TIMEOUT_SECONDS) as client:
            resp = await client.get(f"{url.rstrip('/')}/collections")
        return resp.status_code < 400
    except Exception as exc:  # noqa: BLE001 - mọi lỗi mạng/HTTP đều là "chết"
        logger.warning("health: Qdrant %s không truy cập được: %s", url, exc)
        return False


def _pg_answers(conn: Any) -> bool:
    try:
        conn.execute("SELECT 1")
    except Exception as exc:  # noqa: BLE001 - connection đã đóng/cũ cũng là "chết"
        logger.warning("health: PostgreSQL không trả lời: %s", exc)
        return False
    return True


def _fresh_pg() -> Any | None:
    """Connection mới (tách hàm để test thay được). `None` khi không nối được."""
    try:
        return psycopg.connect(
            dsn_from_env(),
            connect_timeout=_PG_CONNECT_TIMEOUT_SECONDS,
            autocommit=True,
        )
    except Exception as exc:  # noqa: BLE001 - mọi lỗi kết nối đều là "chết"
        logger.warning("health: PostgreSQL không kết nối được: %s", exc)
        return None


def _close(conn: Any) -> None:
    try:
        conn.close()
    except Exception:  # noqa: BLE001 - đóng lỗi không đổi kết luận
        pass


def _rebind(state: Any, old: Any, fresh: Any) -> None:
    """Gán connection mới cho app (và cho `settings` của vé p8/03), đóng cái cũ đã chết.

    Thiếu bước này thì health xanh trong khi chat/admin vẫn dùng connection cũ đã chết
    và trả 500 — sau một lần PG restart, app hỏng tới khi restart `api`.
    """
    state.db_conn = fresh
    settings.bind(fresh)
    if old is not None and old is not fresh:
        _close(old)
    logger.warning("health: đã thay connection PostgreSQL đã chết bằng connection mới")


def _check_pg(state: Any) -> bool:
    """Kiểm bằng một connection thật, không bằng connection giữ từ lúc khởi động.

    Connection của app chết khi PG restart (container bị tạo lại), nên phải thử một
    connection mới; sống thì **gán lại** cho app chứ không đóng đi.
    """
    conn = getattr(state, "db_conn", None)
    if conn is not None and _pg_answers(conn):
        return True
    fresh = _fresh_pg()
    if fresh is None:
        return False
    if not _pg_answers(fresh):
        _close(fresh)
        return False
    _rebind(state, conn, fresh)
    return True


@router.get("/health")
async def health(request: Request) -> JSONResponse:
    state = request.app.state
    qdrant_ok = await _check_qdrant(startup.qdrant_url())
    # `_check_pg` chặn (psycopg sync, connect_timeout 3 s): chạy trong threadpool để PG
    # chết không giữ event loop 3 s mỗi 15 s (lượt chat khác cũng dùng loop đó).
    pg_ok = await run_in_threadpool(_check_pg, state)
    ok = qdrant_ok and pg_ok
    body = {
        "status": "ok" if ok else "degraded",
        "corpus": getattr(getattr(state, "retriever", None), "corpus_code", None),
        "qdrant": "ok" if qdrant_ok else "down",
        "pg": "ok" if pg_ok else "down",
        "model": getattr(state, "llm_model", None),
        "version": _version(),
    }
    return JSONResponse(body, status_code=200 if ok else 503)
