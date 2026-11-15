"""Hợp đồng arm A9 contextual (P10-05, ADR-0033 §1 + addendum B7).

Ba thứ ticket 05 bắt phải canh: model **ghim** (không đọc `LLM_MODEL` sống), cache khoá
theo `(chunk_id, prompt_hash)`, và `ctx_failed` khớp đúng số dòng dùng text trần. Thêm
một bất biến artifact: dựng lại **từ cache** ra byte-identical.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CORPUS = "2026-10-08@bfc575b04422"
SHARED = {
    "cleaning_log.jsonl": {"corpus": CORPUS, "log": []},
    "documents.jsonl": {
        "doc_id": "A/2024/NĐ-CP",
        "label": "Văn bản A",
        "corpus": CORPUS,
    },
    "provisions.jsonl": {"id": "A/2024/NĐ-CP:Điều1", "corpus": CORPUS},
    "relations.jsonl": {"from": "A/2024/NĐ-CP:Điều1", "corpus": CORPUS},
}


def _load():
    path = ROOT / "scripts" / "build_contextual_chunks.py"
    spec = importlib.util.spec_from_file_location("build_contextual_chunks", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


A9 = _load()


def _chunk(chunk_id: str, body: str, doc_id: str = "A/2024/NĐ-CP") -> dict:
    header = f"Văn bản A\n{chunk_id.split(':')[-1]}"
    return {
        "chunk_id": chunk_id,
        "provision_id": chunk_id,
        "doc_id": doc_id,
        "kind": "article",
        "part": None,
        "clause_id": None,
        "chapter": None,
        "chapter_title": None,
        "section": None,
        "section_title": None,
        "header": header,
        "body": body,
        "text": f"{header}\n{body}",
        "n_tokens": 1,
        "footnotes": [],
        "status": "con_hieu_luc",
        "via": [],
        "repealed_payload": [],
    }


def _a0_dir(tmp_path: Path, chunks: list[dict]) -> Path:
    """Artifact A0 tí hon: `chunks.jsonl` + tệp dùng chung (byte-identical khi copy)."""
    a0 = tmp_path / "a0"
    a0.mkdir()
    (a0 / "chunks.jsonl").write_text(
        "".join(
            json.dumps({"corpus": CORPUS, **chunk}, ensure_ascii=False) + "\n"
            for chunk in chunks
        ),
        encoding="utf-8",
    )
    for name, payload in SHARED.items():
        line = json.dumps(payload, ensure_ascii=False) + "\n"
        (a0 / name).write_text(line, encoding="utf-8")
    (a0 / "sources.sha256").write_text("abc  doc.md\n", encoding="utf-8")
    return a0


def _fake_call(contexts: dict[str, str], seen: list[dict] | None = None):
    """Gọi giả: bồi cảnh tra theo `chunk_id` lấy từ phần "Văn bản ... (doc_id)"."""

    def call(payload: dict) -> dict:
        if seen is not None:
            seen.append(payload)
        user = payload["messages"][1]["content"]
        for chunk_id, context in contexts.items():
            if chunk_id.split(":")[-1] in user or chunk_id in user:
                return {
                    "text": context,
                    "model": A9.MODEL,
                    "cost": 0.00001,
                    "usage": {"prompt_tokens": 10, "completion_tokens": 5},
                }
        raise AssertionError(f"không khớp chunk nào: {user[:80]}")

    return call


def test_model_ghim_khong_doc_env(monkeypatch):
    """`LLM_MODEL` của app đổi được; lượt đo phải ghim đúng model của ADR-0033 §1."""
    monkeypatch.setenv("LLM_MODEL", "google/gemini-3.5-flash-lite")
    chunk = _chunk("A/2024/NĐ-CP:Điều1", "Nội dung")
    payload = A9.payload_for(chunk, "Văn bản A", "PROMPT")
    assert payload["model"] == "deepseek/deepseek-v4.1-flash-1017"
    assert payload["model"] != "google/gemini-3.5-flash-lite"
    assert payload["reasoning"] == {"effort": A9.EFFORT}
    assert payload["max_tokens"] == A9.MAX_TOKENS


def test_cache_khoa_theo_chunk_va_prompt_hash(tmp_path):
    chunks = [_chunk("A/2024/NĐ-CP:Điều1", "aaa"), _chunk("A/2024/NĐ-CP:Điều2", "bbb")]
    contexts = {
        "A/2024/NĐ-CP:Điều1": "bồi cảnh 1",
        "A/2024/NĐ-CP:Điều2": "bồi cảnh 2",
    }
    cache_path = tmp_path / "context.jsonl"
    common = {
        "chunks": chunks,
        "labels": {"A/2024/NĐ-CP": "Văn bản A"},
        "cache_path": cache_path,
        "call": _fake_call(contexts),
        "today": "2026-11-16",
    }
    first = A9.run(prompt="PROMPT", cache=A9.load_cache(cache_path), **common)
    assert first["called"] == 2

    again = A9.run(prompt="PROMPT", cache=A9.load_cache(cache_path), **common)
    assert again["called"] == 0  # cùng (chunk_id, prompt_hash) ⇒ cache hit

    changed = A9.run(prompt="PROMPT KHÁC", cache=A9.load_cache(cache_path), **common)
    assert changed["called"] == 2  # đổi prompt ⇒ prompt_hash mới, miss toàn bộ

    raw = cache_path.read_text(encoding="utf-8").splitlines()
    rows = [json.loads(line) for line in raw]
    old = [row for row in rows if row["prompt_hash"] == A9.prompt_hash("PROMPT")]
    assert len(old) == 2
    assert {row["model"] for row in old} == {A9.MODEL}
    ids = {row["chunk_id"] for row in old}
    assert ids == {"A/2024/NĐ-CP:Điều1", "A/2024/NĐ-CP:Điều2"}


def test_ctx_failed_dem_dung_so_dong_text_tran(tmp_path):
    chunks = [
        _chunk("A/2024/NĐ-CP:Điều1", "một"),
        _chunk("A/2024/NĐ-CP:Điều2", "hai"),
        _chunk("A/2024/NĐ-CP:Điều3", "ba"),
        _chunk("A/2024/NĐ-CP:Điều4", "bốn"),
    ]
    a0 = _a0_dir(tmp_path, chunks)
    out = tmp_path / "a9"
    prompt = "PROMPT"
    digest = A9.prompt_hash(prompt)
    cache_path = out / "context.jsonl"
    out.mkdir()
    ok_row = {
        "key": A9.cache_key("A/2024/NĐ-CP:Điều1", digest),
        "chunk_id": "A/2024/NĐ-CP:Điều1",
        "prompt_hash": digest,
        "date": "2026-11-16",
        "model": A9.MODEL,
        "cost": 0.00002,
        "usage": {"prompt_tokens": 10, "completion_tokens": 5, "reasoning_tokens": 3},
        "ok": True,
        "context": "Bồi cảnh cho Điều 1",
    }
    failed_row = {
        **ok_row,
        "key": A9.cache_key("A/2024/NĐ-CP:Điều2", digest),
        "chunk_id": "A/2024/NĐ-CP:Điều2",
        "ok": False,
        "context": "",
        "error": "ReadTimeout",
    }
    empty_row = {
        **ok_row,
        "key": A9.cache_key("A/2024/NĐ-CP:Điều3", digest),
        "chunk_id": "A/2024/NĐ-CP:Điều3",
        "ok": True,
        "context": "   ",
    }
    cache_path.write_text(
        "".join(
            json.dumps(row, ensure_ascii=False) + "\n"
            for row in (ok_row, failed_row, empty_row)
        ),
        encoding="utf-8",
    )
    report = A9.materialize(
        a0_dir=a0,
        out_dir=out,
        cache=A9.load_cache(cache_path),
        prompt=prompt,
        cache_path=cache_path,
    )
    rows = [
        json.loads(line)
        for line in (out / "chunks.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    # Điều 2 (lỗi), Điều 3 (rỗng), Điều 4 (không có dòng cache) ⇒ text trần.
    assert report["ctx_failed"] == 3
    assert report["ctx_failed_ratio"] == 0.75
    # `cost_usd` là tổng thật: dòng lỗi vẫn bị tính tiền (thinking cắt trần vẫn bill).
    # `cost_usd_ok` chỉ cộng dòng dùng được, giữ để đối chiếu chứ không phải tổng chi.
    assert report["cost_usd"] == pytest.approx(0.00006)
    assert report["cost_usd_ok"] == pytest.approx(0.00004)
    # `usage` cộng **cả** dòng lỗi (cắt trần vẫn tốn token) để chia tiền cho token ra
    # đơn giá đúng; `usage_ok` chỉ cộng dòng dùng được (p10-fix N4).
    assert report["usage"]["prompt_tokens"] == 30
    assert report["usage_ok"]["prompt_tokens"] == 20
    assert rows[0]["text"] == "Bồi cảnh cho Điều 1\n\nVăn bản A\nĐiều1\nmột"
    assert [row["text"] for row in rows[1:]] == [
        chunk["text"] for chunk in chunks[1:]
    ]
    assert rows[0]["n_tokens"] > 1  # đếm lại token trên text có bồi cảnh


def test_dung_lai_tu_cache_byte_identical(tmp_path):
    chunks = [
        _chunk("A/2024/NĐ-CP:Điều1", "một"),
        _chunk("A/2024/NĐ-CP:Điều2", "hai"),
    ]
    a0 = _a0_dir(tmp_path, chunks)
    out = tmp_path / "a9"
    out.mkdir()
    prompt = "PROMPT"
    digest = A9.prompt_hash(prompt)
    cache_path = out / "context.jsonl"
    cache_path.write_text(
        json.dumps(
            {
                "key": A9.cache_key("A/2024/NĐ-CP:Điều1", digest),
                "chunk_id": "A/2024/NĐ-CP:Điều1",
                "prompt_hash": digest,
                "date": "2026-11-16",
                "model": A9.MODEL,
                "cost": 0.00002,
                "usage": {},
                "ok": True,
                "context": "Bồi cảnh cho Điều 1",
            },
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )

    def build() -> str:
        A9.materialize(
            a0_dir=a0,
            out_dir=out,
            cache=A9.load_cache(cache_path),
            prompt=prompt,
            cache_path=cache_path,
        )
        return hashlib.sha256((out / "chunks.jsonl").read_bytes()).hexdigest()

    assert build() == build()
    for name in SHARED:
        assert (out / name).read_bytes() == (a0 / name).read_bytes()


def test_chay_song_song_ghi_du_dong_cache(tmp_path):
    """Đường chạy toàn bộ dùng thread: kết quả cache phải y như chạy tuần tự."""
    chunks = [_chunk(f"A/2024/NĐ-CP:Điều{i}", f"nội dung {i}") for i in range(1, 9)]
    cache_path = tmp_path / "context.jsonl"

    def call(payload: dict) -> dict:
        return {
            "text": "bồi cảnh",
            "model": A9.MODEL,
            "cost": 0.00001,
            "usage": {"finish_reason": "stop"},
        }

    stats = A9.run_parallel(
        chunks,
        {"A/2024/NĐ-CP": "Văn bản A"},
        prompt="PROMPT",
        cache=A9.load_cache(cache_path),
        cache_path=cache_path,
        call=call,
        workers=4,
        today="2026-11-16",
    )
    assert (stats["called"], stats["ok"], stats["failed"]) == (8, 8, 0)
    rows = cache_path.read_text(encoding="utf-8").splitlines()
    assert len(rows) == 8
    again = A9.run_parallel(
        chunks,
        {"A/2024/NĐ-CP": "Văn bản A"},
        prompt="PROMPT",
        cache=A9.load_cache(cache_path),
        cache_path=cache_path,
        call=call,
        workers=4,
    )
    assert again["called"] == 0
