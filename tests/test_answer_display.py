"""Địa chỉ hiển thị thứ tự tự nhiên (ticket P4-05) trên provision thật của Bản corpus.

Đầu ra là hợp đồng người dùng thấy (prompt generator + panel Căn cứ), nên test ghim
chuỗi trên provision thật, gồm cả VBHN (nhãn phải là văn bản gốc + ghi chú VBHN,
ADR-0002) và `#pN` (chi tiết ID máy, không được lọt ra chuỗi hiển thị).
"""

import pytest

from traffic_law_chatbot.answer.display import natural_address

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
