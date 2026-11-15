"""Hợp đồng artifact cửa sổ A2/A3/A3b (P6-02, ADR-0029).

Chỉ kiểm hợp đồng quan trọng trên biên dựng artifact: cửa sổ không vắt qua
`doc_id`, không chứa preamble/annex, guard sha256 cắn, chạy hai lần ra byte giống
nhau, và A3b không vượt 512 token trên **artifact đã commit**.
"""

from __future__ import annotations

import importlib.util
import shutil
import sys
from pathlib import Path

import pytest

from traffic_law_chatbot.corpus import build

ROOT = Path(__file__).resolve().parents[1]


def _load_windows():
    path = ROOT / "scripts" / "build_window_artifacts.py"
    spec = importlib.util.spec_from_file_location("build_window_artifacts", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


WINDOWS = _load_windows()


def _row(
    doc_id: str,
    kind: str,
    order: int,
    text: str,
    *,
    provision_id: str | None = None,
    parent: str | None = None,
) -> dict:
    return {
        "id": provision_id,
        "doc_id": doc_id,
        "kind": kind,
        "address": None,
        "parent": parent,
        "order": order,
        "text": text,
        "title": None,
        "chapter": None,
        "chapter_title": None,
        "section": None,
        "section_title": None,
        "annex_note": None,
        "index": True,
        "status": "con_hieu_luc",
        "status_via": [],
        "status_inherited_from": None,
        "corpus": WINDOWS.CORPUS_CODE,
    }


def _synthetic():
    """Hai văn bản + preamble/annex mang marker riêng, đủ dài để sinh cửa sổ."""
    body = ("Nội dung quy định về xử phạt vi phạm giao thông đường bộ. " * 30).strip()
    rows: list[dict] = []
    documents: dict[str, dict] = {}
    for doc_id, marker in (("A/2024/NĐ-CP", "DOC_A"), ("B/2024/NĐ-CP", "DOC_B")):
        article = f"{doc_id}:Điều1"
        clause = f"{article}.Khoản1"
        rows += [
            _row(doc_id, "preamble", 0, f"{marker}_PREAMBLE_ONLY"),
            _row(doc_id, "annex", 1, f"{marker}_ANNEX_ONLY"),
            _row(
                doc_id,
                "article",
                2,
                f"Điều 1. {marker} quy định thử nghiệm",
                provision_id=article,
            ),
            _row(doc_id, "content", 3, f"{marker} đoạn không đánh số", parent=article),
            _row(
                doc_id, "clause", 4, f"1. {body}", provision_id=clause, parent=article
            ),
            _row(
                doc_id,
                "item",
                5,
                f"a) {body}",
                provision_id=f"{clause}.Điểma",
                parent=clause,
            ),
        ]
        documents[doc_id] = {
            "doc_id": doc_id,
            "label": f"Văn bản {marker}",
            "index": True,
        }
    return WINDOWS.build_corpus(rows, documents)


@pytest.fixture(scope="module")
def synthetic():
    return _synthetic()


@pytest.fixture(scope="module")
def real():
    rows = build.read_jsonl(build.COMMITTED / "provisions.jsonl")
    documents = {
        row["doc_id"]: row
        for row in build.read_jsonl(build.COMMITTED / "documents.jsonl")
    }
    return WINDOWS.build_corpus(rows, documents), rows


def test_cua_so_khong_vat_qua_doc_va_khong_co_annex_preamble(synthetic):
    """Ranh giới theo `doc_id`; preamble/annex bị loại theo `kind` (ADR-0029)."""
    for arm in WINDOWS.ARMS.values():
        chunks = WINDOWS.build_arm(synthetic, arm)
        assert chunks
        for chunk in chunks:
            assert chunk["chunk_id"].split(":w", 1)[0] == chunk["doc_id"]
            assert chunk["provision_spans"]
            assert all(
                pid.split(":", 1)[0].startswith(chunk["doc_id"])
                for pid, _start, _end in chunk["provision_spans"]
            )
            assert "_PREAMBLE_ONLY" not in chunk["text"]
            assert "_ANNEX_ONLY" not in chunk["text"]


def test_guard_sha256_can(tmp_path):
    """Bản gốc qua guard; đổi đúng 1 byte trên bản copy ⇒ abort."""
    source = build.COMMITTED / "provisions.jsonl"
    assert WINDOWS.verify_provisions(source) == WINDOWS.PROVISIONS_SHA256

    copy = tmp_path / "provisions.jsonl"
    shutil.copyfile(source, copy)
    data = bytearray(copy.read_bytes())
    data[0] = ord("[")
    copy.write_bytes(data)
    with pytest.raises(WINDOWS.WindowBuildError, match="sha256"):
        WINDOWS.verify_provisions(copy)


def test_chay_hai_lan_byte_identical(synthetic, tmp_path):
    """`chunk_id` tất định: hai lượt dựng ra chunks.jsonl giống nhau từng byte."""
    first = WINDOWS.build_arm(synthetic, WINDOWS.ARMS["A3b"])
    second = WINDOWS.build_arm(synthetic, WINDOWS.ARMS["A3b"])
    left = tmp_path / "first.jsonl"
    right = tmp_path / "second.jsonl"
    WINDOWS.write_chunks(first, left, WINDOWS.CORPUS_CODE)
    WINDOWS.write_chunks(second, right, WINDOWS.CORPUS_CODE)
    assert left.read_bytes() == right.read_bytes()
    assert len({chunk["chunk_id"] for chunk in first}) == len(first)


def test_a3b_khong_qua_512_tren_artifact_that(real):
    """A3b giữ header **trong** 512 token; mọi span cùng doc và đúng kind index."""
    prepared, rows = real
    kind_of = {row["id"]: row["kind"] for row in rows if row.get("id")}
    chunks = WINDOWS.build_arm(prepared, WINDOWS.ARMS["A3b"])
    assert chunks
    assert max(chunk["n_tokens"] for chunk in chunks) <= WINDOWS.WINDOW_TOKENS
    for chunk in chunks:
        assert chunk["provision_spans"]
        assert chunk["chunk_id"].split(":w", 1)[0] == chunk["doc_id"]
        for pid, _start, _end in chunk["provision_spans"]:
            assert pid.split(":", 1)[0].startswith(chunk["doc_id"])
            assert kind_of[pid] in ("article", "clause", "item")


def test_a5_a6_theo_dung_luat_cat_da_dang_ky():
    """A6 dùng đúng luật câu của `chunker.sentence_pieces`; A5 tách ở chỗ xuống dòng.

    Addendum 16/11/2026 (B4): `1.000.000` không bị cắt vì luật câu đòi `\\s+` sau
    `[.;:]`; A5 thử `"\\n\\n"`/`"\\n"` trước `". "`; mảnh nào cũng ≤ 512 token.
    """
    from traffic_law_chatbot.corpus.chunker import sentence_pieces
    from traffic_law_chatbot.corpus.embed_tokenizer import count_tokens

    sentences = (
        "Mức phạt là 1.000.000 đồng. Người điều khiển xe máy bị phạt tiền. "
        "Số hiệu 168/2024/NĐ-CP có hiệu lực từ 01/01/2025."
    )
    spans = WINDOWS._sentence_spans(sentences, WINDOWS.WINDOW_TOKENS)
    pieces = [sentences[start:end] for start, end in spans]
    assert "".join(pieces) == sentences
    assert any("1.000.000" in piece for piece in pieces)
    assert all(count_tokens(piece) <= WINDOWS.WINDOW_TOKENS for piece in pieces)
    assert [piece.strip() for piece in pieces] == sentence_pieces(sentences)

    multiline = (
        "Điều 1. Phạm vi\n1. Thông tư này quy định về kiểm tra.\n2. Đối tượng áp dụng."
    )
    recursive = WINDOWS._recursive_spans(multiline, WINDOWS.WINDOW_TOKENS)
    assert "".join(multiline[start:end] for start, end in recursive) == multiline
    assert all(
        count_tokens(multiline[start:end]) <= WINDOWS.WINDOW_TOKENS
        for start, end in recursive
    )
