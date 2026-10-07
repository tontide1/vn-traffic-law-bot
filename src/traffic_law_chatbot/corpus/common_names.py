"""Bảng tên thường gọi → văn bản (ticket 14, dùng chung với analyzer ở P4).

Một tên có thể ứng với nhiều văn bản (ví dụ "Luật Đường bộ" vừa là văn bản
gốc 35/2024/QH15 vừa là VBHN 49/VBHN-VPQH đang index). Bộ phân tích địa chỉ
(`legal_address`) lọc danh sách này theo văn bản đang index (`known_docs`):
chỉ giữ văn bản có trong corpus; không có văn bản nào trong corpus thì trả
một đích `target_id = null` theo văn bản đầu danh sách (để đo bỏ sót).

Ngày VBHN: 55/VBHN-VPQH là 23/03/2026 (xác minh PDF gốc, candidates.md ¹³);
49/VBHN-VPQH là 17/03/2026 (tests/test_pdf_only_units.py DOC49, HANDOFF mục 6).
"""

from __future__ import annotations

import re

#: Tên thường gọi (đã chuẩn hoá chữ thường, một dấu cách) → danh sách văn bản,
#: văn bản hiện hành (đang index) đứng trước.
COMMON_NAMES: dict[str, list[str]] = {
    "luật đường bộ": ["49/VBHN-VPQH@2026-03-17", "35/2024/QH15"],
    "luật trật tự, an toàn giao thông đường bộ": [
        "55/VBHN-VPQH@2026-03-23",
        "36/2024/QH15",
    ],
    # Biến thể không dấu phẩy, vẫn gặp trong văn bản và câu hỏi.
    "luật trật tự an toàn giao thông đường bộ": [
        "55/VBHN-VPQH@2026-03-23",
        "36/2024/QH15",
    ],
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
