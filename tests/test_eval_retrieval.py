"""Test harness P2: metric mức provision (ADR-0013), gold parser, paired bootstrap.

Fixture tổng hợp, giá trị kỳ vọng tính tay được (không dựa vào retriever thật).
Một smoke-test chạy CLI trên Bản corpus chốt với gold nhỏ + `--limit`.
"""

from __future__ import annotations

import importlib.util
import json
import math
import sys
from dataclasses import replace
from types import SimpleNamespace

import pytest

from traffic_law_chatbot.retrieval.eval import (
    GoldQuestion,
    RankedItem,
    branch_hit,
    evaluate,
    load_gold,
    ndcg_at_k,
    paired_bootstrap,
    parse_gold_cell,
    recall_at_k,
    reciprocal_rank,
    rrf_fuse,
)

from traffic_law_chatbot.retrieval.embed_index import COLLECTION
from traffic_law_chatbot.retrieval.retriever import (
    VARIANTS,
    Evidence,
    EvidenceChunk,
)

QDRANT_URL = "http://127.0.0.1:6333"

_HAS_EMBED_LIBS = all(
    importlib.util.find_spec(name) is not None
    for name in ("sentence_transformers", "qdrant_client")
)


def _qdrant_alive() -> bool:
    if not _HAS_EMBED_LIBS:
        return False
    try:
        from qdrant_client import QdrantClient

        QdrantClient(url=QDRANT_URL).get_collection(COLLECTION)
    except Exception:  # noqa: BLE001 - thiếu service là điều kiện skip, không phải lỗi test
        return False
    return True


# Cây 3 tầng: Điều 1 > Khoản 1 > Điểm a, Điểm b; Điều 2 > Khoản 1
PARENT = {
    "D:Điều1": None,
    "D:Điều1.Khoản1": "D:Điều1",
    "D:Điều1.Khoản1.Điểma": "D:Điều1.Khoản1",
    "D:Điều1.Khoản1.Điểmb": "D:Điều1.Khoản1",
    "D:Điều2": None,
    "D:Điều2.Khoản1": "D:Điều2",
    "D:Điều9": None,  # ngoài mọi nhánh gold (dùng làm "trượt")
}


def test_parse_gold_cell_tach_doc_va_gold():
    doc, golds = parse_gold_cell("168/2024/NĐ-CP + 168/2024/NĐ-CP:Điều6.Khoản5.Điểmh")
    assert doc == "168/2024/NĐ-CP"
    assert golds == ("168/2024/NĐ-CP:Điều6.Khoản5.Điểmh",)


def test_parse_gold_cell_nhieu_gold_va_gold_khong_tien_to():
    doc, golds = parse_gold_cell(
        "41/VBHN-BCA@2025-09-11 + 41/VBHN-BCA@2025-09-11:Điều19.Khoản1;"
        " 47/2024/TT-BGTVT:Điều7"
    )
    assert doc == "41/VBHN-BCA@2025-09-11"
    assert golds == (
        "41/VBHN-BCA@2025-09-11:Điều19.Khoản1",
        "47/2024/TT-BGTVT:Điều7",
    )


def test_load_gold_bang_markdown_that(tmp_path):
    gold = tmp_path / "g.md"
    gold.write_text(
        "| STT | Câu hỏi | Tầng | Gold | Rủi ro | Ghi chú |\n"
        "|---|---|---|---|---|---|\n"
        "| 1 | Vượt đèn đỏ phạt bao nhiêu? | L2 | D + D:Điều1.Khoản1 | số tiền | |\n"
        "| 2 | Hai provision | L3 | D + D:Điều1.Khoản1.Điểma; D:Điều2.Khoản1 | | |\n",
        encoding="utf-8",
    )
    questions = load_gold(gold)
    assert [q.qid for q in questions] == ["1", "2"]
    assert questions[0].golds == ("D:Điều1.Khoản1",)
    assert questions[1].golds == ("D:Điều1.Khoản1.Điểma", "D:Điều2.Khoản1")


def test_load_gold_jsonl(tmp_path):
    gold = tmp_path / "g.jsonl"
    gold.write_text(
        json.dumps(
            {"qid": "q1", "question": "x", "gold": ["D:Điều1"], "doc_id": "D"},
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    questions = load_gold(gold)
    assert questions == [
        GoldQuestion(qid="q1", question="x", tier="", doc_id="D", golds=("D:Điều1",))
    ]


# --- luật trúng gold (ADR-0013) ---------------------------------------------


def _I(*covers: tuple[str, float], chunk: str = "") -> RankedItem:
    return tuple(covers)


def _R(*pids: str) -> list:
    """Hạng theo kiểu P6-01: mỗi mục là một chunk mang `(provision_id, phủ)`."""
    return [_I((pid, 1.0)) for pid in pids]


def test_branch_hit_nhan_chinh_no_to_tien_con_chau():
    gold = "D:Điều1.Khoản1.Điểma"
    assert branch_hit(gold, gold, PARENT)  # chính nó
    assert branch_hit("D:Điều1", gold, PARENT)  # tổ tiên (chunk chứa gold)
    assert branch_hit("D:Điều1.Khoản1", gold, PARENT)  # tổ tiên
    assert branch_hit("D:Điều1.Khoản1.Điểmb", "D:Điều1.Khoản1", PARENT)  # con cháu
    assert not branch_hit("D:Điều2.Khoản1", gold, PARENT)  # khác nhánh
    assert not branch_hit("D:Điều2", "D:Điều1", PARENT)


def test_recall_at_k_tinh_tay():
    golds = ("D:Điều1.Khoản1",)
    ranked = _R("D:Điều2", "D:Điều1.Khoản1.Điểma", "D:Điều1")
    assert recall_at_k(ranked, golds, PARENT, 1) == 0.0
    assert recall_at_k(ranked, golds, PARENT, 2) == 1.0  # Điểm a là con cháu gold


def test_recall_nhieu_gold_la_ty_le():
    golds = ("D:Điều1.Khoản1", "D:Điều2.Khoản1")
    # Cả hai đều là tổ tiên của một gold → recall@2 = 1,0.
    assert recall_at_k(_R("D:Điều1", "D:Điều2"), golds, PARENT, 2) == 1.0
    # Chỉ trúng gold 1 (hai mục đều thuộc nhánh Điều 1) → 0,5.
    assert recall_at_k(_R("D:Điều1", "D:Điều1.Khoản1"), golds, PARENT, 2) == 0.5


def test_hai_chunk_cung_provision_chi_dem_mot_lan():
    """Đơn vị P3-09: hai chunk cùng provision không đếm hai lần (P3-09)."""
    golds = ("D:Điều1.Khoản1",)
    ranked = _R("D:Điều1.Khoản1.Điểma", "D:Điều1.Khoản1.Điểmb", "D:Điều2")
    assert recall_at_k(ranked, golds, PARENT, 2) == 1.0
    assert reciprocal_rank(ranked, golds, PARENT) == 1.0
    assert ndcg_at_k(ranked, golds, PARENT, 10) == 1.0


def test_k_chunk_dau_chu_khong_phai_k_provision_quyet_dinh():
    """Đơn vị P3-09: cắt k **chunk** đầu rồi mới khử trùng (P3-09)."""
    golds = ("D:Điều2.Khoản1",)
    ranked = _R("D:Điều1.Khoản1.Điểma", "D:Điều1.Khoản1.Điểmb", "D:Điều2.Khoản1")
    assert recall_at_k(ranked, golds, PARENT, 2) == 0.0
    assert recall_at_k(ranked, golds, PARENT, 3) == 1.0


def test_reciprocal_rank_lay_hang_dau_tien_trung():
    golds = ("D:Điều1.Khoản1",)
    assert reciprocal_rank(_R("D:Điều2", "D:Điều2.Khoản1"), golds, PARENT) == 0.0
    assert reciprocal_rank(
        _R("D:Điều2", "D:Điều2.Khoản1", "D:Điều1"), golds, PARENT
    ) == pytest.approx(1 / 3)


def test_ndcg_at_10_tinh_tay():
    """ranked = [trúng, trượt, trúng], 2 gold → DCG = 1/log2(2) + 1/log2(4) = 1,5;
    IDCG = 1/log2(2) + 1/log2(3)."""
    golds = ("D:Điều1.Khoản1", "D:Điều2.Khoản1")
    # hạng 2 là mục ngoài mọi nhánh gold (trượt), hạng 3 trúng gold 2
    ranked = _R("D:Điều1", "D:Điều9", "D:Điều2.Khoản1")
    dcg = 1.0 + 1.0 / math.log2(4)
    idcg = 1.0 + 1.0 / math.log2(3)
    assert ndcg_at_k(ranked, golds, PARENT, 10) == pytest.approx(dcg / idcg)
    assert ndcg_at_k([], golds, PARENT, 10) == 0.0


def test_evaluate_tra_trung_binh_va_cau_khong_trung_gold():
    golds = {"q1": ("D:Điều1.Khoản1",), "q2": ("D:Điều2.Khoản1",)}
    rankings = {
        "q1": _R("D:Điều1"),  # trúng (tổ tiên) ở hạng 1
        "q2": _R("D:Điều1.Khoản1.Điểma"),  # không liên quan tới Điều 2
    }
    result = evaluate(rankings, golds, PARENT, ks=(1, 2))
    assert result["per_question"]["q1"]["recall@1"] == 1.0
    assert result["per_question"]["q2"]["recall@1"] == 0.0
    assert result["mean"]["recall@1"] == 0.5
    assert result["mean"]["mrr"] == pytest.approx(0.5)
    assert result["no_gold_found"] == ["q2"]


# --- paired bootstrap (ADR-0009) --------------------------------------------


def test_bootstrap_giong_nhau_cho_chenh_0_va_p_1():
    scores = {"q1": 1.0, "q2": 0.0, "q3": 0.5}
    out = paired_bootstrap(scores, dict(scores), samples=200)
    assert out["diff"] == 0.0 and out["lo"] == 0.0 and out["hi"] == 0.0
    assert out["p_value"] == 1.0


def test_bootstrap_thang_moi_cau_cho_ci_duong():
    a = {"q1": 1.0, "q2": 1.0, "q3": 1.0, "q4": 1.0}
    b = {qid: 0.0 for qid in a}
    out = paired_bootstrap(a, b, samples=200)
    assert out["diff"] == 1.0
    assert out["lo"] == 1.0 and out["hi"] == 1.0
    assert out["p_value"] == 0.0


def test_bootstrap_tat_dinh_theo_seed():
    a = {"q1": 1.0, "q2": 0.5, "q3": 0.0, "q4": 0.75}
    b = {"q1": 0.5, "q2": 0.5, "q3": 0.5, "q4": 0.25}
    first = paired_bootstrap(a, b, samples=300, seed=7)
    second = paired_bootstrap(a, b, samples=300, seed=7)
    assert first == second
    # chênh từng câu: +0,5 / 0 / −0,5 / +0,5 → trung bình 0,125
    assert first["diff"] == pytest.approx(0.125)
    assert first["lo"] <= first["diff"] <= first["hi"]
    assert 0.0 <= first["p_value"] <= 1.0


def test_bootstrap_bo_qua_cau_khong_co_o_ca_hai():
    out = paired_bootstrap({"q1": 1.0}, {"q2": 1.0}, samples=50)
    assert out["samples"] == 0 and out["diff"] == 0.0


def test_rrf_fuse_cong_diem_theo_hang():
    b0 = {"q1": ["A", "B"]}
    b1 = {"q1": ["B", "C"]}
    fused = rrf_fuse({"b0": b0, "b1": b1})
    # B có ở hạng 2 (b0) và hạng 1 (b1) → điểm cao nhất
    assert fused["q1"][0] == "B"
    assert set(fused["q1"]) == {"A", "B", "C"}
    score_b = 1 / 62 + 1 / 61
    score_a = 1 / 61
    assert score_b > score_a


# --- smoke-test CLI trên Bản corpus chốt -----------------------------------


def test_cli_b0_tren_corpus_chot(tmp_path, capsys):
    """CLI chạy được trên Bản corpus chốt với gold nhỏ; in mã Bản corpus."""
    gold = tmp_path / "gold-smoke.jsonl"
    gold.write_text(
        "\n".join(
            json.dumps(row, ensure_ascii=False)
            for row in (
                {
                    "qid": "1",
                    "question": "mức phạt vượt đèn đỏ với xe ô tô",
                    "doc_id": "168/2024/NĐ-CP",
                    "gold": ["168/2024/NĐ-CP:Điều6.Khoản5"],
                },
                {
                    "qid": "2",
                    "question": "thời hạn kiểm định xe ô tô chở người",
                    "doc_id": "58/VBHN-BXD@2026-07-02",
                    "gold": ["58/VBHN-BXD@2026-07-02#p1:Điều21"],
                },
            )
        )
        + "\n",
        encoding="utf-8",
    )
    out = tmp_path / "out.json"
    import importlib.util
    import sys

    spec = importlib.util.spec_from_file_location(
        "eval_retrieval", "scripts/eval_retrieval.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules["eval_retrieval"] = module
    spec.loader.exec_module(module)
    assert (
        module.main(
            ["--gold", str(gold), "--variant", "b0", "--k", "5,10", "--out", str(out)]
        )
        == 0
    )
    printed = capsys.readouterr().out
    assert "Bản corpus: 2026-10-08@bfc575b04422" in printed
    assert "recall@5" in printed and "ndcg@10" in printed
    # B0 đi qua bộ truy hồi dùng chung: in tên Biến thể + mã băm cấu hình (P3-08).
    assert "cấu hình b0: " in printed
    written = json.loads(out.read_text(encoding="utf-8"))
    assert written["corpus"] == "2026-10-08@bfc575b04422"
    assert written["questions"] == 2
    assert written["configs"]["b0"] == f"N=10 hash={VARIANTS['b0'].config_hash}"


def _cli_module():
    spec = importlib.util.spec_from_file_location(
        "eval_retrieval_excl", "scripts/eval_retrieval.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules["eval_retrieval_excl"] = module
    spec.loader.exec_module(module)
    return module


def _write_gold(path, rows):
    path.write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n",
        encoding="utf-8",
    )


# `151/2024/NĐ-CP:Điều18` bị bãi bỏ toàn bộ nên không chunk nào cùng nhánh trong
# index của Bản corpus chốt (gold câu 55): gold không thể trúng.
UNREACHABLE = "151/2024/NĐ-CP:Điều18"
REACHABLE = "168/2024/NĐ-CP:Điều6"
# BM25 (b0) trên Bản corpus chốt xếp chunk dưới Điều 6 ở hạng 1 cho cả hai câu.
Q_DEN_DO = "ô tô không chấp hành hiệu lệnh của đèn tín hiệu giao thông bị phạt tiền"
Q_DIEN_THOAI = "người điều khiển xe ô tô sử dụng điện thoại khi xe đang chạy bị phạt"


def test_cli_loai_gold_khong_the_trung_khoi_mau_so(tmp_path):
    """ADR-0013 addendum: gold không thể trúng không kéo Recall xuống — loại cả câu
    (câu 2) lẫn từng gold trong câu nhiều gold (câu 3), và ghi lại danh sách loại."""
    gold = tmp_path / "gold-excl.jsonl"
    _write_gold(
        gold,
        [
            {"qid": "1", "question": Q_DEN_DO, "gold": [REACHABLE]},
            {"qid": "2", "question": "điều 18 nghị định 151", "gold": [UNREACHABLE]},
            {"qid": "3", "question": Q_DIEN_THOAI, "gold": [REACHABLE, UNREACHABLE]},
        ],
    )
    out = tmp_path / "out.json"
    assert (
        _cli_module().main(
            ["--gold", str(gold), "--variant", "b0", "--k", "10", "--out", str(out)]
        )
        == 0
    )
    written = json.loads(out.read_text(encoding="utf-8"))
    # Mẫu số chỉ có gold đạt được: 2 câu còn lại đều trúng REACHABLE ⇒ recall 1.0
    # (nếu giữ gold không thể trúng, câu 2 = 0 và câu 3 = 0.5 ⇒ 0.5).
    assert written["results"]["b0"]["recall@10"] == pytest.approx(1.0)
    assert written["questions"] == 3
    assert written["questions_scored"] == 2
    assert written["excluded_unretrievable"] == {
        "2": [UNREACHABLE],
        "3": [UNREACHABLE],
    }


def test_cli_tu_choi_khi_moi_gold_khong_the_trung(tmp_path):
    gold = tmp_path / "gold-all-excl.jsonl"
    _write_gold(
        gold,
        [{"qid": "1", "question": "điều 18 nghị định 151", "gold": [UNREACHABLE]}],
    )
    with pytest.raises(SystemExit, match="không còn câu nào để đo"):
        _cli_module().main(["--gold", str(gold), "--variant", "b0"])


def test_ndcg_khong_vuot_1_khi_nhieu_muc_cung_nhanh_gold():
    """Hồi quy: nDCG phải ≤ 1 — nhiều mục cùng trúng *một* gold (Điểm, Khoản, Điều
    của cùng nhánh — ADR-0013) không được cộng dồn thành điểm > 1."""
    gold = "D:Điều1.Khoản1.Điểma"
    ranked = _R("D:Điều1.Khoản1.Điểma", "D:Điều1.Khoản1", "D:Điều1")
    assert ndcg_at_k(ranked, (gold,), PARENT, 10) == pytest.approx(1.0)
    # Hai gold cùng nhánh (Khoản + Điểm): một mục trúng cả hai → nDCG vẫn ≤ 1.
    same_branch = ("D:Điều1.Khoản1", "D:Điều1.Khoản1.Điểma")
    assert ndcg_at_k(ranked, same_branch, PARENT, 10) == pytest.approx(1.0)
    assert ndcg_at_k(_R("D:Điều9"), same_branch, PARENT, 10) == 0.0


def test_do_phu_chon_nguong_va_span_trong_nhanh_gold():
    """P6-01 (ADR-0029): một mục hạng mang nhiều provision cùng độ phủ.

    (a) phủ ≥ X: mục phủ Điều 2 ở mức 0,4 nên trượt ở X=0,5 nếu chỉ dựa vào (a);
    (b) span nằm trọn trong nhánh gold: mọi provision phủ đều là hậu duệ ⇒ vẫn trúng.
    """
    gold = ("D:Điều2.Khoản1",)
    # (a) provision Điều 2 phủ 1,0 thì trúng; hạ phủ còn 0,4 thì trượt ở X=0,5.
    assert recall_at_k([_I(("D:Điều2", 1.0))], gold, PARENT, 1) == 1.0
    assert recall_at_k([_I(("D:Điều2", 0.4))], gold, PARENT, 1) == 0.0
    assert recall_at_k([_I(("D:Điều2", 0.4))], gold, PARENT, 1, min_coverage=0.5) == 0.0
    assert recall_at_k([_I(("D:Điều2", 0.4))], gold, PARENT, 1, min_coverage=0.4) == 1.0
    # (b) gold cấp Điều: chunk nằm sâu trong Khoản (phủ thấp từng Điểm) vẫn trúng.
    dieu = ("D:Điều1",)
    sau_khoan = [_I(("D:Điều1.Khoản1.Điểma", 0.3), ("D:Điều1.Khoản1.Điểmb", 0.3))]
    assert recall_at_k(sau_khoan, dieu, PARENT, 1, min_coverage=1.0) == 1.0
    assert reciprocal_rank(sau_khoan, dieu, PARENT) == 1.0
    # Mục có một provision ngoài nhánh ⇒ span KHÔNG nằm trọn trong gold ⇒ trượt.
    lan_sang_nhanh_khac = [_I(("D:Điều1.Khoản1.Điểma", 0.3), ("D:Điều9", 0.3))]
    assert recall_at_k(lan_sang_nhanh_khac, dieu, PARENT, 1) == 0.0


def test_muc_a0_mot_provision_phu_1_tra_dung_luat_cu():
    """Bất biến P6-01: A0/A1 là trường hợp riêng (một tuple, phủ 1,0) ⇒ mọi metric
    phải **trùng khít** luật `branch_hit` cũ, nếu không số đã công bố mất hiệu lực."""
    golds = ("D:Điều1.Khoản1", "D:Điều2.Khoản1")
    pids = [
        "D:Điều1",
        "D:Điều1.Khoản1",
        "D:Điều1.Khoản1.Điểma",
        "D:Điều2",
        "D:Điều9",
    ]
    ranked = _R(*pids)
    for k in (1, 2, 3, 5):
        old = len(
            {g for g in golds if any(branch_hit(p, g, PARENT) for p in pids[:k])}
        ) / len(golds)
        assert recall_at_k(ranked, golds, PARENT, k) == pytest.approx(old)
    assert reciprocal_rank(ranked, golds, PARENT) == pytest.approx(
        1 / next(i for i, p in enumerate(pids, 1) if p == "D:Điều1")
    )
    # X = 0,5 cho đúng cùng số khi mọi mục phủ 1,0.
    row = evaluate({"q": ranked}, {"q": golds}, PARENT, ks=(2,))["per_question"]["q"]
    assert row["recall@2"] == row["recall@2@0.5"]
    assert row["mrr"] == row["mrr@0.5"]


def test_evaluate_bao_ca_hai_muc_phu():
    """P6-01: `evaluate()` mặc định báo X = 1,0 (metric chính) **và** X = 0,5."""
    golds = {"q": ("D:Điều2.Khoản1",)}
    rankings = {"q": [_I(("D:Điều2", 0.6))]}
    row = evaluate(rankings, golds, PARENT, ks=(1,))["per_question"]["q"]
    assert row["recall@1"] == 0.0  # X = 1,0: chưa phủ đủ
    assert row["recall@1@0.5"] == 1.0  # X = 0,5: đủ
    assert row["mrr"] == 0.0 and row["mrr@0.5"] == 1.0
    # `hit@k` theo cùng mức phủ: X = 1,0 chưa trúng, X = 0,5 đã trúng (K12-4).
    assert row["hit@1"] == 0.0 and row["hit@1@0.5"] == 1.0
    assert set(evaluate(rankings, golds, PARENT, ks=(1,))["mean"]) == {
        "recall@1",
        "recall@1@0.5",
        "hit@1",
        "hit@1@0.5",
        "mrr",
        "mrr@0.5",
        "ndcg@10",
        "ndcg@10@0.5",
        "max_recall",
        "max_recall@0.5",
    }


def test_no_gold_found_khong_gan_nhan_khi_thieu_muc_1_0():
    """`no_gold_found` chỉ có nghĩa ở X = 1,0; thiếu mức đó thì không kết luận (QA P6-01
    bắt: `row.get("max_recall", 0.0)` gán nhãn mọi câu là "không trúng gold nào")."""
    golds = {"q": ("D:Điều2.Khoản1",)}
    rankings = {"q": [_I(("D:Điều9", 1.0))]}
    out = evaluate(rankings, golds, PARENT, ks=(1,), coverages=(0.5,))
    assert out["no_gold_found"] == []
    # Có mức 1,0 thì vẫn báo đúng câu trượt.
    out = evaluate(rankings, golds, PARENT, ks=(1,))
    assert out["no_gold_found"] == ["q"]


def test_muc_rong_van_chiem_suat_hang_theo_chunk():
    """Chunk không phủ provision nào vẫn là một chunk trong `k` (ADR-0029: cắt theo
    chunk); harness phải lọc chúng lúc dựng rankings nếu arm sinh ra."""
    gold = ("D:Điều1",)
    ranked = [(), _I(("D:Điều1", 1.0))]
    assert recall_at_k(ranked, gold, PARENT, 1) == 0.0
    assert recall_at_k(ranked, gold, PARENT, 2) == 1.0
    # MRR/nDCG: mục rỗng chiếm hạng 1, gold ở hạng 2.
    assert reciprocal_rank(ranked, gold, PARENT) == pytest.approx(0.5)


def test_load_gold_nhan_dinh_dang_dev_set(tmp_path):
    """Dev set dùng `gold_provision_id` + `gold_doc_id` (một gold mỗi câu)."""
    gold = tmp_path / "dev.jsonl"
    gold.write_text(
        json.dumps(
            {
                "question": "Theo Điều 5 Thông tư 105/2026/TT-BCA, nội dung là gì?",
                "tier": "L1",
                "gold_doc_id": "105/2026/TT-BCA",
                "gold_provision_id": "105/2026/TT-BCA:Điều5",
                "stratum": "105/2026/TT-BCA",
                "seed": 20261009,
            },
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    questions = load_gold(gold)
    assert len(questions) == 1
    assert questions[0].golds == ("105/2026/TT-BCA:Điều5",)
    assert questions[0].doc_id == "105/2026/TT-BCA"


def test_load_gold_nhieu_tep_cho_hop(tmp_path):
    """Nhiều tệp ⇒ hợp lại (template + LLM), `qid` gắn tiền tố tệp để không trùng."""
    one = tmp_path / "a.jsonl"
    two = tmp_path / "b.jsonl"
    row = {"question": "x", "gold_doc_id": "D", "gold_provision_id": "D:Điều1"}
    one.write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
    two.write_text(
        json.dumps({**row, "question": "y"}, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    questions = load_gold(f"{one},{two}")
    assert len(questions) == 2
    assert [q.qid for q in questions] == ["a:1", "b:1"]


def test_load_gold_nhan_cau_ghep_nhieu_gold_va_tier_l4(tmp_path):
    """Dòng câu ghép L4/compound: gold là hợp hai gold, tier giữ để --tier lọc."""
    gold = tmp_path / "compound.jsonl"
    gold.write_text(
        json.dumps(
            {
                "question": "Theo Điều 5 Thông tư A là gì; đồng thời, "
                "khoản 2 điều 7 thông tư B nói gì?",
                "tier": "L4/compound",
                "gold_provision_ids": ["A:Điều5", "B:Điều7.Khoản2"],
                "gold_doc_ids": ["A", "B"],
                "parts": [
                    "Theo Điều 5 Thông tư A là gì?",
                    "Khoản 2 Điều 7 Thông tư B nói gì?",
                ],
                "stratum": "A+B",
                "seed": 20261012,
            },
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    questions = load_gold(gold)
    assert len(questions) == 1
    assert questions[0].golds == ("A:Điều5", "B:Điều7.Khoản2")
    assert "l4" in questions[0].tier.lower()
    assert "compound" in questions[0].tier.lower()


def _harness():
    spec = importlib.util.spec_from_file_location(
        "eval_retrieval_gates", "scripts/eval_retrieval.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules["eval_retrieval_gates"] = module
    spec.loader.exec_module(module)
    return module


def _evidence(**steps) -> SimpleNamespace:
    return SimpleNamespace(trace={"steps": steps})


def test_print_step_gates_in_theo_buoc_va_giu_format_dense(capsys):
    """Cổng đo in **theo bước**: `b2` không có `rerank` thì không in; `b2rj` hạ cấp 1/1
    thì in cả hai dòng; `retries` có dòng riêng. Dòng `dense:` giữ nguyên format cũ."""
    harness = _harness()
    dense_ok = {"candidates": 20, "ranked": []}

    # (a) b2: chỉ có bước dense ⇒ một dòng, không KeyError vì thiếu `rerank`.
    harness._print_step_gates(
        VARIANTS["b2"],
        {"q1": _evidence(dense=dense_ok), "q2": _evidence(dense=dense_ok)},
    )
    out = capsys.readouterr().out
    assert out == "  dense: hạ cấp 0/2 câu, ứng viên {20: 2}\n"

    # (b)(c) b2rj: dense tốt, rerank hạ cấp ở 1/1 câu, có 2 lần thử lại 429.
    harness._print_step_gates(
        VARIANTS["b2rj"],
        {
            "q1": _evidence(
                dense=dense_ok,
                rerank={"candidates": 0, "degraded": True, "retries": 2},
            )
        },
    )
    out = capsys.readouterr().out
    assert "  dense: hạ cấp 0/1 câu, ứng viên {20: 1}" in out
    assert "  rerank: hạ cấp 1/1 câu, ứng viên {0: 1}" in out
    assert "  rerank: thử lại 429/529 2 lần" in out

    # (d) format dòng `dense:` = đúng bản đã commit ở 5c95afb (mô tả `run.log` cũ).
    assert out.splitlines()[0] == "  dense: hạ cấp 0/1 câu, ứng viên {20: 1}"


@pytest.mark.integration
@pytest.mark.skipif(
    not (_HAS_EMBED_LIBS and _qdrant_alive()),
    reason=f"cần extra embed + Qdrant sống và collection {COLLECTION} tồn tại",
)
def test_cli_parity_union_b2_b2s1_tren_devset(tmp_path):
    # Baseline P3-13 (S1 vào bộ truy hồi ở mức chunk, đơn vị k chunk đầu → khử
    # trùng cho MỌI biến thể). b2 KHÔNG đổi so P3-09 (S1 không đụng đường hybrid).
    # Gold 08/10/2026 (devset-v1+devset-v1-llm = 127 câu); đổi gold đo lại pin.
    out = tmp_path / "out.json"
    spec = importlib.util.spec_from_file_location(
        "eval_retrieval_parity", "scripts/eval_retrieval.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules["eval_retrieval_parity"] = module
    spec.loader.exec_module(module)
    assert (
        module.main(
            [
                "--gold",
                "docs/gold/devset-v1.jsonl,docs/gold/devset-v1-llm.jsonl",
                "--variant",
                "b2,b2s1",
                "--k",
                "5,10",
                "--baseline",
                "b2",
                "--out",
                str(out),
            ]
        )
        == 0
    )
    written = json.loads(out.read_text(encoding="utf-8"))
    assert written["questions"] == 127
    assert written["corpus"] == "2026-10-08@bfc575b04422"

    res_b2 = written["results"]["b2"]
    assert res_b2["recall@5"] == pytest.approx(0.2677, abs=1e-4)
    assert res_b2["recall@10"] == pytest.approx(0.3937, abs=1e-4)
    assert res_b2["mrr"] == pytest.approx(0.1961, abs=1e-4)
    assert res_b2["ndcg@10"] == pytest.approx(0.2415, abs=1e-4)

    # b2s1 ĐỔI ở P3-13 (S1 mức chunk, chia ô trong N thay vì prepend ID provision).
    # Đo lại cả hai phía trên cùng gold/Bản corpus:
    #   trước (P3-09, đường compose cũ): R@5 .6457 / R@10 .7008 / MRR .6023 / nDCG .6254
    #   sau  (P3-13, bộ truy hồi)     : R@5 .6378 / R@10 .7165 / MRR .5976 / nDCG .6251
    # chênh −0,0079 / +0,0157 / −0,0047 / −0,0003 — đến từ việc S1 ghim chunk dưới
    # ngân sách N (trần ⌊N/2⌋) thay vì nhồi mọi provision lên trước.
    res_b2s1 = written["results"]["b2s1"]
    assert res_b2s1["recall@5"] == pytest.approx(0.6378, abs=1e-4)
    assert res_b2s1["recall@10"] == pytest.approx(0.7165, abs=1e-4)
    assert res_b2s1["mrr"] == pytest.approx(0.5976, abs=1e-4)
    assert res_b2s1["ndcg@10"] == pytest.approx(0.6251, abs=1e-4)


# --- P3-13: harness dùng bộ truy hồi, cờ Qdrant không bị bỏ qua ----------------


def test_via_retriever_truyen_url_va_collection_xuong_buoc_dense(monkeypatch):
    """Sửa kèm ticket P3-13: `--url`/`--collection` trước đây bị bỏ qua im lặng
    (dense trỏ endpoint cứng). `via_retriever` phải chuyển cặp đó xuống
    `Retriever.build`."""
    from pathlib import Path

    harness = _cli_module()
    seen: dict = {}

    def fake_build(*args, **kwargs):
        seen.update(kwargs)
        raise RuntimeError("dừng trước khi dựng chỉ mục thật")

    monkeypatch.setattr(harness.Retriever, "build", staticmethod(fake_build))
    with pytest.raises(RuntimeError):
        harness.via_retriever(
            [],
            Path("khong-dung-toi"),
            "b2",
            budget=10,
            dense_url="http://qdrant-khac:9999",
            dense_collection="collection-khac",
        )
    assert seen["dense_url"] == "http://qdrant-khac:9999"
    assert seen["dense_collection"] == "collection-khac"


def test_bien_the_s1_di_qua_bo_truy_hoi_khong_con_duong_ghep_thu_hai():
    """Sửa kèm ticket P3-13: `s1`/`b2s1` chạy qua bộ truy hồi (mức chunk, có mã
    băm cấu hình), không còn nhánh ghép `compose` riêng."""
    from pathlib import Path

    harness = _cli_module()
    question = (
        "Điểm c Khoản 4 Điều 4 Nghị định 158/2024/NĐ-CP (VBHN 58/VBHN-BXD, 02/07/2026)"
    )
    questions = [
        GoldQuestion(
            qid="1",
            question=question,
            tier="L1",
            doc_id="58/VBHN-BXD@2026-07-02",
            golds=("58/VBHN-BXD@2026-07-02#p1:Điều4.Khoản4.Điểmc",),
        )
    ]
    rankings, info, latency = harness.via_retriever(
        questions, Path("tests/fixtures/p3-artifacts"), "s1", budget=10
    )
    assert info == f"N=10 hash={VARIANTS['s1'].config_hash}"
    assert rankings["1"][0] == (("58/VBHN-BXD@2026-07-02#p1:Điều4.Khoản4.Điểmc", 1.0),)
    assert set(latency) == {"1"} and latency["1"] >= 0.0
    # Bảng ánh xạ rerank giữ nguyên (bộ test rerank ghim) dù đường chạy đã đổi.
    assert harness.rerank_base("r1") == ("b2s1", "r1")
    assert harness.rerank_base("b2r2") == ("b2", "r2")


def test_via_retriever_truyen_co_luoi_xuong_cau_hinh():
    """Ticket P3-18 + P6-06: `--s2-seeds`/`--cap-s2`/`--pool` phải **tới được** cấu
    hình; cờ bị bỏ qua im lặng là lỗi đã có tiền lệ (P3-13 với `--url`/`--collection`).
    `--pool 20` phải ra đúng cấu hình đã đăng ký (giữ số cũ so được)."""
    from pathlib import Path

    harness = _cli_module()
    seen: dict = {}
    real_search = harness.Retriever.search

    def spy_search(self, query, config=None):
        seen["config"] = config
        return real_search(self, query, config)

    questions = [
        GoldQuestion(
            qid="1",
            question=Q_DEN_DO,
            tier="L3",
            doc_id="168/2024/NĐ-CP",
            golds=(REACHABLE,),
        )
    ]
    harness.Retriever.search = spy_search
    try:
        harness.via_retriever(
            questions,
            Path("tests/fixtures/p3-artifacts"),
            "b0",
            budget=10,
            s2_seeds=2,
            cap_s2=5,
        )
        assert (seen["config"].s2_seeds, seen["config"].cap_s2) == (2, 5)
        _, info20, _ = harness.via_retriever(
            questions, Path("tests/fixtures/p3-artifacts"), "b0", budget=10, pool=20
        )
        assert info20 == f"N=10 hash={VARIANTS['b0'].config_hash}"
        _, info50, _ = harness.via_retriever(
            questions, Path("tests/fixtures/p3-artifacts"), "b0", budget=10, pool=50
        )
        assert seen["config"].pool == 50 and info50 != info20
        # `0` = không ghi đè, giữ nguyên giá trị đã đăng ký của Biến thể.
        harness.via_retriever(
            questions, Path("tests/fixtures/p3-artifacts"), "b0", budget=10
        )
    finally:
        harness.Retriever.search = real_search
    assert seen["config"].s2_seeds == VARIANTS["b0"].s2_seeds
    assert seen["config"].cap_s2 == VARIANTS["b0"].cap_s2
    assert seen["config"].pool == VARIANTS["b0"].pool


def _window_chunk(chunk_id: str, provision_id: str, spans: list[list]) -> dict:
    """Một dòng `chunks.jsonl` của arm cửa sổ (đủ trường để `read_chunks` đọc)."""
    return {
        "corpus": "2026-10-08@bfc575b04422",
        "chunk_id": chunk_id,
        "provision_id": provision_id,
        "provision_spans": spans,
    }


def _write_chunks(path, rows):
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8",
    )


def test_via_retriever_dung_do_phu_tu_provision_spans(tmp_path, monkeypatch):
    """P6-04 bước 0: chunk cửa sổ dựng `RankedItem` từ độ phủ, không phải
    `(provision_id, 1.0)`; chunk A0/A1 (không có spans) giữ nguyên đường cũ."""
    _write_chunks(
        tmp_path / "chunks.jsonl",
        [
            _window_chunk(
                "D:w100-300",
                "D:Điều1",
                [["D:Điều1", 0, 250], ["D:Điều1.Khoản1.Điểma", 200, 300]],
            ),
            {
                "corpus": "2026-10-08@bfc575b04422",
                "chunk_id": "D:Điều2",
                "provision_id": "D:Điều2",
            },
        ],
    )
    harness = _cli_module()
    evidence = SimpleNamespace(
        chunks=[
            SimpleNamespace(chunk_id="D:w100-300", provision_id="D:Điều1"),
            SimpleNamespace(chunk_id="D:Điều2", provision_id="D:Điều2"),
        ],
        trace={"steps": {}},
    )

    class FakeRetriever:
        def search(self, query, config=None):
            return evidence

    monkeypatch.setattr(
        harness.Retriever, "build", staticmethod(lambda *a, **k: FakeRetriever())
    )
    question = GoldQuestion(
        qid="1", question="x", tier="L1", doc_id="D", golds=("D:Điều1",)
    )
    rankings, _, _ = harness.via_retriever([question], tmp_path, "b0", budget=10)
    item = rankings["1"][0]
    assert len(item) >= 2
    assert all(0 < coverage <= 1 for _, coverage in item)
    assert min(coverage for _, coverage in item) < 1.0
    assert rankings["1"][1] == (("D:Điều2", 1.0),)


def test_indexed_provisions_dung_guard_phu_0_5_cho_cua_so(tmp_path):
    """P6-04 bước 0: mẫu số của arm cửa sổ hợp provision phủ ≥ 0,5; provision chỉ
    chạm một phần nhỏ bị loại, còn chunk A0/A1 giữ nguyên `provision_id`."""
    _write_chunks(
        tmp_path / "chunks.jsonl",
        [
            _window_chunk("D:w0-100", "D:Điều1", [["D:Điều1", 0, 100]]),
            _window_chunk(
                "D:w100-200", "D:Điều1.Khoản1", [["D:Điều1.Khoản1", 100, 400]]
            ),
            {
                "corpus": "2026-10-08@bfc575b04422",
                "chunk_id": "D:Điều2",
                "provision_id": "D:Điều2",
            },
        ],
    )
    assert _cli_module().indexed_provisions(tmp_path) == {"D:Điều1", "D:Điều2"}


def test_cli_out_ghi_per_question_tang_va_do_tre(tmp_path):
    """Ticket P3-18: `--out` ghi điểm **từng câu** + tầng + độ trễ ms (đủ để cắt số
    theo tầng sau một lần chạy); `results` (trung bình) giữ nguyên."""
    gold = tmp_path / "gold-small.jsonl"
    _write_gold(
        gold,
        [
            {"qid": "1", "question": Q_DEN_DO, "tier": "L1", "gold": [REACHABLE]},
            {"qid": "2", "question": Q_DIEN_THOAI, "tier": "L2", "gold": [REACHABLE]},
        ],
    )
    out = tmp_path / "out.json"
    assert (
        _cli_module().main(
            ["--gold", str(gold), "--variant", "b0", "--k", "5,10", "--out", str(out)]
        )
        == 0
    )
    written = json.loads(out.read_text(encoding="utf-8"))
    assert written["tiers"] == {"1": "L1", "2": "L2"}
    per_question = written["per_question"]["b0"]
    assert set(per_question) == {"1", "2"}
    assert {"recall@5", "recall@10", "mrr", "ndcg@10"} <= set(per_question["1"])
    for key in ("recall@5", "recall@10", "mrr", "ndcg@10"):
        mean = sum(row[key] for row in per_question.values()) / len(per_question)
        assert written["results"]["b0"][key] == pytest.approx(mean, abs=1e-9)
    assert set(written["latency_ms"]["b0"]) == {"1", "2"}
    assert all(value >= 0.0 for value in written["latency_ms"]["b0"].values())


def test_cli_hit_k_co_it_nhat_mot_gold_khac_recall_k(tmp_path):
    """K12-4: `hit@k` = có **ít nhất một** gold trong top-k, khác `recall@k` (coverage
    toàn bộ gold) ⇒ câu 2 gold trúng 1 gold có `recall@1 = 0,5` nhưng `hit@1 = 1,0`;
    câu không trúng gold nào trong top-1 có cả hai 0,0."""
    gold = tmp_path / "gold-hitk.jsonl"
    _write_gold(
        gold,
        [
            # Gold thứ hai (`Điều10`) ở hạng 5 của BM25 b0 ⇒ ngoài top-1, trong top-10.
            {
                "qid": "1",
                "question": Q_DEN_DO,
                "gold": [REACHABLE, "168/2024/NĐ-CP:Điều10"],
            },
            # `Điều20.Khoản2` ở hạng 3: có trong index (không bị loại khỏi mẫu số)
            # nhưng ngoài top-1.
            {
                "qid": "2",
                "question": "thời hạn kiểm định xe ô tô chở người",
                "gold": ["168/2024/NĐ-CP:Điều20.Khoản2"],
            },
        ],
    )
    out = tmp_path / "out.json"
    assert (
        _cli_module().main(
            ["--gold", str(gold), "--variant", "b0", "--k", "1,10", "--out", str(out)]
        )
        == 0
    )
    written = json.loads(out.read_text(encoding="utf-8"))
    per_question = written["per_question"]["b0"]
    assert per_question["1"]["recall@1"] == pytest.approx(0.5)
    assert per_question["1"]["hit@1"] == pytest.approx(1.0)
    assert per_question["2"]["recall@1"] == pytest.approx(0.0)
    assert per_question["2"]["hit@1"] == pytest.approx(0.0)
    # k = 10: mọi gold đều trúng ⇒ hai metric bằng nhau; khác biệt chỉ ở k nhỏ.
    assert per_question["1"]["recall@10"] == pytest.approx(1.0)
    assert per_question["1"]["hit@10"] == pytest.approx(1.0)
    # Trung bình: recall@1 = 0,25 còn hit@1 = 0,5 ⇒ phát hiện `hit_at_k` bị thay bằng
    # `recall_at_k` (AC1).
    assert written["results"]["b0"]["recall@1"] == pytest.approx(0.25)
    assert written["results"]["b0"]["hit@1"] == pytest.approx(0.5)


def test_harness_doc_parts_va_truyen_cau_hoi_con(tmp_path):
    """P3-17: harness đọc khoá `parts` của dòng dev set làm Câu hỏi con; dòng
    không có danh sách chạy như một phần (tệp nhỏ tự dựng)."""
    import json
    from pathlib import Path

    harness = _cli_module()
    gold = tmp_path / "compound-mini.jsonl"
    gold.write_text(
        "\n".join(
            json.dumps(row, ensure_ascii=False)
            for row in [
                {
                    "qid": "ghep",
                    "question": "đua xe và dây an toàn",
                    "tier": "L4/compound",
                    "gold_provision_ids": ["168/2024/NĐ-CP:Điều20"],
                    "parts": [
                        "hành vi đua xe trái phép bị phạt thế nào",
                        "người lái xe ô tô phải thắt dây an toàn",
                    ],
                },
                {
                    "qid": "don",
                    "question": "hành vi đua xe trái phép bị phạt thế nào",
                    "tier": "L1",
                    "gold_provision_ids": ["168/2024/NĐ-CP:Điều20"],
                },
            ]
        ),
        encoding="utf-8",
    )
    assert harness._parts_by_qid(gold) == {
        "ghep": [
            "hành vi đua xe trái phép bị phạt thế nào",
            "người lái xe ô tô phải thắt dây an toàn",
        ]
    }
    assert harness._parts_by_qid(None) == {}
    assert harness._parts_by_qid(tmp_path / "khong-co-tep.jsonl") == {}
    seen: dict[str, object] = {}

    real_search = harness.Retriever.search

    def spy_search(self, query, config=None):
        seen[query.raw or query.parts[0]] = query.parts
        return real_search(self, query, config)

    harness.Retriever.search = spy_search
    try:
        questions = harness.E.load_gold(gold)
        rankings, _, _ = harness.via_retriever(
            questions,
            Path("tests/fixtures/p3-artifacts"),
            "b0",
            budget=10,
            gold=gold,
        )
    finally:
        harness.Retriever.search = real_search
    assert seen["đua xe và dây an toàn"] == (
        "hành vi đua xe trái phép bị phạt thế nào",
        "người lái xe ô tô phải thắt dây an toàn",
    )
    assert seen["hành vi đua xe trái phép bị phạt thế nào"] == (
        "hành vi đua xe trái phép bị phạt thế nào",
    )
    assert rankings["ghep"] and rankings["don"]


def test_cli_drop_gold_bo_gold_va_loai_cau_het_gold(tmp_path, capsys):
    """ADR-0013 addendum 04/11/2026 (chỉ bảng RQ4): `--drop-gold <qid> <provision_id>`
    bỏ gold khỏi **đúng** câu sau luật gold không thể trúng, câu hết gold rời mẫu số;
    không cờ thì kết quả y hệt lần chạy trước (không thêm khoá nào)."""
    other = "58/VBHN-BXD@2026-07-02#p1:Điều21"
    gold = tmp_path / "gold-drop.jsonl"
    # Câu 1 hai gold: chỉ gold 301/2025 trúng trong top 10 ⇒ Recall@10 = 0,5. Câu 2 một
    # gold `other` ⇒ bỏ nó thì câu 2 hết gold.
    _write_gold(
        gold,
        [
            {
                "qid": "1",
                "question": "lệ phí bảo trì kết cấu hạ tầng nội bộ",
                "gold": ["301/2025/NĐ-CP:Điều2.Khoản1", other],
            },
            {
                "qid": "2",
                "question": "thời hạn kiểm định xe ô tô chở người",
                "gold": [other],
            },
        ],
    )
    args = [
        "--gold",
        str(gold),
        "--artifacts",
        "tests/fixtures/p3-artifacts",
        "--variant",
        "b0",
        "--k",
        "10",
    ]
    module = _cli_module()
    base_path = tmp_path / "base.json"
    assert module.main([*args, "--out", str(base_path)]) == 0
    again_path = tmp_path / "again.json"
    assert module.main([*args, "--out", str(again_path)]) == 0
    base = json.loads(base_path.read_text(encoding="utf-8"))
    # Chỉ `latency_ms` là số đo đồng hồ tường từng lần chạy, phần còn lại phải trùng.
    assert base | {"latency_ms": {}} == json.loads(
        again_path.read_text(encoding="utf-8")
    ) | {"latency_ms": {}}
    assert "drop_gold" not in base and "gold_tuples" not in base
    assert base["questions_scored"] == 2
    assert base["results"]["b0"]["recall@10"] == pytest.approx(0.75)

    out_path = tmp_path / "dropped.json"
    assert (
        module.main(
            [
                *args,
                "--drop-gold",
                "1",
                other,
                "--drop-gold",
                "2",
                other,
                "--out",
                str(out_path),
            ]
        )
        == 0
    )
    printed = capsys.readouterr().out
    assert "mẫu số: 1 câu / 1 gold tuple / 1 provision gold duy nhất" in printed
    dropped = json.loads(out_path.read_text(encoding="utf-8"))
    assert dropped["drop_gold"] == [f"1:{other}", f"2:{other}"]
    assert dropped["questions_scored"] == 1
    assert dropped["gold_tuples"] == 1
    assert dropped["unique_gold_provisions"] == 1
    assert set(dropped["per_question"]["b0"]) == {"1"}
    assert set(dropped["tiers"]) == {"1"}
    # Câu 1 chỉ còn gold trúng ⇒ Recall@10 lên 1,0: gold bị bỏ đúng ở câu đó.
    assert dropped["results"]["b0"]["recall@10"] == pytest.approx(1.0)
    # Phần còn lại của lần chạy không đổi (cờ chỉ đụng mẫu số).
    for key in (
        "corpus",
        "gold",
        "subset",
        "gold_is_draft",
        "questions",
        "excluded_unretrievable",
        "k",
        "bootstrap",
        "configs",
    ):
        assert dropped[key] == base[key]


def test_cli_drop_gold_tu_choi_cap_khong_ton_tai(tmp_path):
    """Cặp `--drop-gold` gõ sai phải nổ, không im lặng đo sai mẫu số."""
    gold = tmp_path / "gold-drop-typo.jsonl"
    _write_gold(gold, [{"qid": "1", "question": Q_DEN_DO, "gold": [REACHABLE]}])
    with pytest.raises(SystemExit, match="không có gold"):
        _cli_module().main(
            [
                "--gold",
                str(gold),
                "--artifacts",
                "tests/fixtures/p3-artifacts",
                "--variant",
                "b0",
                "--drop-gold",
                "1",
                "168/2024/NĐ-CP:Điều1",
            ]
        )


def _fake_evidence(cost=None, restart=None, reason=None):
    """Bằng chứng giả: chỉ cần `trace["steps"]` để kiểm tổng hợp bước rerank."""
    step = {"candidates": 3, "ms": restart.pop("ms", 100.0)}
    step.update(restart)
    if cost is not None:
        step["cost_usd"] = cost
    return SimpleNamespace(trace={"steps": {"rerank": step}, "degraded_reason": reason})


def test_jev_summary_cong_don_va_tra_none_khi_khong_phai_rj():
    """Khoá `jev` của tệp `--out`: cộng dồn phí/retry/hạ cấp theo câu, p50/p95 của
    **bước rerank**, model API đầu tiên; biến thể không Jev ⇒ `None` (không có khoá).
    `degraded_reasons` chỉ chứa câu mà **bước rerank** hạ cấp và có lý do."""
    harness = _harness()
    evidences = {
        "q1": _fake_evidence(
            0.001,
            {
                "model": "typesafe/jev-1.14-20261014",
                "provider": "openrouter",
                "ms": 500.0,
            },
        ),
        "q2": _fake_evidence(0.0004, {"retries": 2, "ms": 700.0}),
        "q3": _fake_evidence(
            None,
            {"degraded": True, "retries": 1, "ms": 900.0},
            reason="rerank tắt (timeout): giữ thứ tự cũ",
        ),
    }
    config = replace(VARIANTS["b2rj"], rerank="rj:batch:" + "abc12345")
    summary = harness._jev_summary(config, evidences)
    assert summary == {
        "mode": "batch",
        "noul_sha": "abc12345",
        "cost_usd": 0.0014,
        "retries": 3,
        "degraded": 1,
        "questions": 3,
        "model": "typesafe/jev-1.14-20261014",
        "provider": "openrouter",
        "ms_p50": 700.0,
        # nội suy tuyến tính như `phan-tich.py`: 0,95 × (3−1) = 1,9 ⇒ 700 + 200 × 0,9
        "ms_p95": 880.0,
        "degraded_reasons": {"q3": "rerank tắt (timeout): giữ thứ tự cũ"},
    }
    assert harness._jev_summary(VARIANTS["b2r1"], evidences) is None
    assert harness._jev_summary(VARIANTS["b2"], evidences) is None


def test_payload_out_chi_them_khoa_jev_khi_luot_chay_co_rj(tmp_path, monkeypatch):
    """`--out` chỉ thêm khoá `jev` khi lượt chạy có biến thể RJ (additive: lượt không
    RJ thì tệp y hệt bản cũ)."""
    harness = _harness()
    gold = tmp_path / "gold.jsonl"
    _write_gold(
        gold,
        [
            {
                "qid": "q1",
                "question": "xe ô tô",
                "tier": "L1",
                "gold_doc_id": "58/VBHN-BXD@2026-07-02",
                "gold": ["58/VBHN-BXD@2026-07-02#p1:Điều21"],
            }
        ],
    )

    def fake_via(questions, artifacts, variant, **kwargs):
        is_rj = VARIANTS[variant].rerank.split(":")[0] == "rj"
        if is_rj:
            if kwargs.get("jev_out") is not None:
                kwargs["jev_out"][variant] = {"cost_usd": 0.5, "degraded": 0}
            if kwargs.get("top10_out") is not None:
                kwargs["top10_out"][variant] = {q.qid: ["c1", "c2"] for q in questions}
        return (
            {q.qid: [] for q in questions},
            f"N=10 hash={VARIANTS[variant].config_hash}",
            {q.qid: 100.0 for q in questions},
        )

    monkeypatch.setattr(harness, "via_retriever", fake_via)
    rj_out = tmp_path / "rj.json"
    harness.main(
        ["--gold", str(gold), "--variant", "b2rj", "--k", "5,10", "--out", str(rj_out)]
    )
    written = json.loads(rj_out.read_text(encoding="utf-8"))
    assert written["jev"] == {"b2rj": {"cost_usd": 0.5, "degraded": 0}}
    assert written["top10"] == {"b2rj": {"q1": ["c1", "c2"]}}

    plain_out = tmp_path / "plain.json"
    harness.main(
        ["--gold", str(gold), "--variant", "b0", "--k", "5,10", "--out", str(plain_out)]
    )
    plain = json.loads(plain_out.read_text(encoding="utf-8"))
    assert "jev" not in plain and "top10" not in plain


def _fake_rj_retriever(sizes: list[int]):
    """Bộ truy hồi giả: câu thứ i trả `sizes[i]` chunk theo hạng, không chạm Qdrant."""
    calls = {"i": 0}

    class Fake:
        def search(self, query, config):
            i = calls["i"]
            calls["i"] += 1
            qid = str(i + 1)
            n = sizes[i]
            chunks = tuple(
                EvidenceChunk(
                    chunk_id=f"{qid}-c{i}",
                    provision_id=f"p{i}",
                    doc_id="d",
                    address=f"Điều{i}.Khoản1",
                    text="x",
                    status="con_hieu_luc",
                    via=("rerank",),
                    step="rerank",
                    rank=i + 1,
                )
                for i in range(n)
            )
            return Evidence(
                chunks=chunks,
                notes=(),
                degraded=False,
                degraded_reason=None,
                trace={"steps": {"rerank": {"candidates": n, "cost_usd": 0.0001}}},
            )

    return Fake()


def test_top10_out_ghi_chunk_id_dung_thu_tu_hang_cho_bien_the_rj(
    tmp_path, monkeypatch
):
    """P1 (ticket P6-07): `top10_out` ghi chunk id **theo thứ tự hạng** để đo top-10
    trùng nhau giữa hai lượt rc=20; biến thể không RJ thì không ghi gì."""
    from pathlib import Path

    harness = _cli_module()
    monkeypatch.setattr(
        harness.Retriever,
        "build",
        staticmethod(lambda *a, **k: _fake_rj_retriever([3, 2])),
    )
    questions = [
        GoldQuestion(
            qid=qid, question="xe ô tô", tier="L1", doc_id="d", golds=("p0",)
        )
        for qid in ("1", "2")
    ]
    out: dict = {}
    rankings, _, _ = harness.via_retriever(
        questions,
        Path("tests/fixtures/p3-artifacts"),
        "b2rj",
        budget=10,
        top10_out=out,
    )
    assert out["b2rj"] == {"1": ["1-c0", "1-c1", "1-c2"], "2": ["2-c0", "2-c1"]}
    assert [r[0][0] for r in rankings["1"]] == ["p0", "p1", "p2"]

    plain: dict = {}
    harness.via_retriever(
        questions, Path("tests/fixtures/p3-artifacts"), "b0", budget=10, top10_out=plain
    )
    assert plain == {}


# --- nhóm câu: ref (gold có tham chiếu đi ra) / plain (ticket P7-03) --------


def test_evaluate_groups_khong_doi_tong_all(tmp_path):
    """Nhóm chỉ **cắt** điểm sẵn có: `all` phải khớp từng chữ số với lượt không nhóm
    (bất biến P7-03), hai nhóm cộng lại đủ mẫu số."""
    golds = {
        "q1": ("D:Điều1.Khoản1",),
        "q2": ("D:Điều2.Khoản1",),
        "q3": ("D:Điều1",),
    }
    rankings = {
        "q1": _R("D:Điều1"),
        "q2": _R("D:Điều1.Khoản1.Điểma"),
        "q3": _R("D:Điều2.Khoản1.Điểma"),
    }
    plain = evaluate(rankings, golds, PARENT)
    grouped = evaluate(
        rankings,
        golds,
        PARENT,
        groups={"q1": "ref", "q2": "ref", "q3": "plain"},
    )
    assert "groups" not in plain
    groups = grouped["groups"]
    assert groups["all"]["mean"] == grouped["mean"] == plain["mean"]
    assert groups["ref"]["n"] == 2 and groups["plain"]["n"] == 1
    assert groups["ref"]["n"] + groups["plain"]["n"] == groups["all"]["n"]
    assert groups["plain"]["mean"]["recall@5"] == 0.0
    assert groups["ref"]["mean"]["recall@5"] == pytest.approx(0.5)


def test_crossref_groups_cau_gold_lan_roi_vao_ref(tmp_path):
    """Luật chia theo **gold** (spec P7 §9.6): câu nhiều gold vào `ref` khi **bất kỳ**
    gold nào có `tham_chieu` đi ra; quan hệ thiếu đầu nhận (`target_id` rỗng) không
    tính."""
    relations = tmp_path / "relations.jsonl"
    relations.write_text(
        "\n".join(
            json.dumps(row, ensure_ascii=False)
            for row in (
                {
                    "level": "provision",
                    "kind": "tham_chieu",
                    "source_id": "D:Điều1.Khoản1",
                    "target_id": "D:Điều2.Khoản1",
                },
                {
                    "level": "provision",
                    "kind": "tham_chieu",
                    "source_id": "D:Điều3",
                    "target_id": "",
                },
            )
        )
        + "\n",
        encoding="utf-8",
    )
    questions = [
        GoldQuestion(
            qid="mixed",
            question="x",
            tier="L4",
            doc_id="D",
            golds=("D:Điều1.Khoản1", "D:Điều9"),
        ),
        GoldQuestion(
            qid="plain", question="x", tier="L1", doc_id="D", golds=("D:Điều2.Khoản1",)
        ),
        GoldQuestion(
            qid="null", question="x", tier="L1", doc_id="D", golds=("D:Điều3",)
        ),
    ]
    groups, n_mixed = _cli_module().crossref_groups(questions, relations)
    assert groups == {"mixed": "ref", "plain": "plain", "null": "plain"}
    assert n_mixed == 1


def test_in_canh_bao_khong_du_power_khi_nhom_duoi_100(capsys):
    """Nhóm nhỏ thì chênh lệch không diễn giải được (ADR-0019): cảnh báo phải in ra,
    không im lặng."""
    result = evaluate(
        {"q1": _R("D:Điều1"), "q2": _R("D:Điều9")},
        {"q1": ("D:Điều1.Khoản1",), "q2": ("D:Điều2.Khoản1",)},
        PARENT,
        groups={"q1": "ref", "q2": "plain"},
    )
    _cli_module()._print_groups("b2", result, [5, 10], 100, None, None)
    printed = capsys.readouterr().out
    assert (
        "nhóm ref n=1 ⇒ không đủ power (ADR-0019 cần ~800 câu cho +3 điểm)"
        in printed
    )
    assert (
        "nhóm plain n=1 ⇒ không đủ power (ADR-0019 cần ~800 câu cho +3 điểm)"
        in printed
    )
    assert "b2/ref" in printed and "b2/all" in printed


def test_cli_canh_bao_baseline_ngoai_variant_ra_stderr(tmp_path, capsys):
    """`--baseline X` ngoài `--variant` thì Δ không in được — phải cảnh báo ra stderr
    nhưng vẫn chạy (exit 0) và **không** đổi stdout: `--baseline` mặc định là b0 nên
    lệnh một biến thể là hợp lệ."""
    gold = tmp_path / "gold.jsonl"
    _write_gold(
        gold,
        [
            {
                "qid": "q1",
                "question": Q_DEN_DO,
                "tier": "L1",
                "gold_provision_id": REACHABLE,
                "gold_doc_id": "168/2024/NĐ-CP",
            }
        ],
    )
    argv = ["--gold", str(gold), "--variant", "b0", "--baseline", "b2", "--k", "5,10"]
    assert _cli_module().main(argv) == 0
    captured = capsys.readouterr()
    assert "không có trong --variant" in captured.err
    assert "không in được Δ" in captured.err
    assert "chênh so" not in captured.out


def test_in_delta_theo_ks_khong_hardcode_recall_5(capsys):
    """Dòng điểm lấy khoá từ `ks` ⇒ Δ cũng phải thế: `--k 3,10` thiếu Δ recall@3 là
    im lặng mất số (nợ K3-2 #2)."""
    rankings = {"q1": _R("D:Điều1"), "q2": _R("D:Điều9")}
    golds = {"q1": ("D:Điều1.Khoản1",), "q2": ("D:Điều2.Khoản1",)}
    base = evaluate(rankings, golds, PARENT, ks=[3, 10])
    other = evaluate(rankings, golds, PARENT, ks=[3, 10])
    _cli_module()._print_metrics("b1", other, [3, 10], 100, "b0", base)
    printed = capsys.readouterr().out
    delta_lines = [ln for ln in printed.splitlines() if "chênh so b0:" in ln]
    assert any("recall@3 " in ln for ln in delta_lines)
    assert any("recall@10" in ln for ln in delta_lines)
    assert any("mrr" in ln for ln in delta_lines)
    assert any("ndcg@10" in ln for ln in delta_lines)
    assert not any("recall@5" in ln for ln in delta_lines)


def test_in_delta_nhom_theo_ks_khong_hardcode_recall_5(capsys):
    """Δ theo nhóm cũng lấy khoá từ `ks` (không hardcode): `--k 3,10` phải có Δ
    recall@3/hit@3 cho **từng** nhóm, và không có recall@5."""
    golds = {"q1": ("D:Điều1.Khoản1",), "q2": ("D:Điều2.Khoản1",)}
    groups = {"q1": "ref", "q2": "plain"}
    base = evaluate(
        {"q1": _R("D:Điều1"), "q2": _R("D:Điều9")},
        golds,
        PARENT,
        ks=[3, 10],
        groups=groups,
    )
    other = evaluate(
        {"q1": _R("D:Điều1"), "q2": _R("D:Điều2.Khoản1.Điểma")},
        golds,
        PARENT,
        ks=[3, 10],
        groups=groups,
    )
    _cli_module()._print_groups("b1", other, [3, 10], 100, "b0", base)
    delta_lines = [
        ln for ln in capsys.readouterr().out.splitlines() if "chênh so b0:" in ln
    ]
    for group in ("ref", "plain", "all"):
        keys = {
            ln.split("/")[1].split()[0]
            for ln in delta_lines
            if ln.strip().startswith(f"{group}/")
        }
        assert keys == {
            "recall@3",
            "recall@10",
            "hit@3",
            "hit@10",
            "mrr",
            "ndcg@10",
        }, group


def test_cli_rerank_candidates_chi_ghi_de_khi_duoc_truyen():
    """Không truyền `--rerank-candidates` thì `rerank_pool` của Biến thể thắng."""
    module = _cli_module()
    assert VARIANTS["b2r2"].rerank_pool == 10  # cấu hình đã đăng ký trước (ADR-0009)
    assert "rerank_pool" not in module.rerank_overrides("b2r2", None, None)
    assert module.rerank_overrides("b2r2", 20, None)["rerank_pool"] == 20
    assert module.rerank_overrides("b2", 20, None) == {}


# --- A8: xếp hạng theo parent + cờ `--depth` (ADR-0033 addendum B2/B3) -------

A8_CODE = "2026-10-08@bfc575b04422"


def _a8_fixture(tmp_path):
    """40 chunk của **12 parent**: 4 parent × 4 con + 8 parent × 3 con, xếp xen kẽ.

    Chunk thứ `j` của parent `i` phủ trọn provision con của nó (độ phủ 1,0) và một
    phần của parent ⇒ cộng dồn các con trong một parent ra đúng 1,0.
    """
    rows, provisions, per_parent = [], [], [4, 4, 4, 4, 3, 3, 3, 3, 3, 3, 3, 3]
    by_parent: list[list[str]] = []
    for index, count in enumerate(per_parent, start=1):
        parent = f"D:Điều1.Khoản{index}"
        provisions.append({"id": parent, "parent": "D:Điều1"})
        width = 1000 // count
        group: list[str] = []
        for slot in range(count):
            start = index * 1000 + slot * width
            end = start + width
            child = f"{parent}.Điểm{slot}"
            provisions.append({"id": child, "parent": parent})
            chunk_id = f"D:w{start}-{end}"
            group.append(chunk_id)
            rows.append(
                {
                    "corpus": A8_CODE,
                    "chunk_id": chunk_id,
                    "provision_id": child,
                    "parent_id": parent,
                    "root_id": "D:Điều1",
                    "provision_spans": [
                        [child, start, end],
                        [parent, index * 1000, index * 1000 + 1000],
                    ],
                }
            )
        by_parent.append(group)
    _write_chunks(tmp_path / "chunks.jsonl", rows)
    (tmp_path / "provisions.jsonl").write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in provisions),
        encoding="utf-8",
    )
    # Hạng chunk xen kẽ Khoản1..Khoản12 ⇒ parent lấy hạng của con tốt nhất 1..12.
    order = [
        group[slot] for slot in range(4) for group in by_parent if slot < len(group)
    ]
    gold = tmp_path / "gold-a8.jsonl"
    _write_gold(
        gold,
        [
            {"qid": "1", "question": "trong 10 parent", "gold": ["D:Điều1.Khoản10"]},
            {"qid": "2", "question": "ngoài 10 parent", "gold": ["D:Điều1.Khoản11"]},
        ],
    )
    return gold, order


def _a8_harness(monkeypatch, order, calls):
    harness = _cli_module()
    evidence_chunks = [
        SimpleNamespace(chunk_id=chunk_id, provision_id="x") for chunk_id in order
    ]

    class FakeRetriever:
        def search(self, query, config=None):
            calls.append(config.budget)
            return SimpleNamespace(chunks=evidence_chunks, trace={"steps": {}})

    monkeypatch.setattr(
        harness.Retriever, "build", staticmethod(lambda *a, **k: FakeRetriever())
    )
    return harness


def test_group_by_parent_giu_hang_con_tot_nhat_va_cong_do_phu():
    """Một parent = một mục hạng ở hạng của con tốt nhất; độ phủ các con cộng dồn
    (kẹp 1,0); chunk không có parent thì mỗi chunk một đơn vị."""
    from traffic_law_chatbot.retrieval.eval import group_by_parent

    items = [
        (("P2", 0.5),),
        (("P1", 1.0),),
        (("P2", 0.5),),
        (("P3", 1.0),),
        (("P2", 0.25),),
        (("P4", 1.0),),
    ]
    parents = ["K2", "K1", "K2", "K3", "K2", None]
    grouped = group_by_parent(items, parents)
    assert grouped == [
        (("P2", 1.0),),
        (("P1", 1.0),),
        (("P3", 1.0),),
        (("P4", 1.0),),
    ]
    assert group_by_parent([(("P1", 1.0),), (("P1", 1.0),)], [None, None]) == [
        (("P1", 1.0),),
        (("P1", 1.0),),
    ]


def test_cli_a8_depth_40_rank_parent_cat_o_10_parent(tmp_path, monkeypatch, capsys):
    """Ticket 03: `--depth 40` không đổi `--k`; khử trùng parent theo hạng chunk tốt
    nhất; metric cắt ở 10 **parent**; in phân bố parent thực có."""
    gold, order = _a8_fixture(tmp_path)
    calls: list[int] = []
    harness = _a8_harness(monkeypatch, order, calls)
    out = tmp_path / "a8.json"
    assert (
        harness.main(
            [
                "--gold", str(gold), "--artifacts", str(tmp_path), "--variant", "b0",
                "--k", "5,10", "--depth", "40", "--rank-by", "parent",
                "--out", str(out),
            ]
        )
        == 0
    )
    printed = capsys.readouterr().out
    assert calls == [40, 40]  # 2 câu × budget = depth
    assert "k=[5, 10]" in printed  # --depth KHÔNG đổi k (k đếm parent)
    assert "đơn vị xếp hạng: parent" in printed
    assert "parent thực có sau khử trùng: n=2" in printed
    assert "min=12 p50=12.0 p90=12.0 max=12" in printed
    assert "đủ 10 parent: 2/2" in printed
    assert "phân bố số parent: {12: 2}" in printed

    written = json.loads(out.read_text(encoding="utf-8"))
    assert written["k"] == [5, 10]
    assert written["depth"] == 40 and written["rank_by"] == "parent"
    deep = replace(VARIANTS["b0"], budget=40)
    assert written["configs"]["b0"] == f"N=40 hash={deep.config_hash}"
    assert written["parents"]["b0"]["per_question"] == {"1": 12, "2": 12}
    assert written["parents"]["b0"]["summary"]["with_10"] == 2
    per_question = written["per_question"]["b0"]
    # 12 parent ⇒ 10 parent đầu là Khoản1..Khoản10: Khoản10 trúng, Khoản11 trượt.
    assert per_question["1"]["recall@10"] == 1.0
    assert per_question["2"]["recall@10"] == 0.0
    assert per_question["2"]["recall@5"] == 0.0


def test_cli_khong_co_depth_thi_giu_max_k(tmp_path, monkeypatch, capsys):
    """Không có `--depth`/`--rank-by` ⇒ hành vi cũ: budget = max(k), đơn vị chunk,
    tệp `--out` không thêm khoá nào và không in dòng depth/phân bố parent."""
    gold, order = _a8_fixture(tmp_path)
    calls: list[int] = []
    harness = _a8_harness(monkeypatch, order, calls)
    out = tmp_path / "old.json"
    assert (
        harness.main(
            [
                "--gold", str(gold), "--artifacts", str(tmp_path), "--variant", "b0",
                "--k", "5,10", "--out", str(out),
            ]
        )
        == 0
    )
    printed = capsys.readouterr().out
    assert calls == [10, 10]  # 2 câu × budget = max(k)
    assert "độ sâu truy hồi" not in printed
    assert "phân bố số parent" not in printed
    written = json.loads(out.read_text(encoding="utf-8"))
    assert written["configs"]["b0"] == f"N=10 hash={VARIANTS['b0'].config_hash}"
    assert not {"depth", "rank_by", "parents"} & set(written)
    # Khử trùng theo chunk (không gộp parent): 40 chunk ⇒ 40 mục hạng.
    assert written["per_question"]["b0"]["1"]["max_recall"] == 1.0


def test_indexed_provisions_theo_parent_giu_mau_so_chung(tmp_path):
    """A8: lá bị tách thành ba mảnh ⇒ cộng độ phủ ra 1,0 nên vẫn "có trong index";
    parent/root vào tập này vì chữ của chúng nằm trong header của con — mẫu số không
    bị guard 0,5 đẩy ra khỏi mẫu số chung (ADR-0033 addendum B1)."""
    _write_chunks(
        tmp_path / "chunks.jsonl",
        [
            _window_chunk(
                f"D:w{start}-{start + 100}",
                "D:Điều1.Khoản1",
                [["D:Điều1.Khoản1", 0, 300], ["D:Điều1", 0, 4000]],
            ) | {"parent_id": "D:Điều1.Khoản1", "root_id": "D:Điều1"}
            for start in (0, 100, 200)
        ],
    )
    harness = _cli_module()
    # Mỗi mảnh chỉ phủ 1/3 provision nên guard 0,5 theo **từng chunk** loại cả ba.
    assert harness.indexed_provisions(tmp_path) == set()
    assert harness.indexed_provisions(tmp_path, rank_by="parent") == {
        "D:Điều1.Khoản1",
        "D:Điều1",
    }
