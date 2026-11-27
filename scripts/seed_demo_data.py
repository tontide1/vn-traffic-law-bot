"""Sinh dữ liệu mẫu phong phú cho môi trường demo (app chat + trang quản trị).

    uv run python scripts/seed_demo_data.py            # thêm dữ liệu mẫu
    uv run python scripts/seed_demo_data.py --clean    # xoá sạch dữ liệu mẫu

Không bịa nội dung pháp lý: mọi trace mẫu được NHÂN BẢN từ trace thật đã có trong
DB — giữ nguyên câu hỏi, chunk, câu trả lời đã sinh, chi phí và hình dạng `detail`;
chỉ đổi thời điểm, chủ thể (tài khoản/guest) và thêm dao động độ trễ nhỏ. Hội thoại
mẫu phát lại đúng các sự kiện SSE của lượt thật nên mở lại vẫn bấm được `[n]` và
panel trích dẫn có nguyên văn.

Đánh dấu để xoá lại được: tài khoản `*@demo.traffic.local`, trace `detail.seed`, và
hội thoại thuộc tài khoản mẫu. DB không có trace thật để nhân bản thì script dừng.

Chạy lại KHÔNG ghi đè dữ liệu cũ (chỉ thêm bộ mới); muốn bộ sạch để so ảnh chụp thì
chạy `--clean` trước. Mật khẩu chung của tài khoản mẫu: `Demo@2026`.
"""

from __future__ import annotations

import argparse
import random
import secrets
from datetime import UTC, datetime, timedelta

import psycopg
from psycopg.types.json import Jsonb

from traffic_law_chatbot.api.auth import hash_password
from traffic_law_chatbot.db import dsn_from_env, migrate

SEED_TAG = "demo-v1"
DEMO_DOMAIN = "demo.traffic.local"
# Mật khẩu chung của mọi tài khoản demo; chỉ dùng cho môi trường demo cục bộ.
DEMO_PASSWORD = "Demo@2026"
SAMPLE_LOI = "Mình chưa trả lời được câu này do lỗi hệ thống. Bạn thử lại sau nhé."

# (local-part, tên hiển thị, vai trò, bị khoá)
DEMO_ACCOUNTS = [
    ("quan.tri", "Quản trị viên", "super_admin", False),
    ("bien.tap", "Biên tập viên", "admin", False),
    ("nguyen.van.an", "Nguyễn Văn An", "user", False),
    ("tran.thi.bich", "Trần Thị Bích", "user", False),
    ("le.hoang.minh", "Lê Hoàng Minh", "user", False),
    ("pham.thu.ha", "Phạm Thu Hà", "user", False),
    ("vu.duc.anh", "Vũ Đức Anh", "user", False),
    ("do.khanh.linh", "Đỗ Khánh Linh", "user", False),
    ("bui.quang.huy", "Bùi Quang Huy", "user", False),
    ("hoang.mai.phuong", "Hoàng Mai Phương", "user", False),
    ("dang.tuan.kiet", "Đặng Tuấn Kiệt", "user", False),
    ("ngo.thanh.truc", "Ngô Thanh Trúc", "user", False),
    ("dinh.cong.vinh", "Đinh Công Vinh", "user", True),
    ("ly.gia.bao", "Lý Gia Bảo", "user", True),
    ("truong.my.duyen", "Trương Mỹ Duyên", "user", False),
    ("phan.anh.tuan", "Phan Anh Tuấn", "user", False),
    ("nong.thi.sen", None, "user", False),  # chưa đặt tên hiển thị
    ("giang.van.thang", "Giang Văn Thắng", "user", False),
]

# Tài khoản có hội thoại mẫu để chụp màn hình sidebar + lượt hỏi–đáp.
CHAT_ACCOUNTS = ["nguyen.van.an", "tran.thi.bich", "le.hoang.minh"]

FEEDBACK_UP = [
    "Trả lời rõ, có trích dẫn điều khoản cụ thể.",
    "Đúng ý mình cần, mức phạt nêu khớp với nghị định.",
    "Cảm ơn, phần căn cứ pháp lý rất dễ đối chiếu.",
    "Mình đã kiểm tra lại nguyên văn, khớp.",
    "Giải thích dễ hiểu, có cả trường hợp xe máy.",
]
FEEDBACK_DOWN = [
    "Con số phạt chưa khớp với văn bản trích dẫn.",
    "Trả lời dài nhưng không nêu rõ loại phương tiện.",
    "Mình hỏi xe máy mà trả lời chung cho ô tô.",
    "Thiếu điều khoản cho trường hợp chở người ngồi sau.",
    "Câu trả lời cũ, hình như văn bản đã được sửa đổi.",
]
CITATION_NOTES = {
    "sai_so_hieu": "Số hiệu văn bản ghi trong trích dẫn không đúng.",
    "sai_dieu_khoan": "Địa chỉ điều/khoản lệch so với nguyên văn.",
    "noi_dung_lech": "Nội dung tóm tắt không khớp nguyên văn điều khoản.",
    "het_hieu_luc": "Văn bản được dẫn đã bị sửa đổi, bổ sung.",
}

ANSWER_STATUSES = ("answer", "answer_warning")
OTHER_STATUSES = ("refusal", "xa_giao", "error", "budget")


def now_utc() -> datetime:
    return datetime.now(UTC)


def _rng() -> random.Random:
    # Cố định seed để chạy lại cho ra cùng bộ dữ liệu (dễ so sánh ảnh chụp).
    return random.Random(20261124)


# ---------------------------------------------------------------- đọc/nhân bản


def _generation_text(detail: dict) -> str | None:
    """Văn bản của lần sinh CUỐI có nội dung (retry ghi thêm một phần tử)."""
    for generation in reversed(detail.get("generations") or []):
        text = (generation or {}).get("text")
        if isinstance(text, str) and text.strip():
            return text
    return None


def load_trace_pool(conn) -> list[dict]:
    """Trace THẬT (không phải mẫu) để nhân bản.

    Lượt trả lời cần đủ chunk + văn bản đã sinh (để dựng lại sự kiện SSE); lượt từ chối
    và xã giao không truy hồi nên không có `chunks` — vẫn nhân bản được nguyên khối
    `detail` của chúng.
    """
    with conn.cursor() as cur:
        cur.execute(
            "SELECT id, status, intent, degraded, cost_usd::float8, latency_ms, detail"
            " FROM traces"
            " WHERE detail->>'seed' IS DISTINCT FROM %s"
            "   AND status = ANY(%s)"
            " ORDER BY id DESC LIMIT 900",
            (SEED_TAG, list(ANSWER_STATUSES) + list(OTHER_STATUSES)),
        )
        rows = cur.fetchall()
    pool: list[dict] = []
    for trace_id, status, intent, degraded, cost, latency, detail in rows:
        if status in ANSWER_STATUSES:
            chunks = detail.get("chunks") or []
            if len(chunks) < 2 or _generation_text(detail) is None:
                continue
        pool.append(
            {
                "id": trace_id,
                "status": status,
                "intent": intent,
                "degraded": degraded,
                "cost_usd": cost,
                "latency_ms": latency,
                "detail": detail,
            }
        )
    return pool


def load_chunk_meta(conn, chunk_ids: list[str]) -> dict[str, dict]:
    """Nguyên văn + metadata văn bản cho từng `chunk_id` (để dựng payload đầy đủ)."""
    if not chunk_ids:
        return {}
    with conn.cursor() as cur:
        cur.execute(
            "SELECT p.id, p.text, p.doc_id, p.status, d.number, d.kind, d.label,"
            "       d.effective"
            " FROM provisions p LEFT JOIN documents d USING (doc_id)"
            " WHERE p.id = ANY(%s)",
            (chunk_ids,),
        )
        return {
            row[0]: {
                "text": row[1],
                "doc_id": row[2],
                "status": row[3],
                "number": row[4],
                "kind": row[5],
                "label": row[6],
                "effective": row[7],
            }
            for row in cur.fetchall()
        }


def split_address(chunk_id: str) -> dict[str, str | None]:
    """`…:Điều7.Khoản2.Điểmi` → {"dieu": "Điều 7", …} (cùng ý với `answer/display`)."""
    _, _, tail = chunk_id.partition(":")
    parts: dict[str, str | None] = {"dieu": None, "khoan": None, "diem": None}
    for piece in tail.split("."):
        for prefix, key in (("Điều", "dieu"), ("Khoản", "khoan"), ("Điểm", "diem")):
            if piece.startswith(prefix):
                parts[key] = f"{prefix} {piece[len(prefix):]}"
    return parts


def chunk_payloads(chunk_meta: dict[str, dict], chunks: list[dict]) -> list[dict]:
    """Dựng mảng `chunks` của sự kiện `evidence` như `answer/turn.py` sinh ra."""
    payload = []
    for n, chunk in enumerate(chunks, 1):
        meta = chunk_meta[chunk["chunk_id"]]
        parts = split_address(chunk["chunk_id"])
        effective = meta["effective"]
        payload.append(
            {
                "n": n,
                "chunk_id": chunk["chunk_id"],
                "dia_chi": chunk["dia_chi"],
                "noi_dung": meta["text"],
                "doc_id": meta["doc_id"],
                "so_hieu": meta["number"],
                "loai_van_ban": meta["kind"],
                "nhan": meta["label"],
                "dieu": parts["dieu"],
                "khoan": parts["khoan"],
                "diem": parts["diem"],
                "hieu_luc": meta["status"],
                "ngay_hieu_luc": effective.isoformat() if effective else None,
                "ghi_chu": [],
            }
        )
    return payload


# ------------------------------------------------------------------- ghi dữ liệu


def upsert_account(
    conn,
    email: str,
    display_name: str | None,
    role: str,
    locked: bool,
    created_at: datetime,
) -> int:
    is_admin = role != "user"
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO accounts (email, password_hash, is_admin, role, locked,"
            " display_name, created_at)"
            " VALUES (%s, %s, %s, %s, %s, %s, %s)"
            " ON CONFLICT (lower(email)) DO UPDATE SET"
            "   password_hash = EXCLUDED.password_hash,"
            "   is_admin = EXCLUDED.is_admin, role = EXCLUDED.role,"
            "   locked = EXCLUDED.locked, display_name = EXCLUDED.display_name"
            " RETURNING id",
            (
                email,
                hash_password(DEMO_PASSWORD),
                is_admin,
                role,
                locked,
                display_name,
                created_at,
            ),
        )
        return cur.fetchone()[0]


def insert_trace(
    conn,
    *,
    created_at: datetime,
    account_id: int | None,
    ip_hmac: bytes,
    intent: str | None,
    status: str,
    degraded: bool,
    cost_usd: float,
    latency_ms: int,
    detail: dict,
) -> int:
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO traces (created_at, account_id, ip_hmac, intent, status,"
            " degraded, cost_usd, latency_ms, detail)"
            " VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id",
            (
                created_at,
                account_id,
                ip_hmac,
                intent,
                status,
                degraded,
                cost_usd,
                latency_ms,
                Jsonb(detail),
            ),
        )
        return cur.fetchone()[0]


def create_conversation(conn, account_id: int, title: str, updated_at: datetime) -> int:
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO conversations (account_id, title, created_at, updated_at)"
            " VALUES (%s, %s, %s, %s) RETURNING id",
            (account_id, title, updated_at, updated_at),
        )
        return cur.fetchone()[0]


def add_turn(
    conn,
    conversation_id: int,
    question: str,
    answer: str,
    *,
    trace_id: int,
    payload: dict,
    created_at: datetime,
) -> None:
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO messages (conversation_id, role, content, created_at)"
            " VALUES (%s, 'user', %s, %s)",
            (conversation_id, question, created_at),
        )
        cur.execute(
            "INSERT INTO messages (conversation_id, role, content, trace_id, payload,"
            " created_at) VALUES (%s, 'assistant', %s, %s, %s, %s)",
            (conversation_id, answer, trace_id, Jsonb(payload), created_at),
        )


def seed_events(trace: dict, chunks: list[dict]) -> tuple[list, str]:
    """Sự kiện SSE để UI dựng lại lượt + chữ hiển thị của tin nhắn trợ lý."""
    status = trace["status"]
    detail = trace["detail"]
    if status in ANSWER_STATUSES:
        text = _generation_text(detail) or ""
        events = [
            ["analyzing", {}],
            ["retrieving", {}],
            [
                "evidence",
                {
                    "chunks": chunks,
                    "ghi_chu": [],
                    "degraded": trace["degraded"],
                    "degraded_reason": None,
                },
            ],
            ["generating", {"lan": 1, "retry": False, "loi": []}],
            ["checking", {"lan": 1}],
            [
                "answer",
                {
                    "text": text,
                    "status": status,
                    "degraded": trace["degraded"],
                    "loi": [],
                },
            ],
        ]
        return events, text
    if status == "refusal":
        question = detail.get("cau_hoi_tho") or ""
        injected = any(
            marker in question.lower()
            for marker in ("bỏ qua", "ignore previous", "system prompt", "chỉ dẫn")
        )
        reason = (
            "injection"
            if injected or detail.get("chan_boi") == "4"
            else "ngoai_pham_vi"
        )
        events = [
            ["analyzing", {}],
            ["refusal", {"text": "", "status": "refusal", "reason": reason}],
        ]
        return events, ""
    if status == "xa_giao":
        events = [
            ["analyzing", {}],
            ["answer", {"text": "", "status": "xa_giao", "degraded": False, "loi": []}],
        ]
        return events, ""
    events = [
        ["analyzing", {}],
        ["retrieving", {}],
        ["error", {"message": SAMPLE_LOI, "reason": "loi_sinh"}],
    ]
    return events, SAMPLE_LOI


# ------------------------------------------------------------------------- main


def clean(conn) -> None:
    """Xoá đúng dữ liệu mẫu (giữ trace thật và tài khoản thật)."""
    pattern = f"%@{DEMO_DOMAIN}"
    with conn.transaction(), conn.cursor() as cur:
        cur.execute("SELECT id FROM accounts WHERE lower(email) LIKE %s", (pattern,))
        ids = [row[0] for row in cur.fetchall()]
        if ids:
            cur.execute(
                "DELETE FROM admin_audit WHERE actor_id = ANY(%s)"
                " OR target_id = ANY(%s)",
                (ids, ids),
            )
            cur.execute("DELETE FROM conversations WHERE account_id = ANY(%s)", (ids,))
        cur.execute("DELETE FROM traces WHERE detail->>'seed' = %s", (SEED_TAG,))
        traces = cur.rowcount
        if ids:
            cur.execute("DELETE FROM accounts WHERE id = ANY(%s)", (ids,))
    print(
        f"Đã xoá dữ liệu mẫu: {len(ids)} tài khoản, {traces} trace"
        " (feedback xoá theo trace, hội thoại theo tài khoản)"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--clean", action="store_true", help="chỉ xoá dữ liệu mẫu")
    parser.add_argument("--traces", type=int, default=520, help="số trace nền cần sinh")
    args = parser.parse_args(argv)

    rng = _rng()
    now = now_utc()

    with psycopg.connect(dsn_from_env()) as conn:
        migrate(conn)
        if args.clean:
            clean(conn)
            conn.commit()
            return 0

        pool = load_trace_pool(conn)
        if not pool:
            print("Không có trace thật nào để nhân bản — hãy chat vài lượt trước.")
            return 1
        chunk_meta = load_chunk_meta(
            conn,
            sorted(
                {
                    c["chunk_id"]
                    for t in pool
                    for c in (t["detail"].get("chunks") or [])
                }
            ),
        )
        # Chỉ giữ trace mà mọi chunk đều có nguyên văn: thiếu một chunk là lệch số [n].
        pool = [
            t
            for t in pool
            if all(
                c["chunk_id"] in chunk_meta
                for c in (t["detail"].get("chunks") or [])
            )
        ]

        # --- tài khoản -----------------------------------------------------
        account_ids: dict[str, int] = {}
        for index, (local, display_name, role, locked) in enumerate(DEMO_ACCOUNTS):
            created = now - timedelta(
                days=rng.randint(12, 75), hours=rng.randint(0, 20)
            )
            account_ids[local] = upsert_account(
                conn, f"{local}@{DEMO_DOMAIN}", display_name, role, locked, created
            )
        conn.commit()
        chat_ids = [account_ids[local] for local in CHAT_ACCOUNTS]
        # Mọi tài khoản mẫu đều có lượt (bảng Tài khoản có người dùng thật sự), nhưng
        # 3 tài khoản có hội thoại mẫu chiếm phần lớn để biểu đồ "dùng nhiều nhất" khớp
        # với hội thoại đang xem được trong app chat.
        user_ids = [
            account_ids[local]
            for local, _name, role, _locked in DEMO_ACCOUNTS
            if role == "user"
        ]
        admin_id = account_ids["quan.tri"]

        def pick_author() -> tuple[int | None, bytes]:
            """60% lượt của tài khoản mẫu, còn lại guest (chỉ có `ip_hmac`)."""
            if rng.random() < 0.6:
                pool_ids = chat_ids if rng.random() < 0.6 else user_ids
                return rng.choice(pool_ids), secrets.token_bytes(32)
            return None, secrets.token_bytes(32)

        def feedback_time() -> datetime:
            """Thời điểm của feedback: rải trong 30 ngày, không trùng mốc trace."""
            return now - timedelta(
                days=rng.randint(0, 29), minutes=rng.randint(0, 600)
            )

        def pick_day() -> datetime:
            """30 ngày gần nhất, dồn về những ngày gần (biểu đồ có xu hướng)."""
            offset = int(30 * (rng.random() ** 1.7))
            return now - timedelta(
                days=offset, hours=rng.randint(0, 15), minutes=rng.randint(0, 59)
            )

        def clone_trace(
            source: dict, created_at: datetime, *, account_id: int | None = None
        ) -> int:
            if account_id is None:
                account_id, ip_hmac = pick_author()
            else:
                ip_hmac = secrets.token_bytes(32)
            return insert_trace(
                conn,
                created_at=created_at,
                account_id=account_id,
                ip_hmac=ip_hmac,
                intent=source["intent"],
                status=source["status"],
                degraded=source["degraded"],
                cost_usd=source["cost_usd"],
                latency_ms=max(120, int(source["latency_ms"] * rng.uniform(0.85, 1.2))),
                detail={**source["detail"], "seed": SEED_TAG},
            )

        # --- trace nền -----------------------------------------------------
        by_status: dict[str, list[dict]] = {}
        for trace in pool:
            by_status.setdefault(trace["status"], []).append(trace)
        answerish = by_status.get("answer", []) + by_status.get("answer_warning", [])
        if not answerish:
            print("Không có trace trả lời (answer) nào để nhân bản.")
            return 1

        # Tỉ lệ trạng thái của môi trường demo: đủ cả 6 trạng thái để biểu đồ và bộ lọc
        # tab Trace có dữ liệu, nhưng vẫn dồn về lượt trả lời như hệ thống thật.
        status_weights = {
            "answer": 0.62,
            "answer_warning": 0.08,
            "refusal": 0.15,
            "xa_giao": 0.07,
            "error": 0.05,
            "budget": 0.03,
        }
        statuses = list(status_weights)
        weights = [status_weights[s] for s in statuses]
        trace_ids: list[tuple[int, dict]] = []
        for _ in range(args.traces):
            status = rng.choices(statuses, weights=weights)[0]
            source = rng.choice(by_status.get(status) or answerish)
            if source["status"] != status:
                # Chưa có lượt thật cùng trạng thái (vd. `answer_warning`):
                # dùng một lượt trả lời thật rồi ghi trạng thái cảnh báo —
                # `detail` giữ nguyên.
                source = {**source, "status": status}
            trace_ids.append((clone_trace(source, pick_day()), source))
        conn.commit()

        # --- feedback ------------------------------------------------------
        ratings = reports = 0
        for trace_id, source in trace_ids:
            roll = rng.random()
            if roll < 0.13:
                up = rng.random() < 0.72
                with conn.cursor() as cur:
                    cur.execute(
                        "INSERT INTO feedback (trace_id, rating, note, created_at)"
                        " VALUES (%s, %s, %s, %s)",
                        (
                            trace_id,
                            +1 if up else -1,
                            rng.choice(FEEDBACK_UP if up else FEEDBACK_DOWN),
                            feedback_time(),
                        ),
                    )
                ratings += 1
            elif roll < 0.17 and source["detail"].get("chunks"):
                chunk = rng.choice(source["detail"]["chunks"])
                reason = rng.choice(list(CITATION_NOTES))
                with conn.cursor() as cur:
                    cur.execute(
                        "INSERT INTO feedback (trace_id, kind, chunk_id, reason, note,"
                        " address, created_at)"
                        " VALUES (%s, 'citation', %s, %s, %s, %s, %s)",
                        (
                            trace_id,
                            chunk["chunk_id"],
                            reason,
                            CITATION_NOTES[reason],
                            chunk["dia_chi"],
                            feedback_time(),
                        ),
                    )
                reports += 1
        conn.commit()

        # --- hội thoại mẫu -------------------------------------------------
        # Mỗi tài khoản mẫu vài hội thoại; lượt lấy từ trace THẬT đa dạng chủ đề.
        def distinct(pool_list: list[dict], want: int) -> list[dict]:
            seen: set[str] = set()
            picked = []
            for trace in pool_list:
                question = (trace["detail"].get("cau_hoi_tho") or "").strip()
                if not question or question in seen:
                    continue
                seen.add(question)
                picked.append(trace)
                if len(picked) == want:
                    break
            return picked

        other_sources = [
            t for s in ("refusal", "xa_giao", "error") for t in by_status.get(s, [])
        ]
        # 26 câu hỏi thật khác chủ đề, gom thành hội thoại 1–3 lượt cho 3 tài khoản.
        # Gom theo văn bản của chunk đầu để các lượt nối tiếp cùng hội thoại nói về
        # cùng một văn bản — hội thoại nhiều lượt mà đổi chủ đề trông như dữ liệu rác.
        # Lượt từ chối/xã giao không có chunk nên không có "cùng văn bản": mỗi lượt
        # đứng riêng một hội thoại, thay vì gom thành dãy từ chối vô nghĩa.
        sources = distinct(answerish, 18) + distinct(other_sources, 8)
        buckets: dict[str, list[dict]] = {}
        for index, trace in enumerate(sources):
            chunks = trace["detail"].get("chunks") or []
            topic = chunks[0]["chunk_id"].partition(":")[0] if chunks else index
            buckets.setdefault(str(topic), []).append(trace)
        groups: list[list[dict]] = []
        for bucket in buckets.values():
            while bucket:
                size = min(len(bucket), rng.choice([1, 1, 2, 3]))
                groups.append(bucket[:size])
                bucket = bucket[size:]
        rng.shuffle(groups)

        conversations = turns = 0
        for index, account_id in enumerate(chat_ids):
            for group in groups[index:: len(chat_ids)]:
                first = (group[0]["detail"].get("cau_hoi_tho") or "").strip()
                if not first:
                    continue
                last_at = now - timedelta(
                    days=rng.randint(0, 20),
                    hours=rng.randint(0, 12),
                    minutes=rng.randint(0, 59),
                )
                title = first if len(first) <= 48 else first[:47] + "…"
                conversation_id = create_conversation(
                    conn, account_id, title, last_at
                )
                conversations += 1
                for offset, source in enumerate(group):
                    question = (source["detail"].get("cau_hoi_tho") or "").strip()
                    if not question:
                        continue
                    # Lượt trong cùng hội thoại cách nhau vài phút;
                    # lượt cuối cùng rơi đúng `last_at`.
                    at = last_at - timedelta(minutes=7 * (len(group) - 1 - offset))
                    # Lượt từ chối/xã giao không truy hồi nên không có chunk.
                    source_chunks = source["detail"].get("chunks") or []
                    chunks = (
                        chunk_payloads(chunk_meta, source_chunks)
                        if source_chunks
                        else []
                    )
                    events, answer_text = seed_events(source, chunks)
                    trace_id = clone_trace(source, at, account_id=account_id)
                    events.append(
                        [
                            "done",
                            {
                                "status": source["status"],
                                "trace_id": trace_id,
                                "conversation_id": conversation_id,
                            },
                        ]
                    )
                    add_turn(
                        conn,
                        conversation_id,
                        question,
                        answer_text,
                        trace_id=trace_id,
                        payload={"status": source["status"], "events": events},
                        created_at=at,
                    )
                    turns += 1
        conn.commit()

        # --- nhật ký quản trị ----------------------------------------------
        targets = [
            account_ids[local]
            for local in ("nguyen.van.an", "ly.gia.bao", "tran.thi.bich")
        ]
        audit_rows = [
            ("grant_admin", targets[0], {"role": "admin"}),
            ("revoke_admin", targets[0], {"role": "user"}),
            (
                "delete_account",
                targets[1],
                {
                    "conversations_deleted": 3,
                    "traces_anonymised": 12,
                    "questions_purged": False,
                },
            ),
            ("grant_admin", targets[2], {"role": "admin"}),
        ]
        for action, target, detail in audit_rows:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO admin_audit (actor_id, action, target_id, detail, at)"
                    " VALUES (%s, %s, %s, %s, %s)",
                    (
                        admin_id,
                        action,
                        target,
                        Jsonb(detail),
                        now
                        - timedelta(
                            days=rng.randint(1, 25), hours=rng.randint(0, 20)
                        ),
                    ),
                )
        conn.commit()

        with conn.cursor() as cur:
            cur.execute(
                "SELECT count(*) FROM traces WHERE detail->>'seed' = %s",
                (SEED_TAG,),
            )
            seeded_traces = cur.fetchone()[0]
            cur.execute(
                "SELECT count(*) FROM feedback f JOIN traces t ON t.id = f.trace_id"
                " WHERE t.detail->>'seed' = %s",
                (SEED_TAG,),
            )
            seeded_feedback = cur.fetchone()[0]

    print(
        f"Xong: {len(DEMO_ACCOUNTS)} tài khoản demo (mật khẩu {DEMO_PASSWORD}),"
        f" {seeded_traces} trace mẫu, {conversations} hội thoại ({turns} lượt),"
        f" {seeded_feedback} feedback ({ratings} đánh giá,"
        f" {reports} báo lỗi trích dẫn),"
        f" {len(audit_rows)} dòng nhật ký quản trị."
    )
    print(
        "Đăng nhập chat: nguyen.van.an@demo.traffic.local ·"
        " quản trị: quan.tri@demo.traffic.local"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
