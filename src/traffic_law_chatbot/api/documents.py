"""Trang "Văn bản pháp luật" (ticket P4-11): danh sách văn bản của Bản corpus đang nạp.

Công khai, chỉ đọc bảng `documents`; không trả `status_note` vì đó là ghi chú vận hành
của việc dựng corpus, không phải câu chữ hiển thị cho người dùng.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request, status

from traffic_law_chatbot.db import queries

router = APIRouter(prefix="/api/documents")


@router.get("")
def list_documents(request: Request) -> list[dict]:
    conn = request.app.state.db_conn
    if conn is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Dịch vụ cơ sở dữ liệu không khả dụng",
        )
    return queries.list_documents(conn)
