"""Bỏ dấu tiếng Việt để so khớp truy vấn gõ không dấu.

PostgreSQL làm việc này bằng `unaccent` cho cột trong bảng; phía Python cần **cùng**
phép biến đổi cho truy vấn (và cho lần quét dự phòng trên chunk đã nạp trong RAM), nếu
không hai đường tìm kiếm sẽ khớp khác nhau.

Chỉ NFD + bỏ combining marks + `đ`/`Đ` → `d`: đủ cho tiếng Việt, không đụng chữ khác.
"""

from __future__ import annotations

import unicodedata

__all__ = ["fold_diacritics"]


def fold_diacritics(text: str) -> str:
    """`Không đội mũ bảo hiểm` → `khong doi mu bao hiem`."""
    decomposed = unicodedata.normalize("NFD", text.lower())
    stripped = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return stripped.replace("đ", "d")
