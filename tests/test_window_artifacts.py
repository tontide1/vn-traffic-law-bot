"""Hợp đồng artifact cửa sổ A2/A3/A3b (P6-02, ADR-0029).

Chỉ kiểm hợp đồng quan trọng trên biên dựng artifact: cửa sổ không vắt qua
`doc_id`, không chứa preamble/annex, guard sha256 cắn, chạy hai lần ra byte giống
nhau, và A3b không vượt 512 token trên **artifact đã commit**.
"""

from __future__ import annotations

import importlib.util
import json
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
    prepared = _synthetic()
    prepared.semantic = _semantic_of(prepared)
    return prepared


def _semantic_of(prepared, distances: list[float] | None = None) -> dict[str, dict]:
    """Ranh giới câu của fixture + khoảng cách giả (0,1/0,9 xen kẽ).

    Xen kẽ để fixture **vừa gom vừa cắt**: Q90 rơi vào 0,9 nên chỉ cặp 0,9 mới cắt,
    còn các cặp 0,1 bị gom vào cùng chunk.
    """
    semantic: dict[str, dict] = {}
    for doc_id, stream in prepared.streams.items():
        spans = WINDOWS._semantic_sentences(stream.text)
        count = len(spans) - 1
        values = (
            distances
            if distances is not None
            else [0.1 if index % 2 else 0.9 for index in range(count)]
        )
        semantic[doc_id] = {"spans": spans, "distances": values[:count]}
    return semantic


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


def _oversized_leaf_corpus():
    """Một Điều có đúng một lá (Điểm) vượt 768 token **khi tính header**.

    Thân của lá một mình vẫn dưới trần, nên fixture canh đúng chỗ dễ sai: trần của con
    A8 tính **cả header** (ADR-0033 addendum B3).
    """
    sentence = (
        "Người điều khiển xe phải chấp hành hiệu lệnh của người điều khiển giao thông. "
    )
    rows = [
        _row(
            "C/2024/NĐ-CP",
            "article",
            0,
            "Điều 1. Phạm vi điều chỉnh",
            provision_id="C/2024/NĐ-CP:Điều1",
        ),
        _row(
            "C/2024/NĐ-CP",
            "clause",
            1,
            "1. " + sentence * 30,
            provision_id="C/2024/NĐ-CP:Điều1.Khoản1",
            parent="C/2024/NĐ-CP:Điều1",
        ),
        _row(
            "C/2024/NĐ-CP",
            "item",
            2,
            "a) " + sentence * 24,
            provision_id="C/2024/NĐ-CP:Điều1.Khoản1.Điểma",
            parent="C/2024/NĐ-CP:Điều1.Khoản1",
        ),
    ]
    documents = {
        "C/2024/NĐ-CP": {"doc_id": "C/2024/NĐ-CP", "label": "Văn bản C", "index": True}
    }
    return WINDOWS.build_corpus(rows, documents)


def test_a8_la_qua_co_bi_tach_va_giu_lien_ket():
    """Con > 768 token (cả header) tách theo luật chunker; mọi mảnh giữ liên kết và
    không mất chữ (so sau khi bỏ khoảng trắng, như bất biến ADR-0016)."""
    from traffic_law_chatbot.corpus.embed_tokenizer import count_tokens

    prepared = _oversized_leaf_corpus()
    chunks = WINDOWS.build_arm(prepared, WINDOWS.ARMS["A8"])
    assert len(chunks) > 1, "trần 768 phải tính cả header, không chỉ thân"
    assert {chunk["part"] for chunk in chunks} == {"split"}
    leaf = "C/2024/NĐ-CP:Điều1.Khoản1.Điểma"
    assert {chunk["provision_id"] for chunk in chunks} == {leaf}
    assert {chunk["parent_id"] for chunk in chunks} == {"C/2024/NĐ-CP:Điều1.Khoản1"}
    assert {chunk["root_id"] for chunk in chunks} == {"C/2024/NĐ-CP:Điều1"}
    assert all(chunk["n_tokens"] <= WINDOWS.LEAF_TOKENS for chunk in chunks)
    assert len({chunk["chunk_id"] for chunk in chunks}) == len(chunks)
    # Thân một mình vẫn vừa trần ⇒ cái làm lá quá cỡ là header, không phải thân.
    assert sum(count_tokens(chunk["body"]) for chunk in chunks) < WINDOWS.LEAF_TOKENS
    body = "".join(chunk["body"] for chunk in chunks)
    source = prepared.streams["C/2024/NĐ-CP"].text
    assert "".join(body.split()) in "".join(source.split())


def test_a8_moi_chunk_co_parent_root_va_tran_768(real):
    """A8 (ADR-0033 B3): mọi con có `parent_id` (Khoản) + `root_id` (Điều) hợp lệ,
    ≤ 768 token **tính cả header**, `chunk_id` tất định, và con là **lá** provision."""
    prepared, rows = real
    kind_of = {row["id"]: row["kind"] for row in rows if row.get("id")}
    parent_of = {row["id"]: row.get("parent") for row in rows if row.get("id")}
    structural_children = {
        row["parent"]
        for row in rows
        if row.get("parent") and row["kind"] in ("clause", "item")
    }
    chunks = WINDOWS.build_arm(prepared, WINDOWS.ARMS["A8"])
    assert chunks
    # Hai ngưỡng đăng ký trước của A8: trần lá 768 token (ADR-0033 B3) và 7.129 con
    # trên artifact đã commit. Test cũ so với chính hằng nên đổi 768 → 512 vẫn xanh.
    assert WINDOWS.LEAF_TOKENS == 768
    assert len(chunks) == 7129
    assert len({chunk["chunk_id"] for chunk in chunks}) == len(chunks)
    for chunk in chunks:
        assert chunk["parent_id"] and chunk["root_id"]
        assert kind_of[chunk["root_id"]] == "article"
        assert kind_of[chunk["parent_id"]] in ("clause", "article")
        leaf = chunk["provision_id"]
        assert kind_of[leaf] in ("item", "clause", "article")
        chain = []
        current = leaf
        while current:
            chain.append(current)
            current = parent_of.get(current)
        # parent = Khoản **gần nhất** (chính lá nếu nó là Khoản), không phải Điều.
        nearest_clause = next(
            (pid for pid in chain if kind_of[pid] == "clause"), chain[-1]
        )
        assert chunk["parent_id"] == nearest_clause
        assert chunk["root_id"] == chain[-1]
        assert chunk["n_tokens"] <= WINDOWS.LEAF_TOKENS
        assert chunk["provision_spans"]
        # Lá thật: Điểm/Khoản/Điều không còn con cấu trúc nào (trừ đoạn kết của cha).
        if chunk["part"] is None:
            assert leaf not in structural_children


def test_arm_cat_cu_khong_doi_so_chunk(real):
    """Artifact arm cũ không đổi byte: số chunk A4/A5/A6 khớp ADR-0033 addendum B12."""
    prepared, _rows = real
    counts = {
        name: len(WINDOWS.build_arm(prepared, WINDOWS.ARMS[name]))
        for name in ("A4", "A5", "A6")
    }
    assert counts == {"A4": 943, "A5": 1068, "A6": 1156}


def test_a7_nguong_q90_va_tat_dinh(synthetic, tmp_path):
    """A7 (ADR-0033 addendum B9): ngưỡng = `percentile(distances, 0.90)` nội suy tuyến
    tính, cắt khi `1 − cos ≥ Q90`, hai lượt dựng ra cùng byte, không header, không vắt
    qua `doc_id`, mọi chunk ≤ 512 token và phủ ≥ 1 provision."""
    from traffic_law_chatbot.retrieval.eval import percentile

    flags, threshold = WINDOWS._semantic_flags(synthetic.semantic)
    distances = [
        value for doc in synthetic.semantic.values() for value in doc["distances"]
    ]
    assert threshold == percentile(distances, WINDOWS.SEMANTIC_Q)
    assert WINDOWS.SEMANTIC_Q == 0.90
    for doc_id, doc in synthetic.semantic.items():
        assert flags[doc_id] == [value >= threshold for value in doc["distances"]]
    # Fixture xen kẽ 0,1/0,9: Q90 = 0,9 nên **chỉ** cặp 0,9 bị cắt ⇒ còn chỗ gom.
    cuts = sum(sum(doc_flags) for doc_flags in flags.values())
    assert 0 < cuts < len(distances)

    first = WINDOWS.build_arm(synthetic, WINDOWS.ARMS["A7"])
    second = WINDOWS.build_arm(synthetic, WINDOWS.ARMS["A7"])
    left, right = tmp_path / "a7.jsonl", tmp_path / "a7-again.jsonl"
    WINDOWS.write_chunks(first, left, WINDOWS.CORPUS_CODE)
    WINDOWS.write_chunks(second, right, WINDOWS.CORPUS_CODE)
    assert left.read_bytes() == right.read_bytes()
    assert len({chunk["chunk_id"] for chunk in first}) == len(first)
    for chunk in first:
        assert chunk["header"] == ""
        assert chunk["n_tokens"] <= WINDOWS.WINDOW_TOKENS
        assert chunk["provision_spans"]
        assert chunk["chunk_id"].split(":w", 1)[0] == chunk["doc_id"]

    # Mỗi điểm cắt của Q90 phải là **ranh giới chunk**: gom chung cả văn bản rồi mới
    # gom lại (bỏ điểm cắt) vẫn ra chunk ≤ 512 nhưng trùng A6 — đây là chỗ canh.
    ends: dict[str, set[int]] = {
        doc_id: set() for doc_id in synthetic.semantic
    }
    for chunk in first:
        start, _, end = chunk["chunk_id"].split(":w", 1)[1].partition("-")
        ends[chunk["doc_id"]].add(int(end))
    for doc_id, doc in synthetic.semantic.items():
        for index, cut in enumerate(flags[doc_id]):
            if cut:
                assert doc["spans"][index][1] in ends[doc_id]
    assert any(ends[doc_id] for doc_id in ends)


def test_a7_tu_choi_khoang_cach_vat_qua_van_ban(tmp_path):
    """Khoảng cách phải bằng **số câu − 1** trong từng văn bản: một cặp vắt qua
    `doc_id` (nối hai văn bản rồi mới tính cặp) làm lệch đúng phép đếm này."""
    path = tmp_path / "sentences.jsonl"
    path.write_text(
        json.dumps(
            {
                "doc_id": "A/2024/NĐ-CP",
                "spans": [[0, 5], [5, 9]],
                "distances": [0.1, 0.2],
            },
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    with pytest.raises(WINDOWS.WindowBuildError, match="số câu − 1"):
        WINDOWS.read_semantic(path)
