"""Chọn prompt theo model và ghim nhà cung cấp upstream (ADR-0022).

Dùng chung cho analyzer và generator: `<vai>_prompt.md` là bản mặc định, tệp
`<vai>_prompt.<khoá>.md` (khoá = phần sau dấu "/" cuối của tên model) là bản riêng
cho model đó; chưa có tệp riêng thì dùng bản mặc định.

Env (chỉ đọc `os.environ`, không tự đọc `.env`): `LLM_PROVIDER_ORDER` (danh sách nhà
cung cấp cách nhau dấu ","), `LLM_ALLOW_FALLBACKS` (mặc định `false`).
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path

_DIR = Path(__file__).parent

_TRUE = {"1", "true", "yes", "on"}


def prompt_for(role: str, model: str | None) -> tuple[str, str]:
    """Văn bản prompt của `role` cho `model` + sha256 của đúng văn bản đó."""
    path = _DIR / f"{role}_prompt.md"
    key = model.rsplit("/", 1)[-1] if model else ""
    specific = _DIR / f"{role}_prompt.{key}.md"
    if key and specific.is_file():
        path = specific
    text = path.read_text(encoding="utf-8")
    return text, hashlib.sha256(text.encode("utf-8")).hexdigest()


def provider_extra_body(model: str) -> dict | None:
    """`extra_body` ghim nhà cung cấp upstream (ADR-0022) từ env.

    Chỉ có nghĩa với model đi qua OpenRouter (`openrouter/...`): gửi trường `provider`
    cho API khác (vd Google gọi thẳng) dễ bị 400. `None` khi model không qua OpenRouter
    hoặc `LLM_PROVIDER_ORDER` rỗng. `LLM_ALLOW_FALLBACKS` thiếu = `false`.
    """
    if not model.startswith("openrouter/"):
        return None
    order = [
        name.strip()
        for name in os.environ.get("LLM_PROVIDER_ORDER", "").split(",")
        if name.strip()
    ]
    if not order:
        return None
    allow = os.environ.get("LLM_ALLOW_FALLBACKS", "").strip().lower() in _TRUE
    return {"provider": {"order": order, "allow_fallbacks": allow}}
