"""Schemas dữ liệu cho API FastAPI (Pydantic v2)."""

from __future__ import annotations

from typing import Annotated
from pydantic import BaseModel, Field, field_validator

__all__ = ["ChatRequest", "FeedbackRequest"]


class ChatRequest(BaseModel):
    """Payload gửi câu hỏi vào endpoint /api/chat."""

    question: str = Field(
        ...,
        min_length=1,
        description="Câu hỏi của người dùng (không được rỗng, m7)",
    )
    history: list[list[str]] | list[tuple[str, str]] = Field(
        default_factory=list,
        description="Lịch sử hội thoại: các cặp (câu_hỏi, câu_trả_lời) gần nhất",
    )

    @field_validator("question")
    @classmethod
    def validate_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Câu hỏi không được chỉ chứa khoảng trắng")
        return v
    # ponytail: m7 - Pydantic validator chặn câu hỏi rỗng trước khi vào pipeline


class FeedbackRequest(BaseModel):
    """Payload gửi đánh giá phản hồi 👍/👎 cho một lượt hỏi."""

    trace_id: int = Field(..., description="ID của trace tương ứng")
    rating: Annotated[
        int,
        Field(description="Đánh giá: 1 (hài lòng) hoặc -1 (không hài lòng)"),
    ]
    note: str | None = Field(default=None, description="Ghi chú chi tiết tuỳ chọn")
