"""Preflight trước demo (nhóm C, HANDOFF.md:73–93).

Chạy trong container `api` (qua `make preflight`) để dùng đúng env/khoá mà app đang
chạy; cũng chạy được trên host nếu env khớp. Fail-fast, in PASS/WARN/FAIL:

1. `/api/health` sống và Qdrant/PG ok.
2. Mã Bản corpus trong health khớp artifact đã commit.
3. Khoá OpenRouter hiệu dụng (DB thắng env), chỉ in bản che.
4. Credit OpenRouter qua `GET /api/v1/key`; ngưỡng mặc định $0,50.
5. Tổng `traces.cost_usd` hôm nay (UTC) so `DAILY_BUDGET_USD`.
6. Một lượt `/api/chat` thật (trừ khi `--skip-turn`).

Bước 6 tốn khoảng $0,001. Không đọc `.env`, không in khoá, không restart,
không ghi DB ngoài trace của lượt chat thật.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections.abc import Iterable, Iterator
from typing import Any

import httpx
import psycopg

from traffic_law_chatbot.api import config, settings
from traffic_law_chatbot.corpus import build
from traffic_law_chatbot.db.dsn import dsn_from_env
from traffic_law_chatbot.retrieval.chunk_file import CHUNKS_FILENAME, read_chunks

__all__ = [
    "DEFAULT_QUESTION",
    "OPENROUTER_KEY_URL",
    "check_budget",
    "check_corpus",
    "check_credit",
    "check_health",
    "check_key",
    "check_turn",
    "evaluate_budget",
    "evaluate_credit",
    "parse_sse",
    "validate_events",
]

DEFAULT_QUESTION = "Điều 6 Nghị định 168/2024/NĐ-CP quy định mức phạt nào?"
OPENROUTER_KEY_URL = "https://openrouter.ai/api/v1/key"
REQUIRED_EVENTS = ("evidence", "answer", "done")
OK_DONE_STATUSES = {"answer", "answer_warning"}


def _number(value: Any) -> float | None:
    """Số thực từ JSON; bỏ bool và giá trị không phải số."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def evaluate_credit(data: dict, min_usd: float) -> tuple[str, str]:
    """Quyết định PASS/WARN/FAIL từ response `/key`.

    `limit_remaining` là `number|null`: null khi key không đặt hạn mức riêng.
    Khi đó dùng `effective_budget.remaining_usd` (lớp chặn trước); cả hai null
    chỉ WARN vì không có căn cứ để kết luận hết credit.
    """
    limit_remaining = data.get("limit_remaining")
    budget = data.get("effective_budget")
    budget_remaining = budget.get("remaining_usd") if isinstance(budget, dict) else None

    candidates = [
        value
        for value in (_number(limit_remaining), _number(budget_remaining))
        if value is not None
    ]
    free_tier = bool(data.get("is_free_tier"))
    detail = (
        f"limit={data.get('limit')}, limit_remaining={limit_remaining}, "
        f"usage_daily={data.get('usage_daily')}, is_free_tier={free_tier}"
    )
    if isinstance(budget, dict):
        detail += (
            f", effective_budget={budget_remaining}"
            f" ({budget.get('scope') or 'không rõ scope'})"
        )

    if not candidates:
        return (
            "WARN",
            detail + " — không xác định được hạn mức còn lại (key không đặt limit); "
            "lượt thật là chốt chặn cuối để bắt 402",
        )

    remaining = min(candidates)
    if remaining < min_usd:
        return (
            "FAIL",
            detail + f" — còn ${remaining:.6f} < ngưỡng ${min_usd:.2f}",
        )
    if free_tier:
        return (
            "WARN",
            detail + " — tài khoản free tier; model trả phí có thể không dùng được",
        )
    return (
        "PASS",
        detail + f" — còn ${remaining:.6f} >= ngưỡng ${min_usd:.2f}",
    )


def evaluate_budget(spent: float, budget: float) -> tuple[str, str]:
    """Quyết định PASS/WARN/FAIL cho chi tiêu ngày (WARN >=70 %, FAIL >=100 %)."""
    if budget <= 0:
        return "FAIL", f"DAILY_BUDGET_USD={budget} không hợp lệ (phải > 0)"
    pct = spent / budget * 100
    detail = f"hôm nay UTC: ${spent:.6f} / ${budget:.2f} ({pct:.1f}%)"
    if pct >= 100:
        return "FAIL", detail
    if pct >= 70:
        return "WARN", detail
    return "PASS", detail


def check_health(
    client: httpx.Client, origin: str, timeout: float = 10.0
) -> tuple[str, str, dict | None]:
    """GET `/api/health`; FAIL khi không 200 hoặc Qdrant/PG không ok."""
    url = origin.rstrip("/") + "/api/health"
    try:
        resp = client.get(url, timeout=timeout)
    except httpx.HTTPError as exc:
        return "FAIL", f"không gọi được {url}: {type(exc).__name__}: {exc}", None
    if resp.status_code != 200:
        return "FAIL", f"{url} trả {resp.status_code}: {resp.text[:300]}", None
    try:
        data = resp.json()
    except ValueError:
        return "FAIL", f"{url} không trả JSON", None
    bad = [key for key in ("status", "qdrant", "pg") if data.get(key) != "ok"]
    if bad:
        return "FAIL", f"health không ok ở {bad}: {data}", data
    return (
        "PASS",
        f"corpus={data.get('corpus')} model={data.get('model')} "
        f"version={data.get('version')}",
        data,
    )


def check_corpus(health: dict | None, expected: str | None = None) -> tuple[str, str]:
    """So mã corpus trong health với artifact đã commit (`build.COMMITTED`).

    `expected` được truyền từ host khi preflight chạy trong container `api`: như vậy
    vẫn bắt được image/artifact cũ, thay vì so health với chính artifact trong image.
    """
    if expected is None:
        try:
            _, expected = read_chunks(build.COMMITTED / CHUNKS_FILENAME)
        except Exception as exc:
            return (
                "FAIL",
                f"không đọc được artifact {build.COMMITTED}: "
                f"{type(exc).__name__}: {exc}",
            )
    actual = (health or {}).get("corpus")
    if actual != expected:
        return "FAIL", f"health corpus={actual!r}, artifact={expected!r}"
    return "PASS", expected


def check_key(conn: psycopg.Connection) -> tuple[str, str, settings.Secret]:
    """Khoá hiệu dụng (DB thắng env); chỉ trả bản che ra ngoài."""
    secret = settings.read(conn)
    masked = settings.mask_key(secret.value)
    if secret.decrypt_failed:
        return (
            "FAIL",
            "không giải mã được khoá trong app_settings — "
            f"{settings.SETTINGS_KEY_ENV} đã đổi? Dán lại khoá trong tab Cấu hình",
            secret,
        )
    if secret.value is None:
        return (
            "FAIL",
            f"không có khoá OpenRouter (PG lẫn {settings.ENV_KEY})",
            secret,
        )
    return (
        "PASS",
        f"source={secret.source} version={secret.version} masked={masked}",
        secret,
    )


def check_credit(
    client: httpx.Client, key: str, min_usd: float = 0.50, timeout: float = 20.0
) -> tuple[str, str, dict | None]:
    """GET `/api/v1/key`; 401/402/khác 200 là FAIL, còn lại giao cho evaluate_credit."""
    try:
        resp = client.get(
            OPENROUTER_KEY_URL,
            headers={"Authorization": f"Bearer {key}"},
            timeout=timeout,
        )
    except httpx.HTTPError as exc:
        return (
            "FAIL",
            f"không gọi được OpenRouter /key: {type(exc).__name__}: {exc}",
            None,
        )
    if resp.status_code == 401:
        return "FAIL", "OpenRouter 401 — khoá không hợp lệ hoặc đã bị thu hồi", None
    if resp.status_code == 402:
        return "FAIL", "OpenRouter 402 — tài khoản hết credit", None
    if resp.status_code != 200:
        # Không in body: phòng trường hợp lỗi của bên thứ ba có echo thông tin xác thực.
        return "FAIL", f"OpenRouter /key trả {resp.status_code}", None
    try:
        data = resp.json().get("data") or {}
    except ValueError:
        return "FAIL", "OpenRouter /key không trả JSON", None
    level, detail = evaluate_credit(data, min_usd)
    return level, detail, data


def check_budget(conn: psycopg.Connection) -> tuple[str, str]:
    """Tổng cost hôm nay theo UTC (khớp `usage_daily` của OpenRouter)."""
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT coalesce(sum(cost_usd), 0)::float8, count(*)
            FROM traces
            WHERE created_at >= (
                date_trunc('day', now() AT TIME ZONE 'UTC') AT TIME ZONE 'UTC'
            )
            """
        )
        spent, turns = cur.fetchone()
    level, detail = evaluate_budget(float(spent or 0.0), config.get_daily_budget())
    return level, f"{detail}, {turns} lượt"


def _event(name: str | None, data_lines: list[str], started: float) -> dict | None:
    if name is None:
        return None
    text = "\n".join(data_lines)
    payload: dict[str, Any] = {}
    if text:
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                payload = parsed
        except json.JSONDecodeError:
            payload = {"_raw": text}
    return {"name": name, "data": payload, "at": time.monotonic() - started}


def parse_sse(lines: Iterable[str], started: float) -> Iterator[dict]:
    """Đọc SSE thành `{name, data, at}`; bỏ comment `: ping`."""
    name: str | None = None
    data_lines: list[str] = []
    for raw in lines:
        line = raw.rstrip("\r")
        if line == "":
            event = _event(name, data_lines, started)
            if event is not None:
                yield event
            name = None
            data_lines = []
            continue
        if line.startswith(":"):
            continue
        if line.startswith("event:"):
            name = line[6:].strip()
        elif line.startswith("data:"):
            data_lines.append(line[5:].lstrip(" "))
    event = _event(name, data_lines, started)
    if event is not None:
        yield event


def validate_events(events: list[dict]) -> tuple[str, str]:
    """Hợp đồng lượt thật: evidence + answer + done, không error/refusal."""
    for event in events:
        if event["name"] == "error":
            payload = event.get("data") or {}
            message = payload.get("reason") or payload.get("message") or payload
            return "FAIL", f"lượt phát error: {message}"
    for event in events:
        if event["name"] == "refusal":
            payload = event.get("data") or {}
            return "FAIL", f"lượt bị refusal: {payload.get('reason') or payload}"

    names = [event["name"] for event in events]
    missing = [name for name in REQUIRED_EVENTS if name not in names]
    if missing:
        return "FAIL", f"thiếu event {missing} (đã nhận: {names})"

    done = next((event for event in reversed(events) if event["name"] == "done"), None)
    status = (done.get("data") or {}).get("status") if done else None
    if status not in OK_DONE_STATUSES:
        return (
            "FAIL",
            f"done.status={status!r} (mong đợi {sorted(OK_DONE_STATUSES)})",
        )
    return "PASS", f"đủ {list(REQUIRED_EVENTS)}, done.status={status}"


def check_turn(origin: str, question: str, timeout: float = 240.0) -> tuple[str, str]:
    """POST `/api/chat` và đọc SSE theo thời gian thực."""
    url = origin.rstrip("/") + "/api/chat"
    started = time.monotonic()
    events: list[dict] = []
    read_timeout = httpx.Timeout(timeout, connect=10.0, write=30.0, pool=10.0)
    try:
        with httpx.Client(timeout=read_timeout) as client:
            with client.stream("POST", url, json={"question": question}) as resp:
                if resp.status_code != 200:
                    body = resp.read().decode("utf-8", "replace")[:300]
                    return "FAIL", f"{url} trả {resp.status_code}: {body}"
                events.extend(parse_sse(resp.iter_lines(), started))
    except httpx.TimeoutException:
        names = [event["name"] for event in events]
        return "FAIL", f"timeout sau {timeout:.0f}s; event đã nhận: {names}"
    except httpx.HTTPError as exc:
        return "FAIL", f"lỗi HTTP khi gọi {url}: {type(exc).__name__}: {exc}"

    level, detail = validate_events(events)
    if events:
        first_ms = events[0]["at"] * 1000
        total_ms = events[-1]["at"] * 1000
        gaps = [
            (later["at"] - earlier["at"]) * 1000
            for earlier, later in zip(events, events[1:])
        ]
        detail += (
            f"; event=[{' '.join(event['name'] for event in events)}]"
            f"; first={first_ms:.0f}ms total={total_ms:.0f}ms"
            f" max_gap={max(gaps, default=0.0):.0f}ms"
        )
    else:
        detail += "; không nhận được event nào"
    return level, detail


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--origin",
        default="http://127.0.0.1:8080",
        help="origin của web/nginx (mặc định: %(default)s)",
    )
    parser.add_argument(
        "--min-credit-usd",
        type=float,
        default=0.50,
        help="ngưỡng credit tối thiểu (mặc định: %(default)s)",
    )
    parser.add_argument(
        "--skip-turn",
        action="store_true",
        help="bỏ bước 6 (lượt chat thật, tốn phí)",
    )
    parser.add_argument(
        "--question",
        default=DEFAULT_QUESTION,
        help="câu hỏi cho bước 6",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=240.0,
        help="timeout đọc stream bước 6, giây (mặc định: %(default)s)",
    )
    parser.add_argument(
        "--health-timeout",
        type=float,
        default=10.0,
        help="timeout health, giây (mặc định: %(default)s)",
    )
    parser.add_argument(
        "--expected-corpus",
        default=None,
        help="mã Bản corpus kỳ vọng từ host (mặc định: đọc artifact trong image)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    results: list[tuple[str, str, str]] = []

    def add(level: str, title: str, detail: str) -> None:
        results.append((level, title, detail))
        print(f"[{level}] {len(results)}. {title} — {detail}", flush=True)

    conn: psycopg.Connection | None = None
    db_error = ""
    try:
        conn = psycopg.connect(dsn_from_env(), connect_timeout=5, autocommit=True)
    except Exception as exc:  # noqa: BLE001 - preflight phải báo FAIL, không traceback
        db_error = f"{type(exc).__name__}: {exc}"

    try:
        with httpx.Client() as client:
            level, detail, health = check_health(
                client, args.origin, args.health_timeout
            )
            add(level, "Stack sống", detail)

        level, detail = check_corpus(health, args.expected_corpus)
        add(level, "Bản corpus", detail)

        secret: settings.Secret | None = None
        if conn is None:
            add("FAIL", "Khoá LLM", f"không kết nối được PostgreSQL: {db_error}")
        else:
            try:
                level, detail, secret = check_key(conn)
            except Exception as exc:  # noqa: BLE001
                level, detail = "FAIL", f"{type(exc).__name__}: {exc}"
            add(level, "Khoá LLM", detail)

        credit: dict | None = None
        if secret is None or secret.value is None:
            add("SKIP", "Credit", "chưa có khoá hiệu dụng để kiểm")
        else:
            try:
                with httpx.Client() as client:
                    level, detail, credit = check_credit(
                        client, secret.value, args.min_credit_usd
                    )
            except Exception as exc:  # noqa: BLE001
                level, detail = "FAIL", f"{type(exc).__name__}: {exc}"
            add(level, "Credit", detail)

        if conn is None:
            add("FAIL", "Ngân sách ngày", f"không kết nối được PostgreSQL: {db_error}")
        else:
            try:
                level, detail = check_budget(conn)
            except Exception as exc:  # noqa: BLE001
                level, detail = "FAIL", f"{type(exc).__name__}: {exc}"
            if credit and credit.get("usage_daily") is not None:
                detail += f"; OpenRouter usage_daily={credit.get('usage_daily')}"
            add(level, "Ngân sách ngày", detail)

        if args.skip_turn:
            add("SKIP", "Lượt thật", "--skip-turn: không gọi /api/chat")
        else:
            try:
                level, detail = check_turn(args.origin, args.question, args.timeout)
            except Exception as exc:  # noqa: BLE001
                level, detail = "FAIL", f"{type(exc).__name__}: {exc}"
            add(level, "Lượt thật", detail)
    finally:
        if conn is not None:
            conn.close()

    fails = sum(1 for level, _, _ in results if level == "FAIL")
    warns = sum(1 for level, _, _ in results if level == "WARN")
    print()
    if fails:
        print(f"PREFLIGHT: FAIL ({fails} mục)")
        return 1
    if warns:
        print(f"PREFLIGHT: WARN ({warns} mục)")
        return 0
    print("PREFLIGHT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
