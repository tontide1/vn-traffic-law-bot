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
    - item: parser 910, prov-item = 909. Đoạn thừa là "b) Thực hiện hành vi…"
      trong khoản 3 Điều 52: text trích dẫn của văn bản bị sửa đổi (sau dòng
      "“a) …"), vbpl xếp là prov-content. Parser hiện nhận nhầm là điểm;
      ticket 05 xử lý text trích dẫn.
    """
    provisions = parse_vbpl_html(load("168-2024-ND-CP.vbpl.html"))
    kinds = [p["kind"] for p in provisions]
    assert kinds.count("article") == 55
    assert kinds.count("clause") == 332
    assert kinds.count("item") == 910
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


def test_tables_kept_as_text():
    """Bảng giữ dạng text, thao tác trên <table> nguyên văn — kiểm bằng văn bản
    giả lập + kiểm 236 lọc template portal không lẫn cookie modal vào clause/item.
    Riêng 236 hiện raise ID trùng (Khoản 2 của Điều 2 gán cho cả clause gốc và
    clause sửa đổi) — đúng chủ đích, ticket 05 xử lý văn bản sửa đổi."""
    html = load("236-2026-ND-CP.vbpl.html")
    with pytest.raises(ValueError, match="ID trùng"):
        parse_vbpl_html(html)
    # bảng thật trong thân văn bản → node 'table' gắn Điều hiện tại (test dưới)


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


def test_amendment_doc_raises_on_duplicates():
    """Văn bản sửa đổi (184/2025) hiện sinh ID trùng hàng loạt vì text dẫn chiếu
    'được sửa đổi như sau' bị parse thành provision — phải raise, ticket 05 xử lý."""
    html = load("184-2025-ND-CP.vbpl.html")
    with pytest.raises(ValueError, match="ID trùng"):
        parse_vbpl_html(html)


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
