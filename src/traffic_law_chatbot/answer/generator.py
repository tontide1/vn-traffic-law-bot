"""Generator: một lần gọi LLM → **văn bản thường** có dấu `[n]` (ticket P4-05).

Không trả JSON (ADR-0021): kiểm tra trích dẫn tách câu và đối chiếu con số với chunk
mà chính câu đó trích. Prompt ở tệp riêng, có mã băm để ghi vào trace (spec P4).

Biến env LLM: xem `answer/llm.py`.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from traffic_law_chatbot.answer import llm
from traffic_law_chatbot.answer.citation_check import CitationError
from traffic_law_chatbot.answer.display import natural_address

__all__ = ["Generation", "PROMPT_SHA256", "build_payload", "generate"]

PROMPT = (Path(__file__).with_name("generator_prompt.md")).read_text(encoding="utf-8")
PROMPT_SHA256 = hashlib.sha256(PROMPT.encode("utf-8")).hexdigest()  # prompt mặc định


class _Chunk(Protocol):
    """Phần của `EvidenceChunk` mà prompt cần."""

    provision_id: str
    text: str


@dataclass(frozen=True)
class Generation:
    """Một lần sinh: văn bản, chi phí và token (`None` = không có bảng giá)."""

    text: str
    prompt_sha256: str  # mã băm của đúng prompt đã gửi (ADR-0022)
    cost: float | None = None
    usage: dict | None = None
    model: str | None = None  # `resp.model`: model THẬT đã trả lời


def build_payload(
    question: str,
    chunks: Sequence[_Chunk],
    notes: Sequence[Mapping] = (),
    *,
    degraded: bool = False,
    errors: Sequence[CitationError] = (),
    draft: str | None = None,
) -> dict:
    """Dữ liệu đưa cho generator; `errors`/`draft` chỉ có ở lần sinh lại."""
    payload: dict = {
        "cau_hoi": question,
        "bang_chung": [
            {
                "n": n,
                "dia_chi": natural_address(chunk.provision_id),
                "noi_dung": chunk.text,
            }
            for n, chunk in enumerate(chunks, 1)
        ],
        "ghi_chu": [note.get("message", "") for note in notes],
        "degraded": degraded,
    }
    if errors:
        payload["ban_nhap"] = draft
        payload["loi"] = [{"loai": e.kind, "so": e.text} for e in errors]
    return payload


async def generate(
    question: str,
    chunks: Sequence[_Chunk],
    notes: Sequence[Mapping] = (),
    *,
    degraded: bool = False,
    errors: Sequence[CitationError] = (),
    draft: str | None = None,
    model: str | None = None,
    fallbacks: Sequence[str] = (),
    pin_providers: Sequence[str] = (),
) -> Generation:
    """Sinh một câu trả lời; lỗi gọi LLM hoặc văn bản rỗng thì ném ra ngoài.

    `model`/`fallbacks`/`pin_providers`: xem `llm.complete` (ADR-0022).
    """
    done = await llm.complete(
        "generator",
        json.dumps(
            build_payload(
                question,
                chunks,
                notes,
                degraded=degraded,
                errors=errors,
                draft=draft,
            ),
            ensure_ascii=False,
        ),
        model=model,
        fallbacks=fallbacks,
        pin_providers=pin_providers,
    )
    text = done.text.strip()
    if not text:
        raise ValueError("generator trả văn bản rỗng")
    return Generation(
        text=text,
        prompt_sha256=done.prompt_sha256,
        cost=done.cost,
        usage=done.usage,
        model=done.model,
    )
