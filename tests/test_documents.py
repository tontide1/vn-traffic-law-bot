"""Trang "Văn bản pháp luật" (ticket P4-11) ở biên HTTP, trên PG thật (marker `pg`).

Endpoint chỉ đọc nên không cần dọn dữ liệu; rollback cuối test giữ theo mẫu test_admin.
"""

from __future__ import annotations

import asyncio

import httpx
import pytest
from httpx import ASGITransport
from urllib.parse import quote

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


def test_toan_van_mot_van_ban_doc_tu_bang_provisions(conn):
    """Tab "Toàn văn": đúng văn bản, đúng thứ tự `doc_order`, 404 khi không có."""
    app = create_app(
        retriever=None,
        db_conn=conn,
        guest_ip_secret=TEST_SECRET,
        llm_model=TEST_PRIMARY_MODEL,
        jwt_secret=b"k" * 32,
    )
    doc_id, expected_count = conn.execute(
        "SELECT doc_id, count(*) FROM provisions GROUP BY doc_id"
        " ORDER BY count(*) DESC LIMIT 1"
    ).fetchone()
    expected_ids = [
        row[0]
        for row in conn.execute(
            "SELECT id FROM provisions WHERE doc_id = %s ORDER BY doc_order", (doc_id,)
        ).fetchall()
    ]

    async def _go():
        async with httpx.AsyncClient(
            transport=ASGITransport(app=app), base_url="https://test"
        ) as guest:
            found = await guest.get("/api/documents/" + quote(doc_id, safe=""))
            missing = await guest.get("/api/documents/khong-co-van-ban-nay")
            return found, missing

    found, missing = asyncio.run(_go())

    assert found.status_code == 200
    body = found.json()
    assert set(body) == {"document", "provisions"}
    assert body["document"]["doc_id"] == doc_id
    assert {
        "doc_id",
        "so_hieu",
        "ten",
        "trang_thai",
        "ngay_hieu_luc",
        "ghi_chu",
    } == set(body["document"])
    assert len(body["provisions"]) == expected_count
    assert [p["id"] for p in body["provisions"]] == expected_ids
    assert set(body["provisions"][0]) == {"id", "address", "kind", "text", "status"}
    assert missing.status_code == 404
