"""Schemas dữ liệu cho API FastAPI (Pydantic v2)."""

from __future__ import annotations

from typing import Annotated, Literal
from pydantic import BaseModel, Field, field_validator

__all__ = [
    "AdminFlag",
    "ChatRequest",
    "CitationReportRequest",
    "Credentials",
    "FeedbackRequest",
    "LockRequest",
    "PasswordChange",
    "TempPassword",
]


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
    conversation_id: int | None = Field(
        default=None,
        description="Tài khoản: hội thoại đang tiếp; trống = hội thoại mới",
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


class CitationReportRequest(BaseModel):
    """Báo lỗi một trích dẫn cụ thể của lượt (vé "Báo lỗi trích dẫn").

    `chunk_id` phải là một trích dẫn thật của trace — tầng API đối chiếu với evidence
    đã lưu, không tin danh sách client gửi lên.
    """

    trace_id: int = Field(..., description="ID trace của lượt chứa trích dẫn")
    chunk_id: str = Field(
        ..., min_length=1, max_length=200, description="ID chunk bị báo lỗi"
    )
    reason: Literal[
        "sai_so_hieu", "sai_dieu_khoan", "noi_dung_lech", "het_hieu_luc"
    ] = Field(
        ..., description="Lý do trích dẫn sai"
    )
    note: str | None = Field(
        default=None, max_length=500, description="Ghi chú chi tiết tuỳ chọn"
    )


# Mật khẩu có trần độ dài vì mỗi lần băm scrypt tốn CPU/bộ nhớ.
Password = Annotated[str, Field(min_length=8, max_length=128)]


class Credentials(BaseModel):
    email: str = Field(..., max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: Password


class PasswordChange(BaseModel):
    old_password: str = Field(..., max_length=128)
    new_password: Password


class ProfileUpdate(BaseModel):
    """Tên hiển thị trong hồ sơ. Chuỗi rỗng = xoá tên, UI rơi về email."""

    display_name: str = Field(default="", max_length=40)


class LockRequest(BaseModel):
    locked: bool


class AdminFlag(BaseModel):
    """Cấp (`true`) hoặc thu (`false`) quyền admin / vai trò quản trị."""

    is_admin: bool | None = None
    role: str | None = None

    @field_validator("role")
    @classmethod
    def _check_role(cls, v: str | None) -> str | None:
        if v is not None and v not in ("user", "admin", "super_admin"):
            raise ValueError("role phải là 'user', 'admin' hoặc 'super_admin'")
        return v


class TempPassword(BaseModel):
    """Mật khẩu tạm do admin đặt; người dùng đổi lại qua Cài đặt."""

    password: Password
