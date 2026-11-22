"""Trang "Văn bản pháp luật" (ticket P4-11) và tra cứu văn bản.

Hai nhóm việc, cùng một router:

- `GET /api/documents`: danh sách văn bản của Bản corpus đang nạp. Công khai, chỉ đọc
  bảng `documents`; không trả `status_note` vì đó là ghi chú vận hành của việc dựng
  corpus, không phải câu chữ hiển thị cho người dùng.
- `GET /api/documents/search`: tra cứu theo từ khoá, dùng **cùng** chỉ mục BM25 của chat
  (`Retriever.lookup`) nên kết quả chỉ gồm điều còn hiệu lực, không cần PostgreSQL.
- `GET /api/documents/{doc_id}`: toàn văn một văn bản, đọc bảng `provisions` theo thứ tự
  văn bản (tab "Toàn văn" của panel).

`/search` phải khai báo TRƯỚC `/{doc_id:path}`, nếu không "search" bị coi là `doc_id`.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, Request, status
import psycopg

from traffic_law_chatbot.answer.display import (
    doc_metadata,
    natural_address,
    split_provision,
)
from traffic_law_chatbot.db import queries

router = APIRouter(prefix="/api/documents")

# Ngắn hơn ngưỡng này thì BM25 chỉ khớp nhiễu (và UI cũng chưa cho gõ).
MIN_LOOKUP_CHARS = 2
LOOKUP_LIMIT = 20
SNIPPET_CHARS = 600


def _conn(request: Request):
    conn = request.app.state.db_conn
    if conn is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Dịch vụ cơ sở dữ liệu không khả dụng",
        )
    return conn


@router.get("")
def list_documents(request: Request) -> list[dict]:
    return queries.list_documents(_conn(request))


@router.get("/search")
def search_documents(
    request: Request, q: str = Query(default="", max_length=200)
) -> list[dict]:
    """Tra cứu điều/khoản theo từ khoá; trả tối đa `LOOKUP_LIMIT` kết quả.

    Địa chỉ và số hiệu lấy từ `documents.jsonl` của artifact (cùng nguồn chat dùng),
    nên endpoint chạy được cả khi PostgreSQL tắt — giống `Retriever`.
    """
    retriever = request.app.state.retriever
    if retriever is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Bộ truy hồi chưa sẵn sàng",
        )
    query = q.strip()
    if len(query) < MIN_LOOKUP_CHARS:
        return []
    meta = doc_metadata()
    results = []
    for chunk, score in retriever.lookup(query, k=LOOKUP_LIMIT):
        doc_id = chunk["doc_id"].split("#", 1)[0]  # `#pN` là chi tiết ID máy của VBHN
        parts = split_provision(chunk["provision_id"])
        info = meta.get(doc_id, {})
        results.append(
            {
                "doc_id": doc_id,
                "so_hieu": info.get("number"),
                "ten": info.get("label"),
                "dia_chi": natural_address(chunk["provision_id"]),
                "dieu": parts["dieu"],
                "khoan": parts["khoan"],
                "diem": parts["diem"],
                "hieu_luc": chunk.get("status"),
                "snippet": chunk["text"][:SNIPPET_CHARS],
                "score": round(score, 4),
            }
        )
    return results


@router.get("/{doc_id:path}")
def document_detail(doc_id: str, request: Request) -> dict:
    try:
        found = queries.document_with_provisions(_conn(request), doc_id)
    except psycopg.Error as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Không đọc được cơ sở dữ liệu",
        ) from exc
    if found is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy văn bản"
        )
    return found
