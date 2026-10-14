"""Truy vấn ghi/đọc tối thiểu trên app DB (migration 002, ticket P4-03).

Không commit: transaction do caller quản lý. `ip_hmac` là HMAC của IP guest với
secret server, tính ở tầng ứng dụng; module này không bao giờ nhận IP thô.
"""

from psycopg.rows import dict_row
from psycopg.types.json import Jsonb


def create_account(
    conn, email: str, password_hash: str, *, is_admin: bool = False
) -> int:
    """Tạo tài khoản; email trùng (không phân biệt hoa thường) ném
    `psycopg.errors.UniqueViolation`."""
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO accounts (email, password_hash, is_admin)"
            " VALUES (%s, %s, %s) RETURNING id",
            (email, password_hash, is_admin),
        )
        return cur.fetchone()[0]


def insert_trace(
    conn,
    *,
    status: str,
    latency_ms: int,
    intent: str | None = None,
    account_id: int | None = None,
    ip_hmac: bytes | None = None,
    degraded: bool = False,
    cost_usd: float = 0,
    detail: dict | None = None,
) -> int:
    """Ghi một trace (một lượt); trả `trace_id`."""
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO traces (status, latency_ms, intent, account_id,"
            " ip_hmac, degraded, cost_usd, detail)"
            " VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING id",
            (
                status,
                latency_ms,
                intent,
                account_id,
                ip_hmac,
                degraded,
                cost_usd,
                Jsonb(detail or {}),
            ),
        )
        return cur.fetchone()[0]


def trace_by_id(conn, trace_id: int) -> dict | None:
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute("SELECT * FROM traces WHERE id = %s", (trace_id,))
        return cur.fetchone()


def add_feedback(conn, trace_id: int, rating: int, note: str | None = None) -> int:
    """👍 = 1, 👎 = -1; gắn với trace của lượt."""
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO feedback (trace_id, rating, note) VALUES (%s, %s, %s)"
            " RETURNING id",
            (trace_id, rating, note),
        )
        return cur.fetchone()[0]


def feedback_of(conn, trace_id: int) -> list[dict]:
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            "SELECT * FROM feedback WHERE trace_id = %s ORDER BY id", (trace_id,)
        )
        return list(cur.fetchall())
