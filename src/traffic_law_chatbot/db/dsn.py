"""DSN PostgreSQL từ môi trường (khớp mặc định của `docker-compose.yml`)."""

import os


def dsn_from_env() -> str:
    """Chuỗi kết nối: ưu tiên `POSTGRES_DSN`, ngược lại ghép từ các biến thành
    phần (mặc định trỏ service compose trên máy này)."""
    direct = os.environ.get("POSTGRES_DSN")
    if direct:
        return direct
    user = os.environ.get("POSTGRES_USER", "traffic")
    password = os.environ.get("POSTGRES_PASSWORD", "traffic")
    db = os.environ.get("POSTGRES_DB", "traffic_law")
    host = os.environ.get("POSTGRES_HOST", "127.0.0.1")
    port = os.environ.get("POSTGRES_PORT", "5432")
    return f"dbname={db} user={user} password={password} host={host} port={port}"
