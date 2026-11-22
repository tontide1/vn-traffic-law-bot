"""Tài khoản (ticket P4-09): đăng ký/đăng nhập JWT trong cookie httpOnly, đổi mật
khẩu, lịch sử hội thoại lưu PG.

Băm mật khẩu bằng `hashlib.scrypt` (stdlib) thay vì thêm dependency.
Đăng ký và đăng nhập có bucket giới hạn riêng theo IP (ADR-0008, ticket p8/06).
"""

from __future__ import annotations

import base64
from collections.abc import Callable
import hashlib
import hmac
import os
import secrets
import time
from typing import Any

import jwt
import psycopg
from fastapi import APIRouter, HTTPException, Query, Request, Response, status

from traffic_law_chatbot.api import config
from traffic_law_chatbot.api.rate_limit import GuestRateLimiter, get_client_ip
from traffic_law_chatbot.api.schemas import (
    Credentials,
    PasswordChange,
    ProfileUpdate,
)
from traffic_law_chatbot.db import app as db_app

__all__ = [
    "ADMIN_COOKIE_NAME",
    "ADMIN_LOGIN_LIMIT",
    "ADMIN_SESSION_SECONDS",
    "COOKIE_NAME",
    "admin_account",
    "authenticate",
    "clear_admin_session",
    "current_account",
    "hash_password",
    "public_account",
    "register_limit",
    "reset_rate_limits",
    "router",
    "set_admin_session",
    "throttle_admin_login",
    "verify_password",
]

COOKIE_NAME = "tlc_session"
SESSION_SECONDS = 7 * 86_400

# Phiên quản trị độc lập (vé p9/01): cookie riêng, chỉ gửi tới `/api/admin`, 8 giờ.
# Chat 7 ngày nên không được dùng chung — nhận cookie chat ở đường quản trị là vô hiệu
# hoá bảo đảm 8 giờ.
ADMIN_COOKIE_NAME = "tlc_admin"
ADMIN_SESSION_SECONDS = 8 * 3600
ADMIN_COOKIE_PATH = "/api/admin"

# Claim `typ` phân biệt loại phiên. Hai phiên dùng **cùng secret**, nên nếu chỉ có
# `sub`/`exp` thì đổi tên cookie phiên chat 7 ngày thành `tlc_admin` là mở được đường
# quản trị, và bảo đảm 8 giờ mất hiệu lực (vé p9/01 vòng 2).
SESSION_KIND_CHAT = "chat"
SESSION_KIND_ADMIN = "admin"
# ~32 MB/lần băm; maxmem phải lớn hơn mặc định 32 MB của OpenSSL.
_N, _R, _P = 2**15, 8, 1
_MAXMEM = 64 * 1024 * 1024

# ADR-0008: chặn spam tài khoản và dò mật khẩu. Hai bucket riêng, cửa sổ trượt nên
# hết cửa sổ là dùng lại được — đây là chặn theo IP, không khoá tài khoản vĩnh viễn.
# 20/giờ/IP (addendum 14/11/2026 mục 3): phòng demo đi chung một IP NAT, hạn mức 5
# làm người thứ 6 bị 429 cả tiếng. Chốt chặn tiền vẫn là `DAILY_BUDGET_USD`.
REGISTER_LIMIT = 20  # tài khoản/giờ/IP
REGISTER_WINDOW_SECONDS = 3600.0
LOGIN_LIMIT = 10  # lượt/phút/IP
LOGIN_WINDOW_SECONDS = 60.0
# Bucket riêng cho đăng nhập quản trị (vé p9/01): dùng chung bucket chat thì dò mật khẩu
# ở `/api/admin/session` cũng mở khoá luôn đăng nhập của người hỏi luật.
ADMIN_LOGIN_LIMIT = 10  # lượt/phút/IP
ADMIN_LOGIN_WINDOW_SECONDS = 60.0

# Một bộ đếm cho cả tiến trình, như `GuestRateLimiter` của guest (uvicorn 1 worker,
# xem compose). Đồng hồ tách ra để kiểm thử tua thời gian thay vì `sleep`.
_clock: Callable[[], float] = time.time
_limiters: dict[str, tuple[float, GuestRateLimiter]] = {}


def reset_rate_limits() -> None:
    """Xoá bộ đếm giới hạn đăng ký/đăng nhập (kiểm thử)."""
    _limiters.clear()


def register_limit() -> int:
    """Hạn mức đăng ký mỗi giờ, đọc `REGISTER_HOURLY_LIMIT` ở mỗi lượt gọi.

    Chỉ nhận số nguyên > 0; biến thiếu, hỏng hay <= 0 đều rơi về `REGISTER_LIMIT`,
    vì đặt 0 là vô tình khoá đăng ký của cả hệ thống.
    """
    try:
        val = int(os.environ.get("REGISTER_HOURLY_LIMIT", ""))
    except ValueError:
        return REGISTER_LIMIT
    return val if val > 0 else REGISTER_LIMIT


def _throttle(
    kind: str, request: Request, limit: int, window_seconds: float, message: str
) -> None:
    cached = _limiters.get(kind)
    if cached is None or cached[0] != window_seconds:
        # Cửa sổ chỉ đổi trong kiểm thử; đổi thật giữa các lượt là chuyện không có.
        cached = _limiters[kind] = (
            window_seconds,
            GuestRateLimiter(window_seconds, clock=_clock),
        )
    ip = get_client_ip(
        request.headers,
        request.client.host if request.client else None,
        behind_cloudflare=config.is_behind_cloudflare(),
        behind_proxy=config.is_behind_proxy(),
    )
    if not cached[1].check_and_record(ip, limit=limit):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=message
        )


def _throttle_register(request: Request) -> None:
    _throttle(
        "register",
        request,
        register_limit(),
        REGISTER_WINDOW_SECONDS,
        "Quá nhiều lần đăng ký từ địa chỉ này, vui lòng thử lại sau",
    )


def _throttle_login(request: Request) -> None:
    # Đếm mọi lượt trong cửa sổ (kể cả lượt đúng): trong 60 s bị chặn thì mật khẩu
    # đúng cũng chưa vào được, hết cửa sổ là dùng lại bình thường.
    _throttle(
        "login",
        request,
        LOGIN_LIMIT,
        LOGIN_WINDOW_SECONDS,
        "Quá nhiều lần đăng nhập từ địa chỉ này, vui lòng thử lại sau 1 phút",
    )


def throttle_admin_login(request: Request) -> None:
    """Bucket `admin_login`, tách khỏi bucket đăng nhập chat (ADR-0008, vé p9/01)."""
    _throttle(
        "admin_login",
        request,
        ADMIN_LOGIN_LIMIT,
        ADMIN_LOGIN_WINDOW_SECONDS,
        "Quá nhiều lần đăng nhập quản trị từ địa chỉ này, vui lòng thử lại sau 1 phút",
    )


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(
        password.encode(), salt=salt, n=_N, r=_R, p=_P, maxmem=_MAXMEM
    )
    b64 = base64.b64encode
    return f"scrypt${_N}${_R}${_P}${b64(salt).decode()}${b64(digest).decode()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _, n, r, p, salt, digest = stored.split("$")
        got = hashlib.scrypt(
            password.encode(),
            salt=base64.b64decode(salt),
            n=int(n),
            r=int(r),
            p=int(p),
            maxmem=_MAXMEM,
        )
    except ValueError:
        return False
    return hmac.compare_digest(got, base64.b64decode(digest))


# Email không tồn tại vẫn tốn một lần băm, để thời gian phản hồi không lộ email nào
# có tài khoản.
_DUMMY_HASH = hash_password(secrets.token_urlsafe(16))


def _db(request: Request) -> Any:
    conn = request.app.state.db_conn
    if conn is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Dịch vụ cơ sở dữ liệu không khả dụng",
        )
    return conn


def _account_of_cookie(request: Request, cookie_name: str, kind: str) -> dict | None:
    token = request.cookies.get(cookie_name)
    conn = request.app.state.db_conn
    if not token or conn is None:
        return None
    try:
        claims = jwt.decode(
            token,
            request.app.state.jwt_secret,
            algorithms=["HS256"],
            options={"require": ["exp", "sub"]},
        )
    except jwt.InvalidTokenError:
        return None
    # Token sai loại phiên bị từ chối y như token hỏng: cookie quản trị và cookie chat
    # khác hạn (8 giờ vs 7 ngày) và khác quyền.
    if claims.get("typ") != kind:
        return None
    account = db_app.account_by_id(conn, int(claims["sub"]))
    if account is None or account["locked"]:
        return None
    return account


def current_account(request: Request) -> dict | None:
    """Tài khoản của cookie phiên chat; `None` = guest (thiếu/sai/hết hạn cookie, hoặc
    tài khoản bị khoá)."""
    return _account_of_cookie(request, COOKIE_NAME, SESSION_KIND_CHAT)


def admin_account(request: Request) -> dict | None:
    """Tài khoản của cookie **quản trị**; `None` nếu thiếu cookie quản trị.

    Không bao giờ đọc `COOKIE_NAME`, và chỉ nhận token mang `typ=admin`: cookie chat
    sống 7 ngày nên nhận nó ở đường quản trị là vô hiệu hoá bảo đảm phiên quản trị 8 giờ
    (vé p9/01).
    """
    return _account_of_cookie(request, ADMIN_COOKIE_NAME, SESSION_KIND_ADMIN)


def authenticate(request: Request, email: str, password: str) -> dict | None:
    """Tài khoản khớp email + mật khẩu; `None` khi sai một trong hai.

    Email không tồn tại vẫn tốn một lần băm, để thời gian phản hồi không lộ email nào
    có tài khoản. Dùng chung cho đăng nhập chat và đăng nhập quản trị.
    """
    account = db_app.account_by_email(_db(request), email)
    stored = account["password_hash"] if account else _DUMMY_HASH
    if not verify_password(password, stored):
        return None
    return account


def _require_account(request: Request) -> dict:
    account = current_account(request)
    if account is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Chưa đăng nhập"
        )
    return account


def public_account(account: dict) -> dict:
    role = account.get("role") or ("admin" if account.get("is_admin") else "user")
    created = account.get("created_at")
    return {
        "email": account["email"],
        "is_admin": account["is_admin"],
        "role": role,
        "display_name": account.get("display_name"),
        "created_at": created.isoformat() if created is not None else None,
    }


def _sign_session(
    request: Request, account_id: int, seconds: int, kind: str
) -> str:
    return jwt.encode(
        {"sub": str(account_id), "exp": int(time.time()) + seconds, "typ": kind},
        request.app.state.jwt_secret,
        algorithm="HS256",
    )


def _set_cookie(
    response: Response, name: str, token: str, *, max_age: int, path: str
) -> None:
    response.set_cookie(
        name,
        token,
        max_age=max_age,
        path=path,
        httponly=True,
        secure=config.cookie_secure(),
        samesite="lax",
    )


def _set_session(request: Request, response: Response, account_id: int) -> None:
    _set_cookie(
        response,
        COOKIE_NAME,
        _sign_session(request, account_id, SESSION_SECONDS, SESSION_KIND_CHAT),
        max_age=SESSION_SECONDS,
        path="/",
    )


def set_admin_session(request: Request, response: Response, account_id: int) -> None:
    """Cookie quản trị: `path=/api/admin`, `Max-Age` 8 giờ khớp `exp` của JWT."""
    _set_cookie(
        response,
        ADMIN_COOKIE_NAME,
        _sign_session(
            request, account_id, ADMIN_SESSION_SECONDS, SESSION_KIND_ADMIN
        ),
        max_age=ADMIN_SESSION_SECONDS,
        path=ADMIN_COOKIE_PATH,
    )


def clear_admin_session(response: Response) -> None:
    response.delete_cookie(
        ADMIN_COOKIE_NAME,
        path=ADMIN_COOKIE_PATH,
        httponly=True,
        secure=config.cookie_secure(),
        samesite="lax",
    )


router = APIRouter(prefix="/api")


@router.post("/auth/register", status_code=status.HTTP_201_CREATED)
def register(body: Credentials, request: Request, response: Response) -> dict:
    _throttle_register(request)
    conn = _db(request)
    try:
        # savepoint: email trùng không làm hỏng transaction của kết nối dùng chung
        with conn.transaction():
            account_id = db_app.create_account(
                conn, body.email, hash_password(body.password)
            )
    except psycopg.errors.UniqueViolation:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Email đã được đăng ký"
        )
    _set_session(request, response, account_id)
    return {"email": body.email, "is_admin": False}


@router.post("/auth/login")
def login(body: Credentials, request: Request, response: Response) -> dict:
    _throttle_login(request)
    account = authenticate(request, body.email, body.password)
    if account is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email hoặc mật khẩu không đúng",
        )
    if account["locked"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Tài khoản đã bị khoá"
        )
    _set_session(request, response, account["id"])
    return public_account(account)


@router.post("/auth/logout")
def logout(response: Response) -> dict:
    response.delete_cookie(
        COOKIE_NAME, httponly=True, secure=config.cookie_secure(), samesite="lax"
    )
    return {"status": "ok"}


@router.get("/auth/me")
def me(request: Request) -> dict:
    return public_account(_require_account(request))


@router.patch("/auth/me")
def update_profile(body: ProfileUpdate, request: Request) -> dict:
    """Cập nhật tên hiển thị. Email là định danh đăng nhập nên không nhận ở đây."""
    account = _require_account(request)
    name = body.display_name.strip() or None
    db_app.set_display_name(_db(request), account["id"], name)
    return public_account({**account, "display_name": name})


@router.post("/auth/password")
def change_password(body: PasswordChange, request: Request) -> dict:
    account = _require_account(request)
    if not verify_password(body.old_password, account["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Mật khẩu hiện tại không đúng",
        )
    db_app.set_password(_db(request), account["id"], hash_password(body.new_password))
    return {"status": "ok"}


@router.get("/conversations")
def list_conversations(
    request: Request, q: str | None = Query(default=None, max_length=200)
) -> list[dict]:
    """Hội thoại của tài khoản; `q` khớp tiêu đề hoặc nội dung tin nhắn (bỏ dấu).

    Khi có `q`, mỗi phần tử mang thêm `match` để UI dựng snippet và cuộn tới lượt:
    `content` là tin nhắn khớp đầu tiên (hoặc tiêu đề), `trace_id` của lượt đó (NULL khi
    khớp tiêu đề) để frontend tìm đúng lượt sau khi nạp.
    """
    account = _require_account(request)
    keyword = (q or "").strip() or None
    rows = db_app.conversations_of(_db(request), account["id"], q=keyword)
    out = []
    for row in rows:
        match = None
        if row.get("match_content") is not None:
            match = {
                "field": "question" if row["match_role"] == "user" else "answer",
                "content": row["match_content"],
                "trace_id": row["match_trace_id"],
            }
        elif row.get("title_hit"):
            match = {"field": "title", "content": row["title"] or "", "trace_id": None}
        out.append(
            {
                "id": row["id"],
                "title": row["title"],
                "updated_at": row["updated_at"].isoformat(),
                "match": match,
            }
        )
    return out


@router.get("/conversations/{conversation_id}")
def conversation_turns(conversation_id: int, request: Request) -> list[dict]:
    account = _require_account(request)
    conn = _db(request)
    if not db_app.owns_conversation(conn, account["id"], conversation_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy hội thoại"
        )
    return db_app.turns_of(conn, conversation_id)
