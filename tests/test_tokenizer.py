"""Test tokenizer pháp lý (ADR-0006): giữ số hiệu, địa chỉ pháp lý, "không"."""

from pathlib import Path

from traffic_law_chatbot.retrieval import tokenize

FIXTURE = Path(__file__).parent / "fixtures" / "nd168_dieu5_dieu6.txt"


def test_keeps_so_hieu_as_single_token():
    tokens = tokenize("Nghị định 168/2024/NĐ-CP quy định xử phạt.")
    assert "168/2024/nđ-cp" in tokens


def test_keeps_dia_chi_phap_ly_as_single_token():
    tokens = tokenize("quy định tại Điều 5 và điểm a khoản 1 Điều này.")
    assert "điều_5" in tokens
    assert "điểm_a" in tokens


def test_keeps_phu_dinh_khong():
    tokens = tokenize("người điều khiển xe không đội mũ bảo hiểm.")
    assert "không" in tokens


def test_fixture_nd168():
    tokens = tokenize(FIXTURE.read_text(encoding="utf-8"))
    assert "điều_5" in tokens
    assert "điều_6" in tokens
    assert "không" in tokens
