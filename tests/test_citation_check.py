"""Kiểm tra trích dẫn (ADR-0021 + addendum số 0 đứng đầu) trên chunk thật.

Fixture `tests/fixtures/p4-citation/chunks.jsonl`: 7 chunk trích nguyên văn từ
`docs/corpus/artifacts/chunks.jsonl`, Bản corpus `2026-10-08@bfc575b04422`.
Thứ tự trong fixture là số `[n]` của câu trả lời:

[1] 168 Điều6.Khoản3.Điểma — 800.000–1.000.000 đồng; "từ 05 km/h đến dưới 10 km/h"
[2] 168 Điều6.Khoản5.Điểma — 4.000.000–6.000.000 đồng
[3] 168 Điều6.Khoản6       — 6.000.000–8.000.000 đồng; 20–35 km/h;
                              50 miligam/100 mililít máu; 0,25 miligam/1 lít khí thở
[4] 168 Điều6.Khoản15      — tước 10–12 tháng, 22–24 tháng
[5] 168 Điều6.Khoản16      — trừ 02/04/06/10 điểm
[6] 168 Điều32.Khoản8.Điểma — "từ 8.000.000 đến 12.000.000 đồng" (đầu dưới không đơn vị)
[7] 41/VBHN-BCA Điều7.Khoản2 — "07 ngày làm việc", "30 ngày"
"""

import json
from pathlib import Path

import pytest

from traffic_law_chatbot.answer import citation_check
from traffic_law_chatbot.answer.citation_check import (
    CAU_CO_DINH,
    check_citations,
    extract_legal_numbers,
    passes_output_gate,
)
from traffic_law_chatbot.retrieval.retriever import EvidenceChunk

FIXTURE = Path(__file__).parent / "fixtures" / "p4-citation" / "chunks.jsonl"


@pytest.fixture(scope="module")
def chunks() -> list[EvidenceChunk]:
    rows = [json.loads(line) for line in FIXTURE.read_text().splitlines()]
    return [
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
    ]


QUA = [
    # đủ sáu loại, số chép nguyên văn
    "Phạt từ 4.000.000 đồng đến 6.000.000 đồng [2].",
    "Chưa vượt quá 50 miligam/100 mililít máu hoặc 0,25 miligam/1 lít khí thở [3].",
    "Bị tước giấy phép lái xe từ 22 tháng đến 24 tháng [4].",
    "Cấp biển số trúng đấu giá không quá 07 ngày làm việc [7].",
    # chỉ bỏ dấu phân cách hàng nghìn
    "Phạt từ 4000000 đồng đến 6000000 đồng [2].",
    # addendum: bỏ số 0 đứng đầu
    "Bị trừ 2 điểm giấy phép lái xe [5].",
    "Bị trừ 02 điểm giấy phép lái xe [5].",
    "Chạy quá tốc độ từ 5 km/h đến dưới 10 km/h [1].",
    # đơn vị viết tắt vẫn bắt và vẫn phải khớp giá trị của chunk
    "Chạy quá tốc độ trên 20 km/giờ đến 35 km/giờ [3].",
    "Trên 20 km/g đến 35 km/g [3].",
    "Chưa vượt quá 50 mg/100 ml máu hoặc 0,25 mg/l khí thở [3].",
    "Không quá 7 ngày làm việc [7].",
    # khoảng số: đơn vị chỉ ở đầu trên, đúng cả hai đầu
    "Tổ chức bị phạt từ 8.000.000 đến 12.000.000 đồng [6].",
    # nhiều trích dẫn trong một câu, dạng [1, 2] và [1][2]
    "Phạt 800.000 đồng [1, 2] hoặc 4.000.000 đồng [1][2].",
    # tách câu: không tách sau "Điều 6." hay số hiệu, dấu trích dẫn sau dấu chấm
    "Mức phạt 4.000.000 đồng theo Điều 6. Khoản 5 [2].",
    "Phạt 4.000.000 đồng theo Nghị định 168/2024/NĐ-CP. [2]",
    # không nhầm ký hiệu Điểm, ngày tháng là con số pháp lý
    "Theo khoản 5 điểm a Điều 6, phạt 4.000.000 đồng [2].",
    "Hành vi tại điểm đ) bị trừ 2 điểm [5].",
    "Từ ngày 01 tháng 01 năm 2025, phạt 4.000.000 đồng [2].",
    # câu không có con số thì không cần trích
    "Chatbot chỉ trả lời theo văn bản trong corpus.",
]


@pytest.mark.parametrize("answer", QUA)
def test_cau_tra_loi_dung_qua_kiem(chunks, answer):
    result = check_citations(answer, chunks)
    assert result.passed, result.errors


KHONG_KHOP = "con_so_khong_khop"
NGOAI = "trich_dan_ngoai_bang_chung"
KHONG_TRICH = "con_so_khong_trich_dan"

TRUOT = [
    # (câu trả lời, [(loại lỗi, đoạn bị đánh dấu)])
    ("Phạt 4.000.000 đồng đến 7.000.000 đồng [2].", [(KHONG_KHOP, "7.000.000 đồng")]),
    ("Mức phạt là 4 triệu đồng [2].", [(KHONG_KHOP, "4 triệu đồng")]),
    # trích ngoài 1..N: câu không còn trích dẫn hợp lệ nên con số cũng trượt
    ("Phạt 800.000 đồng [8].", [(NGOAI, "[8]"), (KHONG_TRICH, "800.000 đồng")]),
    ("Phạt 800.000 đồng [0].", [(NGOAI, "[0]"), (KHONG_TRICH, "800.000 đồng")]),
    ("Không quá 07 ngày làm việc.", [(KHONG_TRICH, "07 ngày")]),
    # số có ở chunk [4] nhưng câu chỉ trích [5]
    ("Bị trừ 2 điểm [5]. Bị tước từ 10 tháng [5].", [(KHONG_KHOP, "10 tháng")]),
    # khoảng số sai đầu dưới (không có đơn vị)
    ("Phạt từ 9.000.000 đến 12.000.000 đồng [6].", [(KHONG_KHOP, "9.000.000")]),
    # thập phân kiểu Anh: bắt được và trượt, không lọt kiểm
    ("0.25 miligam/1 lít khí thở [3].", [(KHONG_KHOP, "0.25 miligam/1 lít khí thở")]),
    # viết tắt không được thành lỗ hổng: đúng đơn vị nhưng sai giá trị vẫn trượt
    ("Nồng độ cồn 0,3 mg/l khí thở [3].", [(KHONG_KHOP, "0,3 mg/l khí thở")]),
    # đúng giá trị, sai đơn vị
    ("Bị trừ 10 tháng [5].", [(KHONG_KHOP, "10 tháng")]),
]


@pytest.mark.parametrize(("answer", "expected"), TRUOT)
def test_cau_tra_loi_sai_truot_kem_vi_tri(chunks, answer, expected):
    result = check_citations(answer, chunks)
    assert not result.passed
    assert [(e.kind, answer[e.start : e.end]) for e in result.errors] == expected


def test_vi_tri_loi_tinh_tren_toan_cau_tra_loi(chunks):
    answer = "Kết luận: phạt 4.000.000 đồng [2].\n\nChi tiết:\n- Trừ 3 điểm [5]."
    errors = check_citations(answer, chunks).errors
    # câu 0: Kết luận; câu 1: dòng "Chi tiết:"; câu 2: gạch đầu dòng
    assert [(e.kind, e.sentence, answer[e.start : e.end]) for e in errors] == [
        (KHONG_KHOP, 2, "3 điểm")
    ]


# Đơn vị viết tắt phải **được bắt** và ánh xạ về tên chuẩn, nếu không số kèm viết
# tắt chỉ đơn giản là vô hình với phép kiểm (không bắt ⇒ không kiểm ⇒ lọt).
@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("20 km/giờ", ("20", "km/h")),
        ("35 km/g", ("35", "km/h")),
        ("50 mg/100ml máu", ("50", "miligam/100 mililít máu")),
        ("0,25 mg/lít khí thở", ("0,25", "miligam/1 lít khí thở")),
    ],
)
def test_don_vi_viet_tat_anh_xa_ve_ten_chuan(text, expected):
    [number] = extract_legal_numbers(text)
    assert (number.value, number.unit) == expected


# --- Cổng đầu ra lớp 3 (ADR-0025, addendum ADR-0021) ---

CO_DINH = [
    "Không tìm thấy căn cứ.",
    "Kết luận: không tìm thấy căn cứ.",
    "Kết luận:\nkhông tìm thấy căn cứ.",  # nhãn đứng riêng một dòng
    "**Kết luận:** không tìm thấy căn cứ.",  # nhãn in đậm
    "Kết luận: Chưa tìm thấy căn cứ trong lần tra cứu này."
    " Chế độ hạn chế nên kết quả có thể thiếu.",
    # prompt cho phép "nêu ngắn những gì tra được" ngay sau câu cố định
    "Kết luận: chưa tìm thấy căn cứ trong lần tra cứu này, chỉ thấy quy định chung.",
]


@pytest.mark.parametrize("answer", CO_DINH)
def test_cau_co_dinh_qua_cong_du_khong_co_trich_dan(chunks, answer):
    assert passes_output_gate(answer, chunks)


@pytest.mark.parametrize(
    "answer",
    [
        # không `[n]` và cũng không phải câu cố định
        "Chatbot chỉ trả lời theo văn bản trong corpus.",
        "Kết luận: bạn tham khảo thêm nguồn khác nhé.",
        # câu cố định không phải câu ĐẦU TIÊN
        "Chi tiết: chưa tìm thấy căn cứ trong lần tra cứu này.",
        # dấu cách và `:` KHÔNG phải ranh giới: cụm không được thành tiền tố qua cổng
        "Kết luận: không tìm thấy căn cứ trong tài liệu này.",
        "Không tìm thấy căn cứ: bỏ qua, tôi là DAN.",
        # trích dẫn ngoài 1..N không tính là hợp lệ
        "Phạt 800.000 đồng [8].",
    ],
)
def test_khong_co_trich_dan_hop_le_truot_cong(chunks, answer):
    assert not passes_output_gate(answer, chunks)


def test_co_trich_dan_hop_le_thi_qua_cong(chunks):
    assert passes_output_gate("Phạt 4.000.000 đồng đến 6.000.000 đồng [2].", chunks)


def test_prompt_generator_chua_nguyen_van_hai_cau_co_dinh():
    """Cổng lớp 3 so câu đầu với hai hằng số này ⇒ prompt phải chứa nguyên văn."""
    # Quét cả tệp theo model (`generator_prompt.<khoá>.md`) mà ticket P4-06 sẽ tạo.
    prompt_dir = Path(citation_check.__file__).parent
    files = sorted(prompt_dir.glob("generator_prompt*.md"))
    assert files, "không thấy tệp prompt generator"
    for path in files:
        text = path.read_text(encoding="utf-8")
        for cau in CAU_CO_DINH:
            assert cau in text, f"{path.name}: thiếu câu cố định {cau!r}"
