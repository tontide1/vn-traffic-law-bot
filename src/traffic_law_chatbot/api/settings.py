"""Seam cấu hình lúc chạy: khoá OpenRouter lưu mã hoá trong PG (vé p8/03).

Vì sao có module này: trước đây khoá chỉ đọc từ `os.environ` ở bốn chỗ, nên đổi khoá
phải sửa file `.env` rồi restart. Giờ mọi nơi đi qua **một** hàm resolve, DB thắng env,
và admin đổi khoá ngay từ trang quản trị.

Ràng buộc đã chốt (spec P8 §1):

- **DB thắng env**; DB trống thì dùng `OPENROUTER_API_KEY`; cả hai trống thì `None`.
- **Không mutate `os.environ`** — khoá đi qua tham số xuống `chat_completion` /
  `NoulConfig` / `JevGate`, nên không lọt `/proc/<pid>/environ` hay `docker inspect`.
- Giá trị trong `app_settings` là Fernet của khoá chủ `SETTINGS_KEY` (env). Thiếu khoá
  chủ thì không đọc/ghi được bí mật trong PG và app dùng env như cũ.
- Khoá **không** vào log, trace hay response: chỉ bản che `sk-or-…abcd` ra ngoài.

Connection: `api/app.py` gọi `bind(conn)` lúc dựng app và trong lifespan, nên
`answer/llm.py` + `answer/jev.py` resolve được mà không phải nhận `conn` xuyên qua mọi
lời gọi. Lỗi đọc DB (chưa migrate, DB chết) được coi như "chưa có bí mật trong PG".

Đường ghi **không** dùng connection chia sẻ đó: `set_openrouter_key()` mở một connection
riêng ngắn hạn (đóng khi xong) khi caller không truyền `conn`, nên BEGIN…COMMIT của
upsert + audit không bao giờ chen vào lượt ghi trace của event loop.
"""

from __future__ import annotations

import logging
import os
import threading
from dataclasses import dataclass
from datetime import datetime
from typing import Any

import psycopg
from cryptography.fernet import Fernet, InvalidToken
from psycopg.rows import dict_row

from traffic_law_chatbot.db.dsn import dsn_from_env

__all__ = [
    "ENV_KEY",
    "SETTINGS_KEY_ENV",
    "InvalidKey",
    "Secret",
    "SettingsKeyMissing",
    "bind",
    "current_version",
    "key_status",
    "mask_key",
    "read",
    "resolve_openrouter_key",
    "set_openrouter_key",
]

logger = logging.getLogger(__name__)

# Khoá OpenRouter trong env, chỉ còn là fallback (DB thắng).
ENV_KEY = "OPENROUTER_API_KEY"
# Khoá chủ mã hoá giá trị trong `app_settings`; thiếu thì không quản lý khoá từ admin.
SETTINGS_KEY_ENV = "SETTINGS_KEY"
# `app_settings.key` của khoá OpenRouter.
SECRET = "openrouter_api_key"
MIN_KEY_LENGTH = 20

_conn: Any | None = None
_warned: set[str] = set()
# Đường **đọc** chạy trên connection của app, mà connection đó chia cho nhiều thread
# (event loop ghi trace + worker thread đọc khoá): lock để hai lượt đọc không chen nhau
# và không chen vào lúc connection đang chạy câu lệnh khác.
_db_lock = threading.Lock()


class SettingsKeyMissing(RuntimeError):
    """Thiếu `SETTINGS_KEY`, hoặc không kết nối được PG: không đọc/ghi được bí mật."""


class InvalidKey(ValueError):
    """Khoá dán vào không dùng được (quá ngắn hoặc có khoảng trắng ở giữa)."""


@dataclass(frozen=True)
class Secret:
    """Khoá hiệu dụng + nguồn của nó; `version = 0` khi DB chưa có dòng nào.

    `decrypt_failed`: PG **có** dòng nhưng không giải mã được (thường là `SETTINGS_KEY`
    đã bị đổi) — khác với "không có khoá nào", để admin biết phải làm gì.
    """

    value: str | None = None
    source: str | None = None  # "db" | "env" | None
    version: int = 0
    updated_at: datetime | None = None
    updated_by: str | None = None
    decrypt_failed: bool = False


def bind(conn: Any | None) -> None:
    """Gắn connection của tiến trình cho các chỗ resolve không có `conn` trong tay."""
    global _conn
    _conn = conn


def _warn_once(key: str, msg: str, *args: Any) -> None:
    # Mỗi lượt chat đều resolve khoá: cảnh báo lặp lại sẽ ngập log.
    if key in _warned:
        return
    _warned.add(key)
    logger.warning(msg, *args)


def _fernet() -> Fernet | None:
    raw = os.environ.get(SETTINGS_KEY_ENV, "").strip()
    if not raw:
        return None
    try:
        return Fernet(raw.encode())
    except (TypeError, ValueError):
        _warn_once(
            "fernet",
            "%s không phải khoá Fernet hợp lệ: bỏ qua bí mật trong PG, dùng %s",
            SETTINGS_KEY_ENV,
            ENV_KEY,
        )
        return None


def _row(conn: Any | None = None) -> dict | None:
    target = conn if conn is not None else _conn
    if target is None:
        return None
    try:
        # Đường **đọc** không mở transaction: connection của app là autocommit nên một
        # SELECT trần đã là một transaction riêng, còn `transaction()` ở đây sẽ phát
        # BEGIN/COMMIT thật trên connection **dùng chung** với event loop (đang ghi
        # trace) — câu lệnh của thread kia bị nuốt vào transaction này. Lỗi SQL trên
        # autocommit cũng không để connection ở trạng thái aborted.
        with _db_lock:
            with target.cursor(row_factory=dict_row) as cur:
                cur.execute(
                    "SELECT s.value_enc, s.version, s.updated_at,"
                    " a.email AS updated_by"
                    " FROM app_settings s"
                    " LEFT JOIN accounts a ON a.id = s.updated_by"
                    " WHERE s.key = %s",
                    (SECRET,),
                )
                row = cur.fetchone()
        if row is None:
            return None
        # Đọc + đổi kiểu trong cùng một khối "được thì dùng": hàng không đúng dạng nghĩa
        # là nguồn không dùng được, rơi về env — không để lỗi hình dạng lọt ra ngoài.
        return {
            "value_enc": bytes(row["value_enc"]),
            "version": int(row["version"]),
            "updated_at": row["updated_at"],
            "updated_by": row["updated_by"],
        }
    except Exception as exc:
        _warn_once(
            "read", "Đọc app_settings thất bại (%s): dùng %s trong env", exc, ENV_KEY
        )
        return None


def _env_value() -> str | None:
    return os.environ.get(ENV_KEY, "").strip() or None


def read(conn: Any | None = None) -> Secret:
    """Khoá hiệu dụng: bản trong PG (nếu giải mã được), không thì bản trong env."""
    env_value = _env_value()
    row = _row(conn)
    if row is None:
        return Secret(env_value, "env" if env_value else None)
    version = row["version"]
    fernet = _fernet()
    if fernet is None:
        return Secret(env_value, "env" if env_value else None, version)
    try:
        value = fernet.decrypt(row["value_enc"]).decode("utf-8")
    except (InvalidToken, UnicodeDecodeError):
        _warn_once(
            "decrypt",
            "Không giải mã được khoá trong app_settings (sai %s?): dùng %s",
            SETTINGS_KEY_ENV,
            ENV_KEY,
        )
        return Secret(
            env_value, "env" if env_value else None, version, decrypt_failed=True
        )
    return Secret(
        value,
        "db",
        version,
        row["updated_at"],
        row["updated_by"],
    )


def resolve_openrouter_key(conn: Any | None = None) -> str | None:
    """Khoá OpenRouter hiệu dụng (DB thắng env); `None` khi chưa cấu hình ở đâu."""
    return read(conn).value


def current_version() -> int:
    """Version của dòng cấu hình trong PG; 0 khi chưa có. Dùng để biết phải dựng lại
    đối tượng đã đọc khoá (`JevGate`) mà không cần restart."""
    return read().version


def mask_key(key: str | None) -> str | None:
    """Bản che để hiện/lưu log: 6 ký tự đầu + `…` + 4 ký tự cuối."""
    if not key:
        return None
    if len(key) <= 12:
        return f"{key[:2]}…{key[-2:]}"
    return f"{key[:6]}…{key[-4:]}"


def key_status() -> dict:
    """Trạng thái cấu hình khoá cho tab Cấu hình; không bao giờ trả khoá đầy đủ."""
    secret = read()
    ready = _fernet() is not None
    reason: str | None = None
    if not ready:
        reason = f"chưa cấu hình {SETTINGS_KEY_ENV}"
    elif secret.decrypt_failed:
        # PG có dòng mà không giải mã được ⇒ khoá chủ đã đổi, khác "chưa cấu hình".
        reason = (
            "không giải mã được khoá đã lưu"
            f" — {SETTINGS_KEY_ENV} đã đổi? Dán lại khoá để mã hoá lại"
        )
    elif secret.value is None:
        reason = f"chưa cấu hình khoá OpenRouter (không có trong PG lẫn {ENV_KEY})"
    return {
        "configured": secret.value is not None,
        "masked": mask_key(secret.value),
        "source": secret.source,
        "version": secret.version,
        "updated_at": secret.updated_at.isoformat() if secret.updated_at else None,
        "updated_by": secret.updated_by,
        "env_fallback": _env_value() is not None,
        "settings_ready": ready,
        "decrypt_failed": secret.decrypt_failed,
        "reason": reason,
    }


def _upsert(target: Any, token: bytes, actor_id: int | None) -> dict:
    """Upsert khoá + một dòng audit trong **một** transaction của `target`."""
    with target.transaction():
        with target.cursor(row_factory=dict_row) as cur:
            cur.execute(
                "INSERT INTO app_settings (key, value_enc, version, updated_at,"
                " updated_by) VALUES (%s, %s, 1, now(), %s)"
                " ON CONFLICT (key) DO UPDATE SET"
                "   value_enc = EXCLUDED.value_enc,"
                "   version = app_settings.version + 1,"
                "   updated_at = now(),"
                "   updated_by = EXCLUDED.updated_by"
                " RETURNING version, updated_at",
                (SECRET, token, actor_id),
            )
            row = cur.fetchone()
            cur.execute(
                "INSERT INTO settings_audit (key, actor_id, action, version)"
                " VALUES (%s, %s, 'set', %s)",
                (SECRET, actor_id, row["version"]),
            )
            return row


def set_openrouter_key(
    key: str, *, actor_id: int | None, conn: Any | None = None
) -> dict:
    """Mã hoá và ghi khoá vào PG, tăng `version`, ghi audit; trả bản che + version.

    `conn` để trống thì mở **connection riêng** ngắn hạn: connection của app chia cho
    event loop (ghi trace) và worker thread (đọc khoá), nên mở transaction trên đó sẽ
    nuốt câu lệnh của thread khác. `conn` truyền vào (test) thì ghi trên đó nhưng vẫn
    nguyên tử (transaction/savepoint).

    Ném `InvalidKey` khi khoá không dùng được, `SettingsKeyMissing` khi thiếu khoá chủ
    hoặc không kết nối được PG (endpoint map thành 503).
    """
    value = key.strip()
    if (
        len(value) < MIN_KEY_LENGTH
        or any(c.isspace() for c in value)
        or not value.isascii()
        or not value.isprintable()
    ):
        raise InvalidKey(
            f"khoá phải dài ít nhất {MIN_KEY_LENGTH} ký tự ASCII in được, "
            "không có khoảng trắng"
        )
    fernet = _fernet()
    if fernet is None:
        raise SettingsKeyMissing(f"thiếu {SETTINGS_KEY_ENV} để mã hoá khoá")
    token = fernet.encrypt(value.encode("utf-8"))
    with _db_lock:
        if conn is not None:
            row = _upsert(conn, token, actor_id)
        else:
            try:
                with psycopg.connect(dsn_from_env(), connect_timeout=3) as own:
                    row = _upsert(own, token, actor_id)
            except psycopg.OperationalError as exc:
                raise SettingsKeyMissing(
                    f"không kết nối được PostgreSQL: {exc}"
                ) from exc
    return {
        "configured": True,
        "masked": mask_key(value),
        "version": int(row["version"]),
        "updated_at": row["updated_at"].isoformat(),
    }
