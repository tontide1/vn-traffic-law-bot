"""Hàm một lượt: câu hỏi + lịch sử → analyzer → truy hồi → generator → kiểm tra.

Không phụ thuộc FastAPI (spec P4): API và harness gọi thẳng. Sinh lại G1 một lần khi
kiểm tra trượt (ADR-0021) **hoặc** khi câu trả lời không qua cổng đầu ra lớp 3
(ADR-0025): phải có ít nhất một `[n]` hợp lệ, trừ câu cố định "không tìm thấy căn cứ".
Vẫn không qua thì lượt kết thúc bằng Từ chối (`errors` rỗng, bản nháp bị bỏ) và trace
ghi `chan_boi = 3`. G0 bỏ hẳn bước kiểm, chỉ dùng để đo RQ3.

Sự kiện tiến trình đi qua `on_event(name, payload)` (callback đồng bộ, API đẩy vào
`asyncio.Queue` của SSE): `analyzing` → `retrieving` → `evidence` → `generating` →
`checking` → `answer` | `refusal` | `error` → `done`. Xã giao: `analyzing` → `answer`
(không truy hồi, không generator); ngoài phạm vi: `analyzing` → `refusal`. Sinh lại phát
thêm một `generating` với `retry: true`.

Câu chữ cố định (câu xã giao, câu Từ chối) do **UI render** theo `status` (spec P4, mục
UI): lõi trả `text = ""` cho hai trạng thái đó, chỉ giữ câu báo lỗi hệ thống.
Câu hỏi có địa chỉ pháp lý phân giải được trong corpus thì **không từ chối** dù analyzer
xếp `ngoai_pham_vi`: tra theo cấu trúc không phụ thuộc ý định (ADR-0004).

Env: `RETRIEVAL_PROFILE` (`jev` | `none_rerank` | `rerank`, mặc định `jev` —
ADR-0030) chọn Biến thể khi `config` để trống; `LLM_MODEL` cho hai lần gọi LLM.
`model`/`fallbacks` (ADR-0022) truyền thẳng xuống analyzer và generator
(`answer/llm.py`; `fallbacks` rỗng = single-model cho harness); trace ghi
`model` + `prompt_sha256` **thật** của từng lần gọi. `generator` = `None` là bình
thường khi lượt không gọi generator (xa_giao / refusal / lỗi trước bước sinh).
"""

from __future__ import annotations

import asyncio
import os
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

from traffic_law_chatbot.answer import analyzer, generator, jev
from traffic_law_chatbot.answer.citation_check import (
    THIEU_TRICH_DAN,
    CitationError,
    check_citations,
    passes_output_gate,
)
from traffic_law_chatbot.answer.display import (
    doc_metadata,
    natural_address,
    split_provision,
)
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

# Câu chữ cố định của UI để trống ô; lõi chỉ trả `status` (spec P4, mục UI).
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
    """Biến thể mặc định theo profile trong môi trường (ADR-0030: mặc định `jev`).

    Profile `jev` bắt buộc có khoá gọi Jev: bước xếp lại của RJ ném lỗi **cấu hình**
    ra ngoài `try` (ADR-0026 — hạ cấp toàn lượt sẽ ra số của hybrid đội `config_hash`
    của RJ), nên máy không có khoá mà vẫn để `jev` thì mọi lượt chết ở bước xếp lại.
    Thiếu khoá ⇒ rơi về `none_rerank`; trace vẫn ghi `variant` thật nên số không bị
    đọc nhầm thành số của Jev.
    """
    profile = os.environ.get(PROFILE_ENV, "jev")
    if profile == "jev" and not jev.co_khoa():
        profile = "none_rerank"
    name = PROFILES.get(profile)
    if name is None:
        raise ValueError(
            f"{PROFILE_ENV} không hợp lệ: {profile!r} (có: {sorted(PROFILES)})"
        )
    return VARIANTS[name]


def _ms(started: float) -> float:
    return round((time.perf_counter() - started) * 1000, 3)


def _co_dia_chi(retriever: Retriever, question: str) -> bool:
    """Câu hỏi có địa chỉ pháp lý phân giải được trong corpus (parser S1).

    Dùng đúng parser của bộ truy hồi (`AddressIndex.lookup`), không viết lại; có ứng
    viên nghĩa là tra được bằng cấu trúc nên ý định của analyzer không được chặn lượt
    (ADR-0004: tra theo cấu trúc không phụ thuộc ý định).

    Câu **chỉ nêu số hiệu văn bản** (không Điều/Khoản) không sinh ứng viên provision
    — `AddressIndex.emit` cố ý không nhồi cả danh sách Điều — nhưng vẫn là câu hỏi về
    văn bản **có trong corpus**, nên không chặn: đo 09/11/2026 (ticket 19) thấy 2/256
    câu dev rơi đúng ca này. `ngoai_corpus`/`khong_phan_giai` thì vẫn chặn.
    """
    if retriever.address is None:
        return False
    found = retriever.address.lookup(question)
    return bool(found.provision_ids) or found.resolution in (
        "van_ban",
        "provision_khong_co",
    )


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


def _jev_branch(
    decision: jev.Decision,
    trace: dict,
    emit: Callable[[str, dict], None],
) -> tuple[str, str] | None:
    """Áp nhánh Cổng quyết định: (status, text) khi lượt kết thúc, `None` ⇒ pipeline."""
    if decision.branch == "chan_q4":  # lớp 4 (ADR-0025)
        trace.update(y_dinh=None, y_dinh_dung=None, chan_boi=4)
        emit("refusal", {"text": "", "status": "refusal", "reason": "injection"})
        return "refusal", ""
    if decision.branch == "chan_som":
        trace.update(y_dinh=decision.reason, y_dinh_dung=decision.reason)
        if decision.reason == "xa_giao":
            emit(
                "answer",
                {"text": "", "status": "xa_giao", "degraded": False, "loi": []},
            )
            return "xa_giao", ""
        emit("refusal", {"text": "", "status": "refusal", "reason": "ngoai_pham_vi"})
        return "refusal", ""
    if decision.branch == "di_tat":
        record = decision.record
        trace.update(
            y_dinh="hoi_luat",
            y_dinh_dung="hoi_luat",
            cau_dung_san={
                "id": record.id,
                "corpus": record.corpus,
                "model": record.model,
                "prompt_sha256": record.prompt_sha256,
            },
        )
        emit(
            "evidence",
            {
                "chunks": list(record.chunks),
                "ghi_chu": [],
                "degraded": False,
                "degraded_reason": None,
            },
        )
        emit(
            "answer",
            {"text": record.text, "status": "answer", "degraded": False, "loi": []},
        )
        return "answer", record.text
    return None


async def answer_turn(
    question: str,
    history: Sequence[tuple[str, str]] = (),
    *,
    retriever: Retriever,
    config: VariantConfig | None = None,
    mode: str = "g1",
    jev_gate: jev.JevGate | None = None,
    always_rewrite: bool = False,
    model: str | None = None,
    fallbacks: Sequence[str] = (),
    pin_providers: Sequence[str] = (),
    on_event: Callable[[str, dict], None] | None = None,
) -> TurnResult:
    """Trả lời một lượt hỏi; `mode="g0"` bỏ bước kiểm (chỉ dùng cho đo RQ3).

    `jev_gate` = `None` ⇒ **không Jev** (harness RQ1–RQ3 và gold, ADR-0024);
    API dựng cổng một lần từ env (`jev.from_env`) rồi truyền vào mỗi lượt. Lượt có
    `history` chỉ để Q4 chặn: Jev chỉ thấy câu thô nên chặn sớm/đi tắt rơi về pipeline.
    """
    if mode not in MODES:
        raise ValueError(f"mode không hợp lệ: {mode!r} (có: {list(MODES)})")
    cfg = config or default_config()

    def emit(name: str, payload: dict | None = None) -> None:
        if on_event is not None:
            on_event(name, payload or {})

    started = time.perf_counter()
    emit("analyzing")
    ms: dict = {}
    costs: list[float | None] = []
    trace: dict = {
        "corpus": retriever.corpus_code,
        "variant": cfg.name,
        "config_hash": cfg.config_hash,
        "model": {"analyzer": None, "generator": None},
        "prompt_sha256": {"analyzer": None, "generator": None},
        "mode": mode,
        "cau_hoi_tho": question,
        "so_chunk": 0,
        "generations": [],
        "ms": ms,
    }

    gate = jev_gate
    if gate is not None:
        stamp = time.perf_counter()
        decision, trace["jev"], jev_cost = await gate.run(
            question,
            corpus_code=retriever.corpus_code,
            co_dia_chi=_co_dia_chi(retriever, question),
            co_lich_su=bool(history),
        )
        ms["jev"] = _ms(stamp)
        if jev_cost is not None:
            costs.append(jev_cost)  # vào chi_phi.total_usd ⇒ trần ngân sách ngày
        done = _jev_branch(decision, trace, emit)
        if done is not None:
            status, text = done
            return _finalize(status, text, None, (), trace, costs, started, emit)

    stamp = time.perf_counter()
    analysis = await analyzer.analyze(
        question,
        history,
        always_rewrite=always_rewrite,
        model=model,
        fallbacks=fallbacks,
        pin_providers=pin_providers,
    )
    ms["analyzer"] = _ms(stamp)
    costs.append(analysis.cost)
    trace["model"]["analyzer"] = analysis.model
    trace["prompt_sha256"]["analyzer"] = analysis.prompt_sha256
    trace.update(
        {
            "y_dinh": analysis.intent,
            "y_dinh_dung": analysis.intent,
            "analyzer": {
                "cau_viet_lai": analysis.rewritten,
                "cau_hoi_con": list(analysis.sub_questions),
                "loai_phuong_tien": list(analysis.vehicle_types),
                "ten_thuong_goi": list(analysis.common_names),
                "fallback_reason": analysis.fallback_reason,
                "raw_output": analysis.raw_output,
                "usage": analysis.usage,
            },
            "truy_van": list(analysis.query.parts),
        }
    )

    # Câu có địa chỉ pháp lý phân giải được thì chạy tiếp như `hoi_luat` dù analyzer
    # xếp ngoài phạm vi (ADR-0004); trace ghi cả ý định analyzer và ý định đã dùng.
    if analysis.intent != "hoi_luat" and _co_dia_chi(retriever, question):
        trace["y_dinh_dung"] = "hoi_luat"
    elif analysis.intent != "hoi_luat":
        # Sự kiện cuối vẫn thuộc tập của spec (`answer` | `refusal`); trạng thái của
        # trace/DB mới là `xa_giao` (câu chữ do UI render).
        if analysis.intent == "xa_giao":
            emit(
                "answer",
                {"text": "", "status": "xa_giao", "degraded": False, "loi": []},
            )
            return _finalize("xa_giao", "", None, (), trace, costs, started, emit)
        emit("refusal", {"text": "", "status": "refusal", "reason": "ngoai_pham_vi"})
        return _finalize("refusal", "", None, (), trace, costs, started, emit)

    # Lượt nối tiếp: generator phải nhận **câu viết lại** ("Còn xe máy thì sao?" một
    # mình không đủ nghĩa); đơn lượt giữ câu thô (spec P4, Generator).
    cau_hoi_generator = analysis.rewritten if analysis.query.has_history else question
    trace["cau_hoi_generator"] = cau_hoi_generator

    emit("retrieving")
    stamp = time.perf_counter()
    try:
        evidence = await asyncio.to_thread(retriever.search, analysis.query, cfg)
    except Exception as exc:
        ms["retrieval"] = _ms(stamp)
        trace["error"] = f"{type(exc).__name__}: {exc}"
        emit("error", {"message": SAMPLE_LOI, "reason": "loi_truy_hoi"})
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
    doc_meta = doc_metadata()
    chunks_payload = []
    for n, chunk in enumerate(evidence.chunks, 1):
        base_doc_id = chunk.doc_id.split("#", 1)[0]
        meta = doc_meta.get(base_doc_id, {})
        parts = split_provision(chunk.provision_id)
        chunks_payload.append(
            {
                "n": n,
                "chunk_id": chunk.chunk_id,
                "dia_chi": natural_address(chunk.provision_id),
                "noi_dung": chunk.text,
                "doc_id": chunk.doc_id,
                "so_hieu": meta.get("number"),
                "loai_van_ban": meta.get("kind"),
                "nhan": meta.get("label"),
                "dieu": parts["dieu"],
                "khoan": parts["khoan"],
                "diem": parts["diem"],
                "hieu_luc": chunk.status,
                "ngay_hieu_luc": meta.get("effective"),
                "ghi_chu": [
                    note.get("message", "")
                    for note in evidence.notes
                    if note.get("provision_id") == chunk.provision_id
                ],
            }
        )
    emit(
        "evidence",
        {
            "chunks": chunks_payload,
            "ghi_chu": [note.get("message", "") for note in evidence.notes],
            "degraded": evidence.degraded,
            "degraded_reason": evidence.degraded_reason,
        },
    )

    errors: tuple[CitationError, ...] = ()

    def fail(exc: Exception) -> TurnResult:
        trace["error"] = f"{type(exc).__name__}: {exc}"
        emit("error", {"message": SAMPLE_LOI, "reason": "loi_sinh"})
        return _finalize("error", SAMPLE_LOI, evidence, (), trace, costs, started, emit)

    # Cổng đầu ra lớp 3 (ADR-0025) chỉ áp cho G1; G0 giữ định nghĩa cũ để đo RQ3.
    dat_cong = True
    try:
        emit("generating", {"lan": 1, "retry": False, "loi": []})
        stamp = time.perf_counter()
        answer = await generator.generate(
            cau_hoi_generator,
            evidence.chunks,
            evidence.notes,
            degraded=evidence.degraded,
            model=model,
            fallbacks=fallbacks,
            pin_providers=pin_providers,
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
            dat_cong = passes_output_gate(answer.text, evidence.chunks)
            entry["kiem"] = {
                "passed": result.passed,
                "dat_cong": dat_cong,
                "loi": _error_positions(errors),
            }
            if errors or not dat_cong:
                emit(
                    "generating",
                    {"lan": 2, "retry": True, "loi": _error_positions(errors)},
                )
                # Chỉ trượt cổng (không có lỗi kiểm) thì phải nói lý do cho generator,
                # không thì payload lần 2 giống hệt lần 1 (sinh lại mù).
                loi_gui: tuple[CitationError, ...] = (
                    tuple(errors) if errors else (THIEU_TRICH_DAN,)
                )
                stamp = time.perf_counter()
                try:
                    retry = await generator.generate(
                        cau_hoi_generator,
                        evidence.chunks,
                        evidence.notes,
                        degraded=evidence.degraded,
                        errors=loi_gui,
                        draft=answer.text,
                        model=model,
                        fallbacks=fallbacks,
                        pin_providers=pin_providers,
                    )
                except Exception as exc:
                    # Lần sinh lại lỗi: gửi **bản nháp lần 1** kèm lỗi kiểm của nó
                    # (`answer_warning`), không ném cả lượt thành `error`; chỉ khi bản
                    # nháp đã qua cổng lớp 3, không thì Từ chối (ADR-0025).
                    ms["generator_retry"] = _ms(stamp)
                    trace["generations"].append(
                        {
                            "text": None,
                            "cost_usd": None,
                            "usage": None,
                            "kiem": None,
                            "loi_goi": f"{type(exc).__name__}: {exc}",
                        }
                    )
                else:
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
                    dat_cong = passes_output_gate(retry.text, evidence.chunks)
                    entry2["kiem"] = {
                        "passed": result2.passed,
                        "dat_cong": dat_cong,
                        "loi": _error_positions(result2.errors),
                    }
                    answer, errors = retry, result2.errors
    except Exception as exc:  # lỗi gọi LLM ở lần sinh đầu tiên
        return fail(exc)

    # Model + prompt THẬT của lần sinh cuối (lần 1 nếu lần sinh lại lỗi). Gán **trước**
    # nhánh Từ chối để lượt bị lớp 3 chặn vẫn còn dấu vết model/prompt đã đốt tiền.
    trace["model"]["generator"] = answer.model
    trace["prompt_sha256"]["generator"] = answer.prompt_sha256

    # Cổng lớp 3 không đạt sau cả lần sinh lại ⇒ Từ chối (ADR-0025): bỏ bản nháp vì nó
    # không có `[n]` hợp lệ, tức không đối chiếu được với Bằng chứng.
    if not dat_cong:
        trace["chan_boi"] = 3
        emit(
            "refusal",
            {"text": "", "status": "refusal", "reason": "khong_dat_cong"},
        )
        return _finalize("refusal", "", evidence, (), trace, costs, started, emit)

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
