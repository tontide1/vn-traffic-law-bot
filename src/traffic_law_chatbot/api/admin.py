"""Trang admin (ticket P4-10): tài khoản, trace, feedback, chi phí theo ngày.

Mọi endpoint đều đi qua `require_admin` ở cấp router: chưa đăng nhập hoặc tài khoản bị
khoá → 401, đăng nhập nhưng không phải admin → 403. Mọi lệnh **ghi** còn phải qua
`require_csrf` (vé p8/04).

Phần **Tài khoản** (vé p8/04): cấp/thu `is_admin`, xoá tài khoản (trace giữ + ẩn danh),
usage 30 ngày theo tài khoản.

Phần **Cấu hình** (vé p8/03): khoá OpenRouter lưu mã hoá trong PG (`api/settings.py`).
GET chỉ trả bản che; PUT đòi header `X-Requested-With` và ghi audit.
"""

from __future__ import annotations

import os

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel, Field

from traffic_law_chatbot.answer import jev
from traffic_law_chatbot.api import auth, settings
from traffic_law_chatbot.api.schemas import AdminFlag, LockRequest, TempPassword
from traffic_law_chatbot.db import app as db_app

__all__ = ["require_admin", "require_super_admin", "require_csrf", "router"]

# Ghi từ trang admin phải kèm header này: trình duyệt không tự thêm khi form bị
# điều hướng chéo site, nên một POST/PUT lạ từ site khác không qua được.
CSRF_HEADER = "X-Requested-With"
CSRF_VALUE = "XMLHttpRequest"

_TRUE = {"1", "true", "yes", "on"}
# Lệnh ghi của trang admin: form bị điều hướng chéo site, hay `fetch` từ site khác,
# không tự thêm header này.
_SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})


def require_admin(request: Request) -> dict:
    """Chỉ đọc **cookie quản trị** (vé p9/01); không nhận cookie phiên chat.

    Cookie chat sống 7 ngày: nhận nó là vô hiệu hoá bảo đảm phiên quản trị 8 giờ.
    """
    account = auth.admin_account(request)
    if account is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Chưa đăng nhập quản trị"
        )
    if not account["is_admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Chỉ admin được truy cập"
        )
    return account


def require_super_admin(account: dict = Depends(require_admin)) -> dict:
    """Chặn thao tác ghi: chỉ vai `super_admin` mới được thực hiện.

    Admin thường có vai `admin` (chỉ đọc), gọi bất kỳ endpoint ghi nào đều nhận 403.
    """
    if account.get("role") != "super_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Chỉ super_admin được thực hiện thao tác này",
        )
    return account


def require_csrf(request: Request) -> None:
    """Chặn CSRF cho MỌI lệnh ghi của trang admin (vé p8/04).

    `require_admin` chạy trước nên khách nhận 401/403 về quyền, không phải về header.
    """
    if request.method in _SAFE_METHODS:
        return
    if request.headers.get(CSRF_HEADER, "") != CSRF_VALUE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Thiếu header {CSRF_HEADER}: {CSRF_VALUE}",
        )


router = APIRouter(
    prefix="/api/admin", dependencies=[Depends(require_admin), Depends(require_csrf)]
)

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


@router.get("/usage")
def usage_by_account(
    request: Request, days: int = Query(default=30, ge=1, le=365)
) -> list[dict]:
    """Số lượt + chi phí trong `days` ngày của **mọi** tài khoản (chưa hỏi ⇒ 0/0)."""
    return db_app.usage_by_account(_db(request), days=days)


@router.post("/accounts/{account_id}/admin")
def set_admin_flag(
    account_id: int,
    body: AdminFlag,
    request: Request,
    admin: dict = Depends(require_super_admin),
) -> dict:
    """Cấp/thu vai quản trị. Chỉ super_admin được gọi.

    Không tự hạ vai / thu quyền của chính mình; không thu hạ super_admin cuối cùng.
    """
    conn = _db(request)
    account = _account_or_404(conn, account_id)
    target_role = account.get("role") or (
        "super_admin" if account["is_admin"] else "user"
    )

    if body.role is not None:
        new_role = body.role
        new_is_admin = new_role != "user"
    elif body.is_admin is not None:
        new_is_admin = body.is_admin
        if not new_is_admin:
            new_role = "user"
        else:
            new_role = (
                target_role
                if target_role in ("admin", "super_admin")
                else "admin"
            )
    else:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Cần cung cấp is_admin hoặc role",
        )

    if new_is_admin == account["is_admin"] and new_role == target_role:
        return {"id": account_id, "is_admin": new_is_admin, "role": new_role}

    with conn.transaction():
        if not new_is_admin:
            admin_ids = db_app.admin_ids_for_update(conn)
            if len(admin_ids) <= 1:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Không thể thu quyền admin cuối cùng",
                )
            if account_id == admin["id"]:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Không thể tự thu quyền admin của mình",
                )

        if target_role == "super_admin" and new_role != "super_admin":
            super_admin_ids = db_app.super_admin_ids_for_update(conn)
            if len(super_admin_ids) <= 1:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Không thể thu hạ super_admin cuối cùng",
                )
            if account_id == admin["id"]:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Không thể tự hạ vai super_admin của mình",
                )

        db_app.set_admin(conn, account_id, new_is_admin, role=new_role)
        db_app.add_admin_audit(
            conn,
            actor_id=admin["id"],
            action="grant_admin" if new_is_admin else "revoke_admin",
            target_id=account_id,
            detail={"old_role": target_role, "new_role": new_role},
        )
    return {"id": account_id, "is_admin": new_is_admin, "role": new_role}


@router.delete("/accounts/{account_id}")
def delete_account(
    account_id: int,
    request: Request,
    admin: dict = Depends(require_super_admin),
    purge_questions: bool = Query(default=False),
) -> dict:
    """Xoá tài khoản: hội thoại mất, trace giữ lại đã ẩn danh, ghi audit.

    `purge_questions=true` xoá thêm câu hỏi thô trong trace của tài khoản đó.
    """
    conn = _db(request)
    account = _account_or_404(conn, account_id)
    with conn.transaction():
        # Đếm super_admin trong CÙNG transaction với lệnh ghi: FOR UPDATE giữ khoá
        # tới khi commit, nên request đồng thời (process/connection khác) phải chờ
        # rồi đếm lại — tránh hai super_admin cùng xoá/khoá nhau xuống 0.
        if account.get("role") == "super_admin":
            super_admin_ids = db_app.super_admin_ids_for_update(conn)
            if len(super_admin_ids) <= 1:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Không thể xoá super_admin cuối cùng",
                )
        if account_id == admin["id"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Không thể xoá tài khoản đang đăng nhập",
            )
        deleted = db_app.delete_account(
            conn,
            account_id,
            actor_id=admin["id"],
            purge_questions=purge_questions,
        )
        return {"id": account_id, **deleted}


@router.post("/accounts/{account_id}/lock")
def set_lock(
    account_id: int,
    body: LockRequest,
    request: Request,
    admin: dict = Depends(require_super_admin),
) -> dict:
    conn = _db(request)
    account = _account_or_404(conn, account_id)
    with conn.transaction():
        # Đếm super_admin trong CÙNG transaction với lệnh ghi: FOR UPDATE giữ khoá
        # tới khi commit, nên request đồng thời (process/connection khác) phải chờ
        # rồi đếm lại — tránh hai super_admin cùng xoá/khoá nhau xuống 0.
        if body.locked and account.get("role") == "super_admin":
            super_admin_ids = db_app.super_admin_ids_for_update(conn)
            if len(super_admin_ids) <= 1:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Không thể khoá super_admin cuối cùng",
                )
        if body.locked and account_id == admin["id"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Không thể khoá tài khoản đang đăng nhập",
            )
        db_app.set_locked(conn, account_id, body.locked)
        return {"id": account_id, "locked": body.locked}


@router.post("/accounts/{account_id}/password")
def set_temp_password(
    account_id: int,
    body: TempPassword,
    request: Request,
    admin: dict = Depends(require_super_admin),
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


@router.get("/stats/daily")
def stats_daily(
    request: Request, days: int = Query(default=30, ge=1, le=365)
) -> dict:
    """Số liệu gộp cho biểu đồ của trang quản trị: `days` ngày lịch liên tiếp + tổng kỳ.

    Đọc-only. Khác `/cost/daily` (chỉ ngày có lượt, để đọc bảng): hàm này trả cả ngày 0
    lượt và percentile độ trễ, token, tỉ trọng guest/tài khoản, feedback theo ngày.
    """
    return db_app.stats_daily(_db(request), days=days)




# ---- Cấu hình: khoá OpenRouter (vé p8/03) ----


def _jev_state() -> dict:
    """Jev đang bật hay không + lý do + model hiệu dụng, để admin biết khoá mới đã có
    hiệu lực chưa.

    Chưa ghim `JEV_MODEL` thì vẫn bật được (alias `jev-latest`) nhưng phải **cảnh báo**:
    alias trượt phiên bản, đã chốt ngưỡng thì phải ghim (AGENTS.md).
    """
    model, pinned = jev.model_hien_dung()
    warning: str | None = None
    if not pinned:
        warning = (
            f"{jev.MODEL_ENV} chưa ghim: đang dùng alias {model}, "
            "phiên bản có thể trượt"
        )
    if os.environ.get(jev.ENABLED_ENV, "true").strip().lower() not in _TRUE:
        return {
            "enabled": False,
            "reason": f"{jev.ENABLED_ENV} đang tắt",
            "model": model,
            "warning": warning,
        }
    if not jev.co_khoa():
        return {
            "enabled": False,
            "reason": "chưa có khoá OpenRouter",
            "model": model,
            "warning": warning,
        }
    return {
        "enabled": True,
        "reason": "đang bật" if pinned else "đang bật (chưa ghim model)",
        "model": model,
        "warning": warning,
    }


class OpenRouterKeyIn(BaseModel):
    """Body của PUT: khoá dán từ trang admin (không bao giờ trả lại nguyên văn)."""

    key: str = Field(min_length=1, max_length=512)


@router.get("/settings/openrouter-key")
def get_openrouter_key() -> dict:
    """Trạng thái cấu hình: bản che + version + trạng thái Jev (không có khoá thật)."""
    return {**settings.key_status(), "jev": _jev_state()}


@router.put("/settings/openrouter-key")
def put_openrouter_key(
    body: OpenRouterKeyIn,
    request: Request,
    admin: dict = Depends(require_super_admin),
) -> dict:
    """Lưu khoá mới (mã hoá Fernet) và tăng version để các tiến trình tự dựng lại."""
    try:
        return settings.set_openrouter_key(body.key, actor_id=admin["id"])
    except settings.SettingsKeyMissing as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Chưa cấu hình khoá chủ trên server: {exc}",
        )
    except settings.InvalidKey as exc:
        raise HTTPException(status_code=422, detail=str(exc))
