# Test parser PDF VBHN — cổng qua thứ hai của P1: Luật 36/2024 (55/VBHN-VPQH)
import functools
from pathlib import Path

import pytest

from traffic_law_chatbot.corpus import vbpl_pdf_parser
from traffic_law_chatbot.corpus.vbpl_pdf_parser import parse_vbhn_pdf

PDF_55 = (
    Path(__file__).resolve().parent.parent
    / "docs"
    / "corpus"
    / "sources"
    / "55-VBHN-VPQH.pdf"
)
DOC = "55/VBHN-VPQH@2026-03-23"


@functools.lru_cache(maxsize=1)
def parse_55() -> tuple[dict, ...]:
    return tuple(parse_vbhn_pdf(PDF_55, DOC, expected_pages=74))


def node(pid: str) -> dict:
    return next(p for p in parse_55() if p.get("id") == f"{DOC}:{pid}")


def test_ids_unique_and_articles_1_to_89():
    ids = [p["id"] for p in parse_55() if "id" in p]
    assert len(ids) == len(set(ids))
    arts = [int(p["address"].split()[1]) for p in parse_55() if p["kind"] == "article"]
    assert arts == list(range(1, 90))


def test_nine_chapters():
    """Dòng xuống hàng "chương trình …" không được thành Chương."""
    chapters = [p["text"] for p in parse_55() if p["kind"] == "chapter"]
    assert chapters == [f"Chương {n}" for n in "I II III IV V VI VII VIII IX".split()]


def test_wrapped_lines_merged_into_clause():
    """Mỗi khoản là trọn đoạn, không chỉ dòng đầu trên trang PDF."""
    assert node("Điều10.Khoản1")["text"].endswith(
        "chấp hành báo hiệu đường bộ và các quy tắc giao thông đường bộ khác."
    )


def test_second_paragraph_belongs_to_open_clause():
    para = next(
        p for p in parse_55() if p["text"].startswith("Trên đường có từ hai làn đường")
    )
    assert para["kind"] == "content"
    assert para["parent"] == f"{DOC}:Điều14.Khoản1"


def test_footnotes_kept_and_linked_by_marker():
    notes = [p for p in parse_55() if p["kind"] == "footnote"]
    assert [int(p["text"].split()[0]) for p in notes] == list(range(1, 48))
    third = notes[2]
    assert third["text"].startswith("3 Điểm này được sửa đổi, bổ sung")
    assert third["parent"] == f"{DOC}:Điều7.Khoản1.Điểmc"
    body = [p["text"] for p in parse_55() if p["kind"] != "footnote"]
    assert not any("được bỏ theo quy định tại điểm a khoản 22" in t for t in body)
    assert not any("bộ1." in t for t in body)  # số chỉ footnote bị bỏ khỏi thân


def test_exponent_digits_kept_in_body():
    """Chữ số mũ nhỏ ("cm3") không phải số chỉ footnote, phải giữ trong text."""
    assert any("125 cm3" in p["text"] for p in parse_55() if p["kind"] == "item")


def test_garbled_last_page_replaced_by_page_errata():
    """Trang 74 là ảnh scan OCR không dấu; text lấy từ _PAGE_ERRATA."""
    assert "Nghị quyết số 73/2022/QH15" in node("Điều89.Khoản7")["text"]
    assert not any("Lu~t" in p["text"] for p in parse_55())


def test_garbled_page_without_errata_raises(monkeypatch):
    monkeypatch.setitem(vbpl_pdf_parser._PAGE_ERRATA, DOC, {})
    with pytest.raises(ValueError, match=r"\[74\]"):
        parse_vbhn_pdf(PDF_55, DOC)
