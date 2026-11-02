"""Harness RQ3 (ticket P4-06): G0/G1 trên cùng Bằng chứng, đếm riêng lớp 3 và fallback.

LLM giả ở biên `llm.chat_completion`; Bằng chứng là chunk thật của fixture `p4-citation`
(gold = Điểm a Khoản 5 Điều 6 NĐ 168, lời dẫn cha mang `4.000.000–6.000.000 đồng`).
Một smoke CLI chạy bộ truy hồi thật ở chế độ hạn chế (BM25 + S1, không dense).
"""

import asyncio
import importlib.util
import json
from pathlib import Path

from llm_fake import llm_json

from traffic_law_chatbot.answer import llm
import pytest

from traffic_law_chatbot.answer import analyzer
from traffic_law_chatbot.retrieval.eval import GoldQuestion
from traffic_law_chatbot.retrieval.retriever import Evidence, EvidenceChunk

_spec = importlib.util.spec_from_file_location("eval_answer", "scripts/eval_answer.py")
eval_answer = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(eval_answer)

FIXTURE = Path(__file__).parent / "fixtures" / "p4-citation" / "chunks.jsonl"
CORPUS = "2026-10-08@bfc575b04422"
GOLD = "168/2024/NĐ-CP:Điều6.Khoản5.Điểma"
SAI = "Phạt 4.000.000 đồng đến 7.000.000 đồng [2]."
DUNG = "Phạt 4.000.000 đồng đến 6.000.000 đồng [2]."
KHONG_TRICH_DAN = "Phạt nặng lắm."
# Con số hợp lệ với chunk [2] (qua cổng lớp 3) nhưng ngoài nhánh gold Điều 2.
MOT_SO = "Phạt 4.000.000 đồng [2]."


class _Retriever:
    corpus_code = CORPUS
    address = None

    def __init__(self):
        rows = [json.loads(line) for line in FIXTURE.read_text().splitlines()]
        self.queries = []
        self.evidence = Evidence(
            chunks=tuple(
                EvidenceChunk(
                    chunk_id=r["chunk_id"],
                    provision_id=r["provision_id"],
                    doc_id=r["doc_id"],
                    address=r["provision_id"],
                    text=r["text"],
                    status=r["status"],
                    via=tuple(r["via"]),
                    step="bm25",
                    rank=i,
                )
                for i, r in enumerate(rows, 1)
            ),
            trace={"corpus": CORPUS, "variant": "b2s1s3a", "config_hash": "a" * 16},
        )

    def search(self, query, config=None):
        self.queries.append(query)
        return self.evidence


def _llm(
    monkeypatch,
    dap: list[str],
    analyzer_json: str | None = None,
    y_dinh_seq: list[str] | None = None,
):
    """Analyzer trả JSON hợp lệ (hoặc `analyzer_json`); generator trả lần lượt `dap`."""
    ok = json.dumps(
        {
            "y_dinh": "hoi_luat",
            "cau_viet_lai": "Mức phạt khi xe máy vượt đèn đỏ?",
            "cau_hoi_con": [],
            "loai_phuong_tien": [],
            "ten_thuong_goi": [],
        },
        ensure_ascii=False,
    )

    async def fake(**kwargs):
        is_analyzer = kwargs["messages"][0]["content"] == analyzer.PROMPT
        if is_analyzer and y_dinh_seq:
            content = json.dumps(
                {**json.loads(ok), "y_dinh": y_dinh_seq.pop(0)}, ensure_ascii=False
            )
        else:
            content = (analyzer_json or ok) if is_analyzer else dap.pop(0)
        return llm_json(
            content,
            usage=None,
            model="fake/model",
        )

    monkeypatch.setattr(llm, "chat_completion", fake)


def _run(retriever, questions=None, **kwargs):
    q = GoldQuestion(
        qid="1",
        question="vượt đèn đỏ phạt bao nhiêu",
        tier="L1/SỐ",
        doc_id="168/2024/NĐ-CP",
        golds=(GOLD,),
    )
    return asyncio.run(
        eval_answer.run(questions or [q], retriever, models=["fake/model"], **kwargs)
    )["fake/model"]


def test_g0_g1_dung_chung_bang_chung_va_g1_sua_con_so(monkeypatch):
    # G0 trả SAI; G1 lần 1 trả SAI (trượt kiểm), sinh lại DUNG.
    _llm(monkeypatch, [SAI, SAI, DUNG])
    retriever = _Retriever()
    data = _run(retriever)

    assert len(retriever.queries) == 1 and data["retrieval_calls"] == 1
    g0 = eval_answer.summarize(data["rows"]["g0"])
    g1 = eval_answer.summarize(data["rows"]["g1"])
    assert g0["so_dung"] == 0.5 and g0["regen"] == 0.0
    assert g1["so_dung"] == 1.0 and g1["regen"] == 1.0
    assert g1["cite_p"] == 1.0 and g1["cite_r"] == 1.0
    assert g1["bo_cuoc"] == 0  # trả lời có `[n]` hợp lệ thì không phải bỏ cuộc
    assert g1["so"]["n"] == 1  # tầng "L1/SỐ" vào nhóm SỐ
    # Row giữ chunk đã dùng để hậu kiểm được "sai vì chunk nào" (ticket 06, 31/10/2026).
    assert [c["chunk_id"] for c in data["rows"]["g1"][0]["chunks"]] == [
        "168/2024/NĐ-CP:Điều6.Khoản3.Điểma",
        "168/2024/NĐ-CP:Điều6.Khoản5.Điểma",
        "168/2024/NĐ-CP:Điều6.Khoản6",
        "168/2024/NĐ-CP:Điều6.Khoản15",
        "168/2024/NĐ-CP:Điều6.Khoản16",
        "168/2024/NĐ-CP:Điều32.Khoản8.Điểma",
        "41/VBHN-BCA@2025-09-11:Điều7.Khoản2",
    ]


def test_dem_rieng_cau_bi_lop_3_chuyen_thanh_tu_choi(monkeypatch):
    _llm(monkeypatch, [KHONG_TRICH_DAN] * 3)  # G0 một lần; G1 lần 1 + sinh lại
    data = _run(_Retriever())
    g0 = eval_answer.summarize(data["rows"]["g0"])
    g1 = eval_answer.summarize(data["rows"]["g1"])
    assert g0["lop3_tu_choi"] == 0 and g0["tu_choi"] == 0.0
    assert g1["lop3_tu_choi"] == 1 and g1["tu_choi"] == 1.0


def test_dem_cau_model_tu_bo_cuoc_du_bang_chung_binh_thuong(monkeypatch):
    # Câu cố định qua cổng lớp 3 nên ra `status="answer"`: `từ chối` không đếm,
    # `cite P` loại câu khỏi mẫu ⇒ thiếu cột `bỏ cuộc` là bỏ sót kiểu hỏng này.
    # G0 và G1 mỗi bên gọi generator một lần (câu cố định qua cổng nên không sinh lại).
    _llm(monkeypatch, ["Kết luận: không tìm thấy căn cứ."] * 2)
    data = _run(_Retriever())
    g1 = eval_answer.summarize(data["rows"]["g1"])
    assert g1["bo_cuoc"] == 1 and g1["tu_choi"] == 0.0
    assert g1["cite_p"] is None and g1["cite_r"] == 0.0
    assert g1["so"]["bo_cuoc"] == 1  # nhóm SỐ cũng đếm (tầng "L1/SỐ")


def test_metric_chinh_co_dinh_tap_do_theo_gold(monkeypatch):
    # q2 có nhánh gold **không** chứa con số nào ⇒ micro (mẫu số = số model sinh) đếm
    # con số của nó là sai, còn metric chính (tập đo theo gold) không thấy q2. Lọc theo
    # `n_numbers` là chọn mẫu sau điều trị — lỗi đã sửa 02/11/2026.
    q1 = GoldQuestion(
        qid="1",
        question="vượt đèn đỏ phạt bao nhiêu",
        tier="L1/SỐ",
        doc_id="168/2024/NĐ-CP",
        golds=(GOLD,),
    )
    q2 = GoldQuestion(
        qid="2",
        question="nghị định này áp dụng cho ai",
        tier="L1",
        doc_id="168/2024/NĐ-CP",
        golds=("168/2024/NĐ-CP:Điều2",),
    )
    # Thứ tự gọi generator: (q1,g0), (q1,g1), (q2,g0), (q2,g1).
    _llm(monkeypatch, [SAI, DUNG, MOT_SO, MOT_SO])
    data = _run(_Retriever(), questions=[q1, q2])
    g0 = eval_answer.summarize(data["rows"]["g0"])
    g1 = eval_answer.summarize(data["rows"]["g1"])
    assert g0["n_gold_co_so"] == g1["n_gold_co_so"] == 1
    # micro: 2 con số sai của q2 vào mẫu số (1/3 so với 2/3) — dấu do model quyết định.
    assert g0["so_dung"] == pytest.approx(1 / 3)
    assert g1["so_dung"] == pytest.approx(2 / 3)
    # metric chính: chỉ câu gold-có-số, trung bình theo câu.
    assert g0["so_dung_macro"] == pytest.approx(0.5)
    assert g1["so_dung_macro"] == pytest.approx(1.0)
    assert g0["dung_het_so"] == 0.0 and g1["dung_het_so"] == 1.0
    b = eval_answer._bootstrap({"fake/model": data}, 50)["fake/model"]
    assert b["n_paired"] == 1 and b["diff"] == pytest.approx(0.5)
    assert b["nhi_phan"]["diff"] == pytest.approx(1.0)


def test_dem_cau_co_y_dinh_khac_nhau_giua_g0_va_g1(monkeypatch):
    # Analyzer chạy hai lần: G0 nhận hoi_luat, G1 nhận xa_giao ⇒ lệch 1 câu.
    _llm(monkeypatch, [DUNG], y_dinh_seq=["hoi_luat", "xa_giao"])
    data = _run(_Retriever())
    assert eval_answer.y_dinh_khac(data["rows"]) == 1


def test_dung_khi_analyzer_roi_ve_fallback_qua_nguong(monkeypatch):
    _llm(monkeypatch, [DUNG] * 2, analyzer_json="[]")  # mảng thay vì object
    with pytest.raises(eval_answer.FallbackTooHigh):
        _run(_Retriever(), min_check=1)


def test_cli_smoke_bo_truy_hoi_that_che_do_han_che(monkeypatch, tmp_path, capsys):
    """BM25 + S1 thật trên Bản corpus chốt (không dense), LLM giả: đủ mã định danh."""
    _llm(monkeypatch, [DUNG] * 6)
    # Mức thinking là phần của cấu hình đóng băng nhưng chỉ nằm ở biến môi trường
    # ⇒ dòng định danh phải in nó, và phải cảnh báo khi thiếu (đo gold không được lặng).
    monkeypatch.setenv("LLM_ANALYZER_EFFORT", "low")
    monkeypatch.delenv("LLM_GENERATOR_EFFORT", raising=False)
    gold = tmp_path / "gold.jsonl"
    gold.write_text(
        json.dumps(
            {
                "qid": "1",
                "question": "mức phạt vượt đèn đỏ với xe ô tô",
                "tier": "L1/SỐ",
                "doc_id": "168/2024/NĐ-CP",
                "gold": [GOLD],
            },
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    out = tmp_path / "out.json"
    code = eval_answer.main(
        [
            "--gold",
            str(gold),
            "--model",
            "fake/model",
            "--bootstrap",
            "50",
            "--out",
            str(out),
        ]
    )
    text = capsys.readouterr().out
    assert code == 0
    for needle in (CORPUS, "b2s1s3a", "mã băm cấu hình", "prompt sha256", "fake/model"):
        assert needle in text
    assert "truy hồi gọi thật 1 lần / 1 câu" in text
    assert "thinking: analyzer=low | generator=?" in text
    assert "!! thiếu LLM_*_EFFORT" in text
    # fake/model không có tệp prompt riêng ⇒ cả hai vai rơi về bản chung.
    assert "dùng prompt CHUNG cho analyzer, generator" in text
    assert "y_dinh_dung khác nhau giữa G0 và G1: 0/1" in text
    assert "embedding: AITeamVN/Vietnamese_Embedding" in text
    assert "revision=f536976248403314225d7fdfdbc87f0e9516a54e" in text
    assert "N ghép cặp=1/1" in text
    assert json.loads(out.read_text())["summaries"]["fake/model"]["g1"]["n"] == 1
