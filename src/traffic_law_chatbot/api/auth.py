"""Tài khoản (ticket P4-09): đăng ký/đăng nhập JWT trong cookie httpOnly, đổi mật
khẩu, lịch sử hội thoại lưu PG.

Băm mật khẩu bằng `hashlib.scrypt` (stdlib) thay vì thêm dependency.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import time
from typing import Any

import jwt
import psycopg
from fastapi import APIRouter, HTTPException, Request, Response, status

from traffic_law_chatbot.api import config
from traffic_law_chatbot.api.schemas import Credentials, PasswordChange
from traffic_law_chatbot.db import app as db_app

__all__ = [
    "COOKIE_NAME",
    "current_account",
    "hash_password",
    "router",
    "verify_password",
]

COOKIE_NAME = "tlc_session"
SESSION_SECONDS = 7 * 86_400
# ~32 MB/lần băm; maxmem phải lớn hơn mặc định 32 MB của OpenSSL.
_N, _R, _P = 2**15, 8, 1
_MAXMEM = 64 * 1024 * 1024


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


def current_account(request: Request) -> dict | None:
    """Tài khoản của cookie phiên; `None` = guest (thiếu/sai/hết hạn cookie, hoặc
    tài khoản bị khoá)."""
    token = request.cookies.get(COOKIE_NAME)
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
    account = db_app.account_by_id(conn, int(claims["sub"]))
    if account is None or account["locked"]:
        return None
    return account


def _require_account(request: Request) -> dict:
    account = current_account(request)
    if account is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Chưa đăng nhập"
        )
    return account


def _public(account: dict) -> dict:
    return {"email": account["email"], "is_admin": account["is_admin"]}


def _set_session(request: Request, response: Response, account_id: int) -> None:
    token = jwt.encode(
        {"sub": str(account_id), "exp": int(time.time()) + SESSION_SECONDS},
        request.app.state.jwt_secret,
        algorithm="HS256",
    )
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=SESSION_SECONDS,
        httponly=True,
        secure=config.cookie_secure(),
        samesite="lax",
    )


router = APIRouter(prefix="/api")


@router.post("/auth/register", status_code=status.HTTP_201_CREATED)
def register(body: Credentials, request: Request, response: Response) -> dict:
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
    account = db_app.account_by_email(_db(request), body.email)
    stored = account["password_hash"] if account else _DUMMY_HASH
    if not verify_password(body.password, stored) or account is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email hoặc mật khẩu không đúng",
        )
    if account["locked"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Tài khoản đã bị khoá"
        )
    _set_session(request, response, account["id"])
    return _public(account)


@router.post("/auth/logout")
def logout(response: Response) -> dict:
    response.delete_cookie(
        COOKIE_NAME, httponly=True, secure=config.cookie_secure(), samesite="lax"
    )
    return {"status": "ok"}


@router.get("/auth/me")
def me(request: Request) -> dict:
    return _public(_require_account(request))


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
def list_conversations(request: Request) -> list[dict]:
    account = _require_account(request)
    return [
        {"id": c["id"], "title": c["title"], "updated_at": c["updated_at"].isoformat()}
        for c in db_app.conversations_of(_db(request), account["id"])
    ]


@router.get("/conversations/{conversation_id}")
def conversation_turns(conversation_id: int, request: Request) -> list[dict]:
    account = _require_account(request)
    conn = _db(request)
    if not db_app.owns_conversation(conn, account["id"], conversation_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy hội thoại"
        )
    return db_app.turns_of(conn, conversation_id)
