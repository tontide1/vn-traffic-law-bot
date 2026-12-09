"""S3a (Hiệu lực) chạy trên **Bản corpus chốt** (ticket P3-14), dense tắt.

Không dùng fixture: chạy thật trên `docs/corpus/artifacts/` để kiểm hai tính chất
chỉ đúng ở dữ liệu thật — cả 38 provision bãi bỏ đều sinh Ghi chú khi được tra, và
sáu dòng bảng hiệu lực tương lai sinh Ghi chú ngày khi chunk của chúng có trong
Bằng chứng. Dense tắt nên không cần GPU/Qdrant (spec P3, Testing Decisions).
"""

import json
import tomllib
from dataclasses import replace
from pathlib import Path

import pytest

from traffic_law_chatbot.retrieval import retriever as RT

REPO = Path(__file__).resolve().parent.parent
ARTIFACTS = REPO / "docs" / "corpus" / "artifacts"
pytestmark = pytest.mark.skipif(
    not ARTIFACTS.exists(),
    reason="docs/corpus/artifacts không nằm trong repo (xem README mục Dữ liệu corpus)",
)
EFFECTIVITY = REPO / "docs" / "corpus" / "effectivity_future.toml"
KIND_WORD = {
    "nghi-dinh": "Nghị định",
    "luat": "Luật",
    "thong-tu": "Thông tư",
    "vbhn": "Văn bản hợp nhất",
    "quyet-dinh": "Quyết định",
}


def _read(name: str) -> list[dict]:
    return [
        json.loads(line)
        for line in (ARTIFACTS / name).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def _address_query(provision_id: str, documents: dict[str, dict]) -> str:
    """Câu hỏi nêu địa chỉ pháp lý đầy đủ của `provision_id`.

    "Khoản … Điều … <văn bản>" — thứ tự người dùng gõ; đủ để Tra theo địa chỉ phân giải.
    """
    doc_id, _, tail = provision_id.partition(":")
    document = documents[doc_id.split("#", 1)[0]]
    parts: list[str] = []
    for piece in tail.split("."):
        for kind in ("Điều", "Khoản", "Điểm"):
            if piece.startswith(kind):
                parts.append(f"{kind} {piece[len(kind) :]}")
                break
    parts.reverse()
    word = KIND_WORD.get(document["type"], "Nghị định")
    return f"{' '.join(parts)} {word} {document['number']}"


@pytest.fixture(scope="module")
def corpus() -> RT.Retriever:
    return RT.Retriever.build(ARTIFACTS)


@pytest.fixture(scope="module")
def documents() -> dict[str, dict]:
    return {row["doc_id"]: row for row in _read("documents.jsonl")}


def test_ca_38_provision_bai_bo_deu_sinh_ghi_chu(corpus, documents):
    """Box 5 (dữ liệu thật): mọi provision `bi_bai_bo` khi được tra đều sinh Ghi chú
    "đã bị bãi bỏ bởi …" và **không** có chunk nào cho nó."""
    repealed = [
        row for row in _read("provisions.jsonl") if row["status"] == "bi_bai_bo"
    ]
    assert len(repealed) == 38
    config = replace(RT.VARIANTS["b0"], steps=("s1", "s3a"), today="2026-10-14")
    missing: list[str] = []
    for row in repealed:
        evidence = corpus.search(
            RT.Query.from_text(_address_query(row["id"], documents)), config
        )
        assert row["id"] not in {chunk.provision_id for chunk in evidence.chunks}
        if not any(
            note["kind"] == RT.NOTE_REPEALED and note["provision_id"] == row["id"]
            for note in evidence.notes
        ):
            missing.append(row["id"])
    assert missing == []


def test_bang_hieu_luc_tuong_lai_tren_ban_corpus_chot(corpus, documents):
    """Box 6 (dữ liệu thật): sáu dòng bảng sinh Ghi chú ngày khi "hôm nay" trước
    ngày hiệu lực, và **không** sinh khi "hôm nay" đã qua ngày đó."""
    rows = tomllib.loads(EFFECTIVITY.read_text(encoding="utf-8"))["rows"]
    assert len(rows) == 6
    now = replace(RT.VARIANTS["b0"], steps=("s1", "s3a"), today="2026-10-14")
    past = replace(now, today="2040-01-01")
    for row in rows:
        query = RT.Query.from_text(_address_query(row["provision_id"], documents))
        evidence = corpus.search(query, now)
        note = next(
            (
                note
                for note in evidence.notes
                if note["kind"] == RT.NOTE_EFFECTIVE_FROM
                and note["provision_id"] == row["provision_id"]
            ),
            None,
        )
        assert note is not None, row["provision_id"]
        assert note["effective_from"] == row["effective_from"]
        assert note["chunk_id"], row["provision_id"]
        after = corpus.search(query, past)
        assert not [
            note for note in after.notes if note["kind"] == RT.NOTE_EFFECTIVE_FROM
        ], row["provision_id"]
