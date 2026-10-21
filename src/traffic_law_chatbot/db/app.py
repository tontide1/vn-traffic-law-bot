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


def account_by_email(conn, email: str) -> dict | None:
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute("SELECT * FROM accounts WHERE lower(email) = lower(%s)", (email,))
        return cur.fetchone()


def account_by_id(conn, account_id: int) -> dict | None:
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute("SELECT * FROM accounts WHERE id = %s", (account_id,))
        return cur.fetchone()


def set_password(conn, account_id: int, password_hash: str) -> None:
    with conn.cursor() as cur:
        cur.execute(
            "UPDATE accounts SET password_hash = %s WHERE id = %s",
            (password_hash, account_id),
        )


def upsert_admin(conn, email: str, password_hash: str) -> int:
    """Lệnh seed: tạo admin, hoặc nâng tài khoản sẵn có lên admin + đặt mật khẩu mới."""
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO accounts (email, password_hash, is_admin)"
            " VALUES (%s, %s, TRUE)"
            " ON CONFLICT (lower(email)) DO UPDATE"
            " SET password_hash = EXCLUDED.password_hash, is_admin = TRUE"
            " RETURNING id",
            (email, password_hash),
        )
        return cur.fetchone()[0]


def account_turns_today(conn, account_id: int) -> int:
    """Số lượt của tài khoản từ 0 giờ hôm nay (giờ Việt Nam) — hạn mức theo ngày."""
    with conn.cursor() as cur:
        cur.execute(
            "SELECT COUNT(*) FROM traces WHERE account_id = %s AND created_at >="
            " date_trunc('day', now() AT TIME ZONE 'Asia/Ho_Chi_Minh')"
            " AT TIME ZONE 'Asia/Ho_Chi_Minh'",
            (account_id,),
        )
        return cur.fetchone()[0]


def create_conversation(conn, account_id: int, title: str) -> int:
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO conversations (account_id, title) VALUES (%s, %s)"
            " RETURNING id",
            (account_id, title),
        )
        return cur.fetchone()[0]


def owns_conversation(conn, account_id: int, conversation_id: int) -> bool:
    with conn.cursor() as cur:
        cur.execute(
            "SELECT 1 FROM conversations WHERE id = %s AND account_id = %s",
            (conversation_id, account_id),
        )
        return cur.fetchone() is not None


def add_turn(
    conn,
    conversation_id: int,
    question: str,
    answer: str,
    *,
    trace_id: int | None,
    payload: dict,
) -> None:
    """Ghi một lượt (câu hỏi + câu trả lời) và đẩy hội thoại lên đầu sidebar."""
    with conn.transaction(), conn.cursor() as cur:
        cur.execute(
            "INSERT INTO messages (conversation_id, role, content)"
            " VALUES (%s, 'user', %s)",
            (conversation_id, question),
        )
        cur.execute(
            "INSERT INTO messages (conversation_id, role, content, trace_id, payload)"
            " VALUES (%s, 'assistant', %s, %s, %s)",
            (conversation_id, answer, trace_id, Jsonb(payload)),
        )
        cur.execute(
            "UPDATE conversations SET updated_at = now() WHERE id = %s",
            (conversation_id,),
        )


def conversations_of(conn, account_id: int) -> list[dict]:
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            "SELECT id, title, updated_at FROM conversations WHERE account_id = %s"
            " ORDER BY updated_at DESC",
            (account_id,),
        )
        return list(cur.fetchall())


def turns_of(conn, conversation_id: int) -> list[dict]:
    """Các lượt theo thứ tự: `question`, `answer`, `trace_id`, `payload`."""
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            "SELECT role, content, trace_id, payload FROM messages"
            " WHERE conversation_id = %s ORDER BY id",
            (conversation_id,),
        )
        rows = cur.fetchall()
    turns: list[dict] = []
    for row in rows:
        if row["role"] == "user":
            turns.append({"question": row["content"]})
        elif turns:
            turns[-1].update(
                answer=row["content"], trace_id=row["trace_id"], payload=row["payload"]
            )
    return turns
