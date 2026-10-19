"""Chọn prompt theo model (ADR-0022).

Dùng chung cho analyzer và generator: `<vai>_prompt.md` là bản mặc định, tệp
`<vai>_prompt.<khoá>.md` (khoá = phần sau dấu "/" cuối của tên model) là bản riêng
cho model đó; chưa có tệp riêng thì dùng bản mặc định.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

_DIR = Path(__file__).parent


def prompt_for(role: str, model: str | None) -> tuple[str, str]:
    """Văn bản prompt của `role` cho `model` + sha256 của đúng văn bản đó."""
    path = _DIR / f"{role}_prompt.md"
    key = model.rsplit("/", 1)[-1] if model else ""
    specific = _DIR / f"{role}_prompt.{key}.md"
    if key and specific.is_file():
        path = specific
    text = path.read_text(encoding="utf-8")
    return text, hashlib.sha256(text.encode("utf-8")).hexdigest()
