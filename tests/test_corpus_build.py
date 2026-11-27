"""Test dựng corpus (ticket 10 cho 168, ticket 11 cho 16 văn bản HTML + 9 văn bản
chỉ lưu): `documents.jsonl`, `provisions.jsonl`, `relations.jsonl`, nhật ký làm
sạch và manifest SHA256 file nguồn.

Cổng ở đây là cổng nghiệm thu của spec P1 (ADR-0016/0017): ID không trùng, mã Bản
corpus có ở mọi hàng, bộ lọc theo Điều có nhật ký, **không mất chữ**, hai lần dựng
byte-identical, manifest khớp file nguồn.
"""

import hashlib
import re
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

import pytest

import test_vbpl_html_parser as ticket09  # bài học: dùng lại cổng block của ticket 09

from traffic_law_chatbot.corpus import build, registry
from traffic_law_chatbot.corpus.filters import apply_filter
from traffic_law_chatbot.corpus.provision_parser import _apply_errata

pytestmark = pytest.mark.slow

BUILT_AT = date(2026, 10, 7)
COMMIT = "deadbeefcafe"
CODE = "2026-10-07@deadbeefcafe"

DOCUMENTS = registry.load_documents()
LOADED = tuple(d for d in DOCUMENTS if d.loaded)
# Cổng block-accounting của ticket 09 đọc file HTML; nhánh PDF có cổng riêng
# (`seam_gate.pdf_page_violations`, ticket 17).
HTML_LOADED = tuple(d for d in LOADED if d.parser == "vbpl_html")
DOCS_BY_ID = {d.doc_id: d for d in DOCUMENTS}
# Số Điều giữ lại sau bộ lọc theo Điều (đo trên nguồn thật, ticket 11).
FILTERED_ARTICLES = {
    "184/2025/NĐ-CP": ["Điều 27"],
    # Điều 12 sửa 79/2024/TT-BCA không được giữ: 79/2024 thuộc đơn vị 15 và nội
    # dung của nó đã nằm trong 41/VBHN-BCA được index (ADR-0002).
    "13/2025/TT-BCA": ["Điều 6", "Điều 10", "Điều 11"],
    "37/2026/TT-BCA": ["Điều 1", "Điều 2"],
    "24/2026/TT-BXD": ["Điều 8", "Điều 9"],
}


@pytest.fixture(scope="module")
def corpus(tmp_path_factory) -> dict:
    root = tmp_path_factory.mktemp("corpus")
    files = build.build_corpus(
        out_dir=root / "committed",
        local_dir=root / "local",
        built_at=BUILT_AT,
        commit=COMMIT,
    )
    return {
        "root": root,
        "files": files,
        "documents": build.read_jsonl(files["documents"]),
        "provisions": build.read_jsonl(files["provisions"]),
        "relations": build.read_jsonl(files["relations"]),
        "log": build.read_jsonl(files["log"]),
    }


def _rows() -> list[dict]:
    return build.build_rows(build.nd168_document(), built_at=BUILT_AT, commit=COMMIT)


# --- Cổng của ticket 10 (đơn vị 168) ---


def test_rows_cover_every_node_with_corpus_code():
    rows = _rows()
    assert len(rows) == 1340
    assert {row["corpus"] for row in rows} == {CODE}
    assert all(row["doc_id"] == "168/2024/NĐ-CP" for row in rows)
    ids = [row["id"] for row in rows if row["id"]]
    assert len(ids) == 1296
    assert len(set(ids)) == len(ids)
    assert [row["order"] for row in rows] == list(range(len(rows)))
    assert all(row["index"] is True for row in rows)


def test_chapter_section_metadata_attached_to_every_row():
    rows = {row["id"]: row for row in _rows() if row["id"]}
    dieu6 = rows["168/2024/NĐ-CP:Điều6"]
    assert dieu6["chapter"] == "Chương II"
    assert dieu6["chapter_title"].startswith("HÀNH VI VI PHẠM, HÌNH THỨC")
    assert dieu6["section"] == "Mục 1"
    assert dieu6["section_title"] == "VI PHẠM QUY TẮC GIAO THÔNG ĐƯỜNG BỘ"
    dieu55 = rows["168/2024/NĐ-CP:Điều55"]
    assert dieu55["chapter"] == "Chương IV"
    assert dieu55["section"] is None


def test_unnumbered_rows_keep_parent_and_null_id():
    content = [
        row
        for row in _rows()
        if row["parent"] == "168/2024/NĐ-CP:Điều55" and row["kind"] == "content"
    ]
    assert len(content) == 1
    assert content[0]["id"] is None
    assert content[0]["text"].startswith("Các Bộ trưởng, Thủ trưởng cơ quan ngang bộ")


def test_markdown_view_has_id_per_provision(tmp_path: Path):
    files = build.build_document(
        build.nd168_document(), out_dir=tmp_path, built_at=BUILT_AT, commit=COMMIT
    )
    text = files["markdown"].read_text(encoding="utf-8")
    assert text.startswith("# Nghị định 168/2024/NĐ-CP")
    assert CODE in text
    assert "`168/2024/NĐ-CP:Điều6.Khoản1`" in text
    assert "Phạt tiền từ 400.000 đồng đến 600.000 đồng" in text
    assert len(build.read_jsonl(files["provisions"])) == 1340
    bullets = [
        line.lstrip() for line in text.splitlines() if line.lstrip().startswith("- ")
    ]
    assert len(bullets) == 1340 - 12  # 12 node chapter/section là tiêu đề markdown
    assert sum(1 for line in bullets if "`" in line) == 1296


def test_two_build_identifiers_do_not_depend_on_out_dir():
    """Mã Bản corpus chỉ phụ thuộc ngày build + commit."""
    assert build.corpus_code(BUILT_AT, COMMIT) == CODE
    assert build.corpus_code(BUILT_AT, COMMIT + "0123456789") == CODE


def test_nd168_registry_document_is_the_one_used():
    assert build.nd168_document().source == DOCS_BY_ID["168/2024/NĐ-CP"].source


# --- Ticket 11: corpus của 25 văn bản HTML ---


def test_corpus_covers_every_loaded_document(corpus):
    """Mọi văn bản đã nạp đều có provision; 28 văn bản index=true (16 HTML + 12 PDF,
    ticket 17) và 9 văn bản chỉ lưu đều có mặt trong artifact."""
    rows = corpus["provisions"]
    counts = Counter(row["doc_id"] for row in rows)
    assert set(counts) == {d.doc_id for d in LOADED}
    assert len(counts) == 38
    assert sum(1 for d in LOADED if d.index) == 28
    assert len(rows) == 32040
    assert sum(1 for row in rows if row["index"]) == 26439
    assert len(corpus["documents"]) == 50
    # 53 quan hệ cấp văn bản + 724 sửa đổi/bổ sung/thay thế/bãi bỏ mức
    # provision (ticket 16) + 2628 tham chiếu chéo (ticket 15).
    assert len(corpus["relations"]) == 4947
    assert sum(1 for row in corpus["relations"] if row["level"] == "document") == 53


def test_provision_ids_are_unique_across_the_corpus(corpus):
    """ADR-0012: ID provision không trùng. Ngoại lệ duy nhất đã ghi là 09/2025/TT-BXD
    (bản gốc đánh số trùng, hậu tố `#2`)."""
    ids = [row["id"] for row in corpus["provisions"] if row["id"]]
    duplicates = [key for key, count in Counter(ids).items() if count > 1]
    assert duplicates == []
    assert len(ids) == 11879
    assert "09/2025/TT-BXD:Điều2.Khoản5#2" in set(ids)
    assert "09/2025/TT-BXD:Điều16.Khoản11#2" in set(ids)


def test_every_row_carries_corpus_code_and_document_index_flag(corpus):
    """Mã Bản corpus có ở mọi hàng; provision của văn bản index=false mang cờ kế thừa
    (chunker/index bỏ qua theo cờ này)."""
    for row in corpus["provisions"]:
        assert row["corpus"] == CODE
        assert row["index"] is DOCS_BY_ID[row["doc_id"]].index
    per_document = defaultdict(list)
    for row in corpus["provisions"]:
        per_document[row["doc_id"]].append(row["order"])
    for doc_id, orders in per_document.items():
        assert orders == list(range(len(orders))), doc_id


def test_article_filter_keeps_only_the_articles_for_the_corpus(corpus):
    """Bộ lọc theo Điều: đúng số Điều giữ lại, ghi vào `documents.jsonl` để rà soát;
    văn bản không có bộ lọc giữ nguyên."""
    rows = corpus["documents"]
    for doc_id, expected in FILTERED_ARTICLES.items():
        document = next(row for row in rows if row["doc_id"] == doc_id)
        kept = [
            row["address"]
            for row in corpus["provisions"]
            if row["doc_id"] == doc_id and row["kind"] == "article"
        ]
        assert kept == expected
        assert document["articles_kept"] == len(expected)
        assert document["articles_kept"] < document["articles_total"]
        assert document["filter"], doc_id
    for document in rows:
        if not document["loaded"] or document["filter"]:
            continue
        assert document["articles_kept"] == document["articles_total"], document[
            "doc_id"
        ]
        assert document["nodes_kept"] == document["nodes_total"]


def test_filter_scope_is_the_documents_own_units():
    """Mốc của `targets_in_corpus` là các văn bản thuộc **chính các đơn vị** của văn
    bản sửa đổi, không phải mọi văn bản đã nạp: 13/2025 (đơn vị 13/16/17) giữ Điều
    sửa 65/2024, 72/2024, 73/2024 nhưng không giữ Điều 12 sửa 79/2024 — 79/2024
    thuộc đơn vị 15 và đã nằm trong 41/VBHN-BCA được index (ADR-0002)."""
    scope = build.article_scope_numbers(DOCS_BY_ID["13/2025/TT-BCA"])
    assert "65/2024/TT-BCA" in scope
    assert "72/2024/TT-BCA" in scope
    assert "73/2024/TT-BCA" in scope
    assert "79/2024/TT-BCA" not in scope
    assert DOCS_BY_ID["79/2024/TT-BCA"].index is False
    assert "79/2024/TT-BCA" in build.article_scope_numbers(DOCS_BY_ID["37/2026/TT-BCA"])
    assert "Điều 12" not in FILTERED_ARTICLES["13/2025/TT-BCA"]


def test_filtered_nodes_are_logged_one_to_one(corpus):
    """Mỗi node bị bộ lọc bỏ có đúng một dòng nhật ký `action="filter"`, và không
    node nào được giữ lại mà lại có dòng nhật ký."""
    log = [
        entry
        for entry in corpus["log"]
        if entry["action"] == "filter" and entry["doc_id"] in FILTERED_ARTICLES
    ]
    assert Counter(entry["doc_id"] for entry in log) == {
        "184/2025/NĐ-CP": 582,
        "13/2025/TT-BCA": 179,
        "37/2026/TT-BCA": 20,
        "24/2026/TT-BXD": 217,
    }
    for doc_id in FILTERED_ARTICLES:
        document = DOCS_BY_ID[doc_id]
        nodes = build._parse(document, [])
        kept, filter_log = apply_filter(
            nodes, document.filter, build.article_scope_numbers(document)
        )
        dropped = [node for node in nodes if node not in kept]
        assert len(dropped) == len(filter_log)
        assert Counter(node["text"] for node in dropped) == Counter(
            entry["text"] for entry in filter_log
        )
        for node in dropped:
            texts = [entry["text"] for entry in log if entry["doc_id"] == doc_id]
            titles = [entry["title"] for entry in log if entry["doc_id"] == doc_id]
            assert node["text"] in texts
            if node.get("title"):
                assert node["title"] in titles
        assert all(entry["pattern"] == document.filter.pattern for entry in filter_log)


def test_no_source_block_lost_across_every_document(corpus):
    """ADR-0017 gate trên cả 25 văn bản: mọi block nguồn hoặc nằm trong node chứa nó
    (đã qua bộ lọc, hoặc bị lọc thì có dòng nhật ký), hoặc có dòng nhật ký của parser.

    Dùng lại đúng logic block-accounting của cổng ticket 09
    (`_source_blocks` + `owners` + `_apply_errata`) thay vì viết lại.
    """
    logged = defaultdict(list)
    for entry in corpus["log"]:
        logged[entry["doc_id"]].append(entry["text"])
        if entry.get("title"):
            # tiêu đề Chương/Mục là một block nguồn riêng (ticket 09)
            logged[entry["doc_id"]].append(entry["title"])
    for document in HTML_LOADED:
        name = document.source.name
        parser_log: list[dict] = []
        owners: list[dict | None] = []
        nodes = ticket09.parse_file(name, parser_log, owners)
        blocks = [
            _apply_errata(text, ticket09.doc_id_of(name))
            for text in ticket09._source_blocks(name)
        ]
        assert len(blocks) == len(owners)
        kept, filter_log = apply_filter(
            nodes, document.filter, build.article_scope_numbers(document)
        )
        assert len(kept) + len(filter_log) == len(nodes)
        kept_objects = {id(node) for node in kept}
        logged_texts = logged[document.doc_id]  # có thể rỗng: văn bản không nhiễu
        for index, text in enumerate(blocks):
            owner = owners[index]
            if owner is None:
                # parser bỏ (footer) hoặc gắn vào node bị lọc
                assert text in logged_texts, (document.doc_id, index, text[:60])
                continue
            if id(owner) not in kept_objects:
                assert text in logged_texts, (document.doc_id, index, text[:60])
                continue
            assert text == owner["text"] or text in (owner.get("title") or ""), (
                document.doc_id,
                index,
                text[:60],
            )


def test_documents_artifact_has_required_fields_and_vbhn_notes(corpus):
    """`documents.jsonl`: số hiệu, loại, tên, ngày ban hành, ngày hiệu lực, trạng
    thái, nhãn hiển thị, cờ index, đơn vị; VBHN chưa nạp và văn bản thành phần ghi
    rõ đơn vị nào dựng từ văn bản gốc cộng văn bản sửa đổi."""
    for document in corpus["documents"]:
        assert document["corpus"] == CODE
        assert document["number"] and document["label"]
        assert document["type"] in registry.TYPE_LABELS
        assert isinstance(document["index"], bool)
    loaded = [d for d in corpus["documents"] if d["loaded"]]
    # Mọi văn bản đã nạp đều thuộc một đơn vị index; văn bản chỉ để nối quan hệ
    # (160/2024, 100/2019, 35/2024/QH15, …) thì không.
    assert all(d["units"] for d in loaded)
    assert all(d["issued"] and d["effective"] and d["title"] for d in loaded)
    # `documents.jsonl` chỉ ghi `source` (một file); văn bản nhiều part (58, 51) khai
    # `sources` nên hàng artifact để `source = null` — kiểm sự tồn tại qua registry.
    by_id = {d.doc_id: d for d in DOCUMENTS}
    assert all(
        (by_id[d["doc_id"]].source or by_id[d["doc_id"]].sources)
        and d["parser"] in ("vbpl_html", "vbpl_pdf")
        for d in loaded
    )
    unloaded = [d for d in corpus["documents"] if not d["loaded"]]
    assert unloaded
    # Hàng chưa nạp: nhóm PDF khai `source` (chờ parse trên Arch, ticket 17), nhóm
    # không có file nguồn thì để trống.
    assert all(d["source"] is None or d["source"].endswith(".pdf") for d in unloaded)
    vbhn_bca = next(
        d for d in corpus["documents"] if d["doc_id"] == "14/VBHN-BCA@2025-04-26"
    )
    assert vbhn_bca["loaded"] is False
    assert vbhn_bca["consolidates"] == ["65/2024/TT-BCA", "13/2025/TT-BCA"]
    assert "không lấy được file VBHN" in vbhn_bca["status_note"]
    for doc_id in ("65/2024/TT-BCA", "73/2024/TT-BCA", "72/2024/TT-BCA"):
        row = next(d for d in corpus["documents"] if d["doc_id"] == doc_id)
        assert row["part_of"].endswith("VBHN-BCA@2025-04-26")
        assert row["part_of_loaded"] is False
    vbhn41 = next(
        d for d in corpus["documents"] if d["doc_id"] == "41/VBHN-BCA@2025-09-11"
    )
    assert vbhn41["part_of"] is None
    assert vbhn41["consolidates"] == [
        "79/2024/TT-BCA",
        "13/2025/TT-BCA",
        "51/2025/TT-BCA",
    ]
    assert vbhn41["label"].startswith("Thông tư 79/2024/TT-BCA (VBHN 41/VBHN-BCA")


def test_relations_artifact_document_level_matches_registry(corpus):
    """Quan hệ cấp văn bản lấy từ registry, có mã Bản corpus, không sinh từ text;
    quan hệ mức provision (ticket 15/16) nằm cạnh với `level` phân biệt."""
    registry_pairs = [(r.kind, r.source, r.target) for r in registry.load_relations()]
    doc_rows = [row for row in corpus["relations"] if row["level"] == "document"]
    artifact_pairs = [
        (row["kind"], row["source_doc"], row["target_doc"]) for row in doc_rows
    ]
    assert artifact_pairs == registry_pairs
    assert all(row["corpus"] == CODE for row in corpus["relations"])
    assert all(row["kind"] in registry.RELATION_KINDS for row in doc_rows)
    prov_rows = [row for row in corpus["relations"] if row["level"] == "provision"]
    assert prov_rows
    assert {row["kind"] for row in prov_rows} <= {
        "sua_doi",
        "bo_sung",
        "thay_the",
        "bai_bo",
        "tham_chieu",
    }
    assert all(row["source_id"] for row in prov_rows)


def test_provision_relation_ids_exist_in_provisions(corpus):
    """Mọi `source_id` và mọi `target_id` khác null của quan hệ mức provision
    phải có trong `provisions.jsonl` (để join không lọt)."""
    ids = {row["id"] for row in corpus["provisions"] if row["id"]}
    for row in corpus["relations"]:
        if row["level"] != "provision":
            continue
        assert row["source_id"] in ids, row["source_id"]
        assert row["target_id"] is None or row["target_id"] in ids, row["target_id"]


def test_status_via_only_lists_existing_provisions(corpus):
    """`status_via` chỉ chứa ID provision tồn tại trong artifact."""
    ids = {row["id"] for row in corpus["provisions"] if row["id"]}
    for row in corpus["provisions"]:
        assert row["status"] in ("con_hieu_luc", "bi_bai_bo", "bi_sua_doi")
        assert all(via in ids for via in row["status_via"]), row["id"]
        assert (
            row["status_inherited_from"] is None or row["status_inherited_from"] in ids
        ), row["id"]


def test_37_amendments_point_into_indexed_vbhn(corpus):
    """37/2026 sửa 79/2024 nhưng text được index là VBHN-41: quan hệ trỏ vào ID
    của VBHN-41 (ánh xạ từ registry, không cứng số hiệu) và trạng thái áp lên
    provision của VBHN."""
    prov_rows = [row for row in corpus["relations"] if row["level"] == "provision"]
    by_source = {row["source_id"]: row for row in prov_rows}
    assert (
        by_source["37/2026/TT-BCA:Điều1"]["target_id"]
        == "41/VBHN-BCA@2025-09-11:Điều3.Khoản6"
    )
    assert (
        by_source["37/2026/TT-BCA:Điều2"]["target_id"]
        == "41/VBHN-BCA@2025-09-11:Điều16.Khoản2.Điểmc"
    )
    rows = {
        row["id"]: row
        for row in corpus["provisions"]
        if row["doc_id"] == "41/VBHN-BCA@2025-09-11" and row["id"]
    }
    assert rows["41/VBHN-BCA@2025-09-11:Điều3.Khoản6"]["status"] == "bi_sua_doi"


def test_151_leadin_scope_points_at_the_law(corpus):
    """151 Điều 1 liệt kê các Điều/Khoản của Luật 36/2024 (lời dẫn nêu văn bản
    khác): 7 quan hệ trỏ `target_doc` số hiệu gốc và **giải được** sang ID provision
    của 55/VBHN-VPQH (VBHN nay đã nạp — ticket 17; trước đó `target_id` là null)."""
    got = [
        row
        for row in corpus["relations"]
        if (row.get("source_id") or "").startswith("151/2024/NĐ-CP:Điều1.")
    ]
    assert len(got) == 7
    assert {row["target_doc"] for row in got} == {"36/2024/QH15"}
    ids = {row["id"] for row in corpus["provisions"] if row["id"]}
    targets = {row["target_id"] for row in got}
    assert None not in targets
    assert targets <= ids
    assert all(target.startswith("55/VBHN-VPQH@2026-03-23:") for target in targets)


def test_artifact_null_id_rows_extract_without_crash():
    """Hàng artifact có khóa `"id": null` (content/table/annex/chapter, khác
    parser là thiếu khóa) không làm `extract_cross_references` sập."""
    from traffic_law_chatbot.corpus.cross_references import (
        extract_cross_references,
    )

    document = DOCS_BY_ID["168/2024/NĐ-CP"]
    rows = build.build_rows(document, built_at=BUILT_AT, commit=COMMIT)
    nulls = [row for row in rows if row["id"] is None]
    assert nulls
    assert {row["kind"] for row in nulls} >= {"content", "chapter"}
    assert all("id" in row for row in nulls)  # khóa tồn tại, giá trị null
    ids = {row["id"] for row in rows if row["id"]}
    out = extract_cross_references(
        rows,
        doc_id=document.doc_id,
        target_index={document.doc_id: ids},
    )
    assert out


def test_two_corpus_builds_are_byte_identical(tmp_path: Path):
    """Hai lần dựng liên tiếp cho artifact byte-identical (ADR-0009)."""
    first = build.build_corpus(
        out_dir=tmp_path / "a",
        local_dir=tmp_path / "a-local",
        built_at=BUILT_AT,
        commit=COMMIT,
    )
    second = build.build_corpus(
        out_dir=tmp_path / "b",
        local_dir=tmp_path / "b-local",
        built_at=BUILT_AT,
        commit=COMMIT,
    )
    for name in ("documents", "provisions", "relations", "log", "sources"):
        assert first[name].read_bytes() == second[name].read_bytes(), name
    markdown_a = sorted((tmp_path / "a-local").glob("*.md"))
    markdown_b = sorted((tmp_path / "b-local").glob("*.md"))
    assert len(markdown_a) == len(markdown_b) == 38
    for a, b in zip(markdown_a, markdown_b, strict=True):
        assert a.name == b.name
        assert a.read_bytes() == b.read_bytes()


def test_sources_manifest_matches_every_source_file(corpus):
    """`sources.sha256` phủ đủ file nguồn (65 file, kể cả PDF của ticket 17) và khớp
    hash hiện tại của từng file."""
    lines = corpus["files"]["sources"].read_text(encoding="utf-8").splitlines()
    parsed = {}
    for line in lines:
        digest, path = re.split(r"  ", line, maxsplit=1)
        parsed[path] = digest
    on_disk = {
        str(path.relative_to(build._REPO_ROOT)): hashlib.sha256(
            path.read_bytes()
        ).hexdigest()
        for path in registry.sources_dir().rglob("*")
        if path.is_file()
    }
    assert parsed == on_disk
    assert len(parsed) == 65


def test_markdown_views_written_for_every_loaded_document(corpus):
    """Bản markdown xem sinh được cho mọi văn bản đã nạp (không commit)."""
    local = corpus["root"] / "local"
    files = sorted(path.name for path in local.glob("*.md"))
    assert len(files) == 38
    assert "168-2024-NĐ-CP.md" in files
    assert "41-VBHN-BCA@2025-09-11.md" in files
    for path in local.glob("*.md"):
        text = path.read_text(encoding="utf-8")
        assert text.startswith("# ")
        assert CODE in text


def test_no_truncated_target_doc_in_relations(corpus):
    """Số hiệu gãy ở gạch nối ("TT- BGTVT", 72/2025) phải khớp trọn: không quan
    hệ nào mang `target_doc` cụt kết thúc bằng "-" (trước sửa: 81)."""
    bad = [
        row
        for row in corpus["relations"]
        if (row.get("target_doc") or "").endswith("-")
    ]
    assert bad == []


def test_index_false_loaded_targets_keep_valid_target_id(corpus):
    """Đích `index=false` nhưng đã nạp giữ `target_id` kiểm chứng được
    (72/2025 → 36/2024/TT-BGTVT: 62 dòng, 60 valid vào VBHN-29 đã nạp, 2 null
    là đích phụ lục đúng note). Cơ chế fallback khi VBHN chưa parse được khóa
    riêng ở `test_fallback_to_original_space_when_indexed_doc_unparsed`
    (test_amendments); bước nạp index (ticket 18/19) tự bỏ qua ID không có
    trong chunk index."""
    got = [
        row
        for row in corpus["relations"]
        if row.get("target_doc") == "36/2024/TT-BGTVT"
        and row["level"] == "provision"
        and row["kind"] != "tham_chieu"
    ]
    assert len(got) == 62
    assert sum(1 for row in got if row["target_id"] is not None) == 60
    assert all(row["detail"] == "phu_luc" for row in got if row["target_id"] is None)
    sua = [row for row in got if row["kind"] == "sua_doi"]
    assert len(sua) == 4
    assert all(row["target_id"] is not None for row in sua)


def test_build_document_keeps_default_status_but_corpus_computes_it(corpus, tmp_path):
    """Hợp đồng quyết định 3 (lượt 1b): dựng lẻ một văn bản giữ trạng thái mặc
    định (không thấy quan hệ ngoài văn bản); dựng cả corpus thì cùng văn bản
    đó có trạng thái thật. Đường dựng chuẩn là `build_corpus`."""
    files = build.build_document(
        build.nd168_document(), out_dir=tmp_path, built_at=BUILT_AT, commit=COMMIT
    )
    single = build.read_jsonl(files["provisions"])
    assert single
    assert all(row["status"] == "con_hieu_luc" for row in single)
    corp = [row for row in corpus["provisions"] if row["doc_id"] == "168/2024/NĐ-CP"]
    assert any(row["status"] != "con_hieu_luc" for row in corp)


def test_bare_letter_list_resolves_to_enclosing_clause(corpus):
    """47/2024 Điều21.Khoản1.Điểmi: 'điểm b, c, d, đ, e, g khoản này' thuộc khoản
    bao — 6 target_id thật (trước sửa: null + note "không có trong" sai)."""
    by_span = {
        row.get("span"): row
        for row in corpus["relations"]
        if row.get("source_id") == "47/2024/TT-BGTVT:Điều21.Khoản1.Điểmi"
    }
    assert set(by_span) >= {"điểm b", "c", "d", "đ", "e", "g", "khoản 5"}
    for letter in ("b", "c", "d", "đ", "e", "g"):
        span = "điểm b" if letter == "b" else letter
        assert by_span[span]["target_id"] == (
            f"47/2024/TT-BGTVT:Điều21.Khoản1.Điểm{letter}"
        )


def test_bare_letter_inventory_unchanged_only_validity_flips(corpus):
    """Danh sách điểm trần còn null đều trung thực: 4 ca "không có trong" (địa
    chỉ tường minh nhưng provision không tồn tại, vd 71/2025-Điều56.Điểmb trỏ
    khoản 1 Điều 10) + 10 ca "ngoài corpus" (văn bản đích không có trong corpus,
    vd 62/2026→75/2024; loại khác, không thuộc phạm vi sửa này)."""
    nulls = [
        row
        for row in corpus["relations"]
        if row["kind"] == "tham_chieu"
        and row["target_id"] is None
        and re.fullmatch(r"[a-zđ]", row.get("span") or "")
    ]
    assert len(nulls) == 14
    assert sum(1 for row in nulls if "không có trong" in (row["note"] or "")) == 4
    assert sum(1 for row in nulls if "ngoài corpus" in (row["note"] or "")) == 10
    # Inventory ổn định: sửa chỉ đổi validity, không thêm/xóa quan hệ.
    assert sum(1 for row in corpus["relations"] if row["kind"] == "tham_chieu") == (
        3835
    )


def test_documents_artifact_lists_source_files_in_part_order(corpus):
    """Quyết định 1e: `documents.jsonl` có trường `sources` (danh sách tệp theo
    thứ tự part, rỗng khi văn bản chỉ có một tệp); `source` giữ nguyên nghĩa
    cũ (một file duy nhất). Ticket 20 nạp PostgreSQL cần trường này."""
    by_id = {d["doc_id"]: d for d in corpus["documents"]}
    assert by_id["58/VBHN-BXD@2026-07-02"]["sources"] == [
        "docs/corpus/sources/58-VBHN-BXD.congbao-p1.pdf",
        "docs/corpus/sources/58-VBHN-BXD.congbao-p2.pdf",
    ]
    assert by_id["51/2024/TT-BGTVT"]["sources"] == [
        f"docs/corpus/sources/51-2024-TT-BGTVT.congbao-p{i}.pdf" for i in (1, 2, 3, 4)
    ]
    assert by_id["58/VBHN-BXD@2026-07-02"]["source"] is None
    assert by_id["168/2024/NĐ-CP"]["sources"] == []
    assert (
        by_id["168/2024/NĐ-CP"]["source"]
        == "docs/corpus/sources/168-2024-ND-CP.vbpl.html"
    )
