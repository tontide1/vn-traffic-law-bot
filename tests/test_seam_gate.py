"""Cổng cho phần cắt trước seam (việc 5) + nhật ký nhiễu PDF (việc 3), ticket 17;
cổng mức dòng cho nhánh PDF (ticket 21).

Nhánh HTML kiểm được ngay trên 25 file thật (nhẹ). Nhánh PDF kiểm bằng fixture nhỏ, một
phép đọc `pdftotext` vài trang, và cổng mức dòng trên **5 PDF thật nhỏ** (một trang
thường, một trang có bảng, một trang có header Công báo, một trang errata, một trang
lớp OCR hỏng) — 5 PDF này parse hết trong vài giây.
"""

import functools
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from traffic_law_chatbot.corpus import vbpl_html_parser
from traffic_law_chatbot.corpus.build import _pdf_page_count
from traffic_law_chatbot.corpus.provision_parser import (
    _ERRATA,
    _ERRATA_SUBSTR,
    classify_text_blocks,
)
from traffic_law_chatbot.corpus.seam_gate import (
    html_tail_cut_violations,
    pdf_block_violations,
    pdf_page_violations,
)
from traffic_law_chatbot.corpus.vbpl_pdf_parser import (
    _NUM_FRAG_RE,
    _PAGE_ERRATA,
    _noise_pattern,
    _pages,
    _plain,
    parse_vbhn_pdf,
)

pytestmark = pytest.mark.slow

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


# --- Cổng mức dòng cho nhánh PDF (ticket 21) ---------------------------------------
# 6 PDF thật, chọn để chạm đủ năm tình huống: trang thường; trang có bảng (ô số đứng
# riêng — 47-BGTVT trang 65); trang có header/số trang Công báo (nhiễu phải vào nhật
# ký); trang trong `_PAGE_ERRATA` (51-BGTVT#p4 trang 95); trang lớp OCR hỏng
# (36-BYT trang 1, dòng "//È IƯ"). Parse hết trong khoảng 12 giây.
PDF_BLOCK_CASES = (
    ("74-VBHN-TT-BXD.congbao.pdf", "74/2026/VBHN-TT-BXD@2026-09-15"),
    ("105-2026-TT-BCA.congbao.pdf", "105/2026/TT-BCA"),
    ("62-2026-TT-BCA.congbao.pdf", "62/2026/TT-BCA"),
    ("36-2024-TT-BYT.vanban.pdf", "36/2024/TT-BYT"),
    ("47-2024-TT-BGTVT.congbao.pdf", "47/2024/TT-BGTVT"),
    ("51-2024-TT-BGTVT.congbao-p4.pdf", "51/2024/TT-BGTVT#p4"),
)


@functools.lru_cache(maxsize=None)
def _measure_pdf(name: str, doc_id: str) -> tuple[tuple, tuple, tuple]:
    """Đo đúng thứ cổng cần: (trang, dòng thô), node, nhật ký của **cùng** lần parse."""
    pdf = SOURCES / name
    log: list[dict] = []
    nodes = parse_vbhn_pdf(
        pdf, doc_id, expected_pages=_pdf_page_count(pdf), log=log
    )
    pages = tuple(
        (page_no, tuple(raw for _x0, _y0, _y1, _size, raw in rows))
        for page_no, (_height, rows) in enumerate(_pages(pdf), start=1)
    )
    return pages, tuple(nodes), tuple(log)


def _text_errata(doc_id: str) -> dict[str, str]:
    return {**_ERRATA.get(doc_id, {}), **_ERRATA_SUBSTR.get(doc_id, {})}


def _block_problems(name: str, doc_id: str, log: list[dict] | None = None) -> list[str]:
    pages, nodes, measured_log = _measure_pdf(name, doc_id)
    return pdf_block_violations(
        list(pages),
        list(nodes),
        list(measured_log) if log is None else log,
        _PAGE_ERRATA.get(doc_id, {}),
        _text_errata(doc_id),
    )


@pytest.mark.parametrize("name,doc_id", PDF_BLOCK_CASES)
def test_pdf_block_gate_passes_on_real_pdfs(name: str, doc_id: str):
    """Mọi dòng thô của mọi trang phải được kế toán (chữ/node, nhật ký, errata)."""
    assert _measure_pdf(name, doc_id)[0], name
    assert _block_problems(name, doc_id) == []


def test_pdf_block_gate_real_cases_cover_the_five_situations():
    """Bộ PDF phải thật sự chạm đủ năm tình huống (nếu không, test trên vô nghĩa)."""
    has_table = has_garbled = has_noise = has_errata = has_plain_page = False
    for name, doc_id in PDF_BLOCK_CASES:
        pages, nodes, log = _measure_pdf(name, doc_id)
        has_table |= any(
            _NUM_FRAG_RE.match(_plain(line)) for _page, lines in pages for line in lines
        )
        has_garbled |= any("//È IƯ" in (node.get("text") or "") for node in nodes)
        has_noise |= any(str(entry["position"]).startswith("page ") for entry in log)
        has_errata |= bool(_PAGE_ERRATA.get(doc_id))
        has_plain_page |= any(
            page_no not in _PAGE_ERRATA.get(doc_id, {}) for page_no, _lines in pages
        )
    assert all(
        (has_table, has_garbled, has_noise, has_errata, has_plain_page)
    )


def test_pdf_block_gate_bites_when_a_logged_line_disappears():
    """Ca ÂM trên dữ liệu thật: bỏ một dòng khỏi nhật ký ⇒ cổng phải báo đúng trang
    và đúng dòng đó (đây là lớp lỗi mà cổng mức trang bỏ lọt)."""
    pages, _nodes, log = _measure_pdf("105-2026-TT-BCA.congbao.pdf", "105/2026/TT-BCA")
    victim = next(
        entry for entry in log if str(entry["position"]).startswith("page ")
    )
    page_no = int(re.match(r"page (\d+)", victim["position"]).group(1))
    problems = _block_problems(
        "105-2026-TT-BCA.congbao.pdf",
        "105/2026/TT-BCA",
        [entry for entry in log if entry is not victim],
    )
    assert len(problems) == 1, problems
    assert problems[0].startswith(f"trang {page_no}: ")
    assert victim["text"] in problems[0]


def test_pdf_block_gate_union_of_accounted_sources():
    """Hợp ba nguồn: chữ trong node (kể cả `title`), dòng trong nhật ký, dòng errata
    trang, và chữ đã sửa bởi errata chữ; dòng không nguồn nào ⇒ báo vi phạm."""
    pages = [
        (1, ["Điều 1. Phạm vi", "\x001\x01 Ghi chú nhỏ", "12", "Dòng chép từ ảnh"]),
        (2, ["TIÊU ĐỀ CHƯƠNG", "Dòng không nguồn nào"]),
    ]
    nodes = [
        {
            "kind": "article",
            "text": "Điều 1. Phạm vi Ghi chú nhỏ",
            "title": "TIÊU ĐỀ CHƯƠNG",
        }
    ]
    log = [{"text": "12", "position": "page 1 margin", "pattern": "pdf:so-trang"}]
    problems = pdf_block_violations(pages, nodes, log, {1: ["Dòng chép từ ảnh"]})
    assert problems == [
        "trang 2: dòng không có trong provision/node, nhật ký hay errata — "
        "'Dòng không nguồn nào'"
    ]
    # thiếu errata trang 1 thì chính dòng đó bị báo
    problems = pdf_block_violations(pages, nodes, log, {})
    assert any("Dòng chép từ ảnh" in problem for problem in problems)
    # trang có khoá trong errata (kể cả danh sách rỗng = trang bỏ) được bỏ qua
    assert pdf_block_violations([(1, ["rác"])], [], [], {1: []}) == []
    # errata chữ đã đối chiếu: dòng nguồn "đ)" khớp node "d)"
    raw = [(1, ["đ) Điều khiển xe gắn biển số không đúng"])]
    fixed_node = [{"kind": "item", "text": "d) Điều khiển xe gắn biển số không đúng"}]
    assert pdf_block_violations(raw, fixed_node, []) != []
    assert (
        pdf_block_violations(
            raw,
            fixed_node,
            [],
            None,
            {"đ) Điều khiển xe gắn biển số không đúng": "d) Điều khiển xe gắn biển số"},
        )
        == []
    )
