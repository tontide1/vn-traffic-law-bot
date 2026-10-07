"""Test S1 — tra theo địa chỉ pháp lý (ticket S1, trục lõi RQ1).

Dùng **chuỗi thật** của 13 câu S1 trong gold nháp v2 (`docs/gold/gold-100-draft.md`)
trên **Bản corpus chốt**; kèm ca viết tắt, ca VBHN thay mặt văn bản gốc (ADR-0002),
ca địa chỉ không tồn tại (phải rỗng, không bịa) và ca câu không có địa chỉ.
"""

from __future__ import annotations

import importlib.util
import sys

import pytest

from traffic_law_chatbot.corpus import build
from traffic_law_chatbot.retrieval.address_lookup import AddressIndex

CORPUS_CODE = "2026-10-08@bfc575b04422"

# 13 câu S1 của gold nháp v2 (11 S1/L1 + 2 S1/S3) + gold tương ứng.
S1_QUESTIONS = (
    ("Điều 48 Nghị định 168/2024 nói về việc gì?", "168/2024/NĐ-CP:Điều48"),
    (
        "Điểm đ khoản 17 Điều 32 Nghị định 168 còn hiệu lực không?",
        "168/2024/NĐ-CP:Điều32.Khoản17.Điểmđ",
    ),
    (
        "Điều 4 VBHN 74/2026 nói về nguyên tắc gì?",
        "74/2026/VBHN-TT-BXD@2026-09-15:Điều4",
    ),
    (
        "Điều 57 Luật Trật tự an toàn giao thông đường bộ quy định về gì?",
        "55/VBHN-VPQH@2026-03-23:Điều57",
    ),
    ("Điều 20 VBHN 65/2026 quy định về việc gì?", "65/2026/VBHN-BXD@2026-08-27:Điều20"),
    ("Điều 10 VBHN 29/2026 quy định về gì?", "29/VBHN-BXD@2026-06-12:Điều10"),
    ("Điều 18 Nghị định 151/2024 còn hiệu lực không?", "151/2024/NĐ-CP:Điều18"),
    ("Điều 20 Thông tư 12/2025 quy định về việc gì?", "12/2025/TT-BCA:Điều20"),
    (
        "Điều 60 Luật Trật tự an toàn giao thông đường bộ nói về gì?",
        "55/VBHN-VPQH@2026-03-23:Điều60.Khoản4",
    ),
    (
        "Điều 30 VBHN 41 quy định gì về biển số đấu giá?",
        "41/VBHN-BCA@2025-09-11:Điều30",
    ),
    ("Điều 5 Thông tư 47/2024 gồm những giấy tờ gì?", "47/2024/TT-BGTVT:Điều5"),
    (
        "Khoản 2 Điều 64 Luật Trật tự an toàn giao thông đường bộ nói về ai?",
        "55/VBHN-VPQH@2026-03-23:Điều64.Khoản2",
    ),
    (
        "Điều 15 Luật Đường bộ quy định nguyên tắc gì?",
        "49/VBHN-VPQH@2026-03-17:Điều15.Khoản2",
    ),
)


@pytest.fixture(scope="module")
def index() -> AddressIndex:
    rows = build.read_jsonl(build.COMMITTED / "provisions.jsonl")
    return AddressIndex.from_corpus(rows)


def _hits(index: AddressIndex, question: str, gold: str) -> bool:
    """Trúng theo ADR-0013: ứng viên là gold, tổ tiên hay con cháu của gold."""
    from traffic_law_chatbot.retrieval.eval import branch_hit

    found = index.lookup(question).provision_ids
    return any(branch_hit(pid, gold, index.parents) for pid in found)


@pytest.mark.parametrize("question,gold", S1_QUESTIONS, ids=lambda x: x[:28])
def test_cau_s1_tren_gold_nhap_phan_giai_dung(index, question, gold):
    result = index.lookup(question)
    assert result.resolution == "phan_giai_duoc", result.mentions
    assert result.candidates, question
    assert _hits(index, question, gold), result.provision_ids


def test_ca_vbhn_dieu_6_nghi_dinh_168(index):
    """Ví dụ của phong bì: "Điều 6 Nghị định 168" → `168/2024/NĐ-CP:Điều6`."""
    result = index.lookup("Điều 6 Nghị định 168 quy định gì về mức phạt?")
    assert result.provision_ids[0] == "168/2024/NĐ-CP:Điều6"
    assert result.candidates[0].reason == "dieu"


def test_ca_viet_tat_vbhn_va_thong_tu(index):
    """Viết tắt của người dùng: "VBHN 41", "Thông tư 47/2024", "VBHN 29/2026"."""
    cases = {
        "Điều 30 VBHN 41 quy định gì?": "41/VBHN-BCA@2025-09-11:Điều30",
        "Điều 5 Thông tư 47/2024 gồm gì?": "47/2024/TT-BGTVT:Điều5",
        "Điều 10 VBHN 29/2026 quy định gì?": "29/VBHN-BXD@2026-06-12:Điều10",
        "Điều 15 Luật Đường bộ nói gì?": "49/VBHN-VPQH@2026-03-17:Điều15",
    }
    for question, expected in cases.items():
        result = index.lookup(question)
        assert result.provision_ids[0] == expected, (question, result.provision_ids)


def test_vbhn_thay_mat_van_ban_goc(index):
    """ADR-0002: "Luật Trật tự an toàn giao thông đường bộ" là 36/2024/QH15 nhưng
    corpus index 55/VBHN-VPQH — S1 phải trỏ vào văn bản **đang index**."""
    result = index.lookup("Điều 57 Luật Trật tự an toàn giao thông đường bộ nói gì?")
    assert result.provision_ids[0].startswith("55/VBHN-VPQH@2026-03-23:")
    assert result.mentions[0].doc_id == "55/VBHN-VPQH@2026-03-23"


def test_thu_tu_ly_do_diem_truoc_khoan_truoc_dieu(index):
    """Ứng viên xếp theo mức cụ thể: Điểm > Khoản > Điều, và mỗi mục có `rank`."""
    result = index.lookup("Điểm đ khoản 17 Điều 32 Nghị định 168 có còn hiệu lực?")
    reasons = [c.reason for c in result.candidates]
    assert reasons[:3] == ["diem", "khoan", "dieu"]
    assert [c.rank for c in result.candidates[:3]] == [0, 1, 2]


def test_dia_chi_khong_ton_tai_tra_rong_khong_bia(index):
    """"Điều 99 Nghị định 168" không có trong corpus ⇒ rỗng, và KHÔNG bịa ID."""
    result = index.lookup("Điều 99 Nghị định 168 quy định gì?")
    assert result.provision_ids == ()
    assert result.resolution in ("khong_phan_giai", "ngoai_corpus")


def test_cau_khong_co_dia_chi_tra_rong(index):
    """Câu không có địa chỉ ⇒ rỗng (S1 không tự bịa), `resolution` nói rõ."""
    for question in (
        "Lái ô tô mà cứ cầm điện thoại nhắn tin thì bị phạt bao nhiêu?",
        "Không đội mũ bảo hiểm có bị phạt không?",
    ):
        result = index.lookup(question)
        assert result.provision_ids == ()
        assert result.resolution == "khong_co_dia_chi"
        assert result.candidates == ()


def test_chi_neu_van_ban_thi_tra_muc_van_ban(index):
    """Chỉ nêu văn bản (không có Điều) ⇒ ứng viên mức văn bản, lý do `van_ban`."""
    result = index.lookup("Nghị định 168 quy định gì về mũ bảo hiểm?")
    assert result.resolution == "phan_giai_duoc"
    assert result.candidates
    assert {c.reason for c in result.candidates} == {"van_ban"}
    assert all(
        c.provision_id.startswith("168/2024/NĐ-CP:") for c in result.candidates
    )


def test_cli_variant_s1_chay_tren_corpus_chot(capsys):
    """`--variant s1` chạy được trên Bản corpus chốt và in mã Bản corpus."""
    spec = importlib.util.spec_from_file_location(
        "eval_retrieval_s1", "scripts/eval_retrieval.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules["eval_retrieval_s1"] = module
    spec.loader.exec_module(module)
    assert (
        module.main(
            [
                "--gold",
                "docs/gold/gold-100-draft.md",
                "--variant",
                "s1",
                "--tier",
                "S1",
                "--k",
                "5,10",
            ]
        )
        == 0
    )
    printed = capsys.readouterr().out
    assert f"Bản corpus: {CORPUS_CODE}" in printed
    assert "recall@5" in printed
    assert "S1 phân giải" in printed
