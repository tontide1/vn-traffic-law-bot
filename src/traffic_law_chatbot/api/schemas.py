"""Schemas dữ liệu cho API FastAPI (Pydantic v2)."""

from __future__ import annotations

from typing import Annotated
from pydantic import BaseModel, Field

__all__ = ["ChatRequest", "CorpusInfoResponse", "FeedbackRequest"]


class ChatRequest(BaseModel):
    """Payload gửi câu hỏi vào endpoint /api/chat."""

    question: str = Field(..., description="Câu hỏi của người dùng")
    history: list[list[str]] | list[tuple[str, str]] = Field(
        default_factory=list,
        description="Lịch sử hội thoại: các cặp (câu_hỏi, câu_trả_lời) gần nhất",
    )


class FeedbackRequest(BaseModel):
    """Payload gửi đánh giá phản hồi 👍/👎 cho một lượt hỏi."""

    trace_id: int = Field(..., description="ID của trace tương ứng")
    rating: Annotated[
        int,
        Field(description="Đánh giá: 1 (hài lòng) hoặc -1 (không hài lòng)"),
    ]
    note: str | None = Field(default=None, description="Ghi chú chi tiết tuỳ chọn")


class CorpusInfoResponse(BaseModel):
    """Thông tin Bản corpus cho badge/header."""

    corpus_code: str = Field(..., description="Mã Bản corpus đã nạp")
    num_documents: int = Field(..., description="Số lượng văn bản trong corpus")
    date: str = Field(..., description="Ngày cập nhật corpus")
