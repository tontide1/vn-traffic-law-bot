"""Địa chỉ hiển thị thứ tự tự nhiên (ticket P4-05) trên provision thật của Bản corpus.

Đầu ra là hợp đồng người dùng thấy (prompt generator + panel Căn cứ), nên test ghim
chuỗi trên provision thật, gồm cả VBHN (nhãn phải là văn bản gốc + ghi chú VBHN,
ADR-0002) và `#pN` (chi tiết ID máy, không được lọt ra chuỗi hiển thị).
"""

import pytest

from traffic_law_chatbot.answer.display import (
    doc_metadata,
    natural_address,
    split_provision,
)

# Đối chiếu `docs/corpus/artifacts/documents.jsonl` + `chunks.jsonl` (Bản corpus chốt).
CASES = [
    ("168/2024/NĐ-CP:Điều1", "Điều 1 Nghị định 168/2024/NĐ-CP"),
    (
        "168/2024/NĐ-CP:Điều6.Khoản5.Điểmb",
        "Điểm b khoản 5 Điều 6 Nghị định 168/2024/NĐ-CP",
    ),
    (
        "168/2024/NĐ-CP:Điều32.Khoản8.Điểma",
        "Điểm a khoản 8 Điều 32 Nghị định 168/2024/NĐ-CP",
    ),
    (
        "41/VBHN-BCA@2025-09-11:Điều7.Khoản2",
        "Khoản 2 Điều 7 Thông tư 79/2024/TT-BCA (VBHN 41/VBHN-BCA, 11/09/2025)",
    ),
    # `#pN` (part của VBHN) là chi tiết ID máy, không hiện ra
    (
        "58/VBHN-BXD@2026-07-02#p1:Điều3.Khoản1",
        "Khoản 1 Điều 3 Nghị định 158/2024/NĐ-CP (VBHN 58/VBHN-BXD, 02/07/2026)",
    ),
]


@pytest.mark.parametrize(("provision_id", "expected"), CASES)
def test_dia_chi_thu_tu_tu_nhien(provision_id, expected):
    assert natural_address(provision_id) == expected


def test_thieu_nhan_van_ban_thi_dung_doc_id():
    assert natural_address("999/2099/NĐ-CP:Điều1") == "Điều 1 999/2099/NĐ-CP"

def test_split_provision():
    assert split_provision("168/2024/NĐ-CP:Điều6.Khoản5.Điểmb") == {
        "dieu": "Điều 6",
        "khoan": "Khoản 5",
        "diem": "Điểm b",
    }
    assert split_provision("168/2024/NĐ-CP:Điều1") == {
        "dieu": "Điều 1",
        "khoan": None,
        "diem": None,
    }
    assert split_provision("41/VBHN-BCA@2025-09-11:Điều7.Khoản2") == {
        "dieu": "Điều 7",
        "khoan": "Khoản 2",
        "diem": None,
    }
    assert split_provision("151/2024/NĐ-CP:PhụLụcI") == {
        "dieu": None,
        "khoan": None,
        "diem": None,
    }
    assert split_provision("khong_co_dau_hai_cham") == {
        "dieu": None,
        "khoan": None,
        "diem": None,
    }


def test_doc_metadata_co_du_truong_tu_artifact():
    meta = doc_metadata()
    assert "168/2024/NĐ-CP" in meta
    doc168 = meta["168/2024/NĐ-CP"]
    assert doc168["number"] == "168/2024/NĐ-CP"
    assert doc168["kind"] == "Nghị định"
    assert doc168["label"] == "Nghị định 168/2024/NĐ-CP"
    assert doc168["effective"] == "2025-01-01"
