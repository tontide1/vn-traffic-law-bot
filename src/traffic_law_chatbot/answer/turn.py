"""Hàm một lượt: câu hỏi + lịch sử → analyzer → truy hồi → generator → kiểm tra.

Không phụ thuộc FastAPI (spec P4): API và harness gọi thẳng. Sinh lại G1 một lần khi
kiểm tra trượt (ADR-0021); G0 bỏ hẳn bước kiểm, chỉ dùng để đo RQ3.

Sự kiện tiến trình đi qua `on_event(name, payload)` (callback đồng bộ, API đẩy vào
`asyncio.Queue` của SSE): `analyzing` → `retrieving` → `evidence` → `generating` →
`checking` → `answer` | `refusal` | `error` → `done`. Xã giao: `analyzing` → `answer`
(không truy hồi, không generator); ngoài phạm vi: `analyzing` → `refusal`. Sinh lại phát
thêm một `generating` với `retry: true`.

Env: `RETRIEVAL_PROFILE` (`mac_dinh` | `gpu`, mặc định `mac_dinh` — ADR-0020) chọn
Biến thể khi `config` để trống; `LLM_MODEL`/`LLM_API_BASE` cho hai lần gọi LLM.
"""

from __future__ import annotations

import asyncio
import os
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

from traffic_law_chatbot.answer import analyzer, generator
from traffic_law_chatbot.answer.citation_check import CitationError, check_citations
from traffic_law_chatbot.answer.display import natural_address
from traffic_law_chatbot.retrieval.retriever import (
    PROFILES,
    VARIANTS,
    Evidence,
    Retriever,
    VariantConfig,
)

__all__ = ["MODES", "PROFILE_ENV", "TurnResult", "answer_turn", "default_config"]

PROFILE_ENV = "RETRIEVAL_PROFILE"
MODES = ("g0", "g1")

# Câu chữ cố định của lõi; UI có thể render bản riêng theo trạng thái (spec P4).
SAMPLE_XA_GIAO = (
    "Chào bạn! Mình là trợ lý tra cứu quy định giao thông đường bộ. Bạn hỏi mình "
    "về mức phạt, giấy phép lái xe, đăng ký xe hay thủ tục hành chính nhé."
)
SAMPLE_TU_CHOI = (
    "Câu hỏi này nằm ngoài phạm vi dữ liệu của mình: corpus chỉ gồm quy định pháp "
    "luật về trật tự, an toàn giao thông đường bộ. Bạn hỏi lại trong phạm vi đó nhé."
)
SAMPLE_LOI = "Mình chưa trả lời được câu này do lỗi hệ thống. Bạn thử lại sau nhé."


@dataclass(frozen=True)
class TurnResult:
    """Kết quả một lượt: trạng thái cuối, văn bản, Bằng chứng, lỗi kiểm và bản trace."""

    status: str
    text: str
    evidence: Evidence | None = None
    errors: tuple[CitationError, ...] = ()
    trace: dict = field(default_factory=dict)


def default_config() -> VariantConfig:
    """Biến thể mặc định theo profile trong môi trường (ADR-0020)."""
    profile = os.environ.get(PROFILE_ENV, "mac_dinh")
    name = PROFILES.get(profile)
    if name is None:
        raise ValueError(
            f"{PROFILE_ENV} không hợp lệ: {profile!r} (có: {sorted(PROFILES)})"
        )
    return VARIANTS[name]


def _ms(started: float) -> float:
    return round((time.perf_counter() - started) * 1000, 3)


def _error_positions(errors: Sequence[CitationError]) -> list[dict]:
    """Lỗi kiểm kèm vị trí trong câu trả lời (để UI tô vàng con số trượt)."""
    return [
        {
            "kind": e.kind,
            "sentence": e.sentence,
            "start": e.start,
            "end": e.end,
            "text": e.text,
        }
        for e in errors
    ]


def _finalize(
    status: str,
    text: str,
    evidence: Evidence | None,
    errors: tuple[CitationError, ...],
    trace: dict,
    costs: Sequence[float | None],
    started: float,
    emit: Callable[[str, dict], None],
) -> TurnResult:
    trace["chi_phi"] = {
        "total_usd": sum(cost for cost in costs if cost),
        # `response_cost` rỗng (model local / không bảng giá) ⇒ cộng 0 và ghi cờ
        "cost_unknown": any(cost is None for cost in costs),
    }
    trace["ms"]["total"] = _ms(started)
    emit("done", {"status": status})
    return TurnResult(
        status=status, text=text, evidence=evidence, errors=errors, trace=trace
    )


async def answer_turn(
    question: str,
    history: Sequence[tuple[str, str]] = (),
    *,
    retriever: Retriever,
    config: VariantConfig | None = None,
    mode: str = "g1",
    always_rewrite: bool = False,
    on_event: Callable[[str, dict], None] | None = None,
) -> TurnResult:
    """Trả lời một lượt hỏi; `mode="g0"` bỏ bước kiểm (chỉ dùng cho đo RQ3)."""
    if mode not in MODES:
        raise ValueError(f"mode không hợp lệ: {mode!r} (có: {list(MODES)})")
    cfg = config or default_config()

    def emit(name: str, payload: dict | None = None) -> None:
        if on_event is not None:
            on_event(name, payload or {})

    started = time.perf_counter()
    emit("analyzing")
    stamp = time.perf_counter()
    analysis = await analyzer.analyze(question, history, always_rewrite=always_rewrite)
    ms = {"analyzer": _ms(stamp)}
    costs: list[float | None] = [analysis.cost]
    trace: dict = {
        "corpus": retriever.corpus_code,
        "variant": cfg.name,
        "config_hash": cfg.config_hash,
        "prompt_sha256": {
            "analyzer": analyzer.PROMPT_SHA256,
            "generator": generator.PROMPT_SHA256,
        },
        "mode": mode,
        "cau_hoi_tho": question,
        "y_dinh": analysis.intent,
        "analyzer": {
            "cau_viet_lai": analysis.rewritten,
            "cau_hoi_con": list(analysis.sub_questions),
            "loai_phuong_tien": list(analysis.vehicle_types),
            "ten_thuong_goi": list(analysis.common_names),
            "fallback_reason": analysis.fallback_reason,
            "raw_output": analysis.raw_output,
        },
        "truy_van": list(analysis.query.parts),
        "so_chunk": 0,
        "generations": [],
        "ms": ms,
    }

    if analysis.intent != "hoi_luat":
        status = "xa_giao" if analysis.intent == "xa_giao" else "refusal"
        text = SAMPLE_XA_GIAO if status == "xa_giao" else SAMPLE_TU_CHOI
        emit(status, {"text": text, "status": status})
        return _finalize(status, text, None, (), trace, costs, started, emit)

    emit("retrieving")
    stamp = time.perf_counter()
    try:
        evidence = await asyncio.to_thread(retriever.search, analysis.query, cfg)
    except Exception as exc:  # lỗi truy hồi: kết thúc lượt bằng sự kiện `error`
        ms["retrieval"] = _ms(stamp)
        trace["error"] = f"{type(exc).__name__}: {exc}"
        emit("error", {"message": trace["error"]})
        return _finalize("error", SAMPLE_LOI, None, (), trace, costs, started, emit)
    ms["retrieval"] = _ms(stamp)
    trace["evidence"] = evidence.trace
    trace["chunks"] = [
        {
            "chunk_id": chunk.chunk_id,
            "step": chunk.step,
            "rank": chunk.rank,
            "dia_chi": natural_address(chunk.provision_id),
        }
        for chunk in evidence.chunks
    ]
    trace["so_chunk"] = len(evidence.chunks)
    emit(
        "evidence",
        {
            "chunks": [
                {
                    "n": n,
                    "chunk_id": chunk.chunk_id,
                    "dia_chi": natural_address(chunk.provision_id),
                    "noi_dung": chunk.text,
                }
                for n, chunk in enumerate(evidence.chunks, 1)
            ],
            "ghi_chu": [note.get("message", "") for note in evidence.notes],
            "degraded": evidence.degraded,
            "degraded_reason": evidence.degraded_reason,
        },
    )

    errors: tuple[CitationError, ...] = ()

    def fail(exc: Exception) -> TurnResult:
        trace["error"] = f"{type(exc).__name__}: {exc}"
        emit("error", {"message": trace["error"]})
        return _finalize("error", SAMPLE_LOI, evidence, (), trace, costs, started, emit)

    try:
        emit("generating", {"lan": 1})
        stamp = time.perf_counter()
        answer = await generator.generate(
            question, evidence.chunks, evidence.notes, degraded=evidence.degraded
        )
        ms["generator"] = _ms(stamp)
        costs.append(answer.cost)
        entry = {
            "text": answer.text,
            "cost_usd": answer.cost,
            "usage": answer.usage,
            "kiem": None,
        }
        trace["generations"].append(entry)

        if mode == "g1":
            emit("checking", {"lan": 1})
            stamp = time.perf_counter()
            result = check_citations(answer.text, evidence.chunks)
            ms["check"] = _ms(stamp)
            errors = result.errors
            entry["kiem"] = {"passed": result.passed, "loi": _error_positions(errors)}
            if errors:
                emit(
                    "generating",
                    {"lan": 2, "retry": True, "loi": _error_positions(errors)},
                )
                stamp = time.perf_counter()
                retry = await generator.generate(
                    question,
                    evidence.chunks,
                    evidence.notes,
                    degraded=evidence.degraded,
                    errors=errors,
                    draft=answer.text,
                )
                ms["generator_retry"] = _ms(stamp)
                costs.append(retry.cost)
                entry2 = {
                    "text": retry.text,
                    "cost_usd": retry.cost,
                    "usage": retry.usage,
                    "kiem": None,
                }
                trace["generations"].append(entry2)
                emit("checking", {"lan": 2})
                stamp = time.perf_counter()
                result2 = check_citations(retry.text, evidence.chunks)
                ms["check_retry"] = _ms(stamp)
                entry2["kiem"] = {
                    "passed": result2.passed,
                    "loi": _error_positions(result2.errors),
                }
                answer, errors = retry, result2.errors
    except Exception as exc:  # lỗi gọi LLM, kể cả ở lần sinh lại
        return fail(exc)

    status = "answer_warning" if errors else "answer"
    emit(
        "answer",
        {
            "text": answer.text,
            "status": status,
            "degraded": evidence.degraded,
            "loi": _error_positions(errors),
        },
    )
    return _finalize(status, answer.text, evidence, errors, trace, costs, started, emit)
