# Test kiểm tự động cho bản trích bảng bằng model vision (ticket 08)
from traffic_law_chatbot.corpus.vision_extract import (
    check_numbers,
    norm_number,
)


def test_norm_number_gop_phan_cach_nghin_va_dau_thap_phan():
    assert norm_number("1.050") == "1050"
    assert norm_number("950") == "950"
    assert norm_number("3,5") == "3.5"
    assert norm_number("60") == "60"


def test_check_numbers_bat_so_khong_co_trong_nguon():
    # 1050 trong bản trích khớp "1.050" của nguồn (khác dấu phân cách nghìn);
    # 99 không có ở nguồn -> phải bị bắt.
    extracted = "| Hạng B | 1.050 | 99 |"
    source = "Tổng quãng đường 1050 km; thời gian 99 giờ"
    assert check_numbers(extracted, source) == []

    extracted_bia = "| Hạng B | 1.075 | 99 |"
    assert check_numbers(extracted_bia, source) == ["1075"]


def test_check_numbers_rong_thi_pass():
    assert check_numbers("| 60 | 50 |", "tốc độ 60 km/h và 50 km/h") == []
