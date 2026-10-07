"""Bảng tên thường gọi → số hiệu gốc (ticket 14/15, dùng chung với analyzer ở P4).

Bảng chỉ ánh xạ tên → số hiệu gốc; ID văn bản được index (VBHN kèm ngày) lấy
từ registry (`registry.load_documents()` + quan hệ `consolidate`), không cứng
trong code (review ticket 14). Một tên có thể ứng với nhiều số hiệu gốc.
"""

from __future__ import annotations

import re

#: Tên thường gọi (đã chuẩn hoá chữ thường, một dấu cách) → danh sách số hiệu
#: gốc (không phải ID index; VBHN tra từ registry).
COMMON_NAMES: dict[str, list[str]] = {
    "luật đường bộ": ["35/2024/QH15"],
    "luật trật tự, an toàn giao thông đường bộ": ["36/2024/QH15"],
    # Biến thể không dấu phẩy, vẫn gặp trong văn bản và câu hỏi.
    "luật trật tự an toàn giao thông đường bộ": ["36/2024/QH15"],
    # Ngoài corpus (để đo bỏ sót, target_id = null).
    "luật xử lý vi phạm hành chính": ["15/2012/QH13"],
    "bộ luật hình sự": ["100/2015/QH13"],
    "luật tổ chức chính phủ": ["63/2025/QH15"],
    "luật tổ chức chính quyền địa phương": ["72/2025/QH15"],
    # Tên ngắn các Nghị định trong và ngoài corpus.
    "nghị định 168": ["168/2024/NĐ-CP"],
    "nghị định 151": ["151/2024/NĐ-CP"],
    "nghị định 336": ["336/2025/NĐ-CP"],
    "nghị định 100": ["100/2019/NĐ-CP"],
    "nghị định 10": ["10/2020/NĐ-CP"],
    "nghị định 123": ["123/2021/NĐ-CP"],
}

_WHITESPACE_RE = re.compile(r"\s+")


def normalize_name(name: str) -> str:
    """Chuẩn hoá tên để tra bảng: chữ thường, gộp khoảng trắng."""
    return _WHITESPACE_RE.sub(" ", name.strip().lower())


def lookup(name: str) -> list[str]:
    """Trả về danh sách văn bản của tên thường gọi (rỗng nếu không có)."""
    return list(COMMON_NAMES.get(normalize_name(name), []))
