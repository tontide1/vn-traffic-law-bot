"""Trang "Văn bản pháp luật" (ticket P4-11) ở biên HTTP, trên PG thật (marker `pg`).

Endpoint chỉ đọc nên không cần dọn dữ liệu; rollback cuối test giữ theo mẫu test_admin.
"""

from __future__ import annotations

import asyncio

import httpx
import pytest
from httpx import ASGITransport

from test_api_sse import TEST_PRIMARY_MODEL, TEST_SECRET
from test_db_corpus import _connect
from traffic_law_chatbot.api.app import create_app
from traffic_law_chatbot.db import migrate

pytestmark = pytest.mark.pg


@pytest.fixture
def conn():
    conn = _connect()
    migrate(conn)
    # migrate đã commit: mở sẵn transaction ngoài để rollback cuối test có tác dụng.
    conn.execute("SELECT 1")
    try:
        yield conn
    finally:
        conn.rollback()
        conn.close()


def test_guest_thay_day_du_van_ban_cua_bang_documents(conn):
    app = create_app(
        retriever=None,
        db_conn=conn,
        guest_ip_secret=TEST_SECRET,
        llm_model=TEST_PRIMARY_MODEL,
        jwt_secret=b"k" * 32,
    )
    expected = conn.execute("SELECT count(*) FROM documents").fetchone()[0]
    assert expected > 0, "Bản corpus chưa nạp vào PG: nạp corpus trước khi chạy test"

    async def _go():
        # Không cookie: trang công khai, guest xem được.
        async with httpx.AsyncClient(
            transport=ASGITransport(app=app), base_url="https://test"
        ) as guest:
            return await guest.get("/api/documents")

    res = asyncio.run(_go())

    assert res.status_code == 200
    rows = res.json()
    assert len(rows) == expected
    # status_note là ghi chú vận hành, không được lộ ra trang công khai.
    assert set(rows[0]) == {"doc_id", "so_hieu", "ten", "trang_thai"}
    # Văn bản có tiêu đề rỗng trong bảng phải vẫn có tên hiển thị.
    assert all(row["ten"].strip() for row in rows)
