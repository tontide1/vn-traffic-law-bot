# Test bộ phân tích địa chỉ pháp lý (ticket 14) — prefactor dùng chung cho
# ticket 15 (tham chiếu chéo) và 16 (sửa đổi/bãi bỏ). Tất định, không LLM.
#
# Quy ước test-audit: mỗi test kiểm hành vi quan sát được qua seam công khai
# `parse_legal_references(text, current, known_docs)` trên CHUỖI THẬT lấy từ
# NĐ 168/151/336 bằng parser hiện có; đáp án do agent đối chiếu với nguồn.
# (Ngoại lệ duy nhất: test khoảng "từ…đến…" dùng chuỗi tổng hợp vì không có
# mẫu thật trong 168/151/336 — xem ticket ## Comments.)
from pathlib import Path

import re

from traffic_law_chatbot.corpus.legal_address import (
    RESOLUTIONS,
    CurrentPosition,
    parse_legal_references,
)
from traffic_law_chatbot.corpus.vbpl_html_parser import parse_vbpl_html

SOURCES = Path(__file__).resolve().parent.parent / "docs" / "corpus" / "sources"

ND168 = "168/2024/NĐ-CP"
ND151 = "151/2024/NĐ-CP"
ND336 = "336/2025/NĐ-CP"


def cur(doc, article=None, clause=None, item=None, known=frozenset()):
    return CurrentPosition(doc_id=doc, article=article, clause=clause, item=item), set(
        known
    ) | {doc}


def test_from_provision_id_parses_adr0012():
    pos = CurrentPosition.from_provision_id(f"{ND168}:Điều6.Khoản16.Điểma")
    assert (pos.doc_id, pos.article, pos.clause, pos.item) == (ND168, "6", "16", "a")


def test_relative_refs_default_to_current_doc():
    # 336 Điều3.Khoản6.Điểma thật: có Điều tường minh (11, 12) nhưng không nêu
    # văn bản → văn bản hiện tại (336), cách phân giải "tương đối".
    text = (
        "a) Đối với hành vi vi phạm quy định tại điểm a khoản 2 Điều 11 và hành vi "
        "vi phạm tương ứng tại điểm d khoản 4 Điều 12, trong trường hợp đơn vị kinh "
        "doanh vận tải là hộ kinh doanh mà chủ hộ kinh doanh vận tải là người trực "
        "tiếp điều khiển phương tiện thì bị áp dụng mức xử phạt của cá nhân theo "
        "quy định tại điểm d khoản 4 Điều 12;"
    )
    position, known = cur(ND336, "3", "6", "a")
    out = parse_legal_references(text, position, known)
    assert [(t.article, t.clause, t.item) for t in out] == [
        ("11", "2", "a"),
        ("12", "4", "d"),
        ("12", "4", "d"),
    ]
    assert {t.target_id for t in out} == {
        f"{ND336}:Điều11.Khoản2.Điểma",
        f"{ND336}:Điều12.Khoản4.Điểmd",
    }
    assert {t.resolution for t in out} == {"tuong_doi"}
    assert all(t.target_doc == ND336 for t in out)


def test_nay_resolves_to_current_article():
    # 151 Điều5.Khoản2 thật: "khoản 1 Điều này" → Điều 5 hiện tại.
    text = (
        "2. Học sinh thực hành lái xe gắn máy an toàn theo quy định tại điểm d, "
        "điểm đ, điểm e, điểm g khoản 1 Điều này."
    )
    position, known = cur(ND151, "5", "2")
    out = parse_legal_references(text, position, known)
    assert [(t.article, t.clause, t.item) for t in out] == [
        ("5", "1", "d"),
        ("5", "1", "đ"),
        ("5", "1", "e"),
        ("5", "1", "g"),
    ]
    assert {t.resolution for t in out} == {"cung_van_ban"}


def test_khoan_nay_resolves_to_current_clause():
    # 168 Điều3.Khoản3.Điểma thật: "khoản này" → Khoản 3 hiện tại.
    text = (
        "a) Buộc khôi phục lại tình trạng ban đầu đã bị thay đổi do vi phạm hành "
        "chính gây ra, trừ các biện pháp khắc phục hậu quả quy định tại điểm e, "
        "điểm n, điểm p khoản này;"
    )
    position, known = cur(ND168, "3", "3", "a")
    out = parse_legal_references(text, position, known)
    assert [(t.article, t.clause, t.item) for t in out] == [
        ("3", "3", "e"),
        ("3", "3", "n"),
        ("3", "3", "p"),
    ]
    assert {t.resolution for t in out} == {"cung_van_ban"}
    assert f"{ND168}:Điều3.Khoản3.Điểme" in {t.target_id for t in out}


def test_explicit_doc_number_gives_tuong_minh_null_when_out_of_corpus():
    # 336 Điều20.Khoản1 thật: "Điều 4 Nghị định số 189/2025/NĐ-CP" (ngoài corpus).
    text = (
        "1. Nguyên tắc xác định thẩm quyền xử phạt vi phạm hành chính và áp dụng "
        "biện pháp khắc phục hậu quả trong hoạt động đường bộ thực hiện theo quy "
        "định tại Điều 52 của Luật Xử lý vi phạm hành chính, Điều 4 Nghị định số "
        "189/2025/NĐ-CP ngày 01 tháng 7 năm 2025 của Chính phủ quy định chi tiết "
        "luật xử lý vi phạm hành chính về thẩm quyền xử phạt vi phạm hành chính."
    )
    position, known = cur(ND336, "20", "1")
    out = parse_legal_references(text, position, known)
    by_span = {t.span: t for t in out}
    assert by_span["Điều 52"].resolution == "ten_thuong_goi"
    assert by_span["Điều 52"].target_id is None
    assert by_span["Điều 52"].target_doc == "15/2012/QH13"
    assert by_span["Điều 4"].resolution == "tuong_minh"
    assert by_span["Điều 4"].target_id is None
    assert by_span["Điều 4"].target_doc == "189/2025/NĐ-CP"


def test_broken_hyphen_docnum_still_resolves_full():
    # 72/2025/TT-BXD Điều2.Khoản5 thật: "… của Thông tư số 36/2024/TT- BGTVT
    # ngày 15…" (nguồn gõ đứt ở gạch nối): số hiệu phải khớp trọn, không cụt.
    text = (
        "5. Bãi bỏ cụm từ “thanh tra” tại khoản 6 Điều 44 của Thông tư số "
        "36/2024/TT- BGTVT ngày 15 tháng 11 năm 2024 của Bộ trưởng Bộ Giao "
        "thông vận tải."
    )
    position, known = cur("72/2025/TT-BXD", "2", "5")
    out = parse_legal_references(text, position, known)
    got = [t for t in out if t.resolution == "tuong_minh"]
    assert got
    assert all(t.target_doc == "36/2024/TT-BGTVT" for t in got)


def test_broken_hyphen_does_not_swallow_next_word():
    # Ca âm: "TT-" đứt mà sau là chữ thường thì regex dừng ở "TT", không được
    # nuốt từ tiếp theo (giới hạn đã biết: vẫn cụt ở "TT", chỉ yêu cầu không
    # bịa thêm chữ ngoài số hiệu).
    text = "khoản 1 Điều 5 của Thông tư số 41/2024/TT- như đã nêu"
    position, known = cur("72/2025/TT-BXD", "3", None)
    out = parse_legal_references(text, position, known)
    got = [t for t in out if t.resolution == "tuong_minh"]
    assert got
    assert all("như" not in t.target_doc for t in got)
    assert all(t.target_doc == "41/2024/TT" for t in got)


def test_bare_letter_list_scoped_to_enclosing_clause():
    # 47/2024/TT-BGTVT Điều21.Khoản1.Điểmi thật: "… tại điểm b, c, d, đ, e, g
    # khoản này … tại khoản 5 Điều 20 …" — danh sách điểm trần theo "khoản này"
    # thuộc khoản bao (21/1), không bị Điều 20 đứng sau cướp phạm vi.
    text = (
        "i) Giấy ủy quyền của chủ sở hữu xe. Các giấy tờ quy định tại điểm b, "
        "c, d, đ, e, g khoản này không áp dụng đối với trường hợp xe cải tạo "
        "nêu tại khoản 5 Điều 20 Thông tư này."
    )
    position, known = cur("47/2024/TT-BGTVT", "21", "1", "i")
    out = parse_legal_references(text, position, known)
    by_span = {t.span: t for t in out}
    for letter in ("b", "c", "d", "đ", "e", "g"):
        target = by_span["điểm b"] if letter == "b" else by_span[letter]
        assert (target.article, target.clause, target.item) == ("21", "1", letter)
    assert by_span["khoản 5"].article == "20"


def test_common_name_resolves_to_original_number():
    # 168 Điều20.Khoản6.Điểmd thật: "khoản 1 Điều 64 của Luật Trật tự, an toàn
    # giao thông đường bộ" → số hiệu gốc 36/2024/QH15 (bảng chỉ ánh xạ tên →
    # gốc; ID VBHN đang index do tầng trên qua registry — review ticket 14).
    text = (
        "d) Điều khiển xe ô tô kinh doanh vận tải quá thời gian quy định tại khoản 1 "
        "Điều 64 của Luật Trật tự, an toàn giao thông đường bộ; không thực hiện đúng "
        "quy định về thời gian nghỉ giữa hai lần lái xe liên tục của người lái xe;"
    )
    position, known = cur(ND168, "20", "6", "d")
    out = parse_legal_references(text, position, known)
    assert len(out) == 1
    assert out[0].target_id is None
    assert out[0].target_doc == "36/2024/QH15"
    assert out[0].resolution == "ten_thuong_goi"


def test_common_name_out_of_indexed_set_gives_null():
    # Cùng chuỗi trên nhưng chỉ index 3 Nghị định → null, vẫn giữ cách phân giải.
    text = (
        "d) Điều khiển xe ô tô kinh doanh vận tải quá thời gian quy định tại khoản 1 "
        "Điều 64 của Luật Trật tự, an toàn giao thông đường bộ;"
    )
    position, known = cur(ND168, "20", "6", "d")
    out = parse_legal_references(text, position, known)
    assert len(out) == 1
    assert out[0].target_id is None
    assert out[0].target_doc == "36/2024/QH15"
    assert out[0].resolution == "ten_thuong_goi"


def test_multilevel_list_dieu6_khoan16_diema_splits_to_19():
    # NĐ 168 Điều6.Khoản16.Điểma thật: danh sách nhiều cấp, phạm vi "Điều này"
    # đứng cuối áp cho mọi nhóm.
    text = (
        "a) Thực hiện hành vi quy định tại điểm h, điểm i khoản 3; điểm a, điểm b, "
        "điểm c, điểm d, điểm đ, điểm g khoản 4; điểm a, điểm b, điểm c, điểm d, "
        "điểm đ, điểm e, điểm g, điểm i, điểm k, điểm n, điểm o khoản 5 Điều này bị "
        "trừ điểm giấy phép lái xe 02 điểm;"
    )
    position, known = cur(ND168, "6", "16", "a")
    out = parse_legal_references(text, position, known)
    got = {(t.article, t.clause, t.item) for t in out}
    expect = (
        {("6", "3", x) for x in ("h", "i")}
        | {("6", "4", x) for x in ("a", "b", "c", "d", "đ", "g")}
        | {
            ("6", "5", x)
            for x in ("a", "b", "c", "d", "đ", "e", "g", "i", "k", "n", "o")
        }
    )
    assert got == expect
    assert len(out) == 19
    assert {t.resolution for t in out} == {"cung_van_ban"}
    assert all(t.target_id is not None for t in out)


def test_trailing_doc_scope_applies_to_all_groups():
    # 168 Điều12.Khoản8 thật: 4 nhóm ";" mỗi nhóm nêu Điều riêng, "của Nghị định
    # này" đứng cuối áp văn bản cho mọi đích (7 đích nguyên tử).
    text = (
        "8. Phạt tiền từ 2.000.000 đồng đến 4.000.000 đồng đối với cá nhân, từ "
        "4.000.000 đồng đến 8.000.000 đồng đối với tổ chức cố ý thay đổi, xóa dấu "
        "vết hiện trường vụ tai nạn giao thông, trừ các hành vi vi phạm quy định "
        "tại điểm g khoản 4, khoản 8 Điều 6; điểm b khoản 5, điểm c khoản 9 Điều 7; "
        "điểm d khoản 5, điểm c khoản 8 Điều 8; điểm a khoản 4 Điều 9 "
        "của Nghị định này."
    )
    position, known = cur(ND168, "12", "8")
    out = parse_legal_references(text, position, known)
    assert {(t.article, t.clause, t.item) for t in out} == {
        ("6", "4", "g"),
        ("6", "8", None),
        ("7", "5", "b"),
        ("7", "9", "c"),
        ("8", "5", "d"),
        ("8", "8", "c"),
        ("9", "4", "a"),
    }
    assert {t.resolution for t in out} == {"cung_van_ban"}


def test_bare_continuations_expand():
    # 336 Điều25.Khoản1 thật: chữ/số trần ("điểm a, b, d", "khoản 9, 10").
    text = (
        "1. Bãi bỏ điểm a, b, d và điểm đ khoản 2; điểm b, c, d và điểm e khoản 3; "
        "khoản 4; điểm a, b khoản 5; điểm a, b, c, d, đ và điểm h khoản 6; "
        "điểm b khoản 8; khoản 9, 10 Điều 12."
    )
    position, known = cur(ND336, "25", "1")
    out = parse_legal_references(text, position, known)
    got = {(t.article, t.clause, t.item) for t in out}
    expect = (
        {("12", "2", x) for x in ("a", "b", "d", "đ")}
        | {("12", "3", x) for x in ("b", "c", "d", "e")}
        | {("12", "4", None)}
        | {("12", "5", x) for x in ("a", "b")}
        | {("12", "6", x) for x in ("a", "b", "c", "d", "đ", "h")}
        | {("12", "8", "b")}
        | {("12", "9", None), ("12", "10", None)}
    )
    assert got == expect
    assert len(out) == 20
    assert {t.resolution for t in out} == {"tuong_doi"}


def test_common_names_table_maps_to_original_numbers():
    # Review ticket 14: bảng chỉ ánh xạ tên → số hiệu gốc (không cứng ID index).
    from traffic_law_chatbot.corpus.common_names import lookup

    assert lookup("Luật Trật tự, an toàn giao thông đường bộ") == ["36/2024/QH15"]
    assert lookup("Luật Đường bộ") == ["35/2024/QH15"]
    assert lookup("Nghị định 168") == [ND168]
    assert lookup("Luật Xử lý vi phạm hành chính") == ["15/2012/QH13"]
    assert lookup("văn bản không tồn tại") == []


def test_short_decree_name_resolves_when_indexed():
    # Cơ chế: tên ngắn "Nghị định 168" → số hiệu gốc 168/2024 (đang index) →
    # đích hợp lệ. Chuỗi tổng hợp tối thiểu (provision thật dùng số hiệu đầy
    # đủ, đi đường tường minh); bảng tra bằng test lookup ở trên.
    text = "thực hiện theo quy định tại khoản 1 Điều 6 Nghị định 168;"
    position, known = cur(ND336, "2", "1", known={ND168})
    out = parse_legal_references(text, position, known)
    assert [(t.target_id, t.resolution) for t in out] == [
        (f"{ND168}:Điều6.Khoản1", "ten_thuong_goi")
    ]


def test_nay_scope_beats_later_doc_anchor():
    # 168 Điều47.Khoản7 thật: "khoản 6 Điều này" phải ở văn bản hiện tại dù sau
    # đó trong cùng câu còn "Luật Xử lý vi phạm hành chính" (hồi quy).
    text = (
        "7. Khi xử phạt đối với chủ phương tiện quy định tại khoản 6 Điều này, thời "
        "hạn ra quyết định xử phạt có thể được kéo dài để xác minh đối tượng bị xử "
        "phạt theo quy định tại khoản 1 Điều 66 của Luật Xử lý vi phạm hành chính."
    )
    position, known = cur(ND168, "47", "7")
    out = parse_legal_references(text, position, known)
    by_span = {t.span: t for t in out}
    assert by_span["khoản 6"].target_id == f"{ND168}:Điều47.Khoản6"
    assert by_span["khoản 6"].resolution == "cung_van_ban"
    assert by_span["khoản 1"].target_id is None
    assert by_span["khoản 1"].resolution == "ten_thuong_goi"


def test_range_expands_to_atomic_targets():
    # Không có mẫu "từ…đến…" thật trong 168/151/336 (đã grep toàn bộ sources);
    # test bằng chuỗi tổng hợp đúng văn phong, ghi lệch ở ## Comments.
    text = "thực hiện hành vi quy định từ điểm a đến điểm e khoản 1 Điều này;"
    position, known = cur(ND168, "6", "16", "a")
    out = parse_legal_references(text, position, known)
    assert [(t.clause, t.item) for t in out] == [
        ("1", x) for x in ("a", "b", "c", "d", "đ", "e")
    ]


def test_paren_group_belongs_to_preceding_article():
    # 168 Điều47.Khoản3.Điểma thật: "Điều 13 (điểm a khoản 4; …)" — nhóm trong
    # ngoặc là chi tiết của Điều đứng trước "(", không phải Điều đứng sau
    # (hồi quy: từng gán nhầm sang Điều 14).
    text = (
        "a) Các hành vi vi phạm quy định về biển số, chứng nhận đăng ký xe, chứng "
        "nhận đăng ký xe tạm thời quy định tại Điều 13 (điểm a khoản 4; điểm a "
        "khoản 6; điểm a, điểm b khoản 7; điểm a khoản 8), Điều 14 (điểm a, "
        "điểm b, điểm c khoản 2; điểm a khoản 3), Điều 16 (điểm a khoản 1; "
        "điểm a, điểm c, điểm d, điểm đ khoản 2) và các hành vi vi phạm tương ứng "
        "quy định tại Điều 32 (điểm đ, điểm e, điểm h khoản 8; điểm đ khoản 9; "
        "điểm a, điểm b khoản 12; điểm d khoản 13), trong trường hợp chủ phương "
        "tiện là người trực tiếp điều khiển phương tiện thì bị xử phạt theo quy "
        "định tại các điểm, khoản tương ứng của Điều 32 của Nghị định này;"
    )
    position, known = cur(ND168, "47", "3", "a")
    out = parse_legal_references(text, position, known)
    ids = {t.target_id for t in out}
    assert f"{ND168}:Điều13.Khoản4.Điểma" in ids
    assert f"{ND168}:Điều14.Khoản2.Điểmb" in ids
    assert f"{ND168}:Điều16.Khoản2.Điểmđ" in ids
    assert f"{ND168}:Điều32.Khoản8.Điểmđ" in ids
    assert not any((i or "").startswith(f"{ND168}:Điều14.Khoản4") for i in ids)
    assert len(out) == 22


def test_lowercase_dieu_list_in_thong_tu():
    # 72/2024/TT-BCA Điều7.Khoản3 thật: "điều" viết thường vẫn là tham chiếu.
    text = (
        "3. Biện pháp điều tra, xác minh tình tiết của vụ tai nạn giao thông đường bộ "
        "được thực hiện theo các điều 8, 9, 10, 11, 12, 13, 14 và 15 Thông tư này."
    )
    position, known = cur("72/2024/TT-BCA", "7", "3")
    out = parse_legal_references(text, position, known)
    assert [(t.article, t.clause, t.item) for t in out] == [
        (str(n), None, None) for n in range(8, 16)
    ]
    assert {t.target_id for t in out} == {
        f"72/2024/TT-BCA:Điều{n}" for n in range(8, 16)
    }
    assert {t.resolution for t in out} == {"cung_van_ban"}


def test_mixed_case_dieu_list():
    # 79/2024/TT-BCA Điều14.Khoản2.Điểma thật: "các điều 10, 11, 12 và Điều 13".
    # Lệch khỏi yêu cầu review (4 đích): chuỗi thật còn "Điều 9" ở vế trước → 5.
    text = (
        "a) Chủ xe kê khai giấy khai đăng ký xe theo quy định tại Điều 9 "
        "Thông tư này, nhận mã hồ sơ đăng ký xe trực tuyến, lịch hẹn giải "
        "quyết hồ sơ do cổng dịch vụ công thông báo qua tin nhắn điện thoại "
        "hoặc qua địa chỉ thư điện tử để làm thủ tục đăng ký xe; đưa xe đến "
        "cơ quan đăng ký xe để kiểm tra, cung cấp mã hồ sơ đăng ký xe và nộp "
        "các giấy tờ quy định tại các điều 10, 11, 12 và Điều 13 Thông tư "
        "này cho cơ quan đăng ký xe; đăng ký sử dụng dịch vụ bưu chính công "
        "ích (nếu có nhu cầu) để nhận chứng nhận đăng ký xe, biển số xe;"
    )
    position, known = cur("79/2024/TT-BCA", "14", "2", "a")
    out = parse_legal_references(text, position, known)
    assert {t.target_id for t in out} == {
        f"79/2024/TT-BCA:Điều{n}" for n in (9, 10, 11, 12, 13)
    }


def test_lowercase_dieu_list_out_of_corpus_law():
    # 13/2025/TT-BCA (nội dung trích dẫn thuộc Điều1.Khoản4) thật: 6 đích null.
    text = (
        '"8. Trách nhiệm thực hiện nhiệm vụ quy định tại các khoản 1, 2, 3, '
        "4, 5 và 6 Điều này:a) Trường hợp vụ tai nạn giao thông đường sắt "
        "không thuộc khoản 3 Điều 6 Thông tư này thuộc trách nhiệm điều tra, "
        "giải quyết của Phòng Cảnh sát giao thông nếu xác định vụ tai nạn "
        "giao thông có khả năng có dấu hiệu tội phạm được quy định tại một "
        "trong các điều 267, 268, 269, 270, 271 và 281 Bộ luật Hình sự năm "
        "2015 (sửa đổi, bổ sung năm 2017) thì "
    )
    position, known = cur("13/2025/TT-BCA", "1", "4")
    out = parse_legal_references(text, position, known)
    hs = [t for t in out if t.article in ("267", "268", "269", "270", "271", "281")]
    assert len(hs) == 6
    assert all(t.target_id is None for t in hs)
    assert all("Hình sự" in t.target_doc or "100/2015" in t.target_doc for t in hs)


def test_lowercase_dieu_nay_is_current_article():
    # 158/2024/NĐ-CP Điều11.Khoản1.Điểmb thật: "tại điều này" → Điều hiện tại.
    text = (
        "b) Xây dựng và thực hiện các nhiệm vụ bảo đảm an toàn giao thông "
        "theo quy định tại điều này;"
    )
    position, known = cur("158/2024/NĐ-CP", "11", "1", "b")
    out = parse_legal_references(text, position, known)
    assert [(t.target_id, t.resolution) for t in out] == [
        ("158/2024/NĐ-CP:Điều11", "cung_van_ban")
    ]


def test_explicit_doc_number_with_colon_typo():
    # Biến thể "số:" (lỗi gõ trong 184/2025 Điều5) vẫn là số hiệu tường minh.
    out = parse_legal_references(
        "Sửa đổi, bổ sung khoản 2 Điều 7 Nghị định số: 92/2015/NĐ-CP.",
        CurrentPosition(doc_id="184/2025/NĐ-CP"),
        {"184/2025/NĐ-CP"},
    )
    assert [(t.target_doc, t.resolution) for t in out] == [
        ("92/2015/NĐ-CP", "tuong_minh")
    ]


def test_unresolvable_item_without_clause_gives_null():
    # Nhánh "không phân giải được": "điểm b" mà vị trí hiện tại không có Khoản
    # (nguồn ở cấp Điều) → target_id null, vẫn giữ đoạn gốc. Không có mẫu thật
    # trong 168/151/336 (mọi "điểm" thật đều có khoản suy được), dùng chuỗi tổng
    # hợp tối thiểu, ghi lệch ở ## Comments.
    position, known = cur(ND168, "6")
    out = parse_legal_references("thực hiện hành vi tại điểm b;", position, known)
    assert len(out) == 1
    assert out[0].target_id is None
    assert out[0].resolution == "khong_phan_giai"
    assert out[0].span == "điểm b"


def test_vague_mention_without_numbers_yields_no_target():
    # 336 Điều25 (tiêu đề Điều) thật: "một số điều, khoản, điểm" không nêu số
    # → không sinh đích (mẫu đo bỏ sót, liệt kê ở ## Comments).
    text = (
        "Điều 25. Bãi bỏ một số điều, khoản, điểm của Nghị định số 100/2019/NĐ-CP "
        "ngày 30 tháng 12 năm 2019 của Chính phủ quy định xử phạt vi phạm hành chính "
        "trong lĩnh vực giao thông đường bộ và đường sắt được sửa đổi, bổ sung bởi "
        "Nghị định số 123/2021/NĐ-CP ngày 28 tháng 12 năm 2021 của Chính phủ, "
        "Nghị định số 168/2024/NĐ-CP ngày 26 tháng 12 năm 2024 của Chính phủ."
    )
    position, known = cur(ND336, "25")
    assert parse_legal_references(text, position, known) == []


def test_complex_exception_list_with_bare_khoan_scope():
    # 168 Điều6.Khoản10.Điểmb thật: "điểm b, …, điểm p, khoản 3" đọc là các điểm
    # của khoản 3 (phạm vi đứng cuối), không phải khoản 3 độc lập.
    text = (
        "b) Vi phạm quy định tại một trong các điểm, khoản sau của Điều này mà gây "
        "tai nạn giao thông: điểm a, điểm b, điểm c, điểm d, điểm đ khoản 1; điểm c "
        "khoản 2; "
        "điểm b, điểm g, điểm h, điểm n, điểm o, điểm p, khoản 3; điểm a, điểm c, "
        "điểm d khoản 4; điểm c, điểm d, điểm e, điểm h, điểm n, điểm o, "
        "điểm q khoản 5; "
        "điểm b khoản 7; điểm b, điểm c, điểm d khoản 9 Điều này."
    )
    position, known = cur(ND168, "6", "10", "b")
    out = parse_legal_references(text, position, known)
    got = {(t.article, t.clause, t.item) for t in out}
    assert ("6", "3", "b") in got and ("6", "3", "p") in got
    assert ("6", "3", None) not in got
    # 26 đích chi tiết + 1 đích cả Điều từ cụm mở đầu "… của Điều này".
    assert len(out) == 5 + 1 + 6 + 3 + 7 + 1 + 3 + 1
    intro = [t for t in out if t.span == "Điều này" and t.clause is None]
    assert len(intro) == 1 and intro[0].target_id == f"{ND168}:Điều6"
    assert all(t.target_id is not None for t in out)


def test_full_run_invariants_on_three_docs():
    """Chạy trên toàn bộ provision có ID của 168/151/336 (nhẹ, chỉ regex):
    mọi đích giữ đúng span/offset, resolution thuộc enum, target_id đúng dạng
    ADR-0012 hoặc null; bao phủ 4 cách phân giải có đích (khong_phan_giai = 0
    trên 3 văn bản này — không có tên văn bản lạ kèm con số, ghi ở Comments)."""
    docs = {
        ND168: "168-2024-ND-CP.vbpl.html",
        ND151: "151-2024-ND-CP.vbpl.html",
        ND336: "336-2025-ND-CP.vbpl.html",
    }
    known = set(docs)
    total = nulls = 0
    seen_res = set()
    id_re = re.compile(r"^[^:]+:Điều\d+[a-z]?(?:\.Khoản\d+[a-z]?)?(?:\.Điểm.+)?$")
    for doc, name in docs.items():
        provs = parse_vbpl_html((SOURCES / name).read_text(encoding="utf-8"))
        assert any("id" in p for p in provs)
        for p in provs:
            if "id" not in p:
                continue
            for t in parse_legal_references(
                p["text"], CurrentPosition.from_provision_id(p["id"]), known
            ):
                total += 1
                seen_res.add(t.resolution)
                assert t.resolution in RESOLUTIONS
                assert 0 <= t.start < t.end <= len(p["text"])
                assert p["text"][t.start : t.end] == t.span
                if t.target_id is None:
                    nulls += 1
                else:
                    assert id_re.match(t.target_id), t.target_id
    assert total > 1000
    assert nulls > 0
    assert {"tuong_doi", "cung_van_ban", "tuong_minh", "ten_thuong_goi"} <= seen_res


def test_find_doc_mentions_without_address_heads():
    # Lời dẫn không có đầu Điều/Khoản/Điểm vẫn nêu được văn bản (tầng lời dẫn).
    from traffic_law_chatbot.corpus.legal_address import find_doc_mentions

    assert find_doc_mentions(
        "Nghị định này quy định chi tiết một số điều và biện pháp thi hành "
        "Luật Trật tự, an toàn giao thông đường bộ bao gồm:"
    ) == [("36/2024/QH15", "name")]
    assert find_doc_mentions(
        "SỬA ĐỔI MỘT SỐ ĐIỀU CỦA THÔNG TƯ SỐ 82/2024/TT-BCA NGÀY 15/03/2025"
    ) == [("82/2024/TT-BCA", "explicit")]
    assert find_doc_mentions("Trong Thông tư này, các từ ngữ được hiểu như sau:") == []
