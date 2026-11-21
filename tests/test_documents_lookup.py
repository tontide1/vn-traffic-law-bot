"""Tra cứu văn bản (BM25 của bộ truy hồi) ở biên HTTP.

Không cần PostgreSQL: endpoint đọc artifact `documents.jsonl` + chỉ mục đã dựng, nên
test chạy trên mọi máy. Trạng thái hiệu lực của kết quả là trạng thái **provision**.
"""

from __future__ import annotations

import asyncio

import httpx
from httpx import ASGITransport

from test_api_sse import TEST_PRIMARY_MODEL, TEST_SECRET
from traffic_law_chatbot.api.app import create_app
from traffic_law_chatbot.retrieval.retriever import Retriever

LOOKUP_FIELDS = {
    "doc_id",
    "so_hieu",
    "ten",
    "dia_chi",
    "dieu",
    "khoan",
    "diem",
    "hieu_luc",
    "snippet",
    "score",
}


def _app(retriever):
    return create_app(
        retriever=retriever,
        guest_ip_secret=TEST_SECRET,
        llm_model=TEST_PRIMARY_MODEL,
    )


def test_tra_cuu_khong_dau_ra_dung_dieu_va_nguong_hai_ky_tu():
    app = _app(Retriever.build(sources={}))

    async def _go():
        async with httpx.AsyncClient(
            transport=ASGITransport(app=app), base_url="https://test"
        ) as guest:
            return (
                await guest.get("/api/documents/search", params={"q": "x"}),
                await guest.get(
                    "/api/documents/search", params={"q": "khong doi mu bao hiem"}
                ),
                await guest.get(
                    "/api/documents/search",
                    params={"q": "mức phạt không đội mũ bảo hiểm"},
                ),
            )

    short, khong_dau, co_dau = asyncio.run(_go())

    assert short.status_code == 200
    assert short.json() == []
    rows = khong_dau.json()
    assert rows, "gõ không dấu vẫn phải tra được"
    assert set(rows[0]) == LOOKUP_FIELDS
    # `doc_id` phải là ID văn bản để mở được toàn văn, không kèm hậu tố `#pN` của VBHN.
    assert "#" not in rows[0]["doc_id"]
    assert rows[0]["snippet"].strip()
    # Cùng một điều cho truy vấn có dấu và không dấu (đo trên corpus đã chốt).
    assert rows[0]["dia_chi"] == co_dau.json()[0]["dia_chi"]


def test_tra_cuu_503_khi_chua_dung_bo_truy_hoi():
    app = _app(None)

    async def _go():
        async with httpx.AsyncClient(
            transport=ASGITransport(app=app), base_url="https://test"
        ) as guest:
            return await guest.get("/api/documents/search", params={"q": "mũ bảo hiểm"})

    assert asyncio.run(_go()).status_code == 503
