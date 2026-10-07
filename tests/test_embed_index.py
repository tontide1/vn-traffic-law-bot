"""Test nhúng + Qdrant (ticket 19).

Hai nhóm:

1. **Không cần GPU/Qdrant** — hình dạng payload, `uuid5` tất định, và số chunk của
   corpus thật sau khi áp trạng thái (3.190, khớp ticket 18).
2. **Tích hợp** (`@pytest.mark.integration`) — cần Qdrant sống (`docker compose up -d
   qdrant`, mặc định `http://127.0.0.1:6333`) và GPU + model đã cache. Tự `skip` khi
   thiếu service/GPU/thư viện nên không chạy trên máy Ubuntu.

Chạy riêng nhóm tích hợp: `pytest tests/test_embed_index.py -m integration -q`.
"""

from __future__ import annotations

import importlib.util
import uuid

import pytest

from traffic_law_chatbot.retrieval import embed_index as E

QDRANT_URL = "http://127.0.0.1:6333"

_HAS_EMBED_LIBS = all(
    importlib.util.find_spec(name) is not None
    for name in ("torch", "sentence_transformers", "qdrant_client")
)


def _cuda_available() -> bool:
    if not _HAS_EMBED_LIBS:
        return False
    import torch

    return bool(torch.cuda.is_available())


def _qdrant_alive() -> bool:
    if not _HAS_EMBED_LIBS:
        return False
    try:
        E._client(QDRANT_URL).get_collections()
    except Exception:  # noqa: BLE001 - thiếu service là điều kiện skip, không phải lỗi test
        return False
    return True


integration = pytest.mark.integration
requires_service = pytest.mark.skipif(
    not (_HAS_EMBED_LIBS and _cuda_available() and _qdrant_alive()),
    reason="cần Qdrant sống + GPU + thư viện nhúng (máy Arch)",
)


# --- không cần GPU/Qdrant ---------------------------------------------------


def test_point_id_is_deterministic_uuid5_of_chunk_id():
    """Nạp lại idempotent dựa vào id: cùng chunk_id ⇒ cùng id, đúng dạng UUID5."""
    first = E.point_id("168/2024/NĐ-CP:Điều6.Khoản1")
    assert first == E.point_id("168/2024/NĐ-CP:Điều6.Khoản1")
    assert first != E.point_id("168/2024/NĐ-CP:Điều6.Khoản2")
    parsed = uuid.UUID(first)
    assert parsed.version == 5
    assert parsed.variant == uuid.RFC_4122


def test_payload_has_the_required_fields():
    chunk = {
        "chunk_id": "D:Điều1.Khoản1",
        "provision_id": "D:Điều1.Khoản1",
        "doc_id": "D",
        "text": "1. x",
        "kind": "clause",
        "status": "bi_sua_doi",
        "clause_id": "D:Điều1.Khoản1",
        "part": None,
        "via": ["E:Điều9"],
    }
    payload = E.payload_of(chunk, "2026-10-08@deadbeef")
    assert set(payload) == {
        "provision_id",
        "doc_id",
        "text",
        "kind",
        "status",
        "clause_id",
        "part",
        "corpus",
        "via",
    }
    assert payload["corpus"] == "2026-10-08@deadbeef"
    live = E.payload_of({**chunk, "status": "con_hieu_luc", "via": []}, "c")
    assert "via" not in live  # chỉ gắn `via` khi chunk bị sửa đổi


def test_corpus_chunks_match_ticket18_count():
    """Chunk của artifact chốt sau khi áp trạng thái phải đúng 3.190 (ticket 18)."""
    rows, code = E.corpus_rows()
    assert code, "artifact thiếu mã Bản corpus"
    chunks, stats = E.prepare_chunks(rows)
    assert len(chunks) == 3190
    assert stats["chunks_in"] == 3199 and stats["dropped_repealed"] == 9
    assert all(chunk["status"] != "bi_bai_bo" for chunk in chunks)
    assert all(chunk["text"] for chunk in chunks)


# --- tích hợp (Qdrant + GPU) ------------------------------------------------


@pytest.mark.integration
@requires_service
def test_upsert_is_idempotent_and_search_returns_the_chunk():
    """Nạp hai lần cùng vector: số điểm không đổi, payload không đổi;
    truy vấn trả đúng chunk."""
    collection = "test_ticket19_idempotent"
    def row(pid, kind, parent, order, text, status="con_hieu_luc"):
        return {
            "id": pid,
            "doc_id": "D",
            "kind": kind,
            "address": None,
            "parent": parent,
            "order": order,
            "text": text,
            "index": True,
            "status": status,
            "status_via": [],
            "status_inherited_from": None,
            "chapter": None,
            "chapter_title": None,
            "section": None,
            "section_title": None,
            "corpus": "test@deadbeef",
        }

    rows = [
        row("D:Điều1", "article", None, 0, "Điều 1. Vượt đèn đỏ"),
        row(
            "D:Điều1.Khoản1",
            "clause",
            "D:Điều1",
            1,
            "1. Phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng.",
        ),
        row(
            "D:Điều2.Khoản1",
            "clause",
            None,
            2,
            "1. Không đội mũ bảo hiểm khi đi xe máy.",
            status="bi_bai_bo",
        ),
    ]
    chunks, _ = E.prepare_chunks(rows)
    # Điều 1 vừa trần nên gộp cả Khoản 1 vào **một** chunk (ADR-0016);
    # Điều 2 bị bãi bỏ nên rơi khỏi index.
    assert [chunk["provision_id"] for chunk in chunks] == ["D:Điều1"]
    assert "Phạt tiền từ 4.000.000" in chunks[0]["text"]
    assert "mũ bảo hiểm" not in chunks[0]["text"]

    client = E._client(QDRANT_URL)
    model = E.load_model()
    E.ensure_collection(client, collection=collection, recreate=True)
    try:
        vectors = E.embed_texts(model, [chunk["text"] for chunk in chunks])
        assert len(vectors[0]) == E.VECTOR_SIZE
        E.upsert_points(client, chunks, vectors, "test@deadbeef", collection=collection)
        first_count = E.count_points(client, collection=collection)
        first_payloads = E.scroll_payloads(client, collection=collection)
        E.upsert_points(client, chunks, vectors, "test@deadbeef", collection=collection)
        assert E.count_points(client, collection=collection) == first_count
        assert first_count == len(chunks)
        assert E.scroll_payloads(client, collection=collection) == first_payloads

        hits = E.search_dense(
            client, model, "vượt đèn đỏ phạt bao nhiêu", k=2, collection=collection
        )
        assert hits[0]["payload"]["provision_id"] == "D:Điều1"
        assert all("mũ bảo hiểm" not in hit["payload"]["text"] for hit in hits)
        assert hits[0]["payload"]["corpus"] == "test@deadbeef"
    finally:
        client.delete_collection(collection)
