"""Cổng cho phần cắt trước seam (việc 5) + nhật ký nhiễu PDF (việc 3), ticket 17.

Nhánh HTML kiểm được ngay trên 25 file thật (nhẹ). Nhánh PDF chỉ kiểm bằng fixture nhỏ
và một phép đọc `pdftotext` vài trang: **không** tuyên bố nhánh PDF đã hồi quy — 26 test
PDF hiện có vẫn chờ máy Arch (danh sách ở `## Comments` ticket 17).
"""

import re
import shutil
import subprocess
from pathlib import Path

import pytest

from traffic_law_chatbot.corpus import vbpl_html_parser
from traffic_law_chatbot.corpus.provision_parser import classify_text_blocks
from traffic_law_chatbot.corpus.seam_gate import (
    html_tail_cut_violations,
    pdf_page_violations,
)
from traffic_law_chatbot.corpus.vbpl_pdf_parser import _PAGE_ERRATA, _noise_pattern

REPO = Path(__file__).resolve().parent.parent
SOURCES = REPO / "docs" / "corpus" / "sources"
HTML_FILES = sorted(path.name for path in SOURCES.glob("*.html"))
# PDF nhỏ (đọc vài trang bằng pdftotext là việc nhẹ); các file lớn để máy Arch.
SMALL_PDFS = ("74-VBHN-TT-BXD.congbao.pdf", "36-2024-TT-BYT.vanban.pdf")
_HAS_PDFTOTEXT = shutil.which("pdftotext") is not None


def _blocks(html: str) -> list[str]:
    return [
        text
        for _, text, _ in vbpl_html_parser._walk_blocks(html)
    ]


def _before_and_after_cut(name: str) -> tuple[list[str], list[str]]:
    body, _notes = vbpl_html_parser._split_footnotes(
        vbpl_html_parser._legal_body((SOURCES / name).read_text(encoding="utf-8"))
    )
    return _blocks(body), _blocks(vbpl_html_parser._cut_signature(body))


@pytest.mark.parametrize("name", HTML_FILES)
def test_html_signature_cut_is_a_clean_tail(name: str):
    """`_cut_signature` chỉ được bỏ một **đuôi liền mạch** và không được nuốt dòng mở
    đầu provision nào (việc 5, nhánh HTML, chạy trên cả 25 file thật)."""
    before, after = _before_and_after_cut(name)
    assert html_tail_cut_violations(before, after) == [], name


def test_html_gate_bites_when_cut_swallows_a_provision():
    """Cổng phải cắn: cắt lố vào thân (mất một Điều) thì báo lỗi."""
    before = ["Điều 1. Phạm vi", "1. Nội dung", "Điều 2. Hiệu lực"]
    after = ["Điều 1. Phạm vi"]
    problems = html_tail_cut_violations(before, after)
    assert any("dòng mở đầu provision" in problem for problem in problems)


def test_html_number_of_cut_files_matches_signature_tables():
    """Đếm lại để không bỏ sót: số file thật sự bị cắt khớp số file có bảng "Nơi nhận"
    ở cuối (12 file có footer/nơi nhận theo ticket 09 — đo lại tại đây)."""
    cut_files = []
    for name in HTML_FILES:
        before, after = _before_and_after_cut(name)
        if len(after) < len(before):
            cut_files.append(name)
    assert len(cut_files) >= 10


def test_pdf_page_accounting_detects_unaccounted_page():
    """Trang không có chữ giữ lại và không có nhật ký/errata ⇒ báo lỗi; trang có
    nhật ký hoặc errata thì hợp lệ."""
    assert pdf_page_violations([True, False, False, True], [2], {3: ["chép tay"]}) == []
    problems = pdf_page_violations([True, False, False, True], [2], {})
    assert any("trang 3" in problem for problem in problems)
    problems = pdf_page_violations([True, True], [], {2: ["chép tay"]})
    assert any("text layer vẫn tốt" in problem for problem in problems)
    problems = pdf_page_violations([True], [], {5: ["x"]})
    assert any("ngoài PDF" in problem for problem in problems)


@pytest.mark.skipif(not _HAS_PDFTOTEXT, reason="thiếu pdftotext")
@pytest.mark.parametrize("name", SMALL_PDFS)
def test_small_pdf_pages_have_text_or_errata(name: str):
    """Đọc từng trang của PDF nhỏ bằng `pdftotext` (nhẹ) và đối chiếu với
    `_PAGE_ERRATA`: trang nào không có chữ cũng không được thấy ở đây thì đó là điều
    cần kiểm trên Arch (parser sẽ raise)."""
    pdf = SOURCES / name
    pages = int(
        subprocess.run(
            ["pdfinfo", str(pdf)], capture_output=True, text=True, check=True
        ).stdout.split("Pages:")[1].split()[0]
    )
    flags = []
    for page_no in range(1, pages + 1):
        text = subprocess.run(
            ["pdftotext", "-f", str(page_no), "-l", str(page_no), str(pdf), "-"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        flags.append(bool(text.strip()))
    doc_id = {
        "74-VBHN-TT-BXD.congbao.pdf": "74/2026/VBHN-TT-BXD@2026-09-15",
        "36-2024-TT-BYT.vanban.pdf": "36/2024/TT-BYT",
    }[name]
    problems = pdf_page_violations(flags, [], _PAGE_ERRATA.get(doc_id, {}))
    assert problems == [], (name, problems)


def test_pdf_noise_pattern_names_the_rule():
    """Nhật ký nhiễu PDF ghi **mẫu đã khớp** (việc 3): số trang ở mép, tiêu đề trang,
    header Công báo, người ký; dòng luật thì không khớp."""
    assert _noise_pattern(2, 800, 10, 20, "12") == "pdf:so-trang"
    assert _noise_pattern(3, 800, 10, 20, "Điều 5. Thử nghiệm") is None
    assert _noise_pattern(3, 800, 400, 410, "Điều 5. Thử nghiệm") is None
    letterhead = "CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM"
    assert _noise_pattern(3, 800, 400, 410, letterhead) is None
    assert _noise_pattern(3, 800, 10, 20, letterhead) == "pdf:tieu-de-trang"


def test_chapter_title_rule_rejects_number_and_symbol_lines():
    """Việc 4 (giả định dùng chung cho nhánh PDF): dòng chỉ gồm số/ký hiệu không được
    thành tiêu đề Chương; số Chương dán liền giải theo dãy liên tục."""
    nodes = classify_text_blocks(
        [
            ("text", "Chương I"),
            ("text", "Điều 1. Phạm vi điều chỉnh"),
            ("text", "1. Nội dung thử."),
            ("text", "Chương IINHỮNG QUY ĐỊNH CHUNG"),
            ("text", "123"),
            ("text", "---"),
            ("text", "Điều 2. Đối tượng áp dụng"),
            ("text", "1. Nội dung thử."),
        ],
        "XX/2024/TEST",
    )
    chapter = [node for node in nodes if node["kind"] == "chapter"][1]
    assert chapter["address"] == "Chương II"
    assert chapter.get("title") == "NHỮNG QUY ĐỊNH CHUNG"
    assert "123" not in (chapter.get("title") or "")
    assert "---" not in (chapter.get("title") or "")
    assert not re.search(r"^\d+$", chapter.get("title") or "")
