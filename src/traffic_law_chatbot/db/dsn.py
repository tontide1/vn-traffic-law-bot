"""DSN PostgreSQL từ môi trường (khớp mặc định của `docker-compose.yml`).

Cách cấp env (mô-đun chỉ đọc `os.environ`, KHÔNG tự đọc file `.env`):
  `set -a; . ./.env; set +a` rồi chạy lệnh, hoặc truyền trực tiếp `POSTGRES_DSN`.
Lưu ý: container Postgres chỉ nhận mật khẩu lúc KHỞI TẠO data dir — đổi mật khẩu
trong `.env`/`compose` sau lần đầu mà không tạo lại volume thì xác thực rớt
(trường hợp này test phải FAIL to chứ không được skip im lặng).
"""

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


def classify_connect_error(exc: Exception) -> str:
    """Quyết định khi không nối được PostgreSQL: `"skip"` hay `"fail"`.

    - `"skip"`: không có service để kiểm (từ chối kết nối/timeout/DNS) — test
      bỏ qua, máy không có service không bao giờ đỏ vì thiếu service.
    - `"fail"`: service tới được nhưng cấu hình sai (sai mật khẩu — vd container
      tạo trước khi đổi `.env`, thiếu `pg_hba.conf`, cấm quyền, sai role/db) —
      test phải ĐỎ kèm hướng sửa, không được skip im lặng rồi tưởng là đủ.
    """
    text = f"{type(exc).__name__}: {exc}".lower()
    misconfigured = (
        "password authentication failed",
        "no pg_hba.conf entry",
        "permission denied",
        "does not exist",
    )
    if any(marker in text for marker in misconfigured):
        return "fail"
    return "skip"
