"""Truy vấn ghi/đọc tối thiểu trên app DB (migration 002, ticket P4-03).

Không commit: transaction do caller quản lý. `ip_hmac` là HMAC của IP guest với
secret server, tính ở tầng ứng dụng; module này không bao giờ nhận IP thô.
"""

from datetime import timedelta

from psycopg.rows import dict_row
from psycopg.types.json import Jsonb


def create_account(
    conn,
    email: str,
    password_hash: str,
    *,
    is_admin: bool = False,
    role: str | None = None,
) -> int:
    """Tạo tài khoản; email trùng (không phân biệt hoa thường) ném
    `psycopg.errors.UniqueViolation`. Giữ bất biến: role <> 'user' <=> is_admin."""
    if not is_admin:
        effective_role = "user"
    elif role in ("admin", "super_admin"):
        effective_role = role
    else:
        effective_role = "admin"
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO accounts (email, password_hash, is_admin, role)"
            " VALUES (%s, %s, %s, %s) RETURNING id",
            (email, password_hash, is_admin, effective_role),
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
    # `cost_usd` đúc sang float8: cột NUMERIC trả Decimal, FastAPI serialize
    # thành chuỗi ("0.0014") và phần hiển thị gọi `usd()` trên nó thì sập. Các
    # truy vấn thống kê khác ở file này cũng đúc ::float8 — giữ một quy ước.
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            "SELECT id, created_at, account_id, intent, status, degraded, latency_ms,"
            " cost_usd::float8 AS cost_usd, detail, ip_hmac FROM traces WHERE id = %s",
            (trace_id,),
        )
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


def add_citation_report(
    conn,
    trace_id: int,
    chunk_id: str,
    reason: str,
    note: str | None,
    address: str | None,
) -> int:
    """Báo lỗi một trích dẫn cụ thể của lượt (migration 007: `feedback.kind`).

    Trùng `(trace_id, chunk_id)` ném `psycopg.errors.UniqueViolation` — tầng API đổi
    thành 409 để người dùng bấm lại không sinh thêm dòng.
    """
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO feedback (trace_id, kind, chunk_id, reason, note, address)"
            " VALUES (%s, 'citation', %s, %s, %s, %s) RETURNING id",
            (trace_id, chunk_id, reason, note, address),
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


def set_display_name(conn, account_id: int, display_name: str | None) -> None:
    """Đặt tên hiển thị; `None` = chưa đặt tên (UI rơi về email)."""
    with conn.cursor() as cur:
        cur.execute(
            "UPDATE accounts SET display_name = %s WHERE id = %s",
            (display_name, account_id),
        )


def set_password(conn, account_id: int, password_hash: str) -> None:
    with conn.cursor() as cur:
        cur.execute(
            "UPDATE accounts SET password_hash = %s WHERE id = %s",
            (password_hash, account_id),
        )


def upsert_admin(
    conn, email: str, password_hash: str, role: str = "super_admin"
) -> int:
    """Lệnh seed: tạo super_admin, hoặc nâng tài khoản sẵn có + đặt mật khẩu mới."""
    if role not in ("admin", "super_admin"):
        raise ValueError("Vai trò admin phải là 'admin' hoặc 'super_admin'")
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO accounts (email, password_hash, is_admin, role)"
            " VALUES (%s, %s, TRUE, %s)"
            " ON CONFLICT (lower(email)) DO UPDATE"
            " SET password_hash = EXCLUDED.password_hash,"
            " is_admin = TRUE, role = EXCLUDED.role"
            " RETURNING id",
            (email, password_hash, role),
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


def conversations_of(conn, account_id: int, q: str | None = None) -> list[dict]:
    """Hội thoại của tài khoản, mới nhất trước; `q` khác rỗng thì lọc theo từ khoá.

    `q` khớp tiêu đề **hoặc** nội dung tin nhắn, không phân biệt dấu (`unaccent`, nên
    gõ "khong doi mu" vẫn khớp "không đội mũ"). Mỗi hội thoại trả tối đa một tin nhắn
    khớp (`match_*`) để UI dựng snippet; dùng `strpos` thay `LIKE` để không phải escape
    `%` trong câu SQL.
    """
    with conn.cursor(row_factory=dict_row) as cur:
        if not q:
            cur.execute(
                "SELECT id, title, updated_at FROM conversations"
                " WHERE account_id = %s ORDER BY updated_at DESC",
                (account_id,),
            )
            return list(cur.fetchall())
        cur.execute(
            "SELECT c.id, c.title, c.updated_at,"
            " strpos(unaccent(lower(COALESCE(c.title, ''))), unaccent(lower(%s))) > 0"
            "   AS title_hit,"
            " m.trace_id AS match_trace_id, m.role AS match_role,"
            " m.content AS match_content"
            " FROM conversations c"
            " LEFT JOIN LATERAL ("
            "   SELECT x.trace_id, x.role, x.content FROM messages x"
            "   WHERE x.conversation_id = c.id"
            "     AND strpos(unaccent(lower(x.content)), unaccent(lower(%s))) > 0"
            "   ORDER BY x.id LIMIT 1"
            " ) m ON TRUE"
            " WHERE c.account_id = %s AND (m.content IS NOT NULL OR"
            "   strpos(unaccent(lower(COALESCE(c.title, ''))), unaccent(lower(%s)))"
            " > 0)"
            " ORDER BY c.updated_at DESC",
            (q, q, account_id, q),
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


def list_accounts(conn) -> list[dict]:
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            "SELECT id, email, is_admin, role, locked, created_at"
            " FROM accounts ORDER BY id"
        )
        return list(cur.fetchall())


def set_locked(conn, account_id: int, locked: bool) -> None:
    with conn.cursor() as cur:
        cur.execute(
            "UPDATE accounts SET locked = %s WHERE id = %s", (locked, account_id)
        )


def set_admin(conn, account_id: int, is_admin: bool, role: str | None = None) -> None:
    """Cập nhật quyền và vai trò tài khoản: đảm bảo role <> 'user' <=> is_admin."""
    if not is_admin:
        effective_role = "user"
    elif role in ("admin", "super_admin"):
        effective_role = role
    else:
        effective_role = "admin"
    with conn.cursor() as cur:
        cur.execute(
            "UPDATE accounts SET is_admin = %s, role = %s WHERE id = %s",
            (is_admin, effective_role, account_id),
        )


def super_admin_ids_for_update(conn) -> list[int]:
    """Id các super_admin hiện có, khoá dòng bằng `FOR UPDATE`.

    Chốt chặn "không thu hạ super_admin cuối cùng" đếm rồi mới ghi; hai super_admin
    hạ quyền nhau cùng lúc mà không khoá thì cả hai cùng thấy count = 2 rồi hệ thống
    về 0 super_admin. Phải gọi trong transaction.
    """
    with conn.cursor() as cur:
        cur.execute(
            "SELECT id FROM accounts WHERE role = 'super_admin' AND is_admin"
            " FOR UPDATE"
        )
        return [row[0] for row in cur.fetchall()]


def admin_ids_for_update(conn) -> list[int]:
    """Id các admin hiện có, khoá dòng bằng `FOR UPDATE`.

    Chốt chặn "thu quyền admin cuối cùng" đếm rồi mới ghi; hai admin thu quyền nhau
    cùng lúc mà không khoá thì cả hai cùng thấy count = 2 rồi hệ thống về 0 admin.
    Phải gọi trong transaction.
    """
    with conn.cursor() as cur:
        cur.execute("SELECT id FROM accounts WHERE is_admin FOR UPDATE")
        return [row[0] for row in cur.fetchall()]


def add_admin_audit(
    conn,
    *,
    actor_id: int | None,
    action: str,
    target_id: int,
    detail: dict | None = None,
) -> None:
    """Ghi một dòng nhật ký thao tác quản trị (xem migration 005)."""
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO admin_audit (actor_id, action, target_id, detail)"
            " VALUES (%s, %s, %s, %s)",
            (actor_id, action, target_id, Jsonb(detail or {})),
        )


def delete_account(
    conn,
    account_id: int,
    *,
    actor_id: int | None = None,
    purge_questions: bool = False,
) -> dict:
    """Xoá tài khoản trong MỘT transaction, giữ lại trace đã ẩn danh.

    Hội thoại xoá trước (messages CASCADE theo), rồi trace về `account_id = NULL`,
    ghi audit, cuối cùng mới xoá account — audit ghi trước để `actor_id` còn thoả khoá
    ngoại khi người thao tác cũng chính là tài khoản bị xoá.
    `purge_questions` xoá thêm `cau_hoi_tho` trong `traces.detail` (phần còn lại của
    detail giữ nguyên).
    """
    with conn.transaction(), conn.cursor() as cur:
        if purge_questions:
            cur.execute(
                "UPDATE traces SET detail = detail - 'cau_hoi_tho'"
                " WHERE account_id = %s",
                (account_id,),
            )
        cur.execute("DELETE FROM conversations WHERE account_id = %s", (account_id,))
        conversations = cur.rowcount
        cur.execute(
            "UPDATE traces SET account_id = NULL WHERE account_id = %s", (account_id,)
        )
        traces = cur.rowcount
        add_admin_audit(
            conn,
            actor_id=actor_id,
            action="delete_account",
            target_id=account_id,
            detail={
                "conversations_deleted": conversations,
                "traces_anonymised": traces,
                "questions_purged": purge_questions,
            },
        )
        cur.execute("DELETE FROM accounts WHERE id = %s", (account_id,))
    return {
        "conversations_deleted": conversations,
        "traces_anonymised": traces,
        "questions_purged": purge_questions,
    }


def usage_by_account(conn, *, days: int) -> list[dict]:
    """Số lượt, tổng chi phí, trạng thái cuối, lần hoạt động cuối trong `days` ngày.

    LEFT JOIN để tài khoản chưa hỏi lần nào vẫn có dòng 0/0 (bảng admin phải liệt kê
    đủ tài khoản, không chỉ tài khoản có lượt).
    """
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            "SELECT a.id AS account_id, a.email, COUNT(t.id) AS turns,"
            " COALESCE(SUM(t.cost_usd), 0)::float8 AS cost_usd,"
            " MAX(t.created_at) AS last_active_at,"
            " (array_agg(t.status ORDER BY t.created_at DESC, t.id DESC))[1]"
            "   AS last_status"
            " FROM accounts a LEFT JOIN traces t ON t.account_id = a.id"
            "   AND t.created_at >= now() - make_interval(days => %s)"
            " GROUP BY a.id, a.email ORDER BY a.id",
            (days,),
        )
        return list(cur.fetchall())


def list_traces(conn, *, status: str | None, limit: int, offset: int) -> list[dict]:
    """Trace mới nhất trước; `status` trống = mọi trạng thái. Không lấy `ip_hmac`."""
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            "SELECT id, created_at, account_id, status, intent, degraded,"
            " cost_usd::float8 AS cost_usd, latency_ms,"
            " detail->>'cau_hoi_tho' AS cau_hoi"
            " FROM traces WHERE (%s::text IS NULL OR status = %s)"
            " ORDER BY created_at DESC, id DESC LIMIT %s OFFSET %s",
            (status, status, limit, offset),
        )
        return list(cur.fetchall())


def list_feedback(conn, *, limit: int, offset: int) -> list[dict]:
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            "SELECT f.id, f.trace_id, f.kind, f.rating, f.note, f.chunk_id, f.reason,"
            " f.address, f.created_at,"
            " t.status, t.intent, t.detail->>'cau_hoi_tho' AS cau_hoi"
            " FROM feedback f JOIN traces t ON t.id = f.trace_id"
            " ORDER BY f.id DESC LIMIT %s OFFSET %s",
            (limit, offset),
        )
        return list(cur.fetchall())


def cost_by_day(conn, *, days: int) -> list[dict]:
    """Số lượt và tổng chi phí theo ngày giờ Việt Nam, mới nhất trước."""
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            "SELECT (created_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::date AS day,"
            " COUNT(*) AS turns, COALESCE(SUM(cost_usd), 0)::float8 AS cost_usd"
            " FROM traces GROUP BY day ORDER BY day DESC LIMIT %s",
            (days,),
        )
        return list(cur.fetchall())


# Sáu trạng thái của `traces.status` (migration 002), thứ tự cố định: client đọc
# `by_status` theo đúng các khoá này.
TRACE_STATUSES = ("answer", "answer_warning", "refusal", "xa_giao", "error", "budget")

# Lượt `error`/`budget` nhảy ra trước khi có đường trả lời (`latency_ms` = 0 ở phần lớn
# ca), để chung trong percentile sẽ kéo p50 xuống một cách giả tạo.
_LATENCY_FILTER = "status NOT IN ('error', 'budget') AND latency_ms > 0"


def _token_sum(field: str) -> str:
    """SQL token của một lượt: lần gọi analyzer + mọi lần sinh.

    `field` là đường dẫn trong object `usage` của OpenRouter, viết bằng dấu chấm
    (`prompt_tokens`, `prompt_tokens_details.cached_tokens`,
    `completion_tokens_details.reasoning_tokens`) — chỉ nhận hằng trong module này.
    Jev (System One) chỉ trả `cost_usd`, không có `usage`, nên không góp token — đừng
    suy token từ chi phí.
    """
    parts = field.split(".")
    path = "".join(f"->'{p}'" for p in parts[:-1]) + f"->>'{parts[-1]}'"
    return (
        f"COALESCE((detail->'analyzer'->'usage'{path})::bigint, 0)"
        f" + COALESCE((SELECT sum(COALESCE((g->'usage'{path})::bigint, 0))"
        f" FROM jsonb_array_elements(COALESCE(detail->'generations', '[]'::jsonb))"
        " g), 0)"
    )


_STATS_SQL = (
    "WITH t AS ("
    " SELECT (created_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::date AS day,"
    "   status, account_id, cost_usd, latency_ms, degraded,"
    "   COALESCE((detail->'chi_phi'->>'cost_unknown')::boolean, FALSE) AS cost_unknown,"
    f"   {_token_sum('prompt_tokens')} AS prompt_tokens,"
    f"   {_token_sum('completion_tokens')} AS completion_tokens,"
    f"   {_token_sum('prompt_tokens_details.cached_tokens')} AS cached_tokens,"
    f"   {_token_sum('completion_tokens_details.reasoning_tokens')}"
    " AS reasoning_tokens"
    " FROM traces WHERE created_at >= now() - make_interval(days => %s)"
    ")"
    " SELECT day, COUNT(*)::int AS turns,"
    "   COALESCE(SUM(cost_usd), 0)::float8 AS cost_usd,"
    "   COUNT(*) FILTER (WHERE account_id IS NULL)::int AS guests,"
    "   COUNT(*) FILTER (WHERE account_id IS NOT NULL)::int AS accounts,"
    + "".join(
        f"   COUNT(*) FILTER (WHERE status = '{s}')::int AS s_{s},"
        for s in TRACE_STATUSES
    )
    + "   COUNT(*) FILTER (WHERE cost_unknown)::int AS cost_unknown,"
    "   COUNT(*) FILTER (WHERE degraded)::int AS degraded,"
    "   COALESCE(SUM(prompt_tokens), 0)::bigint AS prompt_tokens,"
    "   COALESCE(SUM(completion_tokens), 0)::bigint AS completion_tokens,"
    "   COALESCE(SUM(cached_tokens), 0)::bigint AS cached_tokens,"
    "   COALESCE(SUM(reasoning_tokens), 0)::bigint AS reasoning_tokens,"
    "   ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY latency_ms)"
    f"     FILTER (WHERE {_LATENCY_FILTER}))::int AS latency_p50_ms,"
    "   ROUND(PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY latency_ms)"
    f"     FILTER (WHERE {_LATENCY_FILTER}))::int AS latency_p95_ms"
    " FROM t GROUP BY GROUPING SETS ((day), ()) ORDER BY day NULLS LAST"
)

_FEEDBACK_SQL = (
    "SELECT (created_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::date AS day,"
    " COUNT(*) FILTER (WHERE rating = 1)::int AS up,"
    " COUNT(*) FILTER (WHERE rating = -1)::int AS down"
    " FROM feedback WHERE created_at >= now() - make_interval(days => %s)"
    " GROUP BY day"
)


def _stats_row(row: dict | None, feedback: dict | None) -> dict:
    """Một dòng số liệu; `None` (ngày không có lượt) đọc thành 0, không phải null."""
    row = row or {}
    feedback = feedback or {}
    return {
        "turns": row.get("turns", 0),
        "cost_usd": row.get("cost_usd", 0.0),
        "guests": row.get("guests", 0),
        "accounts": row.get("accounts", 0),
        "by_status": {s: row.get(f"s_{s}", 0) for s in TRACE_STATUSES},
        "latency_p50_ms": row.get("latency_p50_ms"),
        "latency_p95_ms": row.get("latency_p95_ms"),
        "tokens": {
            "prompt": row.get("prompt_tokens", 0),
            "completion": row.get("completion_tokens", 0),
            "cached": row.get("cached_tokens", 0),
            "reasoning": row.get("reasoning_tokens", 0),
        },
        "cost_unknown": row.get("cost_unknown", 0),
        "degraded": row.get("degraded", 0),
        "feedback_up": feedback.get("up", 0),
        "feedback_down": feedback.get("down", 0),
    }


def stats_daily(conn, *, days: int) -> dict:
    """Số liệu gộp cho biểu đồ quản trị: `days` ngày lịch liên tiếp (giờ VN) + tổng.

    Ngày **không có lượt vẫn có dòng 0** — biểu đồ nối tắt qua lỗ hổng thời gian là
    biểu đồ nói dối. Tổng kỳ tính bằng `GROUPING SETS` trên cùng một truy vấn, nên
    p50/p95 của tổng kỳ là percentile thật, không phải trung bình của percentile ngày.

    Khác `cost_by_day` (chỉ ngày có lượt, mới nhất trước): hàm này cho cửa sổ cố định,
    cũ nhất trước, để vẽ trục thời gian.
    """
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute("SELECT (now() AT TIME ZONE 'Asia/Ho_Chi_Minh')::date AS today")
        today = cur.fetchone()["today"]
        cur.execute(_STATS_SQL, (days,))
        rows = list(cur.fetchall())
        cur.execute(_FEEDBACK_SQL, (days,))
        feedback = {r["day"]: r for r in cur.fetchall()}

    totals_row = next(r for r in rows if r["day"] is None)
    by_day = {r["day"]: r for r in rows if r["day"] is not None}
    totals = _stats_row(
        totals_row, {"up": sum(f["up"] for f in feedback.values()),
                     "down": sum(f["down"] for f in feedback.values())},
    )
    days_out = []
    for offset in range(days - 1, -1, -1):
        day = today - timedelta(days=offset)
        days_out.append(
            {"day": day.isoformat(), **_stats_row(by_day.get(day), feedback.get(day))}
        )
    return {"days": days_out, "totals": totals}
