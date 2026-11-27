"""Test áp trạng thái hiệu lực ở bước dựng index BM25 (ticket 18, ADR-0002 addendum).

Giao diện trạng thái của ticket 16 nằm trên dòng provision: `status` ∈
{con_hieu_luc, bi_bai_bo, bi_sua_doi}, `status_via`, `status_inherited_from`; thiếu
`status` ⇒ còn hiệu lực. Chunker **không** đọc trạng thái (ADR-0016).
"""

import functools
from datetime import date

import pytest

from pathlib import Path

from traffic_law_chatbot.corpus import build, registry
from traffic_law_chatbot.corpus.amendments import (
    extract_amendment_relations,
    infer_provision_status,
)
from traffic_law_chatbot.corpus.chunker import chunk_document
from traffic_law_chatbot.corpus.vbpl_html_parser import parse_vbpl_html
from traffic_law_chatbot.retrieval.chunk_index import (
    STATUS_AMENDED,
    STATUS_LIVE,
    STATUS_REPEALED,
    ChunkIndex,
    apply_status,
    provision_status,
)

pytestmark = pytest.mark.slow

BUILT_AT = date(2026, 10, 7)
COMMIT = "deadbeefcafe"
SOURCES = Path(__file__).resolve().parent.parent / "docs" / "corpus" / "sources"
DOCS = {doc.doc_id: doc for doc in registry.load_documents()}

ROWS_FIXTURE = [
    {"id": "D:Điều1", "doc_id": "D", "kind": "article", "parent": None,
     "order": 0, "text": "Điều 1. Thử nghiệm", "index": True},
    {"id": "D:Điều1.Khoản1", "doc_id": "D", "kind": "clause", "parent": "D:Điều1",
     "order": 1, "text": "1. Khoản bị bãi bỏ", "index": True,
     "status": STATUS_REPEALED},
    {"id": "D:Điều1.Khoản2", "doc_id": "D", "kind": "clause", "parent": "D:Điều1",
     "order": 2, "text": "2. Khoản bị sửa đổi", "index": True,
     "status": STATUS_AMENDED, "status_via": ["E:Điều9"]},
    {"id": "D:Điều1.Khoản3", "doc_id": "D", "kind": "clause", "parent": "D:Điều1",
     "order": 3, "text": "3. Khoản còn hiệu lực", "index": True},
    {"id": "D2:Điều1", "doc_id": "D2", "kind": "article", "parent": None,
     "order": 0, "text": "Điều 1. Chỉ lưu", "index": False},
]

def _chunk(chunk_id: str, doc_id: str, body: str, *, part: str | None = None) -> dict:
    """Chunk tổng hợp đúng hình dạng chunker sinh (header + body + text + n_tokens)."""
    header = "Điều 1. Thử nghiệm" if doc_id == "D" else "Điều 1. Chỉ lưu"
    return {
        "chunk_id": chunk_id,
        "provision_id": chunk_id.removesuffix("#tail"),
        "doc_id": doc_id,
        "header": header,
        "body": body,
        "text": f"{header}\n{body}",
        "n_tokens": 10,
        "part": part,
        "kind": "clause",
        "clause_id": None,
        "chapter": None,
        "chapter_title": None,
        "section": None,
        "section_title": None,
        "footnotes": [],
    }


CHUNKS_FIXTURE = [
    _chunk("D:Điều1.Khoản1", "D", "1. Khoản bị bãi bỏ"),
    _chunk("D:Điều1.Khoản1#tail", "D", "1. Khoản bị bãi bỏ (kết)", part="tail"),
    _chunk("D:Điều1.Khoản2", "D", "2. Khoản bị sửa đổi"),
    _chunk("D:Điều1.Khoản3", "D", "3. Khoản còn hiệu lực"),
    _chunk("D2:Điều1", "D2", "Điều 1. Chỉ lưu"),
]


# --- Lọc theo trạng thái (fixture nhỏ / bảng) ---


def test_missing_status_means_in_force():
    assert provision_status({"status": None}) == STATUS_LIVE
    assert provision_status({}) == STATUS_LIVE
    assert provision_status({"status": STATUS_REPEALED}) == STATUS_REPEALED


def test_repealed_chunks_and_their_tail_are_not_indexed():
    """Provision bị bãi bỏ không vào index; `#tail` cùng `provision_id` cũng không."""
    kept, stats = apply_status(CHUNKS_FIXTURE, ROWS_FIXTURE)
    kept_ids = {chunk["chunk_id"] for chunk in kept}
    assert "D:Điều1.Khoản1" not in kept_ids
    assert "D:Điều1.Khoản1#tail" not in kept_ids
    assert "D2:Điều1" not in kept_ids  # văn bản index=false không vào index
    assert kept_ids == {"D:Điều1.Khoản2", "D:Điều1.Khoản3"}
    assert stats["dropped_repealed"] == 2
    assert stats["dropped_not_indexed_document"] == 1
    assert stats["chunks_out"] == 2


def test_amended_chunk_keeps_via_links_and_live_chunk_is_plain():
    kept, stats = apply_status(CHUNKS_FIXTURE, ROWS_FIXTURE)
    amended = next(c for c in kept if c["chunk_id"] == "D:Điều1.Khoản2")
    assert amended["status"] == STATUS_AMENDED
    assert amended["via"] == ["E:Điều9"]
    live = next(c for c in kept if c["chunk_id"] == "D:Điều1.Khoản3")
    assert live["status"] == STATUS_LIVE and live["via"] == []
    assert stats["amended"] == 1 and stats["live"] == 1


def test_index_is_not_built_from_repealed_text():
    """Truy vấn đúng câu chữ của provision bị bãi bỏ không trả về chunk nào."""
    index = ChunkIndex.build(CHUNKS_FIXTURE, rows=ROWS_FIXTURE)
    hits = index.search("Khoản bị bãi bỏ", k=5)
    assert all(chunk["chunk_id"] != "D:Điều1.Khoản1" for chunk, _ in hits)
    assert all(chunk["status"] != STATUS_REPEALED for chunk, _ in hits)
    assert len(index.chunks) == 2


def test_mixed_index_flag_in_one_document_raises():
    """Cờ `index` là của cả văn bản: dòng cùng `doc_id` mà lệch cờ ⇒ `raise`
    (không `or`-ghép thành "được index" — lỗi người khai registry)."""
    rows = [
        {"id": "D:Điều1", "doc_id": "D", "kind": "article", "parent": None,
         "order": 0, "text": "Điều 1", "index": True},
        {"id": "D:Điều1.Khoản1", "doc_id": "D", "kind": "clause",
         "parent": "D:Điều1", "order": 1, "text": "1. x", "index": False},
    ]
    with pytest.raises(ValueError, match="cờ `index` không nhất quán"):
        apply_status([_chunk("D:Điều1.Khoản1", "D", "1. x")], rows)


def test_repealed_multiline_lines_are_cut_inside_a_split_chunk():
    """Khoản bị bãi bỏ **nhiều dòng** nằm trong chunk tách `~n`: cắt ĐÚNG từng dòng
    đã bãi bỏ (khớp nguyên dòng), giữ các dòng còn sống, ghi `repealed_payload`.

    Ca thật tương ứng: lá vượt trần bị tách `~n` và một Khoản trong đó bị bãi bỏ
    (62/2026 Điều 6, 236/2026 Điều 13); `#tail` cùng `provision_id` đã có test riêng.
    """
    repealed_text = "2. Khoản bị bãi bỏ dòng một\ndòng hai của khoản bị bãi bỏ"
    rows = [
        {"id": "D:Điều1", "doc_id": "D", "kind": "article", "parent": None,
         "order": 0, "text": "Điều 1", "index": True},
        {"id": "D:Điều1.Khoản1", "doc_id": "D", "kind": "clause",
         "parent": "D:Điều1", "order": 1, "text": "1. Khoản còn sống",
         "index": True},
        {"id": "D:Điều1.Khoản2", "doc_id": "D", "kind": "clause",
         "parent": "D:Điều1", "order": 2, "text": repealed_text,
         "index": True, "status": STATUS_REPEALED,
         "status_via": ["E:Điều9"]},
    ]
    split_chunk = _chunk(
        "D:Điều1~1",
        "D",
        f"1. Khoản còn sống\n{repealed_text}",
        part="split",
    )
    # Chunker thật giữ `provision_id` của node gốc cho mọi phần `~n` (chỉ `chunk_id`
    # mang hậu tố) — `_chunk` chỉ bỏ `#tail` nên phải đặt lại ở đây.
    split_chunk["provision_id"] = "D:Điều1"
    kept, stats = apply_status([split_chunk], rows)
    assert len(kept) == 1
    chunk = kept[0]
    assert chunk["part"] == "split"
    assert "1. Khoản còn sống" in chunk["body"]
    for line in repealed_text.splitlines():
        assert line not in chunk["text"]
    assert chunk["repealed_payload"] == ["D:Điều1.Khoản2"]
    assert stats["trimmed"] == 1 and stats["trimmed_lines"] == 2
    index = ChunkIndex.build([split_chunk], rows=rows)
    hits = index.search("dòng hai của khoản bị bãi bỏ", k=5)
    assert all("dòng hai của khoản bị bãi bỏ" not in c["text"] for c, _ in hits)


def test_ancestor_repeal_drops_every_descendant_chunk():
    rows = [
        {"id": "D:Điều1", "doc_id": "D", "kind": "article", "parent": None,
         "order": 0, "text": "Điều 1", "index": True, "status": STATUS_REPEALED},
        {"id": "D:Điều1.Khoản1", "doc_id": "D", "kind": "clause",
         "parent": "D:Điều1", "order": 1, "text": "1. x", "index": True},
        {"id": "D:Điều1.Khoản1.Điểma", "doc_id": "D", "kind": "item",
         "parent": "D:Điều1.Khoản1", "order": 2, "text": "a) y", "index": True},
    ]
    chunks = [
        _chunk("D:Điều1.Khoản1", "D", "1. x"),
        _chunk("D:Điều1.Khoản1.Điểma", "D", "a) y"),
    ]
    kept, stats = apply_status(chunks, rows)
    assert kept == []
    assert stats["dropped_repealed"] == 2


def test_all_payload_repealed_drops_parent_chunk_and_partial_repeal_trims():
    """Khoản mà **mọi** Điểm con bị bãi bỏ thì chunk của Khoản cũng bỏ (chỉ còn Lời
    dẫn rỗng nghĩa); nếu còn Điểm sống thì **cắt text Điểm đã bãi bỏ** khỏi chunk
    (không đưa nguyên văn điều đã bãi bỏ vào index) và ghi `repealed_payload`."""
    rows = [
        {"id": "D:Điều1", "doc_id": "D", "kind": "article", "parent": None,
         "order": 0, "text": "Điều 1", "index": True},
        {"id": "D:Điều1.Khoản1", "doc_id": "D", "kind": "clause",
         "parent": "D:Điều1", "order": 1, "text": "1. Danh sách:", "index": True},
        {"id": "D:Điều1.Khoản1.Điểma", "doc_id": "D", "kind": "item",
         "parent": "D:Điều1.Khoản1", "order": 2, "text": "a) x", "index": True,
         "status": STATUS_REPEALED},
        {"id": "D:Điều1.Khoản1.Điểmb", "doc_id": "D", "kind": "item",
         "parent": "D:Điều1.Khoản1", "order": 3, "text": "b) y", "index": True,
         "status": STATUS_REPEALED},
    ]
    # Chunk của Khoản chứa **cả** hai Điểm (Điểm a chưa bị tách chunk riêng) → cắt
    # được đúng dòng của Điểm a, phần còn lại là Điểm b.
    chunks = [_chunk("D:Điều1.Khoản1", "D", "a) x\nb) y")]
    kept, stats = apply_status(chunks, rows)
    assert kept == []
    assert stats["dropped_repealed"] == 1 and stats["dropped_repealed_payload"] == 1

    rows[3]["status"] = STATUS_LIVE  # Điểm b sống lại
    kept, stats = apply_status(chunks, rows)
    # Chunk của Điểm a (bị bãi bỏ) biến mất; chunk của Khoản được giữ nhưng Điểm a
    # đã bị cắt khỏi thân, `repealed_payload` ghi lại ID đã cắt.
    assert [chunk["chunk_id"] for chunk in kept] == ["D:Điều1.Khoản1"]
    assert kept[0]["repealed_payload"] == ["D:Điều1.Khoản1.Điểma"]
    assert "a) x" not in kept[0]["body"]
    assert "a) x" not in kept[0]["text"]
    assert kept[0]["body"].strip() == "b) y"
    assert kept[0]["status"] == STATUS_LIVE
    assert stats["dropped_repealed"] == 0
    assert stats["trimmed"] == 1 and stats["trimmed_lines"] == 1


# --- Trên corpus thật (16 văn bản HTML) ---


@pytest.fixture(scope="module")
def corpus() -> dict:
    rows: list[dict] = []
    chunks: list[dict] = []
    for document in registry.load_documents():
        if not (document.loaded and document.index):
            continue
        document_rows = build.build_rows(document, built_at=BUILT_AT, commit=COMMIT)
        rows += document_rows
        chunks += chunk_document(document_rows, document.label)
    return {"rows": rows, "chunks": chunks}


def test_index_size_equals_chunks_of_indexed_documents(corpus):
    """Chưa có trạng thái nào: mọi provision còn hiệu lực ⇒ index đủ số chunk."""
    index = ChunkIndex.build(corpus["chunks"], rows=corpus["rows"])
    assert len(index.chunks) == len(corpus["chunks"]) == 3199
    assert index.stats["dropped_repealed"] == 0
    assert index.stats["live"] == 3199
    assert all(chunk["status"] == STATUS_LIVE for chunk in index.chunks)


def test_real_repealed_provision_disappears_from_index(corpus):
    """Ca thật: đánh dấu Điều 6 Khoản 9 NĐ 168 bị bãi bỏ (238/2026) → chunk đó và
    các chunk con không còn trong index."""
    target = "168/2024/NĐ-CP:Điều6.Khoản9"
    rows = [
        {**row, "status": STATUS_REPEALED} if row["id"] == target else dict(row)
        for row in corpus["rows"]
    ]
    index = ChunkIndex.build(corpus["chunks"], rows=rows)
    ids = {chunk["chunk_id"] for chunk in index.chunks}
    assert target not in ids
    assert not any(chunk.startswith(f"{target}.") for chunk in ids)
    assert len(index.chunks) < 3199
    hits = index.search("Không chấp hành hiệu lệnh của đèn tín hiệu giao thông", k=5)
    assert all(chunk["chunk_id"] != target for chunk, _ in hits)


def test_real_amended_provision_is_still_searchable_with_links(corpus):
    """Ca thật: Điều 6 Khoản 9 bị sửa đổi bởi 238/2026 → vẫn tìm thấy, kèm `status`
    và `via` trỏ provision sửa đổi."""
    target = "168/2024/NĐ-CP:Điều6.Khoản9"
    rows = [
        {
            **row,
            "status": STATUS_AMENDED,
            "status_via": ["238/2026/NĐ-CP:Điều2"],
        }
        if row["id"] == target
        else dict(row)
        for row in corpus["rows"]
    ]
    index = ChunkIndex.build(corpus["chunks"], rows=rows)
    chunk = next(c for c in index.chunks if c["chunk_id"] == target)
    assert chunk["status"] == STATUS_AMENDED
    assert chunk["via"] == ["238/2026/NĐ-CP:Điều2"]
    hits = index.search("Không chấp hành hiệu lệnh của đèn tín hiệu giao thông", k=5)
    assert any(chunk["chunk_id"] == target for chunk, _ in hits)


def test_chunker_ignores_status_and_index_is_deterministic(corpus):
    """ADR-0016: chunker không đọc trạng thái (cùng ID chunk dù có status); hai lần
    dựng index cho cùng thứ hạng."""
    target = "168/2024/NĐ-CP:Điều6.Khoản9"
    rows_with_status = [
        {**row, "status": STATUS_REPEALED} if row["id"] == target else dict(row)
        for row in corpus["rows"]
    ]
    cube = [
        chunk["chunk_id"]
        for chunk in chunk_document(corpus["rows"], "Nghị định 168/2024/NĐ-CP")
    ]
    cubic = [
        chunk["chunk_id"]
        for chunk in chunk_document(rows_with_status, "Nghị định 168/2024/NĐ-CP")
    ]
    assert cube == cubic

    query = "nồng độ cồn xe mô tô"
    first = ChunkIndex.build(corpus["chunks"], rows=corpus["rows"]).search(query, k=5)
    second = ChunkIndex.build(corpus["chunks"], rows=corpus["rows"]).search(query, k=5)
    assert [(c["chunk_id"], round(s, 6)) for c, s in first] == [
        (c["chunk_id"], round(s, 6)) for c, s in second
    ]


def test_document_number_query_prefers_that_document(corpus):
    """Truy vấn bằng số hiệu văn bản ưu tiên chunk của văn bản đó trong corpus nhiều
    văn bản (không đặt tra theo địa chỉ pháp lý làm tiêu chí — việc của S1)."""
    index = ChunkIndex.build(corpus["chunks"], rows=corpus["rows"])
    hits = index.search("168/2024/NĐ-CP", k=5)
    assert hits
    assert sum(1 for chunk, _ in hits if chunk["doc_id"] == "168/2024/NĐ-CP") >= 4


# --- Trạng thái thật (ticket 16) trên corpus: cắt nguyên văn điều đã bãi bỏ ---


@functools.lru_cache(maxsize=None)
def _status_of(target_doc: str, amending_doc: str, filename: str) -> dict:
    """Trạng thái mỗi provision đích suy từ quan hệ sửa đổi (ticket 16, hàm thật)."""
    rows = build.build_rows(
        DOCS[target_doc], built_at=BUILT_AT, commit=COMMIT
    )
    ids = {row["id"] for row in rows if row["id"]}
    relations = extract_amendment_relations(
        list(
            parse_vbpl_html(
                (SOURCES / filename).read_text(encoding="utf-8"), amending_doc
            )
        ),
        amending_doc=amending_doc,
        target_doc=target_doc,
        target_ids=ids,
        known_docs={target_doc, amending_doc},
    )
    return infer_provision_status(target_doc, ids, relations)


@functools.lru_cache(maxsize=None)
def _rows_with_status(doc_id: str) -> tuple:
    """Dòng provision của `doc_id` đã gắn trạng thái thật (238→168, 236/184→151)."""
    rows = build.build_rows(DOCS[doc_id], built_at=BUILT_AT, commit=COMMIT)
    if doc_id == "168/2024/NĐ-CP":
        status = dict(
            _status_of(doc_id, "238/2026/NĐ-CP", "238-2026-ND-CP.vbpl.html")
        )
    elif doc_id == "151/2024/NĐ-CP":
        status = dict(
            _status_of(doc_id, "236/2026/NĐ-CP", "236-2026-ND-CP.vbpl.html")
        )
        for key, value in _status_of(
            doc_id, "184/2025/NĐ-CP", "184-2025-ND-CP.vbpl.html"
        ).items():
            if value["status"] == STATUS_REPEALED and status.get(key, {}).get(
                "status"
            ) != STATUS_REPEALED:
                status[key] = value
    else:
        status = {}
    return tuple(
        {
            **row,
            "status": status.get(row["id"], {}).get("status", STATUS_LIVE),
            "status_via": status.get(row["id"], {}).get("via", []),
            "status_inherited_from": status.get(row["id"], {}).get(
                "inherited_from"
            ),
        }
        for row in rows
    )


def test_real_repealed_items_are_cut_but_live_items_stay():
    """238/2026 Điều 19 Khoản 17 bãi bỏ Điểm d, đ, e, g của 168 Điều 32 Khoản 17:
    chunk giữ lại phải **cắt** nguyên văn 4 Điểm đó, còn Điểm a, b, c và Lời dẫn."""
    target = "168/2024/NĐ-CP:Điều32.Khoản17"
    rows = list(_rows_with_status("168/2024/NĐ-CP"))
    by_id = {row["id"]: row for row in rows if row["id"]}
    repealed = [
        pid
        for pid in (
            f"{target}.Điểmd",
            f"{target}.Điểmđ",
            f"{target}.Điểme",
            f"{target}.Điểmg",
        )
        if by_id[pid]["status"] == STATUS_REPEALED
    ]
    assert len(repealed) == 4
    index = ChunkIndex.build(
        chunk_document(rows, DOCS["168/2024/NĐ-CP"].label), rows=rows
    )
    chunk = next(c for c in index.chunks if c["chunk_id"] == target)
    for pid in repealed:
        assert by_id[pid]["text"] not in chunk["text"]
        assert by_id[pid]["text"] not in chunk["body"]
    assert set(chunk["repealed_payload"]) == set(repealed)
    for letter in "abc":
        assert by_id[f"{target}.Điểm{letter}"]["text"] in chunk["body"]
    assert by_id[target]["text"] in chunk["header"]  # Lời dẫn của Khoản
    assert index.stats["trimmed"] >= 1
    query = by_id[f"{target}.Điểme"]["text"]
    hits = index.search(query, k=5)
    assert all(c["chunk_id"] != target for c, _ in hits)
    assert all(by_id[f"{target}.Điểme"]["text"] not in c["text"] for c, _ in hits)


def test_real_repealed_clause_is_cut_from_151_dieu17():
    """236/2026 bãi bỏ Khoản 4 Điều 17 của 151/2024: chunk Điều 17 giữ Khoản 1–3,
    cắt Khoản 4; truy vấn bằng cụm chỉ có ở Khoản 4 không trả chunk này."""
    target = "151/2024/NĐ-CP:Điều17"
    rows = list(_rows_with_status("151/2024/NĐ-CP"))
    by_id = {row["id"]: row for row in rows if row["id"]}
    repealed = by_id[f"{target}.Khoản4"]
    assert repealed["status"] == STATUS_REPEALED
    index = ChunkIndex.build(
        chunk_document(rows, DOCS["151/2024/NĐ-CP"].label), rows=rows
    )
    chunk = next(c for c in index.chunks if c["chunk_id"] == target)
    assert repealed["text"] not in chunk["text"]
    assert chunk["repealed_payload"] == [f"{target}.Khoản4"]
    mine = "bảo đảm điều kiện về an ninh, trật tự đối với một số"
    assert mine in repealed["text"]
    hits = index.search(mine, k=5)
    assert all(c["chunk_id"] != target for c, _ in hits)


def test_real_wholly_repealed_article_chunk_is_dropped():
    """Điều 18 của 151/2024 bị 236/2026 bãi bỏ toàn bộ: mọi chunk của Điều 18
    (kể cả Điểm con) không vào index."""
    rows = list(_rows_with_status("151/2024/NĐ-CP"))
    index = ChunkIndex.build(
        chunk_document(rows, DOCS["151/2024/NĐ-CP"].label), rows=rows
    )
    assert all(
        not c["chunk_id"].startswith("151/2024/NĐ-CP:Điều18")
        for c in index.chunks
    )
    assert index.stats["dropped_repealed"] >= 1


def test_real_amended_chunk_keeps_status_and_via_links():
    """Provision bị sửa đổi (không bãi bỏ) vẫn được index, chunk mang `status` và
    `via` trỏ provision sửa đổi (liên kết tới bản mới)."""
    rows = list(_rows_with_status("168/2024/NĐ-CP"))
    amended = [
        row
        for row in rows
        if row.get("status") == STATUS_AMENDED and row.get("status_via")
    ]
    assert amended
    index = ChunkIndex.build(
        chunk_document(rows, DOCS["168/2024/NĐ-CP"].label), rows=rows
    )
    kept_ids = {c["chunk_id"] for c in index.chunks}
    sample = next(row for row in amended if row["id"] in kept_ids)
    chunk = next(c for c in index.chunks if c["chunk_id"] == sample["id"])
    assert chunk["status"] == STATUS_AMENDED
    assert chunk["via"] == sample["status_via"]
    assert chunk["via"]
    assert all(link.startswith("238/2026/NĐ-CP") for link in chunk["via"])
