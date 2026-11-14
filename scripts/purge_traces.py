"""Xoá trace cũ hơn số ngày giữ (ADR-0008: 90 ngày) — ticket p8/06.

Trace lưu nguyên văn câu hỏi và câu trả lời của mọi người dùng, nên phải có lịch
xoá. `feedback` gắn trace xoá theo (`ON DELETE CASCADE`); `messages` giữ lại và chỉ
mất `trace_id` (`ON DELETE SET NULL`).

    set -a; . ./.env; set +a
    uv run python scripts/purge_traces.py --days 90 --dry-run   # in số dòng, không xoá
    uv run python scripts/purge_traces.py --days 90             # xoá thật

Lịch chạy — systemd timer, `/etc/systemd/system/purge-traces.service`:

    [Unit]
    Description=Xoá trace quá hạn giữ (ADR-0008)
    [Service]
    Type=oneshot
    WorkingDirectory=/srv/traffic-law-chatbot
    EnvironmentFile=/srv/traffic-law-chatbot/.env
    ExecStart=/usr/bin/uv run python scripts/purge_traces.py --days 90

cùng tên `.timer` (`OnCalendar=daily`, `Persistent=true`) rồi
`systemctl enable --now purge-traces.timer`. Hoặc cron của user chạy compose:

    30 3 * * * cd /srv/traffic-law-chatbot && set -a && . ./.env && set +a \\
        && uv run python scripts/purge_traces.py --days 90

In số dòng ra stdout để đọc trong log (`journalctl -u purge-traces`); `--dry-run`
trước khi hạ `--days` xuống lần đầu.
"""

from __future__ import annotations

import argparse

import psycopg

from traffic_law_chatbot.db import dsn_from_env

_CUTOFF = "now() - make_interval(days => %s)"
_SELECT = f"SELECT count(*) FROM traces WHERE created_at < {_CUTOFF}"
_DELETE = (
    f"WITH xoa AS (DELETE FROM traces WHERE created_at < {_CUTOFF} RETURNING 1)"
    " SELECT count(*) FROM xoa"
)


def purge(conn, *, days: int, dry_run: bool = False) -> int:
    """Xoá trace cũ hơn `days` ngày; trả số dòng (`dry_run`: số dòng sẽ xoá).

    Không commit: người gọi quyết định (CLI dựa vào context manager của
    `psycopg.connect`, test rollback được).
    """
    if days < 1:
        raise ValueError("days phải >= 1: 0 sẽ xoá toàn bộ trace")
    with conn.cursor() as cur:
        cur.execute(_SELECT if dry_run else _DELETE, (days,))
        return cur.fetchone()[0]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--days", type=int, default=90)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    if args.days < 1:
        parser.error("--days phải >= 1 (0 sẽ xoá toàn bộ trace)")

    with psycopg.connect(dsn_from_env()) as conn:
        rows = purge(conn, days=args.days, dry_run=args.dry_run)
    prefix = "[dry-run] sẽ xoá" if args.dry_run else "đã xoá"
    print(f"{prefix} {rows} trace cũ hơn {args.days} ngày")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
