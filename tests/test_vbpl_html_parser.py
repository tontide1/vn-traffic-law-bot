# Test parser HTML vbpl — cổng qua NĐ 168 (ticket 02)
import functools
import hashlib
import json
import re
from pathlib import Path

import pytest

from traffic_law_chatbot.corpus import vbpl_html_parser
from traffic_law_chatbot.corpus.provision_parser import _apply_errata
from traffic_law_chatbot.corpus.vbpl_html_parser import (
    parse_document_id,
    parse_vbpl_html,
)

SOURCES = Path(__file__).resolve().parent.parent / "docs" / "corpus" / "sources"

FAKE_ID = '<script>{"legislationIdentifier":"XX/2024/TEST"}</script>'

# 41/VBHN-BCA là HTML do LibreOffice chuyển từ .doc: không có ld+json, phải
# truyền doc_id tường minh (VBHN định danh kèm ngày, ADR-0002).
DOC_IDS = {"41-VBHN-BCA.bocongan.html": "41/VBHN-BCA@2025-09-11"}
HTML_FILES = sorted(p.name for p in SOURCES.glob("*.html"))


def load(name: str) -> str:
    return (SOURCES / name).read_text(encoding="utf-8")


def doc_id_of(name: str) -> str:
    return DOC_IDS.get(name) or parse_document_id(load(name))


def parse_file(
    name: str,
    log: list[dict] | None = None,
    owners: list[dict | None] | None = None,
) -> list[dict]:
    return parse_vbpl_html(load(name), doc_id_of(name), log, owners)


def test_parse_document_id():
    assert parse_document_id(load("168-2024-ND-CP.vbpl.html")) == "168/2024/NĐ-CP"
    assert parse_document_id(load("37-2026-TT-BCA.vbpl.html")) == "37/2026/TT-BCA"


def test_parse_document_id_unsupported_format_raises():
    with pytest.raises(ValueError, match="Không suy ra được số hiệu"):
        parse_document_id("html rỗng không có metadata")


def test_nd168_counts_match_prov_classes():
    """Cổng qua P1: đối chiếu với class prov-* của NĐ 168
    (10 chapter / 25 section / 55 article / 332 clause / 909 item).

    Chênh lệch được giải thích:
    - prov-chapter = 10: gồm 4 tiêu đề "Chương I..IV" + 6 dòng tên chương (mỗi
      dòng là một <p class="prov-chapter">). Parser chỉ nhận dòng "Chương N"
      làm node chapter → 4. Dòng tên chương được gắn vào node Chương dưới dạng
      trường `title` (ticket 09), không tạo node riêng.
    - prov-section = 25: tương tự, gồm 8 tiêu đề "Mục n" + 17 dòng tên mục → parser 8.
    - article = 55: khớp.
    - clause = 332: khớp.
    - item = 909: khớp. Dòng "b) Thực hiện hành vi…" trong khoản 3 Điều 52 là
      text trích dẫn văn bản bị sửa đổi (sau dòng "“a) …") → ticket 05 gắn thành
      node content, không sinh Điểm.
    """
    provisions = parse_vbpl_html(load("168-2024-ND-CP.vbpl.html"))
    kinds = [p["kind"] for p in provisions]
    assert kinds.count("article") == 55
    assert kinds.count("clause") == 332
    assert kinds.count("item") == 909
    assert kinds.count("chapter") == 4
    assert kinds.count("section") == 8


def test_nd168_provision_ids_follow_adr0012():
    """ID theo ADR-0012: số hiệu + Điều › Khoản › Điểm, giữ ký hiệu gốc;
    Chương và Mục không vào ID."""
    provisions = parse_vbpl_html(load("168-2024-ND-CP.vbpl.html"))
    art2 = next(
        p for p in provisions if p["kind"] == "article" and p["address"] == "Điều 2"
    )
    kl1_2 = next(
        p
        for p in provisions
        if p["kind"] == "clause"
        and p["address"] == "Khoản 2"
        and p["parent"] == art2["id"]
    )
    assert kl1_2["id"] == "168/2024/NĐ-CP:Điều2.Khoản2"
    diem_d = next(
        p
        for p in provisions
        if p["kind"] == "item"
        and p["address"] == "Điểm đ"
        and p["parent"] == kl1_2["id"]
    )
    assert diem_d["id"] == "168/2024/NĐ-CP:Điều2.Khoản2.Điểmđ"
    assert diem_d["text"].startswith("đ)")


def test_reg01_id_stable_if_noise_inserted():
    """Test regression ADR-0012: chèn dòng nhiễu không phải heading → ID giữ nguyên."""
    html = load("168-2024-ND-CP.vbpl.html")
    i = html.find("prov-chapter")
    html_noisy = html[:i] + "<p>ФОO — dòng nhiễu không phải heading</p>" + html[i:]
    base_ids = {p["id"] for p in parse_vbpl_html(html) if "id" in p}
    noisy_ids = {p["id"] for p in parse_vbpl_html(html_noisy) if "id" in p}
    assert base_ids == noisy_ids


def test_tt79_weak_markup_still_yields_40_articles():
    """File markup yếu (79-2024: chỉ 2 prov-article) vẫn phải tách ra 40 Điều
    bằng regex trên dòng text, theo thứ tự DOM."""
    provisions = parse_vbpl_html(load("79-2024-TT-BCA.vbpl.html"))
    arts = [p for p in provisions if p["kind"] == "article"]
    assert len(arts) == 40
    assert arts[0]["address"] == "Điều 1"
    assert arts[-1]["address"] == "Điều 40"
    # Điều 1 của TT 79 phải có clause gắn đúng
    assert any(
        p["kind"] == "clause" and p["parent"] == arts[0]["id"] for p in provisions
    )


def test_tt37_no_prov_classes_still_parses():
    provisions = parse_vbpl_html(load("37-2026-TT-BCA.vbpl.html"))
    arts = [p for p in provisions if p["kind"] == "article"]
    assert len(arts) >= 8
    ids = {p["id"] for p in provisions if "id" in p}
    assert "37/2026/TT-BCA:Điều1" in ids
    # câu chỉnh sửa có chi tiết khoản/điểm, ví dụ Điều 2 "sửa điểm c khoản 2 Điều 16"
    assert any("Điều 16" in p["text"] for p in provisions if p["kind"] == "article")


def test_misassignment_clause_of_wrong_article():
    """Test phát hiện Khoản gán nhầm sang Điều kề bên: khoản 1 của Điều 1
    phải gắn với Điều 1, không trượt sang Điều 2."""
    doc = (
        FAKE_ID
        + "<div><p><strong>Điều 1. Phạm vi điều chỉnh</strong></p>"
        + "<p>1. Quy định về thử nghiệm.</p></div>"
        + "<div><p><strong>Điều 2. Điều khoản thi hành</strong></p>"
        + "<p>1. Có hiệu lực từ 01/10/2025.</p></div>"
    )
    provisions = parse_vbpl_html(doc)
    arts = {p["id"]: p for p in provisions if p["kind"] == "article"}
    assert [p["address"] for p in arts.values()] == ["Điều 1", "Điều 2"]
    clauses = [p for p in provisions if p["kind"] == "clause"]
    assert len(clauses) == 2
    assert arts[clauses[0]["parent"]]["address"] == "Điều 1"
    assert arts[clauses[1]["parent"]]["address"] == "Điều 2"


def test_item_attaches_to_preceding_clause_not_next_article():
    """Điểm phải gắn với Khoản ngay trước nó, không trượt sang Điều kề bên."""
    doc = (
        FAKE_ID
        + "<div><p><strong>Điều 3. Thử nghiệm</strong></p><p>1. Danh sách gồm:</p>"
        + "<p>a) mục thứ nhất.</p></div>"
        + "<div><p><strong>Điều 4. Điều khoản thi hành</strong></p></div>"
    )
    provisions = parse_vbpl_html(doc)
    items = [p for p in provisions if p["kind"] == "item"]
    assert len(items) == 1
    assert items[0]["id"] == "XX/2024/TEST:Điều3.Khoản1.Điểma"
    assert "Điều4" not in items[0]["id"]


# Hợp đồng địa chỉ Chương/Mục (Việc A, ticket 12): `address` sạch ("Chương III",
# "Mục 1") để tham chiếu theo địa chỉ pháp lý khớp được, còn `text` giữ nguyên
# dòng nguồn (cổng "không mất chữ"). Số La Mã dán liền tiêu đề giải theo dãy
# liên tục, tiền tố La Mã dài nhất còn hợp lệ.
ADDRESS_RE = re.compile(r"^(?:Chương|Mục) (?:[IVXLC]+|\d+)$")

GLUED_336 = [
    ("chapter", "Chương INHỮNG QUY ĐỊNH CHUNG", "Chương I", "NHỮNG QUY ĐỊNH CHUNG"),
    ("chapter", "Chương II", "Chương II", None),
    (
        "section",
        "Mục 1\xa0VI PHẠM QUY ĐỊNH VỀ KẾT CẤU HẠ TẦNG ĐƯỜNG BỘ",
        "Mục 1",
        None,
    ),
    (
        "section",
        "Mục 3\xa0VI PHẠM QUY ĐỊNH VỀ HOẠT ĐỘNG VẬN TẢI ĐƯỜNG BỘ",
        "Mục 3",
        None,
    ),
    (
        "chapter",
        "Chương IIITHẨM QUYỀN, THỦ TỤC XỬ PHẠT",
        "Chương III",
        "THẨM QUYỀN, THỦ TỤC XỬ PHẠT",
    ),
    ("chapter", "Chương IVĐIỀU KHOẢN THI HÀNH", "Chương IV", "ĐIỀU KHOẢN THI HÀNH"),
]


def test_336_glued_chapter_and_section_addresses_are_clean():
    """336/2025/NĐ-CP: dòng Chương/Mục dán liền tiêu đề (cả bằng NBSP) vẫn phải
    cho địa chỉ sạch; `text` giữ nguyên dòng nguồn để cổng không mất chữ xanh."""
    nodes = parse_file("336-2025-ND-CP.vbpl.html")
    heads = {n["text"]: n for n in nodes if n["kind"] in ("chapter", "section")}
    for kind, text, address, title in GLUED_336:
        node = heads[text]
        assert node["kind"] == kind
        assert node["address"] == address
        if title is not None:
            assert node.get("title") == title
    muc1 = heads["Mục 1\xa0VI PHẠM QUY ĐỊNH VỀ KẾT CẤU HẠ TẦNG ĐƯỜNG BỘ"]
    assert "\xa0" not in muc1["address"]


def test_158_glued_chapter_and_section_addresses_are_clean():
    """158/2024/NĐ-CP: 5 Chương và 12 Mục đều dán liền tiêu đề bằng dấu cách."""
    nodes = parse_file("158-2024-ND-CP.vbpl.html")
    chapters = [
        (n["address"], n["text"]) for n in nodes if n["kind"] == "chapter"
    ]
    assert chapters == [
        ("Chương I", "Chương I QUY ĐỊNH CHUNG"),
        ("Chương II", "Chương II QUY ĐỊNH VỀ HOẠT ĐỘNG VẬN TẢI ĐƯỜNG BỘ TRONG NƯỚC"),
        ("Chương III", "Chương III QUY ĐỊNH VỀ HOẠT ĐỘNG VẬN TẢI ĐƯỜNG BỘ QUỐC TẾ"),
        ("Chương IV", "Chương IV TỔ CHỨC THỰC HIỆN"),
        ("Chương V", "Chương V ĐIỀU KHOẢN THI HÀNH"),
    ]
    sections = [n for n in nodes if n["kind"] == "section"]
    assert len(sections) == 12
    assert all(re.match(r"^Mục \d+$", n["address"]) for n in sections)
    assert all(n["address"] in n["text"] for n in sections)


@pytest.mark.parametrize("name", HTML_FILES)
def test_chapter_section_addresses_are_clean_in_every_file(name: str):
    r"""Cổng: mọi địa chỉ Chương/Mục của cả 25 văn bản HTML khớp
    `^(Chương|Mục) ([IVXLC]+|\d+)$`; không còn NBSP hay tiêu đề dính trong địa chỉ."""
    for node in parse_file(name):
        if node["kind"] not in ("chapter", "section"):
            continue
        assert ADDRESS_RE.match(node["address"]), (name, node["address"])
        assert "\xa0" not in node["address"]


def test_ambiguous_glued_chapter_number_raises_instead_of_guessing():
    """Dãy liên tục không phân định được thì raise (bài học "đừng chốt luật từ mẫu
    hẹp"): sau Chương I, dòng "Chương IVCÁC QUY ĐỊNH" không thể là II."""
    doc = (
        FAKE_ID
        + "<div><p><strong>Chương I</strong></p>"
        + "<p><strong>Điều 1. Phạm vi điều chỉnh</strong></p>"
        + "<p>1. Quy định về thử nghiệm.</p></div>"
        + "<div><p><strong>Chương IVCÁC QUY ĐỊNH KHÁC</strong></p></div>"
    )
    with pytest.raises(ValueError, match="không phân định được số Chương"):
        parse_vbpl_html(doc)


def test_glued_chapter_number_takes_longest_valid_roman_prefix():
    """Tiền tố La Mã dài nhất **còn hợp lệ**: "IIICÁC…" là III + CÁC (không phải
    II + ICÁC), còn "ICÁC…" là I + CÁC vì "IC" không phải số La Mã hợp lệ —
    không tham lam, không đoán."""
    doc = (
        FAKE_ID
        + "<div><p><strong>Chương I</strong></p>"
        + "<p><strong>Điều 1. Phạm vi điều chỉnh</strong></p>"
        + "<p>1. Quy định về thử nghiệm.</p></div>"
        + "<div><p><strong>Chương IICÁC QUY ĐỊNH CHUNG</strong></p>"
        + "<p><strong>Điều 2. Đối tượng áp dụng</strong></p></div>"
        + "<div><p><strong>Chương IIICÁC QUY ĐỊNH KHÁC</strong></p>"
        + "<p><strong>Điều 3. Hiệu lực thi hành</strong></p></div>"
    )
    chapters = [p for p in parse_vbpl_html(doc) if p["kind"] == "chapter"]
    assert [(c["address"], c["text"]) for c in chapters] == [
        ("Chương I", "Chương I"),
        ("Chương II", "Chương IICÁC QUY ĐỊNH CHUNG"),
        ("Chương III", "Chương IIICÁC QUY ĐỊNH KHÁC"),
    ]


def test_236_portal_template_cut_from_provisions():
    """Template portal vbpl (bảng cookie/modal trước "CỘNG HÒA") không lọt vào
    provision. Hợp đồng `<table>` → node text do test tổng hợp bên dưới giữ."""
    provisions = parse_vbpl_html(load("236-2026-ND-CP.vbpl.html"))
    assert not any("cookie" in p["text"].lower() for p in provisions)
    assert not any("tiếp tục sử dụng trang web" in p["text"] for p in provisions)


def test_synthetic_table_becomes_text_node():
    """Bảng thật trong thân văn bản → node 'table' gắn với Điều hiện tại."""
    doc = (
        FAKE_ID
        + "<p><strong>Điều 5. Mức phạt</strong></p>"
        + "<table><tr><td>Hành vi</td><td>Phạt tiền</td></tr>"
        + "<tr><td>Chạy quá tốc độ</td><td>1.000.000</td></tr></table>"
    )
    provisions = parse_vbpl_html(doc)
    tables = [p for p in provisions if p["kind"] == "table"]
    assert len(tables) == 1
    assert "Phạt tiền" in tables[0]["text"]
    assert tables[0]["address"] == "Điều 5"


def test_nd168_with_errata_all_ids_unique():
    """Errata sửa 3 chỗ gõ nhầm (manifest mục 7) → tất cả provision ID phải duy nhất."""
    html = load("168-2024-ND-CP.vbpl.html")
    provisions = parse_vbpl_html(html)
    ids = [p["id"] for p in provisions if "id" in p]
    assert len(ids) == len(set(ids))
    # Điều 16 khoản 2 phải có điểm d sau errata
    assert "168/2024/NĐ-CP:Điều16.Khoản2.Điểmd" in ids


# --- Ticket 05: ranh giới văn bản sửa đổi, Phụ lục, ID trùng của bản gốc ---

AMENDMENT_DOCS = [
    "09-2025-TT-BXD.vbpl.html",
    "105-2026-TT-BCA.vbpl.html",
    "13-2025-TT-BCA.vbpl.html",
    "17-2026-TT-BXD.vbpl.html",
    "184-2025-ND-CP.vbpl.html",
    "236-2026-ND-CP.vbpl.html",
    "238-2026-ND-CP.vbpl.html",
    "24-2026-TT-BXD.vbpl.html",
    "72-2025-TT-BXD.vbpl.html",
]


@pytest.mark.parametrize("name", AMENDMENT_DOCS)
def test_amendment_doc_ids_unique(name):
    """Ticket 05: văn bản sửa đổi parse được, không còn ID trùng (trước đây
    parser raise ValueError)."""
    provisions = parse_vbpl_html(load(name))
    ids = [p["id"] for p in provisions if "id" in p]
    assert ids
    assert len(ids) == len(set(ids))


def test_amendment_directive_quote_is_content_not_provision():
    """Ticket 05: đoạn sau chỉ thị "… như sau:" là trích dẫn văn bản bị sửa đổi,
    gắn vào chỉ thị đang mở dạng kind="content" (không ID), không thành Khoản
    của chính văn bản sửa đổi."""
    provisions = parse_vbpl_html(load("184-2025-ND-CP.vbpl.html"))
    k1 = next(p for p in provisions if p.get("id") == "184/2025/NĐ-CP:Điều3.Khoản1")
    assert k1["text"].startswith("1. Bổ sung khoản 6, khoản 7")
    quoted = [p for p in provisions if p.get("parent") == k1["id"]]
    assert [p["kind"] for p in quoted] == ["content", "content"]
    assert "id" not in quoted[0]
    assert quoted[0]["text"].startswith("“6.")
    assert "184/2025/NĐ-CP:Điều3.Khoản2" in {p.get("id") for p in provisions}


def test_nd168_quoted_text_is_content_not_item():
    """Ticket 05: dòng "b) Thực hiện hành vi…" trong trích dẫn của khoản 3
    Điều 52 NĐ 168 là content, không sinh Điểm trùng."""
    provisions = parse_vbpl_html(load("168-2024-ND-CP.vbpl.html"))
    k3 = next(p for p in provisions if p.get("id") == "168/2024/NĐ-CP:Điều52.Khoản3")
    children = [p for p in provisions if p.get("parent") == k3["id"]]
    assert [p["kind"] for p in children] == ["content", "content"]
    assert children[1]["text"].startswith("b) Thực hiện hành vi vi phạm")


def test_annex_cuts_form_articles():
    """Ticket 05: từ "PHỤ LỤC" trở đi là node annex, không sinh provision; mẫu
    Quyết định trong phụ lục ("Điều 1. Phê duyệt…") không thành Điều."""
    provisions = parse_vbpl_html(load("72-2025-TT-BXD.vbpl.html"))
    first_annex = next(i for i, p in enumerate(provisions) if p["kind"] == "annex")
    assert provisions[first_annex]["text"].startswith("Nơi nhận")
    tail = provisions[first_annex:]
    assert any(p["text"].startswith("PHỤ LỤC I") for p in tail)
    assert any(p["text"].startswith("Điều 1. Phê duyệt") for p in tail)
    assert not [p for p in tail if p["kind"] in ("article", "clause", "item")]
    assert not [p for p in tail if "id" in p]


@pytest.mark.parametrize(
    "title", ["PHỤ LỤC I", "Phụ lục III", "PHU LUC I", "PlltJ LUC I", "Phụ lục"]
)
def test_annex_title_variants(title):
    """Tiêu đề Phụ lục nhận cả bản OCR không dấu (36-2024-TT-BYT trang 6 gõ
    "PlltJ LUC I"): phần sau tiêu đề là annex, không sinh provision."""
    doc = (
        FAKE_ID
        + "<p>Điều 1. Phạm vi</p><p>1. Nội dung.</p>"
        + f"<p>{title}</p><p>1. Bảng số liệu.</p>"
    )
    provisions = parse_vbpl_html(doc)
    assert [p["kind"] for p in provisions] == ["article", "clause", "annex", "annex"]
    assert "id" not in provisions[-1]


def test_annex_ocr_title_in_merged_paragraph_is_guarded():
    """Parser PDF gộp dòng theo lề nên tiêu đề OCR có thể nằm giữa đoạn (36-BYT
    lề bị nhận nhầm thành cột bảng) — vẫn phải cắt; nhưng câu dẫn "… Phụ lục XIII
    Nghị định này" hay "PlltJ LUC I ban hành…" không phải tiêu đề."""
    merged = (
        FAKE_ID
        + "<p>Điều 1. Phạm vi</p>"
        + "<p>1. In phù hiệu theo mẫu tại Phụ lục XIII Nghị định này.</p>"
        + "<p>a) Ký tên PlltJ LUC I BẢNG TIÊU CHUẨN SỨC KHỎE</p>"
        + "<p>1. Dòng trong phụ lục.</p>"
    )
    assert [p["kind"] for p in parse_vbpl_html(merged)] == [
        "article",
        "clause",
        "annex",
        "annex",
    ]
    guarded = (
        FAKE_ID
        + "<p>Điều 1. Phạm vi</p>"
        + "<p>1. PlltJ LUC I ban hành kèm theo.</p><p>2. Khoản sau.</p>"
    )
    assert [p["kind"] for p in parse_vbpl_html(guarded)] == [
        "article",
        "clause",
        "clause",
    ]


def test_annex_qcvn_cover_cuts_provisions():
    """Bìa QCVN ban hành kèm theo Thông tư (51/2024/TT-BGTVT) đánh số lại Điều
    1..n → từ đó là annex, không sinh provision; nếu không sẽ trùng ID
    "Điều1" với Điều 1 của Thông tư ban hành."""
    doc = (
        FAKE_ID
        + "<p>Điều 1. Ban hành kèm theo Thông tư này Quy chuẩn kỹ thuật quốc gia</p>"
        + "<p>QCVN 41:2024/BGTVT</p>"
        + "<p>Điều 1. Phạm vi điều chỉnh</p>"
        + "<p>1. Quy chuẩn này quy định về báo hiệu đường bộ.</p>"
    )
    provisions = parse_vbpl_html(doc)
    assert [p["kind"] for p in provisions] == [
        "article",
        "annex",
        "annex",
        "annex",
    ]
    assert [p["id"] for p in provisions if "id" in p] == ["XX/2024/TEST:Điều1"]


def test_signature_table_is_annex_not_last_article_child():
    """Ticket 05: bảng chữ ký/nơi nhận đứng trước Phụ lục (236) là node annex,
    không dính vào Điều cuối."""
    provisions = parse_vbpl_html(load("236-2026-ND-CP.vbpl.html"))
    last = [p for p in provisions if p["kind"] == "article"][-1]
    assert not [
        p
        for p in provisions
        if p.get("parent") == last["id"] and p["kind"] == "table"
    ]
    assert any(
        p["kind"] == "annex" and p["text"].startswith("Nơi nhận")
        for p in provisions
    )


def test_duplicate_source_numbering_gets_suffix():
    """Quyết định ticket 05 với ADR-0012: 09/2025/TT-BXD đánh số trùng ở bản
    gốc (Công báo số 911+912 ngày 17-7-2025 in "5." hai lần ở Điều 2 và "11."
    hai lần ở Điều 16). Giữ nguyên ký hiệu gốc, lần thứ hai thêm hậu tố "#2";
    text giữ nguyên như bản gốc."""
    provisions = parse_vbpl_html(load("09-2025-TT-BXD.vbpl.html"))
    by_id = {p["id"]: p for p in provisions if "id" in p}
    assert by_id["09/2025/TT-BXD:Điều2.Khoản5"]["text"].startswith("5. Sửa đổi")
    assert by_id["09/2025/TT-BXD:Điều2.Khoản5#2"]["text"].startswith("5. Thay thế")
    assert (
        by_id["09/2025/TT-BXD:Điều2.Khoản5#2.Điểma"]["parent"]
        == "09/2025/TT-BXD:Điều2.Khoản5#2"
    )
    assert by_id["09/2025/TT-BXD:Điều16.Khoản11#2"]["text"].startswith("11. Bỏ cụm từ")


def test_duplicate_id_in_unverified_doc_still_raises():
    """Lưới an toàn ADR-0012: văn bản chưa xác minh có ID trùng thì vẫn raise,
    không âm thầm thêm hậu tố."""
    doc = (
        FAKE_ID
        + "<p><strong>Điều 1. Phạm vi</strong></p>"
        + "<p>1. Nội dung thứ nhất.</p>"
        + "<p>1. Nội dung trùng số.</p>"
    )
    with pytest.raises(ValueError, match="ID trùng"):
        parse_vbpl_html(doc)


def test_content_line_with_kinh_word_stays_in_article():
    """Bộ lọc 'Kính/Căn cứ' không được đẩy dòng content thành preamble."""
    doc = (
        FAKE_ID
        + "<p><strong>Điều 6. Thông báo</strong></p>"
        + "<p>Đề nghị Cục trưởng hướng dẫn, chạy lộ trình Kính theo quy định.</p>"
    )
    provisions = parse_vbpl_html(doc)
    content = [p for p in provisions if p["kind"] == "content"]
    assert len(content) == 1
    assert "Kính" in content[0]["text"]


def test_html_unescape():
    doc = (
        FAKE_ID
        + "<p><strong>Điều 1. Phạm vi</strong></p>"
        + "<p>1. Quy định &amp; hướng dẫn A&nbsp;B.</p>"
    )
    provisions = parse_vbpl_html(doc)
    clause = next(p for p in provisions if p["kind"] == "clause")
    assert "Quy định & hướng dẫn A" + chr(160) + "B." in clause["text"]


# --- VBHN 41/VBHN-BCA: HTML do LibreOffice chuyển từ .doc (đơn vị 15, ticket 06) ---
VBHN_41 = "41-VBHN-BCA.bocongan.html"
DOC_41 = "41/VBHN-BCA@2025-09-11"  # VBHN định danh kèm ngày (ADR-0002)


@functools.lru_cache(maxsize=1)
def parse_41() -> tuple[dict, ...]:
    return tuple(parse_vbpl_html(load(VBHN_41), DOC_41))


def node41(pid: str) -> dict:
    return next(p for p in parse_41() if p.get("id") == f"{DOC_41}:{pid}")


def test_41_ids_unique_and_articles_1_to_40():
    """41 dòng tiêu đề Điều đo trên file .doc gồm 1 dòng trong footnote 27
    ("Điều 3. Điều khoản thi hành" của 51/2025) → thân VBHN phải đúng 40 Điều,
    footnote không sinh provision (ADR-0012)."""
    ids = [p["id"] for p in parse_41() if "id" in p]
    assert len(ids) == len(set(ids))
    arts = [int(p["address"].split()[1]) for p in parse_41() if p["kind"] == "article"]
    assert arts == list(range(1, 41))
    assert not any(p["kind"] == "footnote" and "id" in p for p in parse_41())


def test_41_dieu31_missing_space_errata_restores_khoan1():
    """Errata ticket 11: HTML LibreOffice mất dấu cách ở số khoản Điều 31
    ("1.Các trường hợp đóng lại số máy…"), nên Khoản 1 không được nhận ra và
    các Điểm a–đ bị gắn vào Điều 31. Bản gốc 79/2024/TT-BCA (văn bản mà VBHN hợp
    nhất) viết đúng "1. Các trường hợp đóng lại số máy, số khung để đăng ký xe"
    — chỉ thêm một dấu cách, không đổi chữ luật (manifest lưu ý 14).
    """
    goc = parse_vbpl_html(load("79-2024-TT-BCA.vbpl.html"), "79/2024/TT-BCA")
    goc_khoan = next(
        p for p in goc if p.get("id") == "79/2024/TT-BCA:Điều31.Khoản1"
    )
    khoan = node41("Điều31.Khoản1")
    assert khoan["text"] == goc_khoan["text"] == (
        "1. Các trường hợp đóng lại số máy, số khung để đăng ký xe"
    )
    assert khoan["parent"] == f"{DOC_41}:Điều31"
    for letter in "abcdđ":
        diem = node41(f"Điều31.Khoản1.Điểm{letter}")
        assert diem["parent"] == f"{DOC_41}:Điều31.Khoản1"
    ids = {p["id"] for p in parse_41() if "id" in p}
    assert not any(i.startswith(f"{DOC_41}:Điều31.Điểm") for i in ids)


def test_41_four_chapters():
    chapters = [p["text"] for p in parse_41() if p["kind"] == "chapter"]
    assert chapters == ["Chương I", "Chương II", "Chương III", "Chương IV"]


def test_41_footnotes_split_from_body():
    """28 footnote tách khỏi thân (kind="footnote"); số chỉ bị bỏ khỏi text thân
    để không phá nhận dạng điểm ("c)12" → "c)")."""
    notes = [p for p in parse_41() if p["kind"] == "footnote"]
    assert [int(p["text"].split()[0]) for p in notes] == list(range(1, 29))
    assert notes[26]["text"].startswith("27 Điều 14 của Thông tư số 13/2025")
    body = [p["text"] for p in parse_41() if p["kind"] != "footnote"]
    assert not any("bưu chính15" in t for t in body)
    assert node41("Điều17.Khoản2.Điểmc")["text"].startswith("c)")


def test_41_footnote_linked_to_provision_of_marker():
    """Footnote gắn với provision chứa số chỉ nó (như parser PDF)."""
    notes = {
        int(p["text"].split()[0]): p for p in parse_41() if p["kind"] == "footnote"
    }
    assert notes[15]["parent"] == f"{DOC_41}:Điều17.Khoản2.Điểmc"
    assert notes[9]["parent"] == f"{DOC_41}:Điều10.Khoản1"
    assert notes[28]["parent"] == f"{DOC_41}:Điều40.Khoản2"


def test_41_signature_block_not_attached_to_last_article():
    """Bảng chữ ký / nơi nhận sau Điều 40 không được vào provision."""
    joined = " ".join(p["text"] for p in parse_41())
    assert "Nơi nhận" not in joined
    assert "(Đã ký)" not in joined
    assert "Lương Tam Quang" not in joined
    last = next(
        p for p in parse_41() if p["kind"] == "article" and p["address"] == "Điều 40"
    )
    assert not any(
        p["kind"] == "content" and p["parent"] == last["id"] for p in parse_41()
    )


def test_41_errata_cong_ich_diem_c_khoan_2_dieu_17():
    """Errata "công ích" (manifest lưu ý 9, chốt 06/10/2026): 13/2025 khoản 10
    Điều 12 bỏ cụm từ ở điểm c, điểm d khoản 2 Điều 17; VBHN chỉ bỏ lần thứ hai
    → parser sửa lần còn lại bằng `_ERRATA_SUBSTR`, HTML gốc giữ nguyên."""
    c = node41("Điều17.Khoản2.Điểmc")
    assert "công ích" not in c["text"]
    errata_text = "qua dịch vụ bưu chính thì đăng ký với đơn vị dịch vụ bưu chính;"
    assert errata_text in c["text"]
    assert node41("Điều17.Khoản2.Điểmd")["text"] == (
        "d) Nhận chứng nhận đăng ký xe tại cơ quan đăng ký xe hoặc"
        " từ đơn vị dịch vụ bưu chính."
    )
    # ngoài footnote (trích nguyên văn văn bản sửa đổi), thân không còn "công ích"
    assert not any(
        "công ích" in p["text"] for p in parse_41() if p["kind"] != "footnote"
    )
    assert "bưu chính công ích thì" in load(VBHN_41)


def test_41_explicit_doc_id_param():
    """HTML LibreOffice không có ld+json: doc_id truyền tường minh; không truyền
    thì vẫn raise như trước (không đoán số hiệu)."""
    with pytest.raises(ValueError, match="Không suy ra được số hiệu"):
        parse_vbpl_html(load(VBHN_41))
    assert node41("Điều1")["address"] == "Điều 1"


# --- Ticket 09: làm sạch nhiễu ở biên parser (ADR-0017) ---

# Ba dòng footer portal vbpl.vn, phải khớp NGUYÊN DÒNG và đứng cuối văn bản.
FOOTER_LINES = (
    "CƠ SỞ DỮ LIỆU QUỐC GIA VỀ PHÁP LUẬT",
    "Đơn vị chủ quản:",
    "Bộ Tư pháp",
)
# 12/25 file HTML có footer đứng cuối văn bản (đo 07/10/2026, ADR-0017).
FOOTER_DOCS = frozenset(
    {
        "12-2025-TT-BCA.vbpl.html",
        "13-2025-TT-BCA.vbpl.html",
        "14-2025-TT-BXD.vbpl.html",
        "151-2024-ND-CP.vbpl.html",
        "168-2024-ND-CP.vbpl.html",
        "184-2025-ND-CP.vbpl.html",
        "336-2025-ND-CP.vbpl.html",
        "36-2024-TT-BGTVT.vbpl.html",
        "51-2025-TT-BCA.vbpl.html",
        "65-2024-TT-BCA.vbpl.html",
        "72-2024-TT-BCA.vbpl.html",
        "73-2024-TT-BCA.vbpl.html",
    }
)


@pytest.mark.parametrize("name", HTML_FILES)
def test_footer_lines_dropped_at_end_and_logged(name):
    """Ticket 09: footer portal không còn trong provision nào của 25 file HTML;
    mỗi dòng bị bỏ nằm trong nhật ký làm sạch (mẫu, vị trí, văn bản).

    So NGUYÊN DÒNG (==) chứ không `in`: 24-2026-TT-BXD và 72-2025-TT-BXD có
    node annex thật chứa "Bộ Tư pháp" trong danh sách "Nơi nhận: …" — cổng
    này không được đòi xoá chữ pháp lý.
    """
    log: list[dict] = []
    provisions = parse_file(name, log)
    assert not [n for n in provisions if n["text"].strip() in FOOTER_LINES]
    drops = [e for e in log if e["action"] == "drop"]
    if name in FOOTER_DOCS:
        assert [e["pattern"] for e in drops] == list(FOOTER_LINES)
        assert [e["text"] for e in drops] == list(FOOTER_LINES)
    else:
        assert drops == []
    assert {e["doc_id"] for e in log} <= {doc_id_of(name)}
    assert {e["position"] for e in log} <= {"end_of_document"}
    assert {e["action"] for e in log} <= {"drop", "annex"}
    assert all(isinstance(e["block_index"], int) for e in log)


def test_footer_lines_not_at_end_of_document_are_kept():
    """Nhiễu chỉ bỏ khi khớp nguyên dòng VÀ đúng vị trí: cùng ba dòng đó ở giữa
    văn bản thì giữ nguyên (dsách cho phép, ADR-0017)."""
    doc = (
        FAKE_ID
        + "<p>Điều 1. Phạm vi</p><p>1. Nội dung.</p>"
        + "".join(f"<p>{line}</p>" for line in FOOTER_LINES)
        + "<p>Điều 2. Điều khoản thi hành</p><p>1. Có hiệu lực.</p>"
    )
    log: list[dict] = []
    provisions = parse_vbpl_html(doc, log=log)
    assert log == []
    assert [n["text"] for n in provisions if n["text"].strip() in FOOTER_LINES] == list(
        FOOTER_LINES
    )


def test_footer_partial_trailing_sequence_is_kept():
    """Chỉ chấp nhận đúng chuỗi ba dòng theo thứ tự: dòng đơn lẻ ở cuối văn bản
    có thể là chữ pháp lý ("Bộ Tư pháp" trong "Nơi nhận"), không bỏ."""
    doc = FAKE_ID + "<p>Điều 1. Phạm vi</p><p>1. Nội dung.</p><p>Bộ Tư pháp</p>"
    log: list[dict] = []
    provisions = parse_vbpl_html(doc, log=log)
    assert log == []
    assert [n["text"] for n in provisions][-1] == "Bộ Tư pháp"


def test_real_provisions_named_in_adr0017_kept():
    """ADR-0017: regex quét text phẳng từng khớp nhầm điều khoản thật. Cổng hồi
    quy: hai điều khoản được ADR nêu tên vẫn nguyên vẹn."""
    by_id = {p["id"]: p for p in parse_file("151-2024-ND-CP.vbpl.html") if "id" in p}
    k2 = by_id["151/2024/NĐ-CP:Điều10.Khoản2"]["text"]
    assert "xây dựng cơ sở dữ liệu quốc gia" in k2
    assert k2.endswith("an toàn giao thông đường bộ.")
    by_id = {p["id"]: p for p in parse_file("12-2025-TT-BCA.vbpl.html") if "id" in p}
    k4 = by_id["12/2025/TT-BCA:Điều12.Khoản4"]["text"]
    assert k4.startswith("4. Thí sinh mang điện thoại")
    assert k4.endswith("hủy bỏ kết quả sát hạch.")


# --- Ticket 09: cổng không mất chữ và cổng ID (ADR-0012, ADR-0017) ---

IDS_FIXTURE = Path(__file__).resolve().parent / "fixtures" / "provision_ids_html.json"


def _source_blocks(name: str) -> list[str]:
    """Block stream đúng biên seam của `parse_vbpl_html` (sau khi tách footnote,
    cắt template/signature; chưa qua classify): dùng private helper của parser
    để cổng không-mất-chữ không lặp lại logic phân loại cần kiểm."""
    body, _notes = vbpl_html_parser._split_footnotes(
        vbpl_html_parser._legal_body(load(name))
    )
    return [
        text
        for _, text, _ in vbpl_html_parser._walk_blocks(
            vbpl_html_parser._cut_signature(body)
        )
    ]


@pytest.mark.parametrize("name", HTML_FILES)
def test_no_source_block_lost(name):
    """ADR-0017 gate: mọi đoạn nguồn hoặc nằm trong node chứa nó (owners[i] —
    node Chương/Mục với dòng tiêu đề, node tương ứng với các block khác), hoặc
    nằm trong nhật ký làm sạch. Không đoạn nào biến mất mà không giải thích."""
    log: list[dict] = []
    owners: list[dict | None] = []
    parse_file(name, log, owners)
    doc_id = doc_id_of(name)
    blocks = [_apply_errata(text, doc_id) for text in _source_blocks(name)]
    assert len(owners) == len(blocks)
    logged = [e["text"] for e in log]
    for i, text in enumerate(blocks):
        node = owners[i]
        if node is None:
            assert text in logged, (name, i, text[:60])
            continue
        assert text == node["text"] or text in (node.get("title") or ""), (
            name,
            i,
            text[:60],
        )
    assert sum(1 for node in owners if node is None) == sum(
        1 for e in log if e["action"] == "drop"
    )


# --- Ticket 09: tiêu đề Chương/Mục gắn vào node Chương/Mục ---

# Đối chiếu tay trên NĐ 168 (ticket 09): mỗi node Chương/Mục mang tiêu đề của
# nó; tiêu đề dài xuống hàng nhiều dòng vẫn phải gom đủ.
ND168_TITLES = {
    "Chương I": "NHỮNG QUY ĐỊNH CHUNG",
    "Chương II": (
        "HÀNH VI VI PHẠM, HÌNH THỨC, MỨC XỬ PHẠT, MỨC TRỪ ĐIỂM GIẤY PHÉP LÁI XE"
        " VÀ BIỆN PHÁP KHẮC PHỤC HẬU QUẢ VI PHẠM HÀNH CHÍNH VỀ TRẬT TỰ, AN TOÀN"
        " GIAO THÔNG TRONG LĨNH VỰC GIAO THÔNG ĐƯỜNG BỘ"
    ),
    "Chương III": (
        "THẨM QUYỀN, THỦ TỤC XỬ PHẠT, TRỪ ĐIỂM, PHỤC HỒI ĐIỂM GIẤY PHÉP LÁI XE"
    ),
    "Chương IV": "ĐIỀU KHOẢN THI HÀNH",
}


def test_nd168_chapter_titles_attached_to_chapter_nodes():
    """Ticket 09: tiêu đề Chương/Mục không còn là node `preamble`; nó nằm ở
    trường `title` của node Chương/Mục, `text` của node giữ nguyên dòng nguồn."""
    provisions = parse_file("168-2024-ND-CP.vbpl.html")
    chapters = [p for p in provisions if p["kind"] == "chapter"]
    assert [p["text"] for p in chapters] == list(ND168_TITLES)
    assert {p["text"]: p["title"] for p in chapters} == ND168_TITLES
    sections = [p for p in provisions if p["kind"] == "section"]
    assert sections[0]["text"] == "Mục 1"
    assert sections[0]["title"] == "VI PHẠM QUY TẮC GIAO THÔNG ĐƯỜNG BỘ"
    assert sections[7]["text"] == "Mục 3"
    assert sections[7]["title"] == (
        "TRÌNH TỰ, THỦ TỤC, THẨM QUYỀN TRỪ ĐIỂM, PHỤC HỒI ĐIỂM GIẤY PHÉP LÁI XE"
    )


@pytest.mark.parametrize("name", HTML_FILES)
def test_every_chapter_section_has_title_and_no_title_preamble(name):
    """Mọi node Chương/Mục của 25 file HTML có tiêu đề, và không còn node
    `preamble` nào đứng ngay sau Chương/Mục (chỗ đó là tiêu đề, đã gắn)."""
    provisions = parse_file(name)
    for i, node in enumerate(provisions):
        if node["kind"] not in ("chapter", "section"):
            continue
        assert node.get("title"), (name, node["text"])
        assert i + 1 >= len(provisions) or provisions[i + 1]["kind"] != "preamble", (
            name,
            node["text"],
        )


def test_glued_chapter_title_extracted_but_text_kept_verbatim():
    """Nhiều file HTML dán tiêu đề vào dòng Chương/Mục ("Chương INHỮNG QUY ĐỊNH
    CHUNG", 158/336): vẫn trích được tiêu đề mà không sửa chữ của node."""
    doc = FAKE_ID + "<p>Chương IQUY ĐỊNH CHUNG</p><p>Điều 1. Phạm vi</p>"
    chapter = parse_vbpl_html(doc)[0]
    assert chapter["text"] == "Chương IQUY ĐỊNH CHUNG"
    assert chapter["title"] == "QUY ĐỊNH CHUNG"
    by_text = {
        p["text"]: p
        for p in parse_file("336-2025-ND-CP.vbpl.html")
        if p["kind"] in ("chapter", "section")
    }
    assert by_text["Chương INHỮNG QUY ĐỊNH CHUNG"]["title"] == "NHỮNG QUY ĐỊNH CHUNG"
    assert by_text["Mục 1\xa0THẨM QUYỀN XỬ PHẠT"]["title"] == "THẨM QUYỀN XỬ PHẠT"


def test_chapter_title_run_stops_at_non_uppercase_text():
    """Chỉ gom các dòng tiêu đề (chữ hoa) ngay sau Chương/Mục: dòng "Căn cứ …"
    vẫn là `preamble` thật, không bị tiêu đề nuốt."""
    doc = (
        FAKE_ID
        + "<p>Chương I</p><p>QUY ĐỊNH CHUNG</p>"
        + "<p>Căn cứ Luật Giao thông đường bộ;</p>"
        + "<p>Điều 1. Phạm vi</p><p>1. Nội dung.</p>"
    )
    provisions = parse_vbpl_html(doc)
    assert provisions[0]["title"] == "QUY ĐỊNH CHUNG"
    assert [p["kind"] for p in provisions] == [
        "chapter",
        "preamble",
        "article",
        "clause",
    ]


def test_chapter_title_run_stops_at_lines_without_uppercase_letters():
    """Ticket 09 (cross-review): chỉ gom dòng CÓ chữ cái viết hoa — dòng chỉ gồm
    số/ký hiệu dừng vùng tiêu đề và rơi về `preamble`, không bị nuốt thành tiêu đề."""
    doc = FAKE_ID + "<p>Chương I</p><p>123</p><p>---</p><p>Điều 1. Phạm vi</p>"
    provisions = parse_vbpl_html(doc)
    assert [p["kind"] for p in provisions] == [
        "chapter",
        "preamble",
        "preamble",
        "article",
    ]
    assert "title" not in provisions[0]
    # Dòng số/ký hiệu dừng vùng tiêu đề: dòng tiêu đề phía sau nó cũng không bị gom.
    doc2 = (
        FAKE_ID + "<p>Mục 2</p><p>123</p><p>QUY ĐỊNH CHUNG</p><p>Điều 1. Phạm vi</p>"
    )
    provisions2 = parse_vbpl_html(doc2)
    assert [p["kind"] for p in provisions2] == [
        "section",
        "preamble",
        "preamble",
        "article",
    ]
    assert "title" not in provisions2[0]


# --- Ticket 09: đoạn nối và bảng thuộc provision sâu nhất đang mở ---

# Các file HTML có node bảng trong provision (15 bảng, đo 07/10/2026).
# 36/2024/TT-BGTVT, 72/2024/TT-BCA và 336/2025/NĐ-CP không còn ở đây: bảng duy
# nhất của chúng là khối chữ ký cuối văn bản → node annex (xem SIGNATURE_TABLE_DOCS).
TABLE_DOCS = (
    "14-2025-TT-BXD.vbpl.html",
    "158-2024-ND-CP.vbpl.html",
    "17-2026-TT-BXD.vbpl.html",
    "38-2024-TT-BGTVT.vbpl.html",
    "41-VBHN-BCA.bocongan.html",
)

# Bảng chữ ký ở cuối văn bản (không còn block nào sau): không phải quy định →
# node annex, không gắn provision. Giá trị: (neo trong text, mẫu khớp nhật ký).
SIGNATURE_TABLE_DOCS = {
    "36-2024-TT-BGTVT.vbpl.html": ("KT. BỘ TRƯỞNG", "(Đã ký)"),
    "72-2024-TT-BCA.vbpl.html": ("BỘ TRƯỞNG", "(Đã ký)"),
    "336-2025-ND-CP.vbpl.html": ("Trần Hồng Hà", "(đã ký)"),
}


def test_content_between_items_belongs_to_previous_item():
    """Ticket 09: đoạn không đánh số nằm giữa hai Điểm thuộc Điểm đứng trước.
    Kiểm trên file thật: NĐ 158/2024 Điều 38 Khoản 2 (hai đoạn "Trường hợp …"
    giữa Điểm b và Điểm c)."""
    provisions = parse_file("158-2024-ND-CP.vbpl.html")
    k2 = "158/2024/NĐ-CP:Điều38.Khoản2"
    assert [p["kind"] for p in provisions if p.get("parent") == k2] == [
        "item",
        "item",
        "item",
    ]
    children = [p for p in provisions if p.get("parent") == f"{k2}.Điểmb"]
    assert [p["kind"] for p in children] == ["content", "content"]
    assert all(p["address"] == "Điểm b" for p in children)
    assert children[0]["text"].startswith(
        "Trường hợp đơn vị kinh doanh vận tải nộp lại Giấy phép liên vận GMS"
    )
    assert children[1]["text"].startswith("Trường hợp quá thời hạn trên")


def test_content_after_item_ending_with_colon_belongs_to_item():
    """Ticket 09: đoạn sau Điểm cuối thuộc Điểm đó khi đoạn trước kết thúc bằng
    ":". Kiểm trên file thật: 41/VBHN-BCA Điều 37 Khoản 5 Điểm e ("Một số
    trường hợp có seri riêng, gồm:" + 8 đoạn "Biển số xe có seri …")."""
    provisions = parse_file(VBHN_41)
    e = f"{DOC_41}:Điều37.Khoản5.Điểme"
    children = [p for p in provisions if p.get("parent") == e]
    assert len(children) == 8
    assert all(p["kind"] == "content" for p in children)
    assert children[0]["text"].startswith("Biển số xe có seri “CD”")
    assert children[-1]["text"].startswith("Biển số xe sử dụng năng lượng sạch")
    assert not [
        p
        for p in provisions
        if p.get("parent") == f"{DOC_41}:Điều37.Khoản5" and p["kind"] == "content"
    ]


def test_clause_tail_after_last_item_belongs_to_clause():
    """Ticket 09: đoạn sau Điểm cuối không thuộc Điểm khi đoạn trước kết thúc
    bằng "." — nó là đoạn kết của Khoản. Kiểm trên file thật: NĐ 94/2026
    Điều 19 Khoản 1 (đoạn "Trường hợp giấy tờ …" sau Điểm đ) và đoạn giữa
    Điểm c với Điểm d phải thuộc Điểm c."""
    provisions = parse_file("94-2026-ND-CP.vbpl.html")
    k1 = "94/2026/NĐ-CP:Điều19.Khoản1"
    tail = [p for p in provisions if p.get("parent") == k1 and p["kind"] == "content"]
    assert len(tail) == 1
    assert tail[0]["text"].startswith(
        "Trường hợp giấy tờ quy định tại điểm b, điểm c và điểm d khoản này"
    )
    assert tail[0]["address"] == "Khoản 1"
    giua = [p for p in provisions if p.get("parent") == f"{k1}.Điểmc"]
    assert len(giua) == 1
    assert giua[0]["text"].startswith("Trường hợp thuê cơ sở vật chất gắn liền với đất")
    assert giua[0]["address"] == "Điểm c"


@pytest.mark.parametrize("name", TABLE_DOCS)
def test_table_attaches_to_deepest_open_provision(name):
    """Ticket 09: bảng thuộc provision sâu nhất đang mở — không còn bảng nào gắn
    vào Điều khi nó nằm trong Khoản/Điểm. Đối chiếu với node cấu trúc gần nhất
    đứng trước bảng trong cùng file."""
    provisions = parse_file(name)
    assert [p for p in provisions if p["kind"] == "table"]
    for i, node in enumerate(provisions):
        if node["kind"] != "table":
            continue
        before = [
            p
            for p in provisions[:i]
            if p["kind"] in ("article", "clause", "item")
        ]
        expected = before[-1] if before else None
        assert node["parent"] == (expected["id"] if expected else None), (name, i)
        assert node["address"] == (expected["address"] if expected else None)


@pytest.mark.parametrize("name", SIGNATURE_TABLE_DOCS)
def test_signature_table_at_end_becomes_annex_and_logged(name):
    """Khối chữ ký cuối văn bản không phải quy định: bảng ở **block cuối cùng**
    của văn bản có dòng "(Đã ký)" hay "(đã ký)" thành node annex (cùng nhánh với
    "Nơi nhận"), không gắn provision; mỗi lần cắt ghi nhật ký làm sạch. Chữ của
    bảng vẫn nằm trong node annex (không mất chữ)."""
    anchor, pattern = SIGNATURE_TABLE_DOCS[name]
    log: list[dict] = []
    provisions = parse_file(name, log)
    assert not [p for p in provisions if p["kind"] == "table"]
    annex = [p for p in provisions if p["kind"] == "annex" and pattern in p["text"]]
    assert len(annex) == 1
    assert annex[0]["parent"] is None
    assert annex[0]["address"] is None
    assert anchor in annex[0]["text"]
    assert not [
        p
        for p in provisions
        if pattern in p["text"] and p["kind"] != "annex"
    ]
    assert [e["pattern"] for e in log if e["action"] == "annex"] == [pattern]
    signature, = [e for e in log if e["pattern"] == pattern]
    assert signature["text"] == annex[0]["text"]
    assert signature["position"] == "end_of_document"
    assert signature["doc_id"] == doc_id_of(name)


def test_signature_table_not_at_end_stays_provision_table():
    """Chỉ cắt khối chữ ký ở cuối văn bản: bảng có mẫu chữ ký mà còn block sau nó
    thì giữ nguyên là node bảng (không quét text phẳng tìm chữ ký)."""
    doc = (
        FAKE_ID
        + "<p>Điều 1. Phạm vi</p>"
        + "<table><tr><td>KT. BỘ TRƯỞNG (Đã ký) Nguyễn Văn A</td></tr></table>"
        + "<table><tr><td>Bảng số liệu</td></tr></table>"
    )
    log: list[dict] = []
    provisions = parse_vbpl_html(doc, log=log)
    assert [p["kind"] for p in provisions] == ["article", "table", "table"]
    assert [e for e in log if e["action"] == "annex"] == []
    # bảng cuối (mẫu chữ thường) mà không ở cuối văn bản cũng không cắt
    doc2 = (
        FAKE_ID
        + "<p>Điều 1. Phạm vi</p>"
        + "<table><tr><td>TM. CHÍNH PHỦ (đã ký) Trần Văn B</td></tr></table>"
        + "<p>Điều 2. Điều khoản thi hành</p>"
    )
    assert [p["kind"] for p in parse_vbpl_html(doc2)] == [
        "article",
        "table",
        "article",
    ]
    # bảng cuối không có mẫu chữ ký thì vẫn là bảng
    doc3 = (
        FAKE_ID
        + "<p>Điều 1. Phạm vi</p>"
        + "<p>1. Nội dung.</p>"
        + "<table><tr><td>Bảng số liệu cuối</td></tr></table>"
    )
    assert [p["kind"] for p in parse_vbpl_html(doc3)] == [
        "article",
        "clause",
        "table",
    ]


def test_table_count_and_docs_match_measured_html():
    """Đo 07/10/2026 trên 8 văn bản HTML: 18 node bảng → **15** bảng giữ
    kind="table" (không đổi) và **3** bảng chữ ký cuối văn bản (36/2024/TT-BGTVT,
    72/2024/TT-BCA, 336/2025/NĐ-CP) thành node annex (có mục nhật ký `annex`).
    Cổng bắt lỗi nhận dạng bảng/annex đổi hành vi."""
    counts: dict[str, int] = {}
    signatures: dict[str, int] = {}
    for name in HTML_FILES:
        log: list[dict] = []
        provisions = parse_file(name, log)
        counts[name] = sum(1 for p in provisions if p["kind"] == "table")
        signatures[name] = sum(1 for e in log if e["action"] == "annex")
    assert {name for name, count in counts.items() if count} == set(TABLE_DOCS)
    assert {name for name, count in signatures.items() if count} == set(
        SIGNATURE_TABLE_DOCS
    )
    assert sum(counts.values()) == 15
    assert sum(signatures.values()) == 3


def test_synthetic_content_between_items_lookahead():
    """Quy tắc nhìn trước ở mức đơn vị: đoạn giữa hai Điểm thuộc Điểm trước;
    đoạn sau Điểm cuối thuộc Điểm nếu Điểm đó kết thúc bằng ":", nếu không thì
    là đoạn kết của Khoản."""
    doc = (
        FAKE_ID
        + "<p>Điều 1. Phạm vi</p><p>1. Danh sách:</p>"
        + "<p>a) Mục a;</p><p>Trường hợp riêng của a.</p><p>b) Mục b.</p>"
        + "<p>2. Danh sách khác:</p>"
        + "<p>a) Mục a của khoản 2;</p><p>Câu kết của khoản 2.</p>"
        + "<p>3. Không có điểm:</p><p>Đoạn của khoản 3.</p>"
    )
    provisions = parse_vbpl_html(doc)
    contents = [p for p in provisions if p["kind"] == "content"]
    assert [p["parent"] for p in contents] == [
        "XX/2024/TEST:Điều1.Khoản1.Điểma",
        "XX/2024/TEST:Điều1.Khoản2",
        "XX/2024/TEST:Điều1.Khoản3",
    ]
    assert contents[0]["address"] == "Điểm a"
    assert contents[1]["address"] == "Khoản 2"


def test_synthetic_content_after_item_ending_with_colon():
    doc = (
        FAKE_ID
        + "<p>Điều 2. Phạm vi</p><p>1. Danh sách:</p>"
        + "<p>a) Mục a;</p><p>b) Gồm:</p><p>Đoạn một của b.</p><p>Đoạn hai của b.</p>"
    )
    provisions = parse_vbpl_html(doc)
    contents = [p for p in provisions if p["kind"] == "content"]
    assert [p["parent"] for p in contents] == [
        "XX/2024/TEST:Điều2.Khoản1.Điểmb",
        "XX/2024/TEST:Điều2.Khoản1.Điểmb",
    ]


def test_synthetic_table_inside_clause_and_item():
    doc = (
        FAKE_ID
        + "<p>Điều 5. Mức phạt</p><p>1. Danh sách:</p>"
        + "<table><tr><td>Bảng 1</td></tr></table>"
        + "<p>2. Khoản sau:</p><p>a) Bảng số 2:</p>"
        + "<table><tr><td>Bảng 2</td></tr></table>"
    )
    tables = [p for p in parse_vbpl_html(doc) if p["kind"] == "table"]
    assert [p["parent"] for p in tables] == [
        "XX/2024/TEST:Điều5.Khoản1",
        "XX/2024/TEST:Điều5.Khoản2.Điểma",
    ]


def test_provision_ids_unchanged_vs_snapshot():
    """ADR-0012: làm sạch ở biên parser không được đổi tập ID provision. Fixture
    là digest tập ID của 25 file HTML sinh từ commit trước thay đổi; mọi thay
    đổi ID (thêm/bớt/đổi tên) làm test này đỏ."""
    rows = json.loads(IDS_FIXTURE.read_text(encoding="utf-8"))
    assert {row["file"] for row in rows} == set(HTML_FILES)
    for row in rows:
        name = row["file"]
        assert doc_id_of(name) == row["doc_id"], name
        ids = sorted(p["id"] for p in parse_file(name) if "id" in p)
        assert len(ids) == row["count"], name
        assert hashlib.sha256("\n".join(ids).encode()).hexdigest() == row[
            "ids_sha256"
        ], name
