# Test parser HTML vbpl — cổng qua NĐ 168 (ticket 02)
import functools
from pathlib import Path

import pytest

from traffic_law_chatbot.corpus.vbpl_html_parser import (
    parse_document_id,
    parse_vbpl_html,
)

SOURCES = Path(__file__).resolve().parent.parent / "docs" / "corpus" / "sources"

FAKE_ID = '<script>{"legislationIdentifier":"XX/2024/TEST"}</script>'


def load(name: str) -> str:
    return (SOURCES / name).read_text(encoding="utf-8")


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
      làm node chapter → 4. Dòng tên chương rơi vào preamble, không tạo node.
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
