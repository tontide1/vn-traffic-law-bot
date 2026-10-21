"""Trang admin (ticket P4-10): tài khoản, trace, feedback, chi phí theo ngày.

Mọi endpoint đều đi qua `require_admin` ở cấp router: chưa đăng nhập hoặc tài khoản bị
khoá → 401, đăng nhập nhưng không phải admin → 403.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from traffic_law_chatbot.api import auth
from traffic_law_chatbot.api.schemas import LockRequest, TempPassword
from traffic_law_chatbot.db import app as db_app

__all__ = ["require_admin", "router"]


def require_admin(request: Request) -> dict:
    account = auth.current_account(request)
    if account is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Chưa đăng nhập"
        )
    if not account["is_admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Chỉ admin được truy cập"
        )
    return account


router = APIRouter(prefix="/api/admin", dependencies=[Depends(require_admin)])

MAX_PAGE = 100


def _db(request: Request):
    # Sau guard: current_account chỉ trả tài khoản khi db_conn khác None.
    return request.app.state.db_conn


def _account_or_404(conn, account_id: int) -> dict:
    account = db_app.account_by_id(conn, account_id)
    if account is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy tài khoản"
        )
    return account


@router.get("/accounts")
def list_accounts(request: Request) -> list[dict]:
    return db_app.list_accounts(_db(request))


@router.post("/accounts/{account_id}/lock")
def set_lock(
    account_id: int,
    body: LockRequest,
    request: Request,
    admin: dict = Depends(require_admin),
) -> dict:
    conn = _db(request)
    if body.locked and account_id == admin["id"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Không thể khoá tài khoản đang đăng nhập",
        )
    _account_or_404(conn, account_id)
    db_app.set_locked(conn, account_id, body.locked)
    return {"id": account_id, "locked": body.locked}


@router.post("/accounts/{account_id}/password")
def set_temp_password(
    account_id: int, body: TempPassword, request: Request
) -> dict:
    conn = _db(request)
    _account_or_404(conn, account_id)
    db_app.set_password(conn, account_id, auth.hash_password(body.password))
    return {"status": "ok"}


@router.get("/traces")
def list_traces(
    request: Request,
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=MAX_PAGE),
    offset: int = Query(default=0, ge=0),
) -> list[dict]:
    return db_app.list_traces(
        _db(request), status=status_filter, limit=limit, offset=offset
    )


@router.get("/traces/{trace_id}")
def get_trace(trace_id: int, request: Request) -> dict:
    row = db_app.trace_by_id(_db(request), trace_id)
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy trace"
        )
    return {k: v for k, v in row.items() if k != "ip_hmac"}


@router.get("/feedback")
def list_feedback(
    request: Request,
    limit: int = Query(default=50, ge=1, le=MAX_PAGE),
    offset: int = Query(default=0, ge=0),
) -> list[dict]:
    return db_app.list_feedback(_db(request), limit=limit, offset=offset)


@router.get("/cost/daily")
def cost_daily(
    request: Request, days: int = Query(default=30, ge=1, le=365)
) -> list[dict]:
    return db_app.cost_by_day(_db(request), days=days)
