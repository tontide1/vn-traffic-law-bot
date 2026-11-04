"""Hợp đồng artifact A1 (P6-03, ADR-0029 + addendum 01/11/2026).

Chỉ kiểm biên dựng artifact: guard sha256 cắn và không tạo output, `provisions.jsonl`
byte-identical + `chunks.jsonl` đọc lại được đúng mã corpus (`_corpus_code` chạy thật),
và `chunk_id` tất định trên artifact thật.
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import sys
from pathlib import Path

import pytest

from traffic_law_chatbot.corpus import build
from traffic_law_chatbot.retrieval.chunk_file import _corpus_code, read_chunks

ROOT = Path(__file__).resolve().parents[1]


def _load_a1():
    path = ROOT / "scripts" / "build_a1_artifact.py"
    spec = importlib.util.spec_from_file_location("build_a1_artifact", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


A1 = _load_a1()


def test_guard_sha256_do_va_khong_tao_output(tmp_path):
    """Đổi đúng 1 byte trên bản copy ⇒ abort, exit khác 0, không tạo thư mục ra."""
    source = build.COMMITTED
    bad = tmp_path / "artifact"
    bad.mkdir()
    for name in ("provisions.jsonl", "documents.jsonl", "chunks.jsonl"):
        shutil.copyfile(source / name, bad / name)
    data = bytearray((bad / "provisions.jsonl").read_bytes())
    data[0] = ord("[")
    (bad / "provisions.jsonl").write_bytes(data)

    out = tmp_path / "out"
    with pytest.raises(SystemExit) as exc:
        A1.main(["--artifacts", str(bad), "--out", str(out)])
    assert "sha256" in str(exc.value)
    assert not out.exists()


def test_artifact_a1_giu_provisions_va_doc_lai_duoc(tmp_path):
    """Bản thật: provisions byte-identical, mã corpus giữ nguyên, đọc lại đủ chunk."""
    source = build.COMMITTED
    out = tmp_path / "a1"
    assert (
        A1.main(
            [
                "--artifacts",
                str(source),
                "--out",
                str(out),
                "--built-at",
                "2026-11-04",
            ]
        )
        == 0
    )
    assert (out / "provisions.jsonl").read_bytes() == (
        source / "provisions.jsonl"
    ).read_bytes()
    rows = build.read_jsonl(out / "provisions.jsonl")
    assert _corpus_code(out, rows) == A1.CORPUS_CODE

    chunks, code = read_chunks(out / "chunks.jsonl")
    assert code == A1.CORPUS_CODE
    assert len(chunks) == len({chunk["chunk_id"] for chunk in chunks})
    assert max(chunk["n_tokens"] for chunk in chunks) <= A1.CONFIG.max_len
    # Cấu hình trần mở thật sự có hiệu lực: A0 (512) không thể sinh chunk > 768.
    assert max(chunk["n_tokens"] for chunk in chunks) > 768

    meta = json.loads((out / "corpus.json").read_text(encoding="utf-8"))
    assert meta["built_at"] == "2026-11-04"
    assert meta["config_hash"] == A1.config_hash(A1.CONFIG)
    report = json.loads((out / "report.json").read_text(encoding="utf-8"))
    assert report["chunks"] == len(chunks)
    assert report["tokens"]["sum"] == sum(chunk["n_tokens"] for chunk in chunks)


def test_chunk_id_tat_dinh_tren_artifact_that():
    """Hai lượt chunk hoá lại từ cùng `provisions.jsonl` ra cùng chunk_id + text."""
    rows = build.read_jsonl(build.COMMITTED / "provisions.jsonl")
    documents = {
        row["doc_id"]: row
        for row in build.read_jsonl(build.COMMITTED / "documents.jsonl")
    }
    first, _ = A1.build_chunks(rows, documents)
    second, _ = A1.build_chunks(rows, documents)
    assert [chunk["chunk_id"] for chunk in first] == [
        chunk["chunk_id"] for chunk in second
    ]
    assert [chunk["text"] for chunk in first] == [chunk["text"] for chunk in second]
