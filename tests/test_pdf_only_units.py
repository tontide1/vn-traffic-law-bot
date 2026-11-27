# Ticket 07: parser PDF trên các đơn vị chỉ có PDF.
# (1) errata trang (_PAGE_ERRATA): trang trắng/bỏ có chủ đích + 49-p66 gõ lại;
# (2) 36-2024-TT-BYT parse đủ Điều 1..10; (3) 47-2024-TT-BGTVT tách Chương/Điều.
# Ranh giới Phụ lục/annex là ticket 05 (provision_parser), không assert ở đây.
import functools
import re
from pathlib import Path

import pytest

from traffic_law_chatbot.corpus import vbpl_pdf_parser as P
from traffic_law_chatbot.corpus.vbpl_pdf_parser import parse_vbhn_pdf

pytestmark = pytest.mark.slow

SRC = Path(__file__).resolve().parent.parent / "docs" / "corpus" / "sources"
DOC49 = "49/VBHN-VPQH@2026-03-17"
DOC47 = "47/2024/TT-BGTVT"
DOC36 = "36/2024/TT-BYT"
DOC51P1 = "51/2024/TT-BGTVT#p1"
DOC65 = "65/2026/VBHN-BXD@2026-08-27"
DOC58P1 = "58/VBHN-BXD@2026-07-02#p1"
DOC58P2 = "58/VBHN-BXD@2026-07-02#p2"
DOC27 = "27/VBHN-BXD@2026-06-12"
DOC29CB = "29/VBHN-BXD@2026-06-12#cb"
DOC29SIGNED = "29/VBHN-BXD@2026-06-12#signed"

_CB_LEFTOVER_RE = re.compile(r"CÔNG BÁO|Thời gian ký|Người ký|Cơ quan:|Email:")


@functools.lru_cache(maxsize=None)
def _parse(fname: str, doc_id: str) -> tuple:
    return tuple(parse_vbhn_pdf(SRC / fname, doc_id))


def _articles(provs) -> list:
    arts = [p for p in provs if p["kind"] == "article"]
    return [int(re.match(r"\d+", p["address"].split()[1]).group()) for p in arts]


def test_page_errata_keys():
    assert P._PAGE_ERRATA["47/2024/TT-BGTVT"] == {95: []}
    for part in ("p1", "p2", "p3", "p4"):
        assert P._PAGE_ERRATA[f"51/2024/TT-BGTVT#{part}"] == {95: []}
    assert P._PAGE_ERRATA["65/2026/VBHN-BXD@2026-08-27"] == {109: []}
    assert P._PAGE_ERRATA["58/VBHN-BXD@2026-07-02#p2"] == {
        27: [],
        28: [],
        30: [],
        31: [],
    }
    assert 66 in P._PAGE_ERRATA[DOC49]


def test_49_articles_1_to_86_with_errata_page_66():
    provs = _parse("49-VBHN-VPQH.pdf", DOC49)
    assert _articles(provs) == list(range(1, 87))
    by_id = {p["id"]: p for p in provs if "id" in p}
    khoan1 = by_id[f"{DOC49}:Điều86.Khoản1"]["text"]
    assert khoan1.startswith("1. Đối với dự án đường cao tốc")
    assert khoan1.endswith("được cấp có thẩm quyền phê duyệt.")
    khoan2 = by_id[f"{DOC49}:Điều86.Khoản2"]["text"]
    assert "lộ trình đầu tư xây dựng" in khoan2
    assert khoan2.endswith("thực hiện theo quy định của Chính phủ.")
    assert not any("Di~u" in p["text"] or "Lu~t" in p["text"] for p in provs)


def test_49_signature_kept_and_page_count():
    provs = _parse("49-VBHN-VPQH.pdf", DOC49)
    texts = [p["text"] for p in provs]
    assert any("XÁC THỰC VĂN BẢN HỢP NHẤT" in t for t in texts)
    assert any("Lê Quang Mạnh" in t for t in texts)
    parse_vbhn_pdf(SRC / "49-VBHN-VPQH.pdf", DOC49, expected_pages=66)


def test_49_without_errata_raises_66(monkeypatch):
    monkeypatch.delitem(P._PAGE_ERRATA, DOC49)
    with pytest.raises(ValueError, match=r"\[66\]"):
        parse_vbhn_pdf(SRC / "49-VBHN-VPQH.pdf", DOC49)


def test_47_articles_1_to_35():
    provs = _parse("47-2024-TT-BGTVT.congbao.pdf", DOC47)
    assert _articles(provs) == list(range(1, 36))
    chapters = [p["text"] for p in provs if p["kind"] == "chapter"]
    assert [c.split()[1] for c in chapters] == ["I", "II", "III", "IV", "V", "VI"]
    sections = [p["text"] for p in provs if p["kind"] == "section"]
    assert len(sections) == 6
    by_id = {p["id"]: p for p in provs if "id" in p}
    assert by_id[f"{DOC47}:Điều1"]["text"].startswith("Điều 1. Phạm vi điều chỉnh")
    khoan = by_id[f"{DOC47}:Điều2.Khoản1"]["text"]
    assert khoan.startswith("1. Thông tư này áp dụng")
    assert "hoạt động:" in khoan
    diem_a = by_id[f"{DOC47}:Điều2.Khoản1.Điểma"]["text"]
    assert "miễn kiểm định lần đầu" in diem_a
    parse_vbhn_pdf(SRC / "47-2024-TT-BGTVT.congbao.pdf", DOC47, expected_pages=95)


def test_47_without_errata_raises_95(monkeypatch):
    monkeypatch.delitem(P._PAGE_ERRATA, DOC47)
    with pytest.raises(ValueError, match=r"\[95\]"):
        parse_vbhn_pdf(SRC / "47-2024-TT-BGTVT.congbao.pdf", DOC47)


def test_reading_order_not_pdfminer_container_order():
    """pdfminer trả text container không theo thứ tự đọc.

    Dòng tiêu đề Chương/Mục nằm dưới dòng "Chương …"/"Mục …" trên trang nhưng
    container của nó đứng **trước** trong luồng nội dung (47/2024 trang 24:
    "Chương IV" y1=617 sau hai dòng tiêu đề y1=593/575) ⇒ đọc theo luồng thì
    tiêu đề bị gộp vào đoạn trước và mất. Cùng lỗi gốc làm xáo chữ đoạn hai cột
    của 36/2024 (Điều 10 Khoản 2 Điểm b).
    """
    provs47 = _parse("47-2024-TT-BGTVT.congbao.pdf", DOC47)
    by_kind = {(p["kind"], p.get("address")): p for p in provs47}
    assert by_kind[("chapter", "Chương IV")]["title"] == (
        "TRÌNH TỰ, THỦ TỤC KIỂM ĐỊNH KHÍ THẢI XE MÔ TÔ, XE GẮN MÁY"
    )
    assert by_kind[("section", "Mục 1")]["title"] == (
        "TRÌNH TỰ, THỦ TỤC MIỄN KIỂM ĐỊNH LẦN ĐẦU"
    )
    provs36 = _parse("36-2024-TT-BYT.vanban.pdf", DOC36)
    by_id = {p["id"]: p for p in provs36 if "id" in p}
    assert by_id[f"{DOC36}:Điều10.Khoản2.Điểmb"]["text"] == (
        "b) Tổng hợp số liệu khám sức khỏe với người hành nghề lái xe ô tô thuộc "
        "thẩm quyền quản lý và gửi về Bộ Y tế (Cục Quản lý Khám, chữa bệnh) theo "
        "định kỳ hằng năm."
    )


def test_36_articles_1_to_10():
    provs = _parse("36-2024-TT-BYT.vanban.pdf", DOC36)
    assert _articles(provs) == list(range(1, 11))
    by_id = {p["id"]: p for p in provs if "id" in p}
    assert by_id[f"{DOC36}:Điều1.Khoản1"]["text"].startswith(
        "1. Thông tư này quy định về tiêu chuẩn sức khỏe"
    )
    assert by_id[f"{DOC36}:Điều10.Khoản3.Điểmb"]["text"].startswith(
        "b) Thực hiện việc kết nối, chia sẻ dữ liệu"
    )
    parse_vbhn_pdf(SRC / "36-2024-TT-BYT.vanban.pdf", DOC36, expected_pages=14)


def test_51p1_errata_skips_empty_last_page():
    try:
        _parse("51-2024-TT-BGTVT.congbao-p1.pdf", DOC51P1)
    except ValueError as e:
        assert "[95]" not in str(e)  # còn raise là do ranh giới QCVN (ticket 05)
    else:
        pass


def test_51p1_without_errata_raises_95(monkeypatch):
    monkeypatch.delitem(P._PAGE_ERRATA, DOC51P1)
    with pytest.raises(ValueError, match=r"\[95\]"):
        parse_vbhn_pdf(SRC / "51-2024-TT-BGTVT.congbao-p1.pdf", DOC51P1)


def test_65_errata_skips_blank_page_109(monkeypatch):
    try:
        _parse("65-VBHN-BXD.signed.pdf", DOC65)
    except ValueError as e:
        assert "[109]" not in str(e)
    monkeypatch.delitem(P._PAGE_ERRATA, DOC65)
    with pytest.raises(ValueError, match=r"\[109\]"):
        parse_vbhn_pdf(SRC / "65-VBHN-BXD.signed.pdf", DOC65)


def test_58p2_errata_skips_english_forms_and_blank_pages(monkeypatch):
    provs = _parse("58-VBHN-BXD.congbao-p2.pdf", DOC58P2)
    assert _articles(provs) == []  # p2 toàn Phụ lục mẫu/biểu (ticket 05)
    monkeypatch.delitem(P._PAGE_ERRATA, DOC58P2)
    with pytest.raises(ValueError, match=r"\[(27|28|30|31)"):
        parse_vbhn_pdf(SRC / "58-VBHN-BXD.congbao-p2.pdf", DOC58P2)


def _no_provision_leftover(provs) -> list:
    return [
        p
        for p in provs
        if p["kind"] not in ("annex", "footnote") and _CB_LEFTOVER_RE.search(p["text"])
    ]


def test_58p1_table_cell_numbers_do_not_steal_clause_ids():
    provs = _parse("58-VBHN-BXD.congbao-p1.pdf", DOC58P1)
    assert _articles(provs) == list(range(1, 79))
    by_id = {p["id"]: p for p in provs if "id" in p}
    assert by_id[f"{DOC58P1}:Điều12.Khoản4"]["text"].startswith("4. Cán bộ tập huấn")
    assert by_id[f"{DOC58P1}:Điều12.Khoản5"]["text"].startswith("5. Sở Xây dựng")
    assert _no_provision_leftover(provs) == []
    assert any("218/2026" in p["text"] for p in provs if p["kind"] == "footnote")
    parse_vbhn_pdf(SRC / "58-VBHN-BXD.congbao-p1.pdf", DOC58P1, expected_pages=111)


def test_27_parses_with_annex_cut():
    provs = _parse("27-VBHN-BXD.congbao.pdf", DOC27)
    assert _articles(provs) == list(range(1, 35))
    assert any(p["kind"] == "annex" for p in provs)
    assert _no_provision_leftover(provs) == []
    parse_vbhn_pdf(SRC / "27-VBHN-BXD.congbao.pdf", DOC27, expected_pages=151)


def test_29_congbao_and_signed_agree():
    provs_cb = _parse("29-VBHN-BXD.congbao.pdf", DOC29CB)
    provs_signed = _parse("29-VBHN-BXD.signed.pdf", DOC29SIGNED)
    assert _articles(provs_cb) == list(range(1, 48))
    assert _articles(provs_signed) == list(range(1, 48))
    assert _no_provision_leftover(provs_cb) == []
    assert _no_provision_leftover(provs_signed) == []
    parse_vbhn_pdf(SRC / "29-VBHN-BXD.congbao.pdf", DOC29CB, expected_pages=90)
    parse_vbhn_pdf(SRC / "29-VBHN-BXD.signed.pdf", DOC29SIGNED, expected_pages=90)


def test_65_articles_include_inserted_52a():
    provs = _parse("65-VBHN-BXD.signed.pdf", DOC65)
    nums = _articles(provs)
    assert sorted(set(nums)) == list(range(1, 71))
    assert any(p["kind"] == "article" and p["address"] == "Điều 52a" for p in provs)
    assert _no_provision_leftover(provs) == []
    parse_vbhn_pdf(SRC / "65-VBHN-BXD.signed.pdf", DOC65, expected_pages=192)


def test_51_parts_p2_p3_p4_are_annex_only():
    for part in ("p2", "p3"):
        provs = _parse(
            f"51-2024-TT-BGTVT.congbao-{part}.pdf", f"51/2024/TT-BGTVT#{part}"
        )
        assert _articles(provs) == []
        assert any(p["kind"] == "annex" for p in provs)
    # p4 hầu như chỉ có hình biển báo (text layer còn vài dòng bìa): không Điều.
    provs = _parse("51-2024-TT-BGTVT.congbao-p4.pdf", "51/2024/TT-BGTVT#p4")
    assert _articles(provs) == []


def test_51p1_tt_articles_with_qcvn_as_annex():
    # Thân TT chỉ có 2 Điều; toàn bộ QCVN 41:2024 từ bìa "QCVN 41:2024/…" trở đi
    # là node kind="annex", không thành Điều (hook ticket 05).
    provs = _parse("51-2024-TT-BGTVT.congbao-p1.pdf", DOC51P1)
    arts = [p for p in provs if p["kind"] == "article"]
    assert [p["address"] for p in arts] == ["Điều 1", "Điều 2"]
    assert arts[0]["text"].startswith("Điều 1. Ban hành kèm theo")
    assert any(p["kind"] == "annex" for p in provs)
    assert _no_provision_leftover(provs) == []
    parse_vbhn_pdf(SRC / "51-2024-TT-BGTVT.congbao-p1.pdf", DOC51P1, expected_pages=95)


def test_no_provision_leftover_on_round1_units():
    for fname, doc in [
        ("47-2024-TT-BGTVT.congbao.pdf", DOC47),
        ("36-2024-TT-BYT.vanban.pdf", DOC36),
        ("49-VBHN-VPQH.pdf", DOC49),
    ]:
        assert _no_provision_leftover(_parse(fname, doc)) == []
