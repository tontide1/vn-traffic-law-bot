"""Một lượt hỏi (ticket P4-05): analyzer → truy hồi → generator → kiểm → sinh lại.

LLM giả ở **biên LiteLLM** (`litellm.acompletion`, cùng module nên phủ cả analyzer và
generator). Bằng chứng là chunk thật của `tests/fixtures/p4-citation/chunks.jsonl` nên
phép kiểm trích dẫn chạy thật (chunk [2] có `4.000.000–6.000.000 đồng`).
"""

import asyncio
import json
from pathlib import Path
from types import SimpleNamespace

import litellm
import pytest

from traffic_law_chatbot.answer import analyzer, generator, turn
from traffic_law_chatbot.retrieval.retriever import Evidence, EvidenceChunk

FIXTURE = Path(__file__).parent / "fixtures" / "p4-citation" / "chunks.jsonl"
CORPUS = "2026-10-08@bfc575b04422"
QUESTION = "vượt đèn đỏ xe máy phạt bao nhiêu"

SAI = "Phạt 4.000.000 đồng đến 7.000.000 đồng [2]."
DUNG = "Phạt 4.000.000 đồng đến 6.000.000 đồng [2]."


def _bao_y_dinh(**overrides) -> str:
    data = {
        "y_dinh": "hoi_luat",
        "cau_viet_lai": "Mức phạt khi xe máy vượt đèn đỏ là bao nhiêu?",
        "cau_hoi_con": [],
        "loai_phuong_tien": ["xe máy"],
        "ten_thuong_goi": [],
    }
    data.update(overrides)
    return json.dumps(data, ensure_ascii=False)


class _Retriever:
    """Bộ truy hồi giả: trả thẳng Bằng chứng dựng từ fixture (không cần dịch vụ)."""

    corpus_code = CORPUS

    def __init__(self, degraded: bool = False) -> None:
        rows = [json.loads(line) for line in FIXTURE.read_text().splitlines()]
        self.evidence = Evidence(
            chunks=tuple(
                EvidenceChunk(
                    chunk_id=row["chunk_id"],
                    provision_id=row["provision_id"],
                    doc_id=row["doc_id"],
                    address=row["provision_id"],
                    text=row["text"],
                    status=row["status"],
                    via=tuple(row["via"]),
                    step="bm25",
                    rank=i,
                )
                for i, row in enumerate(rows, 1)
            ),
            degraded=degraded,
            degraded_reason="Qdrant tắt" if degraded else None,
            trace={"corpus": CORPUS, "variant": "b2s1s3a", "config_hash": "a" * 16},
        )
        self.queries: list = []

    def search(self, query, config=None):
        self.queries.append((query, config))
        return self.evidence


def _llm(monkeypatch, *, y_dinh: str | None = None, dap: list[str]):
    """LLM giả: analyzer trả JSON, generator trả lần lượt các văn bản trong `dap`."""
    calls: list[dict] = []

    async def fake(**kwargs):
        calls.append(kwargs)
        system = kwargs["messages"][0]["content"]
        if system == analyzer.PROMPT:
            content = y_dinh or _bao_y_dinh()
        else:
            assert dap, "generator gọi nhiều lần hơn số đáp giả đã chuẩn bị"
            content = dap.pop(0)
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=content))],
            usage=None,
        )

    monkeypatch.setattr(litellm, "acompletion", fake)
    return calls


def _luot(retriever, mode="g1", **kwargs) -> tuple[turn.TurnResult, list]:
    events: list = []
    result = asyncio.run(
        turn.answer_turn(
            QUESTION,
            retriever=retriever,
            mode=mode,
            on_event=lambda name, payload: events.append((name, payload)),
            **kwargs,
        )
    )
    return result, events


def _payload_guis(call: dict) -> dict:
    return json.loads(call["messages"][1]["content"])


@pytest.fixture
def retriever() -> _Retriever:
    return _Retriever()


def test_lan_dau_truot_lan_hai_qua_thi_khong_canh_bao(monkeypatch, retriever):
    calls = _llm(monkeypatch, dap=[SAI, DUNG])
    result, events = _luot(retriever)

    assert result.status == "answer" and result.errors == ()
    assert result.text == DUNG
    # Prompt sinh lại có kèm bản nháp và danh sách lỗi cụ thể
    assert [p["loai"] for p in _payload_guis(calls[-1])["loi"]] == ["con_so_khong_khop"]
    assert _payload_guis(calls[-1])["ban_nhap"] == SAI
    assert [g["kiem"]["passed"] for g in result.trace["generations"]] == [False, True]
    assert [name for name, _ in events] == [
        "analyzing",
        "retrieving",
        "evidence",
        "generating",
        "checking",
        "generating",
        "checking",
        "answer",
        "done",
    ]


def test_hai_lan_truot_thi_canh_bao_kem_vi_tri(monkeypatch, retriever):
    _llm(monkeypatch, dap=[SAI, SAI])
    result, events = _luot(retriever)

    assert result.status == "answer_warning"
    # Vị trí lỗi trỏ đúng con số trượt trong văn bản trả cho người dùng
    assert [result.text[e.start : e.end] for e in result.errors] == ["7.000.000 đồng"]
    assert events[-2][0] == "answer"
    assert events[-2][1]["status"] == "answer_warning"
    assert events[-2][1]["loi"][0]["text"] == "7.000.000 đồng"
    assert result.trace["generations"][1]["kiem"]["passed"] is False


def test_g0_bo_buoc_kiem_va_chi_sinh_mot_lan(monkeypatch, retriever):
    calls = _llm(monkeypatch, dap=[SAI])
    result, events = _luot(retriever, mode="g0")

    assert result.status == "answer" and result.errors == ()
    assert result.text == SAI  # không kiểm thì con số sai vẫn được gửi
    assert len(result.trace["generations"]) == 1
    assert result.trace["generations"][0]["kiem"] is None
    assert [name for name, _ in events] == [
        "analyzing",
        "retrieving",
        "evidence",
        "generating",
        "answer",
        "done",
    ]
    assert len(calls) == 2  # analyzer + một lần sinh, không gọi thêm


@pytest.mark.parametrize(
    ("y_dinh", "status", "text"),
    [
        ("xa_giao", "xa_giao", turn.SAMPLE_XA_GIAO),
        ("ngoai_pham_vi", "refusal", turn.SAMPLE_TU_CHOI),
    ],
)
def test_khong_luu_truong_hop_khong_tra_luat(
    monkeypatch, retriever, y_dinh, status, text
):
    calls = _llm(monkeypatch, y_dinh=_bao_y_dinh(y_dinh=y_dinh), dap=[])
    result, events = _luot(retriever)

    assert (result.status, result.text) == (status, text)
    assert len(calls) == 1  # chỉ analyzer, không gọi generator
    assert retriever.queries == []  # không truy hồi
    assert [name for name, _ in events] == ["analyzing", status, "done"]


def test_degraded_truyen_vao_prompt_va_vao_su_kien(monkeypatch):
    retriever = _Retriever(degraded=True)
    calls = _llm(monkeypatch, dap=[DUNG])
    result, events = _luot(retriever)

    assert _payload_guis(calls[-1])["degraded"] is True
    assert _payload_guis(calls[-1])["bang_chung"][1]["n"] == 2
    assert _payload_guis(calls[-1])["bang_chung"][1]["dia_chi"] == (
        "Điểm a khoản 5 Điều 6 Nghị định 168/2024/NĐ-CP"
    )
    assert [payload for name, payload in events if name == "evidence"][0]["degraded"]


def test_trace_du_ma_van_hanh_va_bang_chung(monkeypatch, retriever):
    _llm(monkeypatch, dap=[DUNG])
    result, _ = _luot(retriever)
    trace = result.trace

    assert trace["corpus"] == CORPUS
    assert trace["variant"] == "b2s1s3a"
    assert trace["config_hash"] == retriever.queries[0][1].config_hash
    assert trace["prompt_sha256"] == {
        "analyzer": analyzer.PROMPT_SHA256,
        "generator": generator.PROMPT_SHA256,
    }
    assert trace["cau_hoi_tho"] == QUESTION
    assert trace["y_dinh"] == "hoi_luat"
    assert trace["so_chunk"] == len(result.evidence.chunks)
    assert [c["rank"] for c in trace["chunks"]] == list(range(1, 8))
    assert trace["evidence"] is retriever.evidence.trace
    assert trace["chi_phi"]["cost_unknown"] is True  # LLM giả không có bảng giá
    assert trace["ms"]["total"] >= trace["ms"]["analyzer"]
