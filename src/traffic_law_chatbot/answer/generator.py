"""Generator: một lần gọi LLM → **văn bản thường** có dấu `[n]` (ticket P4-05).

Không trả JSON (ADR-0021): kiểm tra trích dẫn tách câu và đối chiếu con số với chunk
mà chính câu đó trích. Prompt ở tệp riêng, có mã băm để ghi vào trace (spec P4).

Env (chỉ đọc `os.environ`, không tự đọc `.env`): `LLM_MODEL`, `LLM_API_BASE`,
`LLM_PROVIDER_ORDER`/`LLM_ALLOW_FALLBACKS` (ghim nhà cung cấp, ADR-0022).
"""

from __future__ import annotations

import hashlib
import json
import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import litellm

from traffic_law_chatbot.answer import prompts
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


def _usage(resp) -> dict | None:
    usage = getattr(resp, "usage", None)
    if not usage:
        return None
    return usage.model_dump() if hasattr(usage, "model_dump") else dict(usage)


async def generate(
    question: str,
    chunks: Sequence[_Chunk],
    notes: Sequence[Mapping] = (),
    *,
    degraded: bool = False,
    errors: Sequence[CitationError] = (),
    draft: str | None = None,
    model: str | None = None,
    extra_body: dict | None = None,
) -> Generation:
    """Sinh một câu trả lời; lỗi gọi LLM hoặc văn bản rỗng thì ném ra ngoài.

    `model`: `None` = `LLM_MODEL` trong env; tệp prompt chọn theo model **hiệu dụng**
    (ADR-0022). `extra_body`: `None` = lấy từ env, chỉ khi model hiệu dụng qua
    OpenRouter; `{}` = không ghim.
    """
    effective_model = model or os.environ.get("LLM_MODEL", "")
    prompt, prompt_sha256 = prompts.prompt_for("generator", effective_model)
    kwargs: dict = {
        "model": effective_model,
        "messages": [
            {"role": "system", "content": prompt},
            {
                "role": "user",
                "content": json.dumps(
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
            },
        ],
    }
    if extra_body is None:
        extra_body = prompts.provider_extra_body(effective_model)
    if extra_body:
        kwargs["extra_body"] = extra_body
    if api_base := os.environ.get("LLM_API_BASE"):
        kwargs["api_base"] = api_base
    resp = await litellm.acompletion(**kwargs)
    text = (resp.choices[0].message.content or "").strip()
    if not text:
        raise ValueError("generator trả văn bản rỗng")
    try:
        cost: float | None = litellm.completion_cost(completion_response=resp)
    except Exception:  # model local / không có bảng giá
        cost = None
    resp_model = getattr(resp, "_called_model", None) or getattr(
        resp, "model", None
    )
    if resp_model and resp_model != effective_model:
        _, prompt_sha256 = prompts.prompt_for("generator", resp_model)
    return Generation(
        text=text,
        prompt_sha256=prompt_sha256,
        cost=cost,
        usage=_usage(resp),
        model=resp_model,
    )
