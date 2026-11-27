# Test công cụ đối chiếu hai nguồn (ticket 13) — fixture nhỏ, không cần PDF lớn.
import dataclasses

import pytest

from traffic_law_chatbot.corpus import crosscheck, registry

pytestmark = pytest.mark.slow


def node(pid: str, text: str, kind: str = "clause") -> dict:
    return {"id": pid, "kind": kind, "text": text}


def test_normalize_collapses_whitespace_and_punctuation():
    assert crosscheck.normalize("  a \n b  ,  c ”d” ") == 'a b, c "d"'


def test_numeric_tokens_repairs_split_thousands_only():
    """Lớp OCR cắt "4.000. 000"; nhưng "1. 2" là hai số, không dính."""
    assert crosscheck.numeric_tokens("4.000. 000 đồng") == ["4.000.000"]
    assert crosscheck.numeric_tokens("1. 2 câu") == ["1", "2"]


def test_join_units_keeps_table_cells_separate():
    """Bảng nhiều cột: mỗi ô một dòng, không dính "0,25" với "0,110"."""
    tokens = crosscheck.numeric_tokens(
        crosscheck.join_units(["0,25", "0,110", "0,25"])
    )
    assert tokens == ["0,25", "0,110", "0,25"]


def test_compare_provisions_classifies_every_difference():
    html = [
        node("X:Điều1", "Điều 1. Phạm vi", "article"),
        node("X:Điều2", "Điều 2. A", "article"),
        node("X:Điều7", "Điều 7. Chỉ có ở HTML", "article"),
        node(None, "1. Chỉ có ở HTML, không ID", "content"),
    ]
    pdf = [
        node("X#p1:Điều1", "Điều 1. Phạm vi", "article"),
        node("X#p1:Điều2", "Điều 2. B", "article"),
        node("X#p1:Điều3", "Điều 3. Chỉ có ở PDF", "article"),
        node("X#p1:Điều9.Khoản1", "1. Chỉ có ở HTML, không ID", "clause"),
    ]
    diff = crosscheck.compare_provisions(html, pdf)
    assert [pid for pid, _ in diff.only_html] == ["X:Điều7"]
    # ID đối chiếu đã bỏ hậu tố part `#p1`; part được ghi riêng ở only_pdf_union
    assert [pid for pid, _ in diff.only_pdf] == ["X:Điều3"]
    # chữ ở nguồn kia dưới dạng node không ID → khác phân loại, không phải thiếu chữ
    assert diff.reclassified == [("X:Điều9.Khoản1", "html:content")]
    assert diff.text_differs[0][0] == "X:Điều2"
    assert diff.number_differs == []


def test_compare_provisions_reports_number_difference():
    html = [node("X:Điều1.Khoản1", "1. Phạt 800.000 đồng")]
    pdf = [node("X#p1:Điều1.Khoản1", "1. Phạt 8.000.000 đồng")]
    diff = crosscheck.compare_provisions(html, pdf)
    assert diff.number_differs == [
        ("X:Điều1.Khoản1", ["800.000"], ["8.000.000"])
    ]


def test_compare_parts_picks_body_part_and_unions_annex_ids():
    """12/2025/TT-BCA: p1 thân văn bản, p2 phụ lục biểu mẫu trùng số Điều."""
    html = [node("X:Điều1", "Điều 1. Thân"), node("X:Điều40", "Điều 40. Thân")]
    parts = [
        crosscheck.PartNodes("X#p1", [node("X#p1:Điều1", "Điều 1. Thân")]),
        crosscheck.PartNodes(
            "X#p2",
            [
                node("X#p2:Điều1", "Điều 1. Biểu mẫu"),
                node("X#p2:Điều2.Khoản9", "9. Mẫu"),
            ],
        ),
    ]
    comparison = crosscheck.compare_parts(html, parts)
    # part thân = p1 (khớp trọn HTML), p2 là phụ lục
    assert comparison.primary == "X#p1"
    assert comparison.text_differs == []
    # ID biểu mẫu trùng số Điều với thân (Điều 1) không tính là "thiếu chữ",
    # ID không có ở HTML mới vào only_pdf_union kèm part
    assert comparison.only_pdf_union == [("X:Điều2.Khoản9", "9. Mẫu", "X#p2")]
    assert [pid for pid, _ in comparison.only_html_union] == ["X:Điều40"]


def test_compare_parts_records_part_errors():
    html = [node("X:Điều1", "Điều 1")]
    parts = [crosscheck.PartNodes("X#p1", [], "bị lỗi parse")]
    comparison = crosscheck.compare_parts(html, parts)
    assert comparison.primary is None
    assert comparison.parts == [("X#p1", None, "bị lỗi parse")]
    assert comparison.text_differs == []


def test_compare_coarse_reports_missing_article_and_spaced_digits():
    """NĐ 168 OCR: tiêu đề Điều 45 bị tách ký tự "đ iề u 4 5"."""
    html = ["Điều 1. Phạm vi", "Điều 45. Nguyên tắc"]
    pdf = [(1, "Điều 1. Phạm vi"), (2, "đ iề u 4 5. Nguyên t ắ c")]
    diff = crosscheck.compare_coarse(html, pdf)
    assert diff.articles_only_html == ["45"]
    # chữ số của tiêu đề tách rời thành hai token "4" và "5" ở nguồn PDF
    assert diff.numbers_only_pdf == [("4", 1), ("5", 1)]
    assert diff.spaced_digits == {"45": "4 5"}
    # ngữ cảnh phía HTML; dạng tách ký tự của PDF nằm ở spaced_digits
    assert diff.contexts["45"] == ["Điều 45. Nguyên tắc"]


def test_compare_coarse_pdf_without_text_layer():
    diff = crosscheck.compare_coarse(["Điều 1. X"], [])
    assert diff.empty_side == "pdf"


def test_discover_pairs_dedupes_and_keeps_part_order(tmp_path):
    html = tmp_path / "99-2026-ND-CP.vbpl.html"
    html.write_text("<p>x</p>", encoding="utf-8")
    (tmp_path / "99-2026-ND-CP.congbao-p1.pdf").write_bytes(b"phan 1")
    (tmp_path / "99-2026-ND-CP.congbao-p2.pdf").write_bytes(b"phan 2")
    (tmp_path / "99-2026-ND-CP.signed.pdf").write_bytes(b"phan 1")  # trùng p1
    document = registry.Document(
        doc_id="99/2026/NĐ-CP",
        label="Nghị định 99/2026/NĐ-CP",
        number="99/2026/NĐ-CP",
        source=html,
        parser="vbpl_html",
    )
    pairs = crosscheck.discover_pairs((document,), tmp_path)
    assert len(pairs) == 1
    assert [path.name for path in pairs[0].pdfs] == [
        "99-2026-ND-CP.congbao-p1.pdf",
        "99-2026-ND-CP.congbao-p2.pdf",
    ]


def test_discover_pairs_finds_the_crosscheck_documents():
    """Hợp đồng của ticket 13: đủ 11 văn bản hai nguồn (thêm 72/2025 có cả hai)."""
    wanted = {
        "168/2024/NĐ-CP",
        "336/2025/NĐ-CP",
        "184/2025/NĐ-CP",
        "236/2026/NĐ-CP",
        "238/2026/NĐ-CP",
        "94/2026/NĐ-CP",
        "105/2026/TT-BCA",
        "12/2025/TT-BCA",
        "13/2025/TT-BCA",
        "65/2024/TT-BCA",
        "72/2024/TT-BCA",
    }
    found = {pair.doc_id for pair in crosscheck.discover_pairs()}
    assert wanted <= found
    # bản Công báo và bản ký số trùng nội dung chỉ giữ một
    assert len(found) == len({pair.doc_id for pair in crosscheck.discover_pairs()})


def test_slug_matches_source_file_names():
    assert crosscheck.slug("168/2024/NĐ-CP") == "168-2024-ND-CP"
    sources = registry.sources_dir()
    assert (sources / (crosscheck.slug("168/2024/NĐ-CP") + ".vbpl.html")).is_file()


def test_source_pair_is_frozen_and_paths_resolve():
    pair = next(
        pair for pair in crosscheck.discover_pairs() if pair.doc_id == "65/2024/TT-BCA"
    )
    assert pair.html.is_file() and all(path.is_file() for path in pair.pdfs)
    assert dataclasses.is_dataclass(pair)
