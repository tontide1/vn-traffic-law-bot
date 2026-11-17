"""Tạo admin (hoặc nâng tài khoản sẵn có lên admin + đặt mật khẩu mới) — ticket P4-09.

    set -a; . ./.env; set +a
    uv run python scripts/seed_admin.py --email admin@example.vn

Mật khẩu lấy từ `ADMIN_PASSWORD` nếu có (chạy không tương tác), không thì hỏi hai lần.
Tự chạy migration trước khi ghi.

`--create-only`: tài khoản đã tồn tại thì **không** đụng vào (không đổi mật khẩu,
không đổi quyền) — bootstrap compose dùng cờ này để mỗi `make up` không reset mật
khẩu admin (vé p8/05).
Muốn đặt lại mật khẩu có chủ đích thì chạy lại **không** kèm cờ (`make seed-admin`).
"""

from __future__ import annotations

import argparse
import getpass
import os
import sys

import psycopg

from traffic_law_chatbot.api.auth import hash_password
from traffic_law_chatbot.api.schemas import Credentials
from traffic_law_chatbot.db import dsn_from_env, migrate
from traffic_law_chatbot.db.app import account_by_email, upsert_admin


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--email", required=True)
    parser.add_argument(
        "--create-only",
        action="store_true",
        help="tài khoản đã tồn tại thì giữ nguyên (không reset mật khẩu/quyền)",
    )
    args = parser.parse_args(argv)

    password = os.environ.get("ADMIN_PASSWORD")
    if not password:
        password = getpass.getpass("Mật khẩu: ")
        if getpass.getpass("Nhập lại: ") != password:
            print("Hai lần nhập không khớp", file=sys.stderr)
            return 1
    try:
        creds = Credentials(email=args.email, password=password)
    except ValueError:  # không in lỗi pydantic: nó kèm input_value là mật khẩu
        msg = "Email hoặc mật khẩu không hợp lệ (mật khẩu 8–128 ký tự)"
        print(msg, file=sys.stderr)
        return 1

    with psycopg.connect(dsn_from_env()) as conn:
        migrate(conn)
        existing = account_by_email(conn, creds.email)
        if existing is not None and args.create_only:
            print(f"Admin {creds.email} đã có (id {existing['id']}) — giữ nguyên")
            return 0
        account_id = upsert_admin(
            conn, creds.email, hash_password(creds.password), role="super_admin"
        )
        conn.commit()
    print(f"Admin {creds.email} (id {account_id}) sẵn sàng")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
