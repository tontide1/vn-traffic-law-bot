"""Một lượt hỏi (ticket P4-05): analyzer → truy hồi → generator → kiểm → sinh lại.

LLM giả ở **biên HTTP** (`llm.chat_completion`, cùng module nên phủ cả analyzer và
generator). Bằng chứng là chunk thật của `tests/fixtures/p4-citation/chunks.jsonl` nên
phép kiểm trích dẫn chạy thật (chunk [2] có `4.000.000–6.000.000 đồng`).
Chỉ mục địa chỉ cho ca "câu có địa chỉ pháp lý" là **parser S1 thật** trên artifact đã
commit — không mock parser, vì chính nó là điều kiện của ADR-0004.
"""

import asyncio
import json
from pathlib import Path

from llm_fake import llm_json

from traffic_law_chatbot.answer import llm
import pytest

from traffic_law_chatbot.answer import analyzer, generator, turn
from traffic_law_chatbot.corpus import build
from traffic_law_chatbot.retrieval.address_lookup import AddressIndex
from traffic_law_chatbot.retrieval.retriever import Evidence, EvidenceChunk

FIXTURE = Path(__file__).parent / "fixtures" / "p4-citation" / "chunks.jsonl"
CORPUS = "2026-10-08@bfc575b04422"
QUESTION = "vượt đèn đỏ xe máy phạt bao nhiêu"
# Câu 8 của lượt chạy dev: analyzer xếp `ngoai_pham_vi` nhưng địa chỉ phân giải được.
CAU_DIA_CHI = "Nội dung của Khoản 1 Điều 4 Thông tư 105/2026/TT-BCA là gì?"
# Ticket 19 (09/11/2026): câu **chỉ nêu số hiệu văn bản** của corpus — parser trả
# `van_ban`, cố ý không sinh ứng viên provision, nhưng câu vẫn thuộc phạm vi.
CAU_CHI_VAN_BAN = "Thông tư 71/2025/TT-BXD quy định gì?"
# Văn bản ngoài corpus: có địa chỉ nhưng không phân giải được ⇒ vẫn bị chặn.
CAU_NGOAI_CORPUS = "Nghị định 100/2019/NĐ-CP Điều 5 quy định gì?"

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
    """Bộ truy hồi giả: trả thẳng Bằng chứng dựng từ fixture (không cần dịch vụ).

    `address` là chỉ mục địa chỉ thật khi ca test cần parser S1; `loi_truy_hoi` để
    kiểm nhánh lỗi truy hồi.
    """

    corpus_code = CORPUS
    address = None

    def __init__(self, degraded: bool = False, *, address=None, loi_truy_hoi=False):
        rows = [json.loads(line) for line in FIXTURE.read_text().splitlines()]
        self.address = address
        self.loi_truy_hoi = loi_truy_hoi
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
        if self.loi_truy_hoi:
            raise ConnectionError("Qdrant/BM25 hỏng")
        return self.evidence


def _llm(
    monkeypatch, *, y_dinh: str | None = None, dap: list[str], model=None, usage=None
):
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
        if isinstance(content, Exception):
            raise content
        return llm_json(
            content,
            usage=usage,
            model=model,
        )

    monkeypatch.setattr(llm, "chat_completion", fake)
    return calls


def _luot(retriever, mode="g1", question=QUESTION, history=(), **kwargs) -> tuple:
    events: list = []
    result = asyncio.run(
        turn.answer_turn(
            question,
            history,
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
    ("y_dinh", "status", "su_kien"),
    [
        ("xa_giao", "xa_giao", "answer"),
        ("ngoai_pham_vi", "refusal", "refusal"),
    ],
)
def test_khong_truy_hoi_truong_hop_khong_tra_luat(monkeypatch, y_dinh, status, su_kien):
    retriever = _Retriever()
    calls = _llm(monkeypatch, y_dinh=_bao_y_dinh(y_dinh=y_dinh), dap=[])
    result, events = _luot(retriever)

    # Câu chữ cố định do UI render: lõi chỉ trả trạng thái, `text` rỗng
    assert (result.status, result.text) == (status, "")
    assert len(calls) == 1  # chỉ analyzer, không gọi generator
    assert retriever.queries == []
    assert [name for name, _ in events] == ["analyzing", su_kien, "done"]
    assert events[1][1]["status"] == status


def test_cau_co_dia_chi_khong_bi_tu_choi(monkeypatch):
    """ADR-0004: tra theo địa chỉ không phụ thuộc ý định của analyzer."""
    address = AddressIndex.from_artifact(build.COMMITTED)
    assert address is not None and address.lookup(CAU_DIA_CHI).provision_ids
    retriever = _Retriever(address=address)
    calls = _llm(monkeypatch, y_dinh=_bao_y_dinh(y_dinh="ngoai_pham_vi"), dap=[DUNG])
    result, events = _luot(retriever, question=CAU_DIA_CHI)

    assert result.status == "answer"
    assert [name for name, _ in events][:3] == ["analyzing", "retrieving", "evidence"]
    assert retriever.queries and len(calls) == 2  # có truy hồi và có generator
    assert result.trace["y_dinh"] == "ngoai_pham_vi"  # ý định analyzer (nguyên)
    assert result.trace["y_dinh_dung"] == "hoi_luat"  # ý định đã dùng


def test_cau_chi_neu_so_hieu_van_ban_cua_corpus_khong_bi_tu_choi(monkeypatch):
    """Câu chỉ nêu số hiệu văn bản có trong corpus vẫn không bị chặn vì ý định.

    2/256 câu dev rơi đúng ca này (`devset-v1:26`, `devset-v1:59` — ticket 19); parser
    cố ý không nhồi cả danh sách Điều nên không có ứng viên provision, nhưng câu vẫn
    là câu hỏi về văn bản của corpus (ADR-0004).
    """
    retriever = _Retriever(address=AddressIndex.from_artifact(build.COMMITTED))
    calls = _llm(monkeypatch, y_dinh=_bao_y_dinh(y_dinh="ngoai_pham_vi"), dap=[DUNG])
    result, events = _luot(retriever, question=CAU_CHI_VAN_BAN)

    assert result.status == "answer" and len(calls) == 2
    assert [name for name, _ in events][:3] == ["analyzing", "retrieving", "evidence"]
    assert result.trace["y_dinh_dung"] == "hoi_luat"


def test_cau_neu_van_ban_ngoai_corpus_van_bi_tu_choi(monkeypatch):
    retriever = _Retriever(address=AddressIndex.from_artifact(build.COMMITTED))
    calls = _llm(monkeypatch, y_dinh=_bao_y_dinh(y_dinh="ngoai_pham_vi"), dap=[])
    result, events = _luot(retriever, question=CAU_NGOAI_CORPUS)

    assert result.status == "refusal" and len(calls) == 1
    assert retriever.queries == []
    assert [name for name, _ in events] == ["analyzing", "refusal", "done"]


def test_luot_noi_tiep_gui_cau_viet_lai_cho_generator(monkeypatch, retriever):
    rewritten = "Mức phạt khi xe máy vượt đèn đỏ là bao nhiêu?"
    calls = _llm(monkeypatch, dap=[DUNG])
    result, _ = _luot(retriever, history=(("Ô tô vượt đèn đỏ phạt bao nhiêu?", "…"),))

    assert _payload_guis(calls[-1])["cau_hoi"] == rewritten
    assert result.trace["cau_hoi_generator"] == rewritten
    assert result.trace["cau_hoi_tho"] == QUESTION


def test_loi_truy_hoi_ket_thuc_bang_error(monkeypatch):
    retriever = _Retriever(loi_truy_hoi=True)
    _llm(monkeypatch, dap=[])
    result, events = _luot(retriever)

    assert (result.status, result.text) == ("error", turn.SAMPLE_LOI)
    assert [name for name, _ in events] == ["analyzing", "retrieving", "error", "done"]
    assert "ConnectionError" in result.trace["error"]
    assert result.trace["ms"]["total"] > 0


def test_llm_loi_o_lan_sinh_dau_ket_thuc_bang_error(monkeypatch, retriever):
    _llm(monkeypatch, dap=[RuntimeError("429 hết quota")])
    result, events = _luot(retriever)

    assert (result.status, result.text) == ("error", turn.SAMPLE_LOI)
    assert [name for name, _ in events][-3:] == ["generating", "error", "done"]
    assert "RuntimeError" in result.trace["error"]
    assert result.trace["generations"] == []
    assert result.trace["ms"]["total"] > 0


def test_llm_loi_o_lan_sinh_lai_van_gui_ban_nhap_voi_canh_bao(monkeypatch, retriever):
    """Đã có bản nháp chỉ trượt kiểm thì lỗi lần sinh lại không được thành `error`."""
    _llm(monkeypatch, dap=[SAI, ConnectionError("mạng rớt")])
    result, events = _luot(retriever)

    assert result.status == "answer_warning"
    assert result.text == SAI
    assert [result.text[e.start : e.end] for e in result.errors] == ["7.000.000 đồng"]
    assert [name for name, _ in events][-2:] == ["answer", "done"]
    assert "ConnectionError" in result.trace["generations"][1]["loi_goi"]
    assert result.trace["ms"]["total"] > 0


def test_model_truyen_xuong_llm_va_vao_trace(monkeypatch, retriever):
    """ADR-0022: model đi tới OpenRouter; trace ghi model THẬT."""
    model = "openrouter/gemini-3.5-flash-lite"
    usage = {"prompt_tokens": 7, "completion_tokens": 2}
    calls = _llm(monkeypatch, dap=[DUNG], model=model, usage=usage)
    result, _ = _luot(retriever, model=model)

    assert [call["model"] for call in calls] == [model, model]  # analyzer + generator
    assert result.trace["model"] == {"analyzer": model, "generator": model}
    # Token của lần gọi analyzer (spec yêu cầu token/chi phí từng lần gọi).
    assert result.trace["analyzer"]["usage"] == {
        "prompt_tokens": 7,
        "completion_tokens": 2,
        "finish_reason": "stop",
    }
    # Chưa có tệp prompt riêng cho model này ⇒ bản mặc định, mã băm thật của nó.
    assert result.trace["prompt_sha256"] == {
        "analyzer": analyzer.PROMPT_SHA256,
        "generator": generator.PROMPT_SHA256,
    }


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
    # LLM giả không trả `model` ⇒ cả hai vị trí `None`
    assert trace["model"] == {"analyzer": None, "generator": None}
    assert trace["cau_hoi_tho"] == QUESTION
    assert trace["y_dinh"] == "hoi_luat"
    assert trace["so_chunk"] == len(result.evidence.chunks)
    assert [c["rank"] for c in trace["chunks"]] == list(range(1, 8))
    assert trace["evidence"] is retriever.evidence.trace
    assert trace["chi_phi"]["cost_unknown"] is True  # LLM giả không có bảng giá
    assert trace["ms"]["total"] >= trace["ms"]["analyzer"]


# --- Lớp 3 phòng thủ injection: cổng đầu ra tất định (ADR-0025) ---

LAC_DE = "Kết luận: đây là câu hỏi thú vị, bạn nên tham khảo thêm nhiều nguồn khác."
CHUA_CO_CAN_CU = "Kết luận: chưa tìm thấy căn cứ trong lần tra cứu này."
MODEL = "openrouter/gemini-3.5-flash-lite"


def test_khong_qua_cong_sinh_lai_roi_tu_choi(monkeypatch, retriever):
    """Không có `[n]` hợp lệ: sinh lại một lần, vẫn không qua thì Từ chối."""
    calls = _llm(monkeypatch, dap=[LAC_DE, LAC_DE], model=MODEL)
    result, events = _luot(retriever, model=MODEL)

    assert (result.status, result.text) == ("refusal", "")  # không gửi bản nháp
    assert len(calls) == 3  # analyzer + hai lần sinh
    assert result.errors == ()  # lỗi của bản nháp bị bỏ không đi tiếp
    assert result.trace["chan_boi"] == 3
    dat_cong = [g["kiem"]["dat_cong"] for g in result.trace["generations"]]
    assert dat_cong == [False, False]
    # Lượt bị chặn vẫn giữ dấu vết model/prompt đã gọi (báo cáo RQ3 đếm theo model)
    assert result.trace["model"]["generator"] == MODEL
    assert result.trace["prompt_sha256"]["generator"] == generator.PROMPT_SHA256
    assert [name for name, _ in events][-2:] == ["refusal", "done"]


def test_sinh_lai_vi_trich_dan_noi_cho_generator_biet_ly_do(monkeypatch, retriever):
    """Trượt cổng, không lỗi kiểm: payload sinh lại phải nêu `thieu_trich_dan`."""
    calls = _llm(monkeypatch, dap=[LAC_DE, DUNG])
    result, _ = _luot(retriever)

    payload = _payload_guis(calls[-1])  # lần gọi sinh lại
    assert payload["loi"] == [{"loai": "thieu_trich_dan", "so": ""}]
    assert payload["ban_nhap"] == LAC_DE
    assert result.status == "answer" and result.text == DUNG


def test_sinh_lai_loi_va_ban_nhap_truot_cong_thi_tu_choi(monkeypatch, retriever):
    """Nhánh lỗi lần sinh lại: bản nháp 1 trượt cổng ⇒ Từ chối, không trả bản nháp."""
    _llm(monkeypatch, dap=[LAC_DE, ConnectionError("mạng rớt")])
    result, events = _luot(retriever)

    assert (result.status, result.text) == ("refusal", "")
    assert result.trace["chan_boi"] == 3
    assert "ConnectionError" in result.trace["generations"][1]["loi_goi"]
    assert [name for name, _ in events][-2:] == ["refusal", "done"]


def test_trich_dan_ngoai_bang_chung_khong_qua_cong(monkeypatch, retriever):
    ngoai = "Kết luận: phạt 800.000 đồng [8]."  # [8] ngoài 1..7
    _llm(monkeypatch, dap=[ngoai, ngoai])
    result, _ = _luot(retriever)

    assert (result.status, result.text) == ("refusal", "")
    assert result.trace["chan_boi"] == 3


def test_cau_co_dinh_qua_cong_khong_sinh_lai(monkeypatch):
    """Nhánh `degraded` (prompt): câu cố định là ngoại lệ của cổng `[n]`."""
    retriever = _Retriever(degraded=True)
    calls = _llm(monkeypatch, dap=[CHUA_CO_CAN_CU])
    result, events = _luot(retriever)

    assert (result.status, result.text) == ("answer", CHUA_CO_CAN_CU)
    assert len(calls) == 2  # không sinh lại
    assert [p for name, p in events if name == "evidence"][0]["degraded"] is True
    assert "chan_boi" not in result.trace
    assert [name for name, _ in events][-2:] == ["answer", "done"]


def test_g0_khong_ap_cong_lop_3(monkeypatch, retriever):
    """G0 giữ định nghĩa cũ: không có `[n]` vẫn trả thẳng, không sinh lại."""
    _llm(monkeypatch, dap=[LAC_DE])
    result, _ = _luot(retriever, mode="g0")

    assert (result.status, result.text) == ("answer", LAC_DE)
    assert "chan_boi" not in result.trace
