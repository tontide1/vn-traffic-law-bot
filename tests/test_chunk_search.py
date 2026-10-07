"""Test tracer NĐ 168 đầu-cuối: nguồn → provision → chunk → BM25 (ticket 10).

Fixture dựng **từ registry**: `docs/corpus/units.toml` → file nguồn HTML →
`provisions.jsonl` (in-memory) → chunk → index BM25. Truy vấn lấy từ chính nội
dung 168 (cách nói của văn bản: "không chấp hành hiệu lệnh của đèn tín hiệu giao
thông", không phải "vượt đèn đỏ"); kỳ vọng là chunk chứa đúng hành vi **kèm mức
phạt** theo nguồn.
"""

from datetime import date

import pytest

from traffic_law_chatbot.corpus import build
from traffic_law_chatbot.corpus.chunker import chunk_document
from traffic_law_chatbot.corpus.invariants import violations
from traffic_law_chatbot.retrieval.chunk_index import ChunkIndex

BUILT_AT = date(2026, 10, 7)
COMMIT = "deadbeefcafe"

# (truy vấn, provision đúng, câu hành vi trong văn bản, mức phạt trong Lời dẫn)
QUERIES = (
    (
        "không chấp hành hiệu lệnh của đèn tín hiệu giao thông xe ô tô",
        "168/2024/NĐ-CP:Điều6.Khoản9",
        "Không chấp hành hiệu lệnh của đèn tín hiệu giao thông",
        "18.000.000 đồng",
    ),
    (
        "nồng độ cồn xe mô tô",
        "168/2024/NĐ-CP:Điều7.Khoản8",
        "nồng độ cồn vượt quá 50 miligam đến 80 miligam/100 mililít máu",
        "6.000.000 đồng",
    ),
    (
        "không đội mũ bảo hiểm xe mô tô",
        "168/2024/NĐ-CP:Điều7.Khoản2.Điểmh",
        "Không đội “mũ bảo hiểm cho người đi mô tô, xe máy”",
        "400.000 đồng",
    ),
)


@pytest.fixture(scope="module")
def tracer() -> dict:
    """Đường ống thật: registry → nguồn → provisions → chunk → index BM25."""
    document = build.nd168_document()
    rows = build.build_rows(document, built_at=BUILT_AT, commit=COMMIT)
    chunks = chunk_document(rows, document.label)
    return {
        "rows": rows,
        "label": document.label,
        "chunks": chunks,
        "index": ChunkIndex.build(chunks),
    }


def test_tracer_pipeline_source_to_bm25(tracer):
    """Một văn bản chạy trọn đường ống, bất biến xanh, index tìm được chunk."""
    assert len(tracer["chunks"]) == 565
    assert violations(tracer["rows"], tracer["chunks"], label=tracer["label"]) == []
    assert tracer["index"].search("mũ bảo hiểm", k=1)


@pytest.mark.parametrize("query, expected_id, behaviour, money", QUERIES)
def test_query_top5_has_correct_behaviour_and_penalty(
    tracer, query, expected_id, behaviour, money
):
    """Câu hỏi thật → top 5 có chunk chứa đúng hành vi kèm mức phạt (theo nguồn)."""
    results = tracer["index"].search(query, k=5)
    assert results
    scores = [score for _, score in results]
    assert scores == sorted(scores, reverse=True) and all(s > 0 for s in scores)
    hit = [
        (rank, chunk, score)
        for rank, (chunk, score) in enumerate(results, 1)
        if chunk["chunk_id"] == expected_id
        or expected_id.startswith(chunk["chunk_id"] + ".")
    ]
    assert hit, (query, [c["chunk_id"] for c, _ in results])
    rank, chunk, _ = hit[0]
    assert rank <= 5
    assert behaviour in chunk["text"]
    assert money in chunk["text"]
    # hành vi nằm trong thân, mức phạt đến từ Lời dẫn của Khoản ở header
    assert behaviour in chunk["body"]
    assert money in chunk["header"]
