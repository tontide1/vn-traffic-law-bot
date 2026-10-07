# Test trích xuất quan hệ sửa đổi/bổ sung/thay thế/bãi bỏ (ticket 16).
#
# Quy ước test-audit: mỗi test kiểm hành vi quan sát được qua seam công khai
# (`extract_amendment_relations`, `infer_provision_status`) trên CHUỖI THẬT do
# parser HTML hiện có sinh ra từ văn bản sửa đổi; đáp án do agent đối chiếu với
# nguồn (văn bản sửa đổi + văn bản đích). Không sửa parser để cho qua.
import functools
import re
from pathlib import Path

from traffic_law_chatbot.corpus.amendments import (
    extract_amendment_relations,
    infer_provision_status,
)
from traffic_law_chatbot.corpus.vbpl_html_parser import parse_vbpl_html

SOURCES = Path(__file__).resolve().parent.parent / "docs" / "corpus" / "sources"

# Cụm trích "…" trong chỉ thị (cũ/mới); test dùng regex riêng, độc lập với code.
_QUOTED_RE = re.compile('“(.+?)”|"(.+?)"')

# Ngoại lệ tường minh của kiểm "cụm cũ phải có trong đích": hiện trống.
# (Vòng 2 từng liệt 7 đích 37-Điều5; vòng 3 chứng minh cả Điều 3–6 thuộc 82/2024
# và 02/2018 nên toàn bộ null ngoài corpus — kiểm này bỏ qua null. Giữ cơ chế
# để ca mới rơi vào là đỏ ngay.)
QUOTE_CHECK_EXCEPTIONS = {}

ND168 = "168/2024/NĐ-CP"
ND151 = "151/2024/NĐ-CP"
TT65 = "65/2024/TT-BCA"
TT79 = "79/2024/TT-BCA"


@functools.lru_cache(maxsize=None)
def provisions(doc: str, filename: str) -> tuple:
    return tuple(parse_vbpl_html((SOURCES / filename).read_text(encoding="utf-8"), doc))


@functools.lru_cache(maxsize=None)
def target_ids(doc: str, filename: str) -> frozenset:
    return frozenset(p["id"] for p in provisions(doc, filename) if "id" in p)


def ids168() -> frozenset:
    return target_ids(ND168, "168-2024-ND-CP.vbpl.html")


def prov238() -> tuple:
    return provisions("238/2026/NĐ-CP", "238-2026-ND-CP.vbpl.html")


def extract238(**kwargs) -> list:
    return extract_amendment_relations(
        list(prov238()),
        amending_doc="238/2026/NĐ-CP",
        target_doc=ND168,
        target_ids=ids168(),
        known_docs={ND168, "238/2026/NĐ-CP"},
        **kwargs,
    )


def test_sua_doi_diem_with_title_scope():
    # 238 Điều1 (tiêu đề: "khoản 3 Điều 3") + Khoản1 "Sửa đổi, bổ sung điểm i
    # như sau:" → đích 168:Điều3.Khoản3.Điểmi (đối chiếu NĐ 238 + NĐ 168).
    rels = extract238()
    got = [(r.kind, r.target_id) for r in rels if r.source_id.endswith("Điều1.Khoản1")]
    assert got == [("sua_doi", f"{ND168}:Điều3.Khoản3.Điểmi")]


def test_title_self_number_is_not_a_target():
    # Hồi quy: "Điều 3. Sửa đổi, bổ sung điểm b khoản 8 Điều 13" — "Điều 3" là
    # số của chính Điều sửa đổi, không phải đích (đích là 168:Điều13.Khoản8.Điểmb).
    rels = extract238()
    got = [(r.kind, r.target_id) for r in rels if r.source_id.endswith("Điều3")]
    assert [r for r in rels if r.target_id == f"{ND168}:Điều3"] == []
    assert ("sua_doi", f"{ND168}:Điều13.Khoản8.Điểmb") in [
        (r.kind, r.target_id) for r in rels if r.source_id.endswith("Điều3")
    ]
    assert got == [("sua_doi", f"{ND168}:Điều13.Khoản8.Điểmb")]


def test_bo_sung_new_targets_anchor_not_new():
    # 238 Điều2.Khoản1 "Bổ sung khoản 1a vào trước khoản 1" (tiêu đề: Điều 6) →
    # đích là provision neo 168:Điều6.Khoản1 đang tồn tại (khoản 1a chưa có ID).
    rels = extract238()
    got = [r for r in rels if r.source_id.endswith("Điều2.Khoản1")]
    assert [(r.kind, r.target_id) for r in got] == [
        ("bo_sung", f"{ND168}:Điều6.Khoản1")
    ]
    assert got[0].detail.startswith("moi_vao_truoc")
    assert "1a" in got[0].detail


def test_bo_sung_new_article_body_adds_no_bogus_targets():
    # 238 Điều18 (tiêu đề: bổ sung khoản 3, 4 vào sau khoản 2 Điều 53): nội dung
    # mới (content "3. …", Khoản4) chứa tham chiếu chéo ("điểm n khoản 5 Điều 20")
    # KHÔNG được thành quan hệ sửa đổi; chỉ một neo 168:Điều53.Khoản2.
    rels = extract238()
    got = [r for r in rels if r.source_id.split(":")[1].startswith("Điều18")]
    assert [(r.kind, r.target_id) for r in got] == [
        ("bo_sung", f"{ND168}:Điều53.Khoản2")
    ]


def test_thay_the_cum_tu_multiple_targets():
    # 238 Điều19.Khoản11 'Thay thế cụm từ A bằng cụm từ B tại điểm q, điểm r
    # khoản 3 Điều 3; …' → mỗi provision một quan hệ thay_the/cum_tu.
    rels = extract238()
    got = [r for r in rels if r.source_id.endswith("Điều19.Khoản11")]
    assert len(got) >= 2
    assert all(r.kind == "thay_the" and r.detail == "cum_tu" for r in got)
    assert all(r.target_id is not None for r in got)
    assert f"{ND168}:Điều3.Khoản3.Điểmq" in {r.target_id for r in got}


def test_bo_cum_tu_is_thay_the_not_bai_bo():
    # 238 Điều19.Khoản12 'Bỏ cụm từ "…" tại điểm b, điểm d khoản 7 Điều 32, cụm
    # từ "điểm e, điểm g khoản 7;" tại điểm đ khoản 18 Điều 32' → provision vẫn
    # tồn tại (bị sửa), KHÔNG phải bi_bai_bo. Địa chỉ nằm TRONG cụm từ trích
    # ("điểm e, điểm g khoản 7") không được thành đích.
    rels = extract238()
    got = [r for r in rels if r.source_id.endswith("Điều19.Khoản12")]
    assert {(r.kind, r.target_id) for r in got} == {
        ("thay_the", f"{ND168}:Điều32.Khoản7.Điểmb"),
        ("thay_the", f"{ND168}:Điều32.Khoản7.Điểmd"),
        ("thay_the", f"{ND168}:Điều32.Khoản18.Điểmđ"),
    }
    assert all(r.detail == "cum_tu" for r in got)


def test_title_only_whole_article_replacement():
    # 238 Điều13 "Sửa đổi, bổ sung Điều 42" + toàn bộ nội dung mới (Khoản1… không
    # động từ) → một quan hệ theo đúng động từ tiêu đề, đích 168:Điều42.
    rels = extract238()
    got = [r for r in rels if r.source_id == "238/2026/NĐ-CP:Điều13"]
    assert [(r.kind, r.target_id) for r in got] == [("sua_doi", f"{ND168}:Điều42")]
    assert got[0].origin == "tieu_de"


def test_title_only_clause_target_other_doc():
    # 37/2026 Điều1 "Sửa đổi, bổ sung khoản 6 Điều 3" + nội dung trích → đích
    # 79/2024/TT-BCA:Điều3.Khoản6 (đối chiếu TT 37 + TT 79).
    rels = extract_amendment_relations(
        list(provisions("37/2026/TT-BCA", "37-2026-TT-BCA.vbpl.html")),
        amending_doc="37/2026/TT-BCA",
        target_doc=TT79,
        target_ids=target_ids(TT79, "79-2024-TT-BCA.vbpl.html"),
        known_docs={TT79, "37/2026/TT-BCA"},
    )
    got = [r for r in rels if r.source_id == "37/2026/TT-BCA:Điều1"]
    assert [(r.kind, r.target_id) for r in got] == [("sua_doi", f"{TT79}:Điều3.Khoản6")]


VBHN41 = "41/VBHN-BCA@2025-09-11"


def test_index_map_remaps_target_to_indexed_doc():
    # 37/2026 sửa 79/2024 nhưng text được index là VBHN-41: qua `index_map`
    # (lấy từ registry, không cứng số hiệu) đích phải trỏ vào ID của VBHN-41,
    # `target_doc` giữ số hiệu gốc để hiển thị.
    from traffic_law_chatbot.corpus.cross_references import build_index_map
    from traffic_law_chatbot.corpus.registry import load_documents, load_relations

    index_map = build_index_map(load_documents(), load_relations())
    assert index_map["79/2024/TT-BCA"] == VBHN41  # từ registry, không cứng
    ids41 = target_ids(VBHN41, "41-VBHN-BCA.bocongan.html")
    rels = extract_amendment_relations(
        list(provisions("37/2026/TT-BCA", "37-2026-TT-BCA.vbpl.html")),
        amending_doc="37/2026/TT-BCA",
        target_doc=TT79,
        target_ids=ids41,
        targets_by_doc={VBHN41: ids41},
        index_map=index_map,
        known_docs={TT79, "37/2026/TT-BCA", VBHN41},
    )
    by_source = {r.source_id: r for r in rels}
    assert by_source["37/2026/TT-BCA:Điều1"].target_id == (f"{VBHN41}:Điều3.Khoản6")
    assert by_source["37/2026/TT-BCA:Điều2"].target_id == (
        f"{VBHN41}:Điều16.Khoản2.Điểmc"
    )
    assert all(r.target_doc == TT79 for r in rels if r.target_id is not None)


def test_broken_hyphen_chapter_title_resolves_full_doc():
    # 72/2025 Chương I: "…THÔNG TƯ SỐ 36/2024/TT- BGTVT…" (nguồn gõ đứt ở gạch
    # nối): Điều1.Khoản1 "Sửa đổi điểm d khoản 2 Điều 38" phải trỏ vào số hiệu
    # đủ, và ID kiểm chứng được trên văn bản đã nạp.
    rels = extract_amendment_relations(
        list(provisions("72/2025/TT-BXD", "72-2025-TT-BXD.vbpl.html")),
        amending_doc="72/2025/TT-BXD",
        target_doc="36/2024/TT-BGTVT",
        target_ids=target_ids("36/2024/TT-BGTVT", "36-2024-TT-BGTVT.vbpl.html"),
        known_docs={"72/2025/TT-BXD", "36/2024/TT-BGTVT"},
    )
    got = [r for r in rels if r.source_id == "72/2025/TT-BXD:Điều1.Khoản1"]
    assert [(r.kind, r.target_doc, r.target_id) for r in got] == [
        (
            "sua_doi",
            "36/2024/TT-BGTVT",
            "36/2024/TT-BGTVT:Điều38.Khoản2.Điểmd",
        )
    ]


def test_broken_hyphen_does_not_swallow_next_word():
    # Ca âm: "TT-" đứt mà sau là chữ thường thì dừng ở "TT", không nuốt từ tiếp.
    from traffic_law_chatbot.corpus.amendments import _explicit_doc

    doc = _explicit_doc(
        "SỬA ĐỔI MỘT SỐ ĐIỀU CỦA THÔNG TƯ SỐ 41/2024/TT- như đã nêu",
        "72/2025/TT-BXD",
    )
    assert "như" not in (doc or "")
    assert doc == "41/2024/TT"


def test_fallback_to_original_space_when_indexed_doc_unparsed():
    # Quyết định 5 (cơ chế, không phụ thuộc registry đã nạp VBHN nào):
    # `index_map` trỏ 36/2024 về VBHN-29 nhưng VBHN chưa có tập ID (không có
    # trong `targets_by_doc`) thì fallback về số hiệu gốc, giữ link valid trên
    # text hiện có thay vì null oan.
    rels = extract_amendment_relations(
        list(provisions("72/2025/TT-BXD", "72-2025-TT-BXD.vbpl.html")),
        amending_doc="72/2025/TT-BXD",
        target_doc="36/2024/TT-BGTVT",
        target_ids=target_ids("36/2024/TT-BGTVT", "36-2024-TT-BGTVT.vbpl.html"),
        targets_by_doc={},
        index_map={"36/2024/TT-BGTVT": "29/VBHN-BXD@2026-06-12"},
        known_docs={"72/2025/TT-BXD", "36/2024/TT-BGTVT"},
    )
    got = [r for r in rels if r.source_id == "72/2025/TT-BXD:Điều1.Khoản1"]
    assert [(r.kind, r.target_doc, r.target_id) for r in got] == [
        (
            "sua_doi",
            "36/2024/TT-BGTVT",
            "36/2024/TT-BGTVT:Điều38.Khoản2.Điểmd",
        )
    ]


def test_thay_the_body_lists_each_target():
    # 37 Điều5 (Chương II → 82/2024): 9 đích đều ngoài corpus (82/2024), null —
    # KHÔNG được ghép vào tập ID của 79 (lỗi lặng lẽ: trước đây 7 cái hiện
    # "hợp lệ" của 79).
    rels = extract_amendment_relations(
        list(provisions("37/2026/TT-BCA", "37-2026-TT-BCA.vbpl.html")),
        amending_doc="37/2026/TT-BCA",
        target_doc=TT79,
        target_ids=target_ids(TT79, "79-2024-TT-BCA.vbpl.html"),
        known_docs={TT79, "37/2026/TT-BCA"},
    )
    got = [r for r in rels if r.source_id == "37/2026/TT-BCA:Điều5"]
    assert len(got) == 9
    assert {r.target_doc for r in got} == {"82/2024/TT-BCA"}
    assert all(r.target_id is None for r in got)
    assert all("ngoài corpus" in r.note for r in got)


def test_explicit_doc_in_title_and_annex_fallback():
    # 105 Điều4 nêu đích "Thông tư số 65/2024/TT-BCA" trong tiêu đề; Khoản1 thay
    # cụm từ có địa chỉ, Khoản2 bãi bỏ Phụ lục/biểu mẫu → đích annex null.
    rels = extract_amendment_relations(
        list(provisions("105/2026/TT-BCA", "105-2026-TT-BCA.vbpl.html")),
        amending_doc="105/2026/TT-BCA",
        target_doc=TT65,
        target_ids=target_ids(TT65, "65-2024-TT-BCA.vbpl.html"),
        known_docs={TT65, "105/2026/TT-BCA"},
    )
    k1 = [r for r in rels if r.source_id.endswith("Điều4.Khoản1")]
    assert len(k1) == 1 and k1[0].target_doc == "65/2024/TT-BCA"
    assert k1[0].target_id is not None and k1[0].detail == "cum_tu"
    k2 = [r for r in rels if r.source_id.endswith("Điều4.Khoản2")]
    assert len(k2) == 1 and k2[0].target_id is None and k2[0].detail == "phu_luc"


def test_out_of_corpus_target_gives_null_no_status_change():
    # 184 Điều3 (tiêu đề nêu NĐ 05/2003) + Khoản1 "Bổ sung khoản 6, khoản 7 vào
    # sau khoản 5 Điều 8" → neo ngoài corpus, target_id null, không đổi trạng
    # thái văn bản nào trong corpus.
    rels = extract_amendment_relations(
        list(provisions("184/2025/NĐ-CP", "184-2025-ND-CP.vbpl.html")),
        amending_doc="184/2025/NĐ-CP",
        target_doc=ND151,
        target_ids=target_ids(ND151, "151-2024-ND-CP.vbpl.html"),
        known_docs={ND151, "184/2025/NĐ-CP"},
    )
    got = [r for r in rels if r.source_id.endswith("Điều3.Khoản1")]
    assert [(r.kind, r.target_id) for r in got] == [("bo_sung", None)]
    assert got[0].target_doc == "05/2003/NĐ-CP"
    status = infer_provision_status(
        ND151, list(target_ids(ND151, "151-2024-ND-CP.vbpl.html")), got
    )
    assert all(
        v == {"status": "con_hieu_luc", "via": [], "inherited_from": None}
        for v in status.values()
    )


def test_184_dieu27_mixed_kinds_to_151():
    # 184 Điều27: sua_doi tên Điều, bai_bo khoản+Điều, thay_the cụm từ.
    rels = extract_amendment_relations(
        list(provisions("184/2025/NĐ-CP", "184-2025-ND-CP.vbpl.html")),
        amending_doc="184/2025/NĐ-CP",
        target_doc=ND151,
        target_ids=target_ids(ND151, "151-2024-ND-CP.vbpl.html"),
        known_docs={ND151, "184/2025/NĐ-CP"},
    )
    by_source = {}
    for r in rels:
        by_source.setdefault(r.source_id.split(":")[1], []).append(r)
    assert by_source["Điều27.Khoản1"][0].target_id == f"{ND151}:Điều7"
    assert by_source["Điều27.Khoản1"][0].detail == "ten"
    assert {(r.kind, r.target_id) for r in by_source["Điều27.Khoản7.Điểmb"]} == {
        ("bai_bo", f"{ND151}:Điều6.Khoản3"),
        ("bai_bo", f"{ND151}:Điều8"),
    }


def test_status_bai_bo_wins_and_links_source():
    # 238 Điều19.Khoản17 bãi bỏ 4 điểm 168 Điều32.Khoản17 → bi_bai_bo + via.
    rels = extract238()
    status = infer_provision_status(ND168, list(ids168()), rels)
    st = status[f"{ND168}:Điều32.Khoản17.Điểmd"]
    assert st == {
        "status": "bi_bai_bo",
        "via": ["238/2026/NĐ-CP:Điều19.Khoản17"],
        "inherited_from": None,
    }
    assert status[f"{ND168}:Điều3.Khoản3.Điểmi"] == {
        "status": "bi_sua_doi",
        "via": ["238/2026/NĐ-CP:Điều1.Khoản1"],
        "inherited_from": None,
    }


def test_status_bo_sung_new_leaves_anchor_alive():
    # Bổ sung khoản mới không sửa text neo → neo giữ con_hieu_luc.
    rels = extract238()
    status = infer_provision_status(ND168, list(ids168()), rels)
    assert status[f"{ND168}:Điều6.Khoản1"] == {
        "status": "con_hieu_luc",
        "via": [],
        "inherited_from": None,
    }
    untouched = [k for k, v in status.items() if v["status"] == "con_hieu_luc"]
    assert len(untouched) < len(status)  # có provision bị tác động thật


def test_explicit_doc_with_colon_typo_resolves():
    # 184 Điều5 tiêu đề "Nghị định số: 92/2015/NĐ-CP" (lỗi gõ nguồn): đích là
    # 92/2015 (ngoài corpus, null), KHÔNG rơi nhầm về 151 (hồi quy).
    rels = extract_amendment_relations(
        list(provisions("184/2025/NĐ-CP", "184-2025-ND-CP.vbpl.html")),
        amending_doc="184/2025/NĐ-CP",
        target_doc=ND151,
        target_ids=target_ids(ND151, "151-2024-ND-CP.vbpl.html"),
        known_docs={ND151, "184/2025/NĐ-CP"},
    )
    got = [r for r in rels if r.source_id.endswith("Điều5.Khoản7")]
    assert [(r.kind, r.target_id, r.target_doc) for r in got] == [
        ("sua_doi", None, "92/2015/NĐ-CP")
    ]


def test_bo_sung_sau_without_vao_targets_anchor():
    # 184 Điều8.Khoản4 "Bổ sung khoản 6 và khoản 7 sau khoản 5 Điều 5" (thiếu
    # "vào"): một quan hệ neo, đích ngoài corpus.
    rels = extract_amendment_relations(
        list(provisions("184/2025/NĐ-CP", "184-2025-ND-CP.vbpl.html")),
        amending_doc="184/2025/NĐ-CP",
        target_doc=ND151,
        target_ids=target_ids(ND151, "151-2024-ND-CP.vbpl.html"),
        known_docs={ND151, "184/2025/NĐ-CP"},
    )
    got = [r for r in rels if r.source_id.endswith("Điều8.Khoản4")]
    assert [(r.kind, r.target_id, r.target_doc) for r in got] == [
        ("bo_sung", None, "19/2018/NĐ-CP")
    ]


def test_status_inherits_to_children_of_whole_target():
    # LỖI 1: 238 Điều7.Khoản1 thay toàn văn 168 Điều20.Khoản5 → mọi Điểm con
    # (kể cả Điểm không nêu đích danh như Điểma) cùng bi_sua_doi, via giữ nguồn,
    # inherited_from phân biệt con kế thừa.
    rels = extract238()
    status = infer_provision_status(ND168, list(ids168()), rels)
    assert status[f"{ND168}:Điều20.Khoản5"] == {
        "status": "bi_sua_doi",
        "via": ["238/2026/NĐ-CP:Điều7.Khoản1"],
        "inherited_from": None,
    }
    child = status[f"{ND168}:Điều20.Khoản5.Điểma"]
    assert child["status"] == "bi_sua_doi"
    assert "238/2026/NĐ-CP:Điều7.Khoản1" in child["via"]
    assert child["inherited_from"] == f"{ND168}:Điều20.Khoản5"


def test_status_inherits_bai_bo_to_children():
    # LỖI 1: 236 Điều16.Khoản4 bãi bỏ 151 Điều18 → các Khoản con bi_bai_bo.
    rels = extract_amendment_relations(
        list(provisions("236/2026/NĐ-CP", "236-2026-ND-CP.vbpl.html")),
        amending_doc="236/2026/NĐ-CP",
        target_doc=ND151,
        target_ids=target_ids(ND151, "151-2024-ND-CP.vbpl.html"),
        known_docs={ND151, "236/2026/NĐ-CP"},
    )
    status = infer_provision_status(
        ND151, list(target_ids(ND151, "151-2024-ND-CP.vbpl.html")), rels
    )
    assert status[f"{ND151}:Điều18"]["status"] == "bi_bai_bo"
    for n in ("1", "2", "8"):
        child = status[f"{ND151}:Điều18.Khoản{n}"]
        assert child["status"] == "bi_bai_bo", n
        assert child["inherited_from"] == f"{ND151}:Điều18"


def test_status_phrase_insertion_marks_target_modified():
    # LỖI 2: 238 Điều19.Khoản5 chèn cụm từ vào 168 Điều14.Khoản6.Điểma → đích
    # bi_sua_doi (không còn con_hieu_luc như bổ sung provision mới).
    rels = extract238()
    hit = [r for r in rels if r.source_id.endswith("Điều19.Khoản5")]
    assert len(hit) == 1 and hit[0].detail.startswith("cum_tu_vao_truoc")
    status = infer_provision_status(ND168, list(ids168()), rels)
    assert status[f"{ND168}:Điều14.Khoản6.Điểma"]["status"] == "bi_sua_doi"


def test_status_new_provision_keeps_anchor_alive():
    # Bổ sung khoản 8a (238 Điều7.Khoản3, detail moi_vao_sau) không đổi text neo.
    rels = extract238()
    hit = [r for r in rels if r.source_id.endswith("Điều7.Khoản3")]
    assert len(hit) == 1 and hit[0].detail.startswith("moi_vao_sau")
    status = infer_provision_status(ND168, list(ids168()), rels)
    assert status[f"{ND168}:Điều20.Khoản8"] == {
        "status": "con_hieu_luc",
        "via": [],
        "inherited_from": None,
    }


def test_old_phrase_present_in_target_subtree():
    """Mọi quan hệ thay_the/cum_tu có đích: ít nhất một cụm trích của chỉ thị
    phải có trong text đích hoặc con cháu đích (kể cả content). Ngoại lệ tường
    minh ở QUOTE_CHECK_EXCEPTIONS (giữ quan hệ + note, không bỏ)."""
    pairs = [
        (
            "238/2026/NĐ-CP",
            "238-2026-ND-CP.vbpl.html",
            ND168,
            "168-2024-ND-CP.vbpl.html",
        ),
        (
            "236/2026/NĐ-CP",
            "236-2026-ND-CP.vbpl.html",
            ND151,
            "151-2024-ND-CP.vbpl.html",
        ),
        (
            "105/2026/TT-BCA",
            "105-2026-TT-BCA.vbpl.html",
            TT65,
            "65-2024-TT-BCA.vbpl.html",
        ),
        (
            "37/2026/TT-BCA",
            "37-2026-TT-BCA.vbpl.html",
            TT79,
            "79-2024-TT-BCA.vbpl.html",
        ),
        (
            "184/2025/NĐ-CP",
            "184-2025-ND-CP.vbpl.html",
            ND151,
            "151-2024-ND-CP.vbpl.html",
        ),
    ]
    checked = 0
    for amending_doc, amending_file, target_doc, target_file in pairs:
        amending = list(provisions(amending_doc, amending_file))
        by_id = {p.get("id"): p for p in amending}
        targets = [p for p in provisions(target_doc, target_file)]
        known = {amending_doc, target_doc}
        tids = {p["id"] for p in targets if "id" in p}
        rels = extract_amendment_relations(
            amending,
            amending_doc=amending_doc,
            target_doc=target_doc,
            target_ids=tids,
            known_docs=known,
        )
        for relation in rels:
            if not (
                relation.kind == "thay_the"
                and relation.detail == "cum_tu"
                and relation.target_id
            ):
                continue
            checked += 1
            phrases = [
                a or b for a, b in _QUOTED_RE.findall(by_id[relation.source_id]["text"])
            ]
            if not phrases and relation.origin == "noi_dung":
                doc_part, addr_part = relation.source_id.split(":")
                art = doc_part + ":" + addr_part.split(".")[0]
                phrases = [
                    a or b
                    for p in amending
                    if p["kind"] == "content"
                    and (p.get("parent") or "").startswith(art)
                    for a, b in _QUOTED_RE.findall(p["text"])
                ]
            subtree = [
                q["text"]
                for q in targets
                if q.get("id") == relation.target_id
                or (q.get("id") or "").startswith(relation.target_id + ".")
                or q.get("parent") == relation.target_id
                or (q.get("parent") or "").startswith(relation.target_id + ".")
            ]
            key = (relation.source_id, relation.target_id)
            if not phrases or not any(
                phrase.casefold() in text.casefold()
                for phrase in phrases
                for text in subtree
            ):
                assert key in QUOTE_CHECK_EXCEPTIONS, key
    assert checked == 48  # số quan hệ thay_the/cum_tu có đích trên 5 văn bản


def test_chapter_title_overrides_pair_default_doc():
    # 37/2026 có 3 Chương sửa 3 Thông tư khác nhau: Điều 1–2 (Chương I) → 79;
    # Điều 3 (Chương II) → 82/2024 (ngoài corpus, null); Điều 6 (Chương III) →
    # 02/2018 (null). Tiêu đề Chương thắng mặc định của cặp.
    rels = extract_amendment_relations(
        list(provisions("37/2026/TT-BCA", "37-2026-TT-BCA.vbpl.html")),
        amending_doc="37/2026/TT-BCA",
        target_doc=TT79,
        target_ids=target_ids(TT79, "79-2024-TT-BCA.vbpl.html"),
        known_docs={TT79, "37/2026/TT-BCA"},
    )
    by_article = {}
    for r in rels:
        by_article.setdefault(r.source_id.split(":")[1].split(".")[0], []).append(r)
    assert [(r.kind, r.target_id) for r in by_article["Điều1"]] == [
        ("sua_doi", f"{TT79}:Điều3.Khoản6")
    ]
    assert {r.target_doc for r in by_article["Điều3"]} == {"82/2024/TT-BCA"}
    assert all(r.target_id is None for r in by_article["Điều3"])
    assert {r.target_doc for r in by_article["Điều6"]} == {"02/2018/TT-BCA"}
    assert all(r.target_id is None for r in by_article["Điều6"])


def test_chapter_scoped_article_body_resolves_to_chapter_doc():
    # 37 Điều5 (Chương II): mọi đích mang target_doc 82/2024, null ngoài corpus —
    # không được ghép vào tập ID của 79 (lỗi lặng lẽ trước đây).
    rels = extract_amendment_relations(
        list(provisions("37/2026/TT-BCA", "37-2026-TT-BCA.vbpl.html")),
        amending_doc="37/2026/TT-BCA",
        target_doc=TT79,
        target_ids=target_ids(TT79, "79-2024-TT-BCA.vbpl.html"),
        known_docs={TT79, "37/2026/TT-BCA"},
    )
    got = [r for r in rels if r.source_id == "37/2026/TT-BCA:Điều5"]
    assert len(got) == 9
    assert {r.target_doc for r in got} == {"82/2024/TT-BCA"}
    assert all(r.target_id is None for r in got)


def test_status_79_has_exactly_two_modified():
    # Sau sửa đích theo Chương: 79 chỉ còn 2 provision bi_sua_doi (từ Điều 1–2).
    rels = extract_amendment_relations(
        list(provisions("37/2026/TT-BCA", "37-2026-TT-BCA.vbpl.html")),
        amending_doc="37/2026/TT-BCA",
        target_doc=TT79,
        target_ids=target_ids(TT79, "79-2024-TT-BCA.vbpl.html"),
        known_docs={TT79, "37/2026/TT-BCA"},
    )
    status = infer_provision_status(
        TT79, list(target_ids(TT79, "79-2024-TT-BCA.vbpl.html")), rels
    )
    assert {k for k, v in status.items() if v["status"] != "con_hieu_luc"} == {
        f"{TT79}:Điều3.Khoản6",
        f"{TT79}:Điều16.Khoản2.Điểmc",
    }


def test_bosung_phrase_multiple_anchors():
    # LỖI 3 (omp): một chỉ thị "Bổ sung cụm từ … tại A; B; C" cho MỖI neo một
    # quan hệ (trước đây chỉ neo đầu). Chuỗi thật 238 Điều19.
    rels = extract238()
    cases = {
        "Điều19.Khoản2": {
            f"{ND168}:Điều6.Khoản2.Điểma",
            f"{ND168}:Điều6.Khoản5.Điểmg",
            f"{ND168}:Điều7.Khoản1.Điểme",
            f"{ND168}:Điều8.Khoản6.Điểmh",
        },
        "Điều19.Khoản3": {
            f"{ND168}:Điều6.Khoản5.Điểmi",
            f"{ND168}:Điều7.Khoản6.Điểmb",
            f"{ND168}:Điều8.Khoản6.Điểmd",
        },
        "Điều19.Khoản4": {
            f"{ND168}:Điều6.Khoản7.Điểmc",
            f"{ND168}:Điều8.Khoản6.Điểmb",
        },
        "Điều19.Khoản6": {
            f"{ND168}:Điều20.Khoản6.Điểmd",
            f"{ND168}:Điều21.Khoản5.Điểmb",
        },
    }
    for source_suffix, expect in cases.items():
        got = {
            r.target_id
            for r in rels
            if r.source_id.endswith(source_suffix) and r.detail.startswith("cum_tu_vao")
        }
        assert got == expect, source_suffix
        kinds = {r.kind for r in rels if r.source_id.endswith(source_suffix)}
        assert kinds == {"bo_sung"}


def test_bosung_two_new_phrases_split():
    # 238 Điều19.Khoản8 có HAI cụm mới (vào trước "Điều 29" và "; khoản 9a" vào
    # sau "điểm n khoản 7", cùng neo 168:Điều47.Khoản3.Điểmh) → 2 quan hệ.
    rels = extract238()
    got = [r for r in rels if r.source_id.endswith("Điều19.Khoản8")]
    assert {(r.target_id, r.detail.split(":")[0]) for r in got} == {
        (f"{ND168}:Điều47.Khoản3.Điểmh", "cum_tu_vao_truoc"),
        (f"{ND168}:Điều47.Khoản3.Điểmh", "cum_tu_vao_sau"),
    }


def test_bosung_236_khoan1_second_anchor():
    # 236 Điều16.Khoản1 "…tại khoản 4 Điều 1, Điều 27" → cả Điều27.
    rels = extract_amendment_relations(
        list(provisions("236/2026/NĐ-CP", "236-2026-ND-CP.vbpl.html")),
        amending_doc="236/2026/NĐ-CP",
        target_doc=ND151,
        target_ids=target_ids(ND151, "151-2024-ND-CP.vbpl.html"),
        known_docs={ND151, "236/2026/NĐ-CP"},
    )
    got = {r.target_id for r in rels if r.source_id.endswith("Điều16.Khoản1")}
    assert got == {f"{ND151}:Điều1.Khoản4", f"{ND151}:Điều27"}


def test_out_of_pair_doc_note_is_out_of_corpus():
    # VIỆC A (vòng 3): 37 Điều3 neo 82/2024 (không thuộc cặp 37↔79, không có tập
    # ID) → note "đích ngoài corpus (82/2024/TT-BCA)", KHÔNG khẳng định neo
    # không tồn tại.
    rels = extract_amendment_relations(
        list(provisions("37/2026/TT-BCA", "37-2026-TT-BCA.vbpl.html")),
        amending_doc="37/2026/TT-BCA",
        target_doc=TT79,
        target_ids=target_ids(TT79, "79-2024-TT-BCA.vbpl.html"),
        known_docs={TT79, "37/2026/TT-BCA"},
    )
    got = [r for r in rels if r.source_id.endswith("Điều3")]
    assert len(got) == 1 and got[0].target_id is None
    assert got[0].target_doc == "82/2024/TT-BCA"
    assert got[0].note == "đích ngoài corpus (82/2024/TT-BCA)"


def test_targets_by_doc_validates_per_doc():
    # Một văn bản sửa đổi nhiều đích (13/2025 sửa 65, 72, 73): tập ID theo từng
    # văn bản đích; target_id chỉ đặt khi thuộc tập của ĐÚNG văn bản đích.
    provs13 = list(provisions("13/2025/TT-BCA", "13-2025-TT-BCA.vbpl.html"))
    ids65 = target_ids("65/2024/TT-BCA", "65-2024-TT-BCA.vbpl.html")
    ids72 = target_ids("72/2024/TT-BCA", "72-2024-TT-BCA.vbpl.html")
    ids73 = target_ids("73/2024/TT-BCA", "73-2024-TT-BCA.vbpl.html")
    rels = extract_amendment_relations(
        provs13,
        amending_doc="13/2025/TT-BCA",
        target_doc="65/2024/TT-BCA",
        target_ids=ids65,
        targets_by_doc={
            "65/2024/TT-BCA": ids65,
            "72/2024/TT-BCA": ids72,
            "73/2024/TT-BCA": ids73,
        },
    )
    assert rels
    for r in rels:
        if r.target_id is not None:
            assert r.target_id in (ids65 | ids72 | ids73), (r.source_id, r.target_id)
            assert r.target_id.startswith(r.target_doc + ":")


def test_bai_bo_list_gives_atomic_targets():
    # 238 Điều19.Khoản17 "Bãi bỏ điểm d, điểm đ, điểm e, điểm g khoản 17 Điều 32"
    # → 4 quan hệ bai_bo, đích 168 (đối chiếu NĐ 238 + NĐ 168).
    rels = extract238()
    got = {
        (r.kind, r.target_id) for r in rels if r.source_id.endswith("Điều19.Khoản17")
    }
    assert got == {
        ("bai_bo", f"{ND168}:Điều32.Khoản17.Điểm{x}") for x in ("d", "đ", "e", "g")
    }
