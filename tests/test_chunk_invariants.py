"""Test bộ bất biến chunk (ADR-0016) trên NĐ 168 — cổng nghiệm thu P1.

Mỗi cổng phải chứng minh nó "cắn": test cuối dựng chunk hỏng (mất chữ, lặp thân,
thiếu Lời dẫn, quá trần, dính footer) và đòi `violations` báo lỗi.
"""

import copy
from datetime import date

import pytest

from traffic_law_chatbot.corpus import build
from traffic_law_chatbot.corpus.chunker import ChunkConfig, chunk_document
from traffic_law_chatbot.corpus.invariants import check_chunks, violations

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
