"""Chạy SQL migration theo thứ tự tên file, ghi nhận đã áp dụng."""

from pathlib import Path

_MIGRATIONS = Path(__file__).resolve().parent / "migrations"


def migrate(conn) -> list[str]:
    """Áp dụng mọi migration còn thiếu trong MỘT transaction; trả về danh sách
    đã áp dụng (rỗng khi đã đủ). Idempotent: chạy lại không đổi gì."""
    applied: list[str] = []
    with conn.cursor() as cur:
        cur.execute(
            """CREATE TABLE IF NOT EXISTS schema_migrations (
                   version TEXT PRIMARY KEY,
                   applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
               )"""
        )
        cur.execute("SELECT version FROM schema_migrations")
        done = {row[0] for row in cur.fetchall()}
        for path in sorted(_MIGRATIONS.glob("*.sql")):
            if path.stem in done:
                continue
            cur.execute(path.read_text(encoding="utf-8"))
            cur.execute(
                "INSERT INTO schema_migrations (version) VALUES (%s)",
                (path.stem,),
            )
            applied.append(path.stem)
    conn.commit()
    return applied
