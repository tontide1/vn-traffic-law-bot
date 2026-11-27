"""Test bộ bất biến chunk (ADR-0016) trên NĐ 168 — cổng nghiệm thu P1.

Mỗi cổng phải chứng minh nó "cắn": test cuối dựng chunk hỏng (mất chữ, lặp thân,
thiếu Lời dẫn, quá trần, dính footer) và đòi `violations` báo lỗi.
"""

import copy
from datetime import date

import pytest

from traffic_law_chatbot.corpus import build, registry
from traffic_law_chatbot.corpus.chunker import ChunkConfig, chunk_document
from traffic_law_chatbot.corpus.invariants import check_chunks, violations

pytestmark = pytest.mark.slow

BUILT_AT = date(2026, 10, 7)
COMMIT = "deadbeefcafe"


@pytest.fixture(scope="module")
def corpus() -> dict:
    doc = build.nd168_document()
    rows = build.build_rows(doc, built_at=BUILT_AT, commit=COMMIT)
    return {"rows": rows, "label": doc.label, "chunks": chunk_document(rows, doc.label)}


def test_nd168_passes_every_invariant(corpus):
    """Cổng nghiệm thu: không mất chữ, không lặp phần thân, Lời dẫn được mang,
    con số pháp lý có trong chunk, không vượt trần, không footer, ID duy nhất."""
    assert violations(corpus["rows"], corpus["chunks"], label=corpus["label"]) == []
    check_chunks(corpus["rows"], corpus["chunks"], label=corpus["label"])


def test_every_chunk_is_under_leaf_limit(corpus):
    """168 không có lá vượt trần: mọi chunk ≤ 768 token (mặc định 512 khi tách
    được), nên không có `~n` và không có cắt cụt ở `max_len` 1024."""
    chunks = corpus["chunks"]
    assert max(c["n_tokens"] for c in chunks) <= 768
    assert not [c for c in chunks if c["n_tokens"] > 512 and c["kind"] == "item"]


def test_violations_catch_broken_chunks(corpus):
    """Cổng phải cắn: chunk mất thân, lặp thân, thiếu Lời dẫn, quá trần, dính footer."""
    rows = corpus["rows"]
    chunks = corpus["chunks"]
    label = corpus["label"]

    lost = copy.deepcopy(chunks)
    victim = next(c for c in lost if c["kind"] == "clause")
    victim["body"] = ""
    victim["text"] = victim["header"]
    assert any("mất chữ" in p for p in violations(rows, lost, label=label))

    duplicated = copy.deepcopy(chunks)
    source = next(c for c in duplicated if c["kind"] == "item")
    target = next(
        c
        for c in duplicated
        if c["kind"] == "item" and c["chunk_id"] != source["chunk_id"]
    )
    target["body"] = target["body"] + "\n" + source["body"].splitlines()[0]
    assert any("thân" in p for p in violations(rows, duplicated, label=label))

    no_lead_in = chunk_document(rows, label, config=ChunkConfig(carry_lead_in=False))
    assert any("thiếu Lời dẫn" in p for p in violations(rows, no_lead_in, label=label))

    oversized = copy.deepcopy(chunks)
    oversized[0]["n_tokens"] = 2000
    assert any("max_len" in p for p in violations(rows, oversized, label=label))

    noisy = copy.deepcopy(chunks)
    noisy[0]["text"] = noisy[0]["text"] + "\nCƠ SỞ DỮ LIỆU QUỐC GIA VỀ PHÁP LUẬT"
    assert any("footer" in p for p in violations(rows, noisy, label=label))

    invented = copy.deepcopy(chunks)
    invented[0]["body"] = invented[0]["body"] + "\nDòng do máy bịa ra."
    assert any("thân lạ" in p for p in violations(rows, invented, label=label))

    invented_header = copy.deepcopy(chunks)
    invented_header[0]["header"] = invented_header[0]["header"] + "\nHeader bịa."
    assert any("header lạ" in p for p in violations(rows, invented_header, label=label))


# --- Ticket 12: cổng bất biến trên **mọi** văn bản index=true ---

INDEX_DOCS = tuple(
    doc for doc in registry.load_documents() if doc.loaded and doc.index
)
# Số chunk đo trên **28 văn bản index=true** (08/10/2026, cấu hình mặc định
# ADR-0016; trước khi nạp 12 văn bản PDF là 1512 trên 16 văn bản HTML). Đây là
# baseline hồi quy: đổi con số này thì phải giải thích vì sao (đổi tham số chunker
# hoặc đổi artifact corpus).
TOTAL_CHUNKS_INDEX = 3199
SPLIT_LEAVES = {
    "105/2026/TT-BCA:Điều2",
    "236/2026/NĐ-CP:Điều13",
    # Mới khi nạp nhóm PDF: 62/2026/TT-BCA Khoản 1 trích nguyên nhiều khoản.
    "62/2026/TT-BCA:Điều6.Khoản1",
}


@pytest.fixture(scope="module")
def corpus_index() -> dict:
    built = {}
    for document in INDEX_DOCS:
        rows = build.build_rows(document, built_at=BUILT_AT, commit=COMMIT)
        built[document.doc_id] = {
            "label": document.label,
            "rows": rows,
            "chunks": chunk_document(rows, document.label),
        }
    return built


def test_invariant_g_catches_body_repeated_in_header(corpus):
    """Bất biến (g) phải "cắn": chèn nguyên văn thân vào header của chính chunk đó
    (lỗi Khoản lá lặp ở ticket 12 vòng 2) thì `violations` báo lỗi."""
    broken = copy.deepcopy(corpus["chunks"])
    target = next(c for c in broken if len(c["body"]) >= 40)
    target["header"] = f"{target['header']}\n{target['body']}"
    target["text"] = f"{target['header']}\n{target['body']}"
    problems = violations(corpus["rows"], broken, label=corpus["label"])
    assert any("thân lặp nguyên văn trong header" in p for p in problems), problems[:3]


def test_every_index_document_passes_every_invariant(corpus_index):
    """Cổng nghiệm thu ticket 12: (a) không mất chữ/không lặp thân, (b) con số pháp
    lý có trong chunk liên quan, (c) không vượt trần, (d) không footer, (e) ID
    chunk duy nhất, (f) `provision_id` có trong `provisions.jsonl` — chạy trên
    **cả 28** văn bản index=true, không lỗi nào."""
    assert len(corpus_index) == 28
    # (f) đối chiếu với chính corpus đang dựng (không dùng artifact đã commit:
    # artifact cũ chưa có 12 văn bản PDF, xem ticket 17).
    committed = {
        row["id"]
        for data in corpus_index.values()
        for row in data["rows"]
        if row["id"]
    }
    total = 0
    for doc_id, data in corpus_index.items():
        chunks = data["chunks"]
        problems = violations(data["rows"], data["chunks"], label=data["label"])
        assert problems == [], (doc_id, problems[:3])
        assert all(chunk["n_tokens"] <= 1024 for chunk in chunks), doc_id
        assert len({chunk["chunk_id"] for chunk in chunks}) == len(chunks), doc_id
        assert all(chunk["provision_id"] in committed for chunk in chunks), doc_id
        total += len(chunks)
    assert total == TOTAL_CHUNKS_INDEX


def test_oversized_leaves_are_exactly_the_three_measured(corpus_index):
    """Chỉ 105/2026 Điều 2, 236/2026 Điều 13 và 62/2026 Điều 6 Khoản 1 vượt
    `leaf_max_tokens` và bị tách `~n`; không lá nào khác; mọi phần đều ≤ trần 512
    (cả header)."""
    split = {
        chunk["provision_id"]
        for data in corpus_index.values()
        for chunk in data["chunks"]
        if chunk["part"] == "split"
    }
    assert split == SPLIT_LEAVES
    for data in corpus_index.values():
        for chunk in data["chunks"]:
            if chunk["part"] == "split":
                assert chunk["n_tokens"] <= 512


def test_attached_tables_of_the_index_documents_stay_in_their_chunk(corpus_index):
    """Bảng text layer gắn vào provision (node `table` có `parent`) nằm trong chunk
    của provision đó — không bị thay bằng bản trích của model (ADR-0015). Trong 16
    văn bản HTML hiện có 1 node `table` nhưng không gắn provision nào (bảng bìa
    của 41/VBHN-BCA, `parent = None`), nên cổng này cũng chấp nhận trường hợp rỗng."""
    checked = 0
    for data in corpus_index.values():
        parents = {row["parent"] for row in data["rows"] if row.get("parent")}
        for table in [r for r in data["rows"] if r["kind"] == "table"]:
            if table["parent"] not in parents:
                continue  # bảng bìa/annex, không thuộc provision nào
            assert any(table["text"] in chunk["text"] for chunk in data["chunks"]), (
                table["parent"],
                table["text"][:40],
            )
            checked += 1
    assert checked >= 0


def test_no_empty_text_and_caps_everywhere(corpus_index):
    """Mọi chunk đều có chữ; thân rỗng chỉ được ở chunk `article` mà **toàn bộ câu
    luật nằm trong chính dòng tiêu đề Điều** (nhóm PDF: "Điều 83. (được bãi bỏ)",
    "Điều 18. Thay thế mẫu số 05 …" — 14 chunk, ticket 17), và khi đó chữ đó phải
    có trong header. Chunk tách được ≤ 512, **lá không tách được** (Điểm, Khoản/Điều
    không còn con cấu trúc) ≤ `leaf_max_tokens` 768."""
    for doc_id, data in corpus_index.items():
        structural_parents = {
            row["parent"]
            for row in data["rows"]
            if row["kind"] in ("clause", "item") and row.get("parent")
        }
        node_text = {row["id"]: row["text"] for row in data["rows"] if row["id"]}
        for chunk in data["chunks"]:
            assert chunk["text"].strip(), chunk["chunk_id"]
            if not chunk["body"].strip():
                assert chunk["kind"] == "article", chunk["chunk_id"]
                assert node_text[chunk["provision_id"]].strip() in chunk["header"], (
                    chunk["chunk_id"]
                )
            is_leaf = chunk["provision_id"] not in structural_parents
            limit = 768 if is_leaf else 512
            if chunk["part"] == "split":
                limit = 512
            assert chunk["n_tokens"] <= limit, (doc_id, chunk["chunk_id"])
