# Test trích xuất tham chiếu chéo (ticket 15, phần trích xuất).
#
# Quy ước test-audit: mỗi test kiểm hành vi quan sát được qua seam công khai
# (`extract_cross_references`, `build_index_map`) trên provision thật do parser
# HTML hiện có sinh ra; đáp án do agent đối chiếu với nguồn. Không sửa parser,
# registry hay build để cho qua.
import functools
from pathlib import Path

from traffic_law_chatbot.corpus.cross_references import (
    build_index_map,
    extract_cross_references,
)
from traffic_law_chatbot.corpus.registry import load_documents, load_relations
from traffic_law_chatbot.corpus.vbpl_html_parser import parse_vbpl_html

SOURCES = Path(__file__).resolve().parent.parent / "docs" / "corpus" / "sources"

ND168 = "168/2024/NĐ-CP"
ND151 = "151/2024/NĐ-CP"


@functools.lru_cache(maxsize=None)
def provisions(doc: str, filename: str) -> tuple:
    return tuple(parse_vbpl_html((SOURCES / filename).read_text(encoding="utf-8"), doc))


@functools.lru_cache(maxsize=None)
def index_of(*docs: str) -> dict:
    return {d: target_ids(d, _FILENAME[d]) for d in docs}


_FILENAME = {
    ND168: "168-2024-ND-CP.vbpl.html",
    ND151: "151-2024-ND-CP.vbpl.html",
    "65/2024/TT-BCA": "65-2024-TT-BCA.vbpl.html",
    "79/2024/TT-BCA": "79-2024-TT-BCA.vbpl.html",
}


@functools.lru_cache(maxsize=None)
def target_ids(doc: str, filename: str) -> frozenset:
    return frozenset(p["id"] for p in provisions(doc, filename) if "id" in p)


def test_index_map_from_registry():
    # Review ticket 14: số hiệu gốc → ID đang index lấy từ registry, không cứng.
    mapping = build_index_map(load_documents(), load_relations())
    assert mapping["36/2024/QH15"] == "55/VBHN-VPQH@2026-03-23"
    assert mapping["35/2024/QH15"] == "49/VBHN-VPQH@2026-03-17"
    assert mapping["168/2024/NĐ-CP"] == "168/2024/NĐ-CP"
    assert "15/2012/QH13" not in mapping


def test_common_name_resolves_through_registry_to_indexed_doc():
    # Review ticket 14: "khoản 1 Điều 64 của Luật Trật tự…" → tên → số gốc
    # 36/2024/QH15 → văn bản đang index 55/VBHN-VPQH@2026-03-23 (registry);
    # target_doc hiển thị số hiệu gốc. VBHN chưa parse (PDF) nên target_id null.
    from traffic_law_chatbot.corpus.registry import load_documents, load_relations

    index_map = build_index_map(load_documents(), load_relations())
    assert index_map["36/2024/QH15"] == "55/VBHN-VPQH@2026-03-23"
    node = next(
        p
        for p in provisions(ND168, _FILENAME[ND168])
        if p.get("id") == f"{ND168}:Điều20.Khoản6.Điểmd"
    )
    rels = extract_cross_references(
        [node],
        doc_id=ND168,
        target_index={ND168: target_ids(ND168, _FILENAME[ND168])},
        index_map=index_map,
    )
    assert len(rels) == 1
    assert rels[0].target_id is None
    assert rels[0].target_doc == "36/2024/QH15"
    assert rels[0].resolution == "ten_thuong_goi"


def test_index_map_keeps_same_doc_targets():
    # index_map không đổi đích cùng văn bản (168→168 qua registry).
    from traffic_law_chatbot.corpus.registry import load_documents, load_relations

    index_map = build_index_map(load_documents(), load_relations())
    assert index_map["168/2024/NĐ-CP"] == "168/2024/NĐ-CP"
    nodes = [
        p
        for p in provisions(ND168, _FILENAME[ND168])
        if p.get("id") == f"{ND168}:Điều6.Khoản16.Điểmb"
    ]
    plain = extract_cross_references(
        nodes,
        doc_id=ND168,
        target_index=index_of(ND168),
    )
    mapped = extract_cross_references(
        nodes,
        doc_id=ND168,
        target_index=index_of(ND168),
        index_map=index_map,
    )
    assert [(r.target_id) for r in mapped] == [(r.target_id) for r in plain]
    assert all(r.target_id is not None for r in mapped)


def test_out_of_corpus_target_gives_null():
    # 336 Điều3.Khoản5 thật ("khoản 2 Điều 28 Luật Xử lý vi phạm hành chính"):
    # ngoài corpus → null, giữ số hiệu gốc, không dùng mở rộng bằng chứng.
    node = next(
        p
        for p in provisions("336/2025/NĐ-CP", "336-2025-ND-CP.vbpl.html")
        if p.get("id") == "336/2025/NĐ-CP:Điều3.Khoản5"
    )
    rels = extract_cross_references(
        [node],
        doc_id="336/2025/NĐ-CP",
        target_index={
            "336/2025/NĐ-CP": target_ids("336/2025/NĐ-CP", "336-2025-ND-CP.vbpl.html")
        },
    )
    assert [(r.target_id, r.target_doc) for r in rels] == [(None, "15/2012/QH13")]


def test_amendment_directives_are_skipped():
    # Chỉ thị sửa đổi (động từ đầu câu) thuộc ticket 16, không thành tham chiếu:
    # 168 Điều52 toàn Khoản/Điểm động từ → 0 quan hệ; 151 Điều38.Điểmb liệt kê
    # bãi bỏ (không động từ đầu) → tham_chieu null ngoài corpus.
    rels52 = extract_cross_references(
        [
            p
            for p in provisions(ND168, _FILENAME[ND168])
            if (p.get("id") or "").startswith(f"{ND168}:Điều52")
        ],
        doc_id=ND168,
        target_index=index_of(ND168),
    )
    assert rels52 == []
    node38b = next(
        p
        for p in provisions(ND151, "151-2024-ND-CP.vbpl.html")
        if p.get("id") == f"{ND151}:Điều38.Khoản2.Điểmb"
    )
    rels38 = extract_cross_references(
        [node38b],
        doc_id=ND151,
        target_index=index_of(ND151),
    )
    assert rels38 and all(r.target_id is None for r in rels38)
    assert {r.target_doc for r in rels38} == {"10/2020/NĐ-CP"}


def _extract238_no16():
    return extract_cross_references(
        list(provisions("238/2026/NĐ-CP", "238-2026-ND-CP.vbpl.html")),
        doc_id="238/2026/NĐ-CP",
        target_index={ND168: target_ids(ND168, _FILENAME[ND168])},
    )


def _extract238_with16():
    from traffic_law_chatbot.corpus.amendments import extract_amendment_relations

    am16 = extract_amendment_relations(
        list(provisions("238/2026/NĐ-CP", "238-2026-ND-CP.vbpl.html")),
        amending_doc="238/2026/NĐ-CP",
        target_doc=ND168,
        target_ids=target_ids(ND168, _FILENAME[ND168]),
        known_docs={ND168, "238/2026/NĐ-CP"},
    )
    return extract_cross_references(
        list(provisions("238/2026/NĐ-CP", "238-2026-ND-CP.vbpl.html")),
        doc_id="238/2026/NĐ-CP",
        target_index={ND168: target_ids(ND168, _FILENAME[ND168])},
        amend_relations=am16,
    )


def test_chapter_title_scopes_quotes_without_amend_relations():
    # Không có quan hệ ticket 16, nội dung trích dẫn vẫn không rò về văn bản
    # sửa đổi: tiêu đề Chương I (238 sửa 168) cho đích 168; vị trí Điều unknowns
    # nên đích null. (Tầng Chương của bài học ticket 16 vòng 3.)
    rels = _extract238_no16()
    got = [
        r
        for r in rels
        if r.context == "noi_dung_sua_doi" and r.source_id.endswith("Điều7.Khoản4")
    ]
    assert got
    assert {r.target_doc for r in got} == {ND168}
    assert all(r.target_id is None for r in got)


def test_quoted_ref_resolves_per_amended_provision():
    # 238 Điều7.Khoản4 trích '"c) … khoản 8, khoản 8a Điều này …"': có quan hệ
    # ticket 16 (đích 168:Điều20.Khoản10.Điểmc) → "Điều này" là Điều 20/168,
    # khoản 8 đích hợp lệ (khoản 8a mới bổ sung nên null trung thực).
    rels = _extract238_with16()
    got = {
        (r.span, r.target_id)
        for r in rels
        if r.source_id.endswith("Điều7.Khoản4") and r.context == "noi_dung_sua_doi"
    }
    assert ("khoản 8", f"{ND168}:Điều20.Khoản8") in got
    assert ("khoản 8a", None) in {(s, t) for s, t in got}


def test_quoted_ref_second_case():
    # 238 Điều10.Khoản2 trích '"4. … khoản 3, khoản 3a Điều này …"' → Điều 29/168
    # theo đích sửa đổi (khoản 3a chưa tồn tại nên null).
    rels = _extract238_with16()
    got = {
        (r.span, r.target_id)
        for r in rels
        if r.source_id.endswith("Điều10.Khoản2") and r.context == "noi_dung_sua_doi"
    }
    assert (f"{ND168}:Điều29.Khoản3") in {t for _, t in got}


def test_quoted_law_name_keeps_original_display():
    # Tên luật trong trích dẫn ("khoản 1 Điều 54 Luật TTATGTĐB", 238-Điều10.Khoản1)
    # → số hiệu gốc, null (VBHN chưa parse).
    rels = _extract238_with16()
    got = [r for r in rels if r.source_id.endswith("Điều10.Khoản1")]
    assert [(r.target_id, r.target_doc) for r in got] == [(None, "36/2024/QH15")]


def test_quoted_nghi_dinh_nay_means_amended_doc():
    # "khoản 8a Điều 20 của Nghị định này" trong trích 238-Điều11.Khoản2 →
    # "Nghị định này" là 168 (văn bản bị sửa), không phải 238.
    rels = _extract238_with16()
    got = [r for r in rels if r.source_id.endswith("Điều11.Khoản2")]
    assert got and all(r.target_doc == ND168 for r in got)
    assert all(r.context == "noi_dung_sua_doi" for r in got)


def test_ban_hanh_quyet_dinh_is_not_a_directive():
    # Hồi quy quét bỏ sót: 158 Điều23.Khoản11.Điểma ("Ban hành quyết định và thu
    # hồi phù hiệu … theo quy định tại khoản 10 Điều này, điểm d khoản 7 Điều 21")
    # là quy định nội dung → tham chiếu giữ lại; ngược lại 184 Điều18.Khoản4
    # ("Ban hành kèm theo … mẫu M04") là phát hành annex → bỏ qua.
    node = next(
        p
        for p in provisions("158/2024/NĐ-CP", "158-2024-ND-CP.vbpl.html")
        if p.get("id") == "158/2024/NĐ-CP:Điều23.Khoản11.Điểma"
    )
    rels = extract_cross_references(
        [node],
        doc_id="158/2024/NĐ-CP",
        target_index={
            "158/2024/NĐ-CP": target_ids("158/2024/NĐ-CP", "158-2024-ND-CP.vbpl.html")
        },
    )
    assert {(r.span, r.target_id) for r in rels} == {
        ("khoản 10", "158/2024/NĐ-CP:Điều23.Khoản10"),
        ("điểm d", "158/2024/NĐ-CP:Điều21.Khoản7.Điểmd"),
    }
    annex = next(
        p
        for p in provisions("184/2025/NĐ-CP", "184-2025-ND-CP.vbpl.html")
        if p.get("id") == "184/2025/NĐ-CP:Điều18.Khoản4"
    )
    assert (
        extract_cross_references(
            [annex],
            doc_id="184/2025/NĐ-CP",
            target_index={},
        )
        == []
    )


def test_lead_in_scope_resolves_to_named_doc():
    # LỖI ticket 15: 151 Điều 1 có lời dẫn "…Luật Trật tự…bao gồm:", các Khoản
    # 1–7 ("Điều 6 về …", "Khoản 3 Điều 7 …") đều là Điều/Khoản của LUẬT
    # (36/2024/QH15), không phải của 151 (151 chỉ có 39 Điều, không có Điều 46).
    # Trước sửa: Khoản1 → 151:Điều6 và Khoản4 → 151:Điều35.Khoản5 (giả hợp lệ).
    rels = extract_cross_references(
        list(provisions(ND151, _FILENAME[ND151])),
        doc_id=ND151,
        target_index=index_of(ND151),
    )
    got = [r for r in rels if r.source_id.startswith(f"{ND151}:Điều1.Khoản")]
    assert len(got) == 7
    assert {r.target_doc for r in got} == {"36/2024/QH15"}
    assert all(r.target_id is None for r in got)
    assert all(r.resolution == "tuong_doi" for r in got)


def test_basic_same_doc_reference():
    # 168 Điều6.Khoản16.Điểmb thật ("điểm h khoản 5; khoản 6; … Điều này"):
    # đích cùng văn bản, tách nguyên tử, span/offset đúng text nguồn.
    rels = extract_cross_references(
        list(provisions(ND168, _FILENAME[ND168])),
        doc_id=ND168,
        target_index=index_of(ND168),
    )
    got = [r for r in rels if r.source_id == f"{ND168}:Điều6.Khoản16.Điểmb"]
    assert {(r.span, r.target_id) for r in got} == {
        ("điểm h", f"{ND168}:Điều6.Khoản5.Điểmh"),
        ("khoản 6", f"{ND168}:Điều6.Khoản6"),
        ("điểm b", f"{ND168}:Điều6.Khoản7.Điểmb"),
        ("điểm b", f"{ND168}:Điều6.Khoản9.Điểmb"),
        ("điểm c", f"{ND168}:Điều6.Khoản9.Điểmc"),
        ("điểm d", f"{ND168}:Điều6.Khoản9.Điểmd"),
    }
    assert all(r.kind == "tham_chieu" and r.context == "binh_thuong" for r in got)
    node = next(
        p
        for p in provisions(ND168, _FILENAME[ND168])
        if p.get("id") == got[0].source_id
    )
    for r in got:
        assert node["text"][r.start : r.end] == r.span


def test_broken_hyphen_chapter_title_resolves_full_doc():
    # 72/2025 Chương III: "…THÔNG TƯ SỐ 41/2024/TT- BGTVT…" (nguồn gõ đứt ở
    # gạch nối): tham chiếu tương đối trong Điều10 phải trỏ vào số hiệu đủ
    # (không kèm amend_relations để đi đúng đường tiêu đề Chương).
    provs = list(provisions("72/2025/TT-BXD", "72-2025-TT-BXD.vbpl.html"))
    own = {p.get("id") for p in provs if p.get("id")}
    rels = extract_cross_references(
        provs, doc_id="72/2025/TT-BXD", target_index={"72/2025/TT-BXD": own}
    )
    got = [r for r in rels if r.source_id == "72/2025/TT-BXD:Điều10.Khoản1"]
    scoped = [r for r in got if r.span != "Điều 77"]  # "Điều 77" là tham chiếu
    # Luật thật (đích khác, đúng); còn lại theo tiêu đề Chương III.
    assert scoped
    assert all(r.target_doc == "41/2024/TT-BGTVT" for r in scoped)
    assert all(not (r.target_doc or "").endswith("-") for r in got)
