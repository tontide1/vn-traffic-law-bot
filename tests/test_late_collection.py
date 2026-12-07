"""Hợp đồng arm A10 late chunking (P10-06, ADR-0033 addendum B8).

Ba thứ ticket 06 bắt phải canh:

1. `embed_index.index_chunks` **không đổi hành vi mặc định** — vẫn nhúng
   `chunk["text"]` (CLS của A0) vào collection sản phẩm; late chunking là đường riêng
   trong `scripts/build_late_collection.py`.
2. `late_truncated` đánh dấu đúng Điều bị cắt cửa sổ, và tệp `chunks.jsonl` của
   artifact là **bản sao byte-identical** của A0.
3. Span vắt qua ranh giới cửa sổ lấy **trung bình có trọng số độ dài**.

Bất biến mạnh nhất của phép ánh xạ (không cần GPU): token của span giải mã ra đúng
thân chunk, nên vector pool đúng chỗ chữ của chunk nằm trong Điều.
"""

from __future__ import annotations

import importlib.util
import json
import sys
import types
from pathlib import Path

import pytest

from traffic_law_chatbot.corpus.embed_tokenizer import load_tokenizer
from traffic_law_chatbot.retrieval import embed_index as E
from traffic_law_chatbot.retrieval.chunk_file import prepare_chunks

ROOT = Path(__file__).resolve().parents[1]
CORPUS = "2026-10-08@deadbeef"


def _load_script(name: str):
    path = ROOT / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


A10 = _load_script("build_late_collection")


def _row(pid, kind, parent, order, text, doc_id="D/2024/NĐ-CP"):
    return {
        "id": pid,
        "doc_id": doc_id,
        "kind": kind,
        "address": None,
        "parent": parent,
        "order": order,
        "text": text,
        "index": True,
        "status": "con_hieu_luc",
        "status_via": [],
        "status_inherited_from": None,
        "chapter": None,
        "chapter_title": None,
        "section": None,
        "section_title": None,
        "corpus": CORPUS,
    }


# --- 1) index_chunks mặc định không đổi -------------------------------------


class _Vectors:
    """Đủ giống mảng numpy cho `embed_index.embed_texts` (astype → tolist)."""

    def __init__(self, rows: list[list[float]]) -> None:
        self._rows = rows

    def astype(self, _dtype: str) -> _Vectors:
        return self

    def tolist(self) -> list[list[float]]:
        return self._rows


class _FakeModel:
    """Model nhúng giả: vector = (độ dài text, 1.0) để nhận ra text nào được nhúng."""

    def __init__(self) -> None:
        self.texts: list[str] = []

    def encode(self, texts, **_kwargs) -> _Vectors:
        self.texts.extend(texts)
        return _Vectors([[float(len(text)), 1.0] for text in texts])


class _FakeClient:
    """Qdrant giả: ghi lại collection, điểm và payload của lần nạp."""

    def __init__(self) -> None:
        self.collections: dict[str, object] = {}
        self.points: dict[str, list] = {}

    def collection_exists(self, name: str) -> bool:
        return name in self.collections

    def create_collection(self, collection_name: str, vectors_config) -> None:
        self.collections[collection_name] = vectors_config

    def delete_collection(self, name: str) -> None:
        self.collections.pop(name, None)
        self.points.pop(name, None)

    def upsert(self, collection_name: str, points, wait: bool = True) -> None:
        self.points.setdefault(collection_name, []).extend(points)

    def count(self, collection_name: str, exact: bool = True):
        return types.SimpleNamespace(count=len(self.points.get(collection_name, [])))


def _fake_qdrant(monkeypatch) -> None:
    """Stub `qdrant_client.models` cho `ensure_collection` khi tạo collection.

    Test dùng client giả nên không cần thư viện Qdrant thật; CI chỉ cài `--extra dev`
    (không có `qdrant_client`), còn máy Arch thì import thật vẫn chạy được.
    """
    models = types.SimpleNamespace(
        Distance=types.SimpleNamespace(COSINE="cosine"),
        VectorParams=lambda size, distance: (size, distance),
        PointStruct=lambda *, id, vector, payload: types.SimpleNamespace(
            id=id, vector=vector, payload=payload
        ),
    )
    package = types.SimpleNamespace(models=models)
    monkeypatch.setitem(sys.modules, "qdrant_client", package)
    monkeypatch.setitem(sys.modules, "qdrant_client.models", models)


def _fake_torch(monkeypatch) -> None:
    """`index_chunks` chỉ dùng torch để đo VRAM — thay bằng stub cho môi trường dev."""
    torch = types.SimpleNamespace(
        cuda=types.SimpleNamespace(
            reset_peak_memory_stats=lambda: None,
            max_memory_allocated=lambda: 0,
        )
    )
    monkeypatch.setitem(sys.modules, "torch", torch)


def _chunk_file(directory: Path, chunks: list[dict]) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "chunks.jsonl").write_text(
        "".join(
            json.dumps({"corpus": CORPUS, **chunk}, ensure_ascii=False) + "\n"
            for chunk in chunks
        ),
        encoding="utf-8",
    )


def _fixture_rows() -> list[dict]:
    return [
        _row("D/2024/NĐ-CP:Điều1", "article", None, 0, "Điều 1. Phạt tiền"),
        _row(
            "D/2024/NĐ-CP:Điều1.Khoản1",
            "clause",
            "D/2024/NĐ-CP:Điều1",
            1,
            "1. Phạt tiền.",
        ),
        _row("D/2024/NĐ-CP:Điều2", "article", None, 2, "Điều 2. Vượt đèn đỏ"),
        _row(
            "D/2024/NĐ-CP:Điều2.Khoản1",
            "clause",
            "D/2024/NĐ-CP:Điều2",
            3,
            "1. Người điều khiển xe ô tô vượt đèn đỏ bị phạt tiền từ 4.000.000 "
            "đồng đến 6.000.000 đồng và bị tước giấy phép lái xe từ 01 tháng đến "
            "03 tháng theo quy định của pháp luật.",
        ),
    ]


def test_index_chunks_mac_dinh_van_nhung_text_chunk_vao_collection_san_pham(
    monkeypatch, tmp_path
):
    """`index_chunks` mặc định: nhúng `chunk["text"]` (CLS A0) vào collection sản phẩm.

    Nếu ai nối late chunking vào đường nạp sản phẩm, text đem nhúng và vector nạp sẽ
    đổi (Điều thay vì chunk, pool thay vì CLS) ⇒ test đỏ.
    """
    chunks, _stats = prepare_chunks(_fixture_rows())
    _chunk_file(tmp_path, chunks)
    _fake_torch(monkeypatch)
    _fake_qdrant(monkeypatch)
    model = _FakeModel()
    client = _FakeClient()

    stats = E.index_chunks(client, model, artifacts=tmp_path)

    assert model.texts == [chunk["text"] for chunk in chunks]
    assert list(client.collections) == [E.COLLECTION]
    assert stats["collection"] == E.COLLECTION
    assert stats["chunks"] == len(chunks)
    assert stats["upserted"] == len(chunks)
    points = client.points[E.COLLECTION]
    assert {point.payload["text"] for point in points} == {
        chunk["text"] for chunk in chunks
    }
    assert [point.vector for point in points] == [
        [float(len(chunk["text"])), 1.0] for chunk in chunks
    ]


# --- 2) span token + late_truncated + artifact -------------------------------


def test_span_token_khop_than_chunk_va_late_truncated_danh_dau_dieu_bi_cat(
    tmp_path,
):
    """Điều dài hơn cửa sổ ⇒ mọi chunk của nó `late_truncated`; span token giải mã ra
    đúng thân chunk; `chunks.jsonl` của artifact là bản sao byte-identical."""
    rows = _fixture_rows()
    chunks, _stats = prepare_chunks(rows)
    articles = A10.article_texts(rows)
    spans, counts = A10.chunk_spans(chunks, articles)
    assert counts == {"exact": len(chunks)}

    window = 10
    plan = A10.late_plan(spans, articles, window=window)
    encoder = load_tokenizer()
    for span, chunk in zip(spans, chunks, strict=True):
        info = plan.per_chunk[span.chunk_id]
        decoded = encoder.decode(
            plan.ids[span.article_id][info["token_start"] : info["token_end"]]
        )
        assert A10.normalized(decoded)[0] == A10.normalized(chunk["body"])[0]

    short = plan.per_chunk["D/2024/NĐ-CP:Điều1"]
    long = plan.per_chunk["D/2024/NĐ-CP:Điều2"]
    assert short["article_windows"] == 1
    assert long["article_windows"] > 1
    assert A10.late_truncated_ratio(plan) == (1, 2, 0.5)

    a0 = tmp_path / "a0"
    _chunk_file(a0, chunks)
    (a0 / "documents.jsonl").write_text(
        json.dumps({"doc_id": "D/2024/NĐ-CP", "corpus": CORPUS}, ensure_ascii=False)
        + "\n",
        encoding="utf-8",
    )
    out = tmp_path / "a10"
    written = A10.write_artifact(a0_dir=a0, out_dir=out, spans=spans, plan=plan)
    assert written["chunks_sha256"] == written["a0_chunks_sha256"]
    assert (out / "chunks.jsonl").read_bytes() == (a0 / "chunks.jsonl").read_bytes()
    copied = (out / "documents.jsonl").read_bytes()
    assert copied == (a0 / "documents.jsonl").read_bytes()

    spans_file = (out / "late_spans.jsonl").read_text(encoding="utf-8")
    rows = [json.loads(line) for line in spans_file.splitlines()]
    flagged = {row["chunk_id"]: row["late_truncated"] for row in rows}
    assert flagged == {
        "D/2024/NĐ-CP:Điều1": False,
        "D/2024/NĐ-CP:Điều2": True,
    }
    assert all(row["span_windows"] >= 1 for row in rows)


# --- 3) vắt mốc cửa sổ: trung bình có trọng số độ dài -----------------------


def test_span_vat_moc_cua_so_lay_trung_binh_co_trong_so_do_dai():
    """Span 8..13 với cửa sổ 10 ⇒ 2 token ở cửa sổ 0 và 3 token ở cửa sổ 1 (trọng số
    2:3), rồi chuẩn hoá L2 — không phải trung bình cộng đều hai vector."""
    slices = A10.window_slices(8, 13, window=10)
    assert slices == [(0, 8, 10, 2), (1, 0, 3, 3)]

    vector = A10.combine([([1.0, 0.0], 2), ([0.0, 1.0], 3)])
    assert vector == pytest.approx([2 / 5 / (13 / 25) ** 0.5, 3 / 5 / (13 / 25) ** 0.5])
    assert sum(value * value for value in vector) == pytest.approx(1.0)
    even = A10.combine([([1.0, 0.0], 1), ([0.0, 1.0], 1)])
    assert even == pytest.approx([2**-0.5, 2**-0.5])
    assert vector != pytest.approx(even)
