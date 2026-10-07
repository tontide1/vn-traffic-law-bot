# Test kiểm tự động cho bản trích bảng bằng model vision (ticket 08 + Việc 1)
import datetime as dt
import shutil
from pathlib import Path

import pytest

from traffic_law_chatbot.corpus import vision_extract
from traffic_law_chatbot.corpus.vision_extract import (
    build_artifact,
    check_numbers,
    check_table_labels,
    extracted_table_labels,
    norm_number,
    source_table_labels,
)


# Chuỗi THẬT của 27/VBHN-BXD tr.8–12 (Bộ Xây dựng viết "Bảng số N"; "c)6 …" có
# số footnote xen giữa mục và nhãn). Trước sửa: `source_table_labels` trả [] nên
# cổng `check_table_labels` mù, và bản trích mất cả 4 nhãn vẫn `auto_check: pass`.
SOURCE_TEXT_27_DIEU7 = (
    "a) Bảng số 1: SỐ TT\n"
    "b) Bảng số 2: SỐ TT\n"
    "c)6 Bảng số 3: SỐ TT\n"
    "d) Bảng số 4: SỐ TT\n"
)


def test_source_table_labels_nhan_cach_viet_bang_so():
    assert source_table_labels(SOURCE_TEXT_27_DIEU7) == ["1", "2", "3", "4"]
    assert source_table_labels("Bảng 1\nBảng 2") == ["1", "2"]
    assert source_table_labels("   Bảng số 10:") == ["10"]


def test_source_table_labels_khong_bat_dan_chieu_trong_van_xuoi():
    """Nhãn phải ở đầu dòng hoặc ngay sau mục a)/b)… — không bắt câu dẫn chiếu."""
    assert source_table_labels("quy định tại Bảng số 1 của Thông tư này") == []
    assert source_table_labels("Kèm theo Bảng 2 và Bảng 3 nêu trên") == []
    assert source_table_labels("theo điểm a) Bảng số 1 quy định") == ["1"]


def test_check_table_labels_bat_ban_trich_thieu_bang_so_3():
    """Cổng phải cắn khi thân bản trích thiếu một nhãn "Bảng số N" của nguồn."""
    body = "Bảng số 1: SỐ TT\n| a | b |\n\nBảng số 2: SỐ TT\n| c | d |\n"
    assert check_table_labels(body, SOURCE_TEXT_27_DIEU7) == ["3", "4"]
    full = (
        "Bảng số 1: SỐ TT\n| a | b |\n\nBảng số 2: SỐ TT\n| c | d |\n\n"
        "c)6 Bảng số 3: SỐ TT\n| e | f |\n\nd) Bảng số 4: SỐ TT\n| g | h |\n"
    )
    assert check_table_labels(full, SOURCE_TEXT_27_DIEU7) == []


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


# --- Ticket 08 nợ (Việc 1): đếm nhãn "Bảng N" của phần thân bản trích ---

REPO = Path(__file__).resolve().parent.parent
EXTRACTED = REPO / "docs" / "corpus" / "extracted"

# Bản trích CŨ của 74/2026/VBHN-TT-BXD Điều 6 (commit 9136624~1): tiêu đề ghi
# "Bảng 1 + Bảng 2" nhưng phần thân chỉ có bảng của Bảng 2 → đúng ca mà
# `check_numbers` không bắt được (60/50 trùng Bảng 2).
_TITLE_74 = (
    "## Bảng 1 + Bảng 2 - tốc độ khai thác tối đa (Điều 6)"
    " (74-VBHN-TT-BXD.congbao.pdf, trang 4-5)"
)
OLD_BODY_74_DIEU6 = f"""{_TITLE_74}

Bảng 2
| Loại xe cơ giới đường bộ | Tốc độ khai thác tối đa |
|---|---|
| Xe ô tô chở người đến 28 chỗ không kể chỗ của người lái xe | 90 |
| Xe buýt; ô tô đầu kéo kéo sơ mi rơ moóc | 70 |
"""

SOURCE_TEXT_74_DIEU6 = """Bảng 1
Trong khu vực đông dân cư       60   50
Bảng 2
Ngoài khu vực đông dân cư       90   80
"""


def test_check_table_labels_bat_ban_trich_thieu_ca_mot_bang():
    """Bản cũ thiếu hẳn Bảng 1 nhưng vẫn có "Bảng 1" trong tiêu đề → phép kiểm
    chỉ đếm nhãn ở phần thân nên phải báo thiếu đúng "1"."""
    assert extracted_table_labels(OLD_BODY_74_DIEU6) == ["2"]
    assert check_table_labels(OLD_BODY_74_DIEU6, SOURCE_TEXT_74_DIEU6) == ["1"]


def test_check_table_labels_bo_qua_nhan_trong_tieu_de_va_front_matter():
    """Nhãn nằm ở front-matter/tiêu đề `##` không tính là có bảng."""
    body = (
        "---\ntitle: Bảng 1 + Bảng 2 - tốc độ\n---\n\n"
        "## Bảng 1 + Bảng 2 (trang 4-5)\n\nKhông có bảng nào ở thân.\n"
    )
    assert extracted_table_labels(body) == []
    assert check_table_labels(body, SOURCE_TEXT_74_DIEU6) == ["1", "2"]


def test_check_table_labels_ban_moi_cua_74_dieu6_du_hai_bang():
    artifact = (EXTRACTED / "74-VBHN-TT-BXD.congbao.dieu6-p4-5.md").read_text(
        encoding="utf-8"
    )
    assert extracted_table_labels(artifact) == ["1", "2"]
    assert check_table_labels(artifact, SOURCE_TEXT_74_DIEU6) == []


def test_build_artifact_missing_label_forces_needs_review():
    """Thiếu nhãn bảng ⇒ `needs-review` (không index), kể cả khi số khớp hết."""
    kwargs = {
        "doc_id": "74/2026/VBHN-TT-BXD",
        "title": "Bảng 1 + Bảng 2 - tốc độ khai thác tối đa (Điều 6)",
        "source": REPO / "docs/corpus/sources/74-VBHN-TT-BXD.congbao.pdf",
        "pages": (4, 5),
        "body": OLD_BODY_74_DIEU6,
        "missing": [],
        "when": dt.date(2026, 10, 7),
    }
    assert "auto_check: pass" in build_artifact(**kwargs)
    review = build_artifact(**kwargs, missing_labels=["1"])
    assert "auto_check: needs-review" in review
    assert "Nhãn Bảng có ở nguồn nhưng thiếu trong phần thân bản trích: ['1']" in review


@pytest.mark.skipif(shutil.which("pdftotext") is None, reason="thiếu pdftotext")
def test_every_extracted_artifact_covers_the_source_table_labels():
    """Cổng trên corpus: mọi artifact `annex_extracted` phải có đủ nhãn "Bảng N" có
    ở text layer của chính các trang nguồn (đối chiếu lại bằng pdftotext)."""
    checked = 0
    with_labels = 0
    for path in sorted(EXTRACTED.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        if not text.startswith("---\nkind: annex_extracted"):
            continue  # README nhắc tên kind trong văn xuôi, không phải artifact
        front = text.split("---", 2)[1]
        fields = dict(
            line.split(": ", 1)
            for line in front.strip().splitlines()
            if ": " in line
        )
        pdf = REPO / fields["source"]
        first, _, last = fields["source_pages"].partition("-")
        pages = (int(first), int(last or first))
        source_text = vision_extract._pages_text(pdf, *pages)
        labels = vision_extract.source_table_labels(source_text)
        assert check_table_labels(text, source_text) == [], (path.name, labels)
        checked += 1
        with_labels += 1 if labels else 0
    assert checked >= 6
    assert with_labels >= 2  # 74 Điều 6 (Bảng 1, 2) và Điều 11 (Bảng 3, 4)
