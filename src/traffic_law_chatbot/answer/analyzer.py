"""Analyzer: một lần gọi LLM → ý định, câu viết lại, câu hỏi con.

ADR-0004 + addendum 14/10/2026.

Đầu ra JSON được kiểm schema ở đây, vì Gemini `json_object` không ép kiểu object
(HANDOFF 12/10); sai schema hoặc lỗi gọi → `hoi_luat` + câu thô, ghi lý do,
không ném lỗi.

Env (chỉ đọc `os.environ`, không tự đọc `.env`): `ANALYZER_HISTORY_MAX_CHARS` (trần ký
tự mỗi câu trong lịch sử, mặc định 1000); biến LLM xem `answer/llm.py`.
"""

import hashlib
import json
import os
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from traffic_law_chatbot.answer import llm, prompts
from traffic_law_chatbot.retrieval.retriever import Query

INTENTS = ("hoi_luat", "xa_giao", "ngoai_pham_vi")
MAX_TURNS = 6
_LIST_FIELDS = ("cau_hoi_con", "loai_phuong_tien", "ten_thuong_goi")

PROMPT = (Path(__file__).with_name("analyzer_prompt.md")).read_text(encoding="utf-8")
PROMPT_SHA256 = hashlib.sha256(PROMPT.encode("utf-8")).hexdigest()  # prompt mặc định

_SCHEMA = {
    "type": "object",
    "properties": {
        "y_dinh": {"type": "string", "enum": list(INTENTS)},
        "cau_viet_lai": {"type": "string"},
        **{f: {"type": "array", "items": {"type": "string"}} for f in _LIST_FIELDS},
    },
    "required": ["y_dinh", "cau_viet_lai", *_LIST_FIELDS],
}


@dataclass(frozen=True)
class Analysis:
    """Kết quả analyzer cho một lượt; `query` là thứ đưa vào truy hồi."""

    intent: str
    rewritten: str
    sub_questions: tuple[str, ...]
    vehicle_types: tuple[str, ...]
    common_names: tuple[str, ...]
    query: Query
    prompt_sha256: str  # mã băm của đúng prompt đã gửi (ADR-0022)
    fallback_reason: str | None = None  # None = JSON hợp lệ
    raw_output: str | None = None
    cost: float | None = None  # `response_cost`; None = không biết
    model: str | None = None  # `resp.model`: model THẬT đã trả lời
    usage: dict | None = None  # token provider trả (spec yêu cầu token từng lần gọi)


def trim_history(
    history: Sequence[tuple[str, str]], max_chars: int | None = None
) -> list[tuple[str, str]]:
    """Giữ `MAX_TURNS` lượt (hỏi, đáp) gần nhất, cắt mỗi câu theo trần ký tự.

    Lịch sử guest là dữ liệu không tin cậy: chỉ đi vào prompt dưới dạng dữ liệu.
    """
    if max_chars is None:
        max_chars = int(os.environ.get("ANALYZER_HISTORY_MAX_CHARS", "1000"))
    return [(q[:max_chars], a[:max_chars]) for q, a in list(history)[-MAX_TURNS:]]


def _parse(content: str | None) -> dict:
    """JSON đúng schema → dict; sai → ValueError có lý do."""
    data = json.loads(content or "")
    if not isinstance(data, dict):
        raise ValueError(f"không phải object: {type(data).__name__}")
    if data.get("y_dinh") not in INTENTS:
        raise ValueError(f"y_dinh sai: {data.get('y_dinh')!r}")
    rewritten = data.get("cau_viet_lai")
    if not isinstance(rewritten, str) or not rewritten.strip():
        raise ValueError("cau_viet_lai thiếu hoặc rỗng")
    for field in _LIST_FIELDS:
        value = data.get(field)
        if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
            raise ValueError(f"{field} không phải mảng chuỗi")
        data[field] = tuple(v.strip() for v in value if v.strip())
    data["cau_viet_lai"] = rewritten.strip()
    return data


def build_query(
    raw: str,
    rewritten: str,
    sub_questions: Sequence[str],
    has_history: bool,
    always_rewrite: bool = False,
) -> Query:
    """Câu đưa vào truy hồi.

    Câu ghép → câu hỏi con; có lịch sử (hoặc cờ) → câu viết lại; còn lại → câu thô.
    """
    if len(sub_questions) >= 2:
        parts = tuple(sub_questions)
    elif has_history or always_rewrite:
        parts = (rewritten,)
    else:
        parts = (raw,)
    return Query(parts=parts, has_history=has_history, raw=raw)


async def analyze(
    question: str,
    history: Sequence[tuple[str, str]] = (),
    *,
    always_rewrite: bool = False,
    model: str | None = None,
    fallbacks: Sequence[str] = (),
    pin_providers: Sequence[str] = (),
) -> Analysis:
    """Phân tích một lượt hỏi.

    `history`: các lượt (câu hỏi, câu trả lời) trước đó, cũ → mới.
    `model`/`fallbacks`/`pin_providers`: xem `llm.complete` (ADR-0022).
    """
    turns = trim_history(history)
    has_history = bool(turns)
    payload = {
        "lich_su": [{"hoi": q, "dap": a} for q, a in turns],
        "cau_hoi": question,
    }
    done: llm.Completion | None = None
    try:
        done = await llm.complete(
            "analyzer",
            json.dumps(payload, ensure_ascii=False),
            model=model,
            fallbacks=fallbacks,
            pin_providers=pin_providers,
            response_format={
                "type": "json_schema",
                "json_schema": {"name": "analyzer", "schema": _SCHEMA},
            },
        )
        data = _parse(done.text)
    except Exception as e:  # lỗi gọi hoặc sai schema → hoi_luat + câu thô
        return Analysis(
            intent="hoi_luat",
            rewritten=question,
            sub_questions=(),
            vehicle_types=(),
            common_names=(),
            query=Query(parts=(question,), has_history=has_history, raw=question),
            prompt_sha256=(
                done.prompt_sha256
                if done
                else prompts.prompt_for("analyzer", llm.resolve_model(model))[1]
            ),
            fallback_reason=f"{type(e).__name__}: {e}",
            raw_output=done.text if done else None,
            cost=done.cost if done else None,
            model=done.model if done else None,
            usage=done.usage if done else None,
        )
    return Analysis(
        intent=data["y_dinh"],
        rewritten=data["cau_viet_lai"],
        sub_questions=data["cau_hoi_con"],
        vehicle_types=data["loai_phuong_tien"],
        common_names=data["ten_thuong_goi"],
        query=build_query(
            question,
            data["cau_viet_lai"],
            data["cau_hoi_con"],
            has_history,
            always_rewrite,
        ),
        prompt_sha256=done.prompt_sha256,
        raw_output=done.text,
        cost=done.cost,
        model=done.model,
        usage=done.usage,
    )
