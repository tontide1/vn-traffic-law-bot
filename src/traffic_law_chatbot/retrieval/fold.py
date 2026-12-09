"""Bỏ dấu tiếng Việt để so khớp truy vấn gõ không dấu."""

from __future__ import annotations

import unicodedata

__all__ = ["fold_diacritics"]


def fold_diacritics(text: str) -> str:
    """`Không đội mũ bảo hiểm` → `khong doi mu bao hiem`."""
    decomposed = unicodedata.normalize("NFD", text.lower())
    stripped = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return stripped.replace("đ", "d")
