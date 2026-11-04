"""Dựng artifact A1 — cây provision trần mở (P6-03, ADR-0029 + addendum 01/11/2026).

A1 = cùng cây provision A0 nhưng `ChunkConfig(max_tokens=1024, leaf_max_tokens=768,
max_len=1024)`. Script **không parse lại nguồn**: đọc `provisions.jsonl` đã commit,
chunk hoá bằng `chunker.chunk_document(..., config=...)` rồi `apply_status` như A0.
`provisions.jsonl` của A1 là bản copy **byte-identical**; `chunks.jsonl` mang **cùng**
mã Bản corpus, phân biệt arm bằng ngày dựng + `config_hash`. Guard sha256 chạy
**trước** khi tạo thư mục ra.

    uv run python scripts/build_a1_artifact.py
    uv run python scripts/build_a1_artifact.py --out /tmp/p6-a1
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from dataclasses import asdict, fields
from datetime import date
from pathlib import Path

from traffic_law_chatbot.corpus import build
from traffic_law_chatbot.corpus.chunker import ChunkConfig, chunk_document, chunk_stats
from traffic_law_chatbot.retrieval.chunk_file import (
    CHUNKS_FILENAME,
    _corpus_code,
    read_chunks,
    write_chunks,
)
from traffic_law_chatbot.retrieval.chunk_index import apply_status

__all__ = [
    "CONFIG",
    "CORPUS_CODE",
    "PROVISIONS_SHA256",
    "WindowBuildError",
    "build_chunks",
    "config_hash",
    "main",
]

REPO_ROOT = Path(__file__).resolve().parents[1]


def _load_window_builder():
    """Nạp `scripts/build_window_artifacts.py` để dùng lại guard + helper artifact."""
    path = Path(__file__).with_name("build_window_artifacts.py")
    spec = importlib.util.spec_from_file_location("build_window_artifacts", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


_WINDOWS = _load_window_builder()
CORPUS_CODE = _WINDOWS.CORPUS_CODE
PROVISIONS_SHA256 = _WINDOWS.PROVISIONS_SHA256
WindowBuildError = _WINDOWS.WindowBuildError

# Hàng giữa bảng ba hàng trần của ADR-0016; trục ablation RQ4 (ADR-0029).
CONFIG = ChunkConfig(max_tokens=1024, leaf_max_tokens=768, max_len=1024)


def config_hash(config: ChunkConfig) -> str:
    """Mã băm ổn định của `ChunkConfig` (16 hex, như `VariantConfig.config_hash`)."""
    payload = {field.name: getattr(config, field.name) for field in fields(config)}
    canon = json.dumps(
        payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")
    )
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()[:16]


def build_chunks(
    rows: list[dict], documents: dict[str, dict], config: ChunkConfig = CONFIG
) -> tuple[list[dict], dict]:
    """Chunk hoá lại từ `provisions.jsonl` rồi áp trạng thái (như `prepare_chunks`)."""
    by_doc: dict[str, list[dict]] = {}
    for row in rows:
        by_doc.setdefault(row["doc_id"], []).append(row)
    chunks: list[dict] = []
    for doc_id, doc_rows in by_doc.items():
        label = documents.get(doc_id, {}).get("label") or doc_id
        chunks += chunk_document(doc_rows, label, config=config)
    return apply_status(chunks, rows)


def _token_stats(chunks: list[dict]) -> dict:
    stats = chunk_stats(chunks)
    return {
        "chunks": len(chunks),
        "median": stats.get("median", 0),
        "p90": stats.get("p90", 0),
        "p99": stats.get("p99", 0),
        "max": stats.get("max", 0),
        "sum": sum(chunk["n_tokens"] for chunk in chunks),
    }


def _delta(a1: dict, a0: dict) -> dict:
    out = {}
    for key in ("chunks", "median", "p90", "p99", "max", "sum"):
        base = a0[key]
        out[key] = {
            "a1": a1[key],
            "a0": base,
            "diff": a1[key] - base,
            "pct": round((a1[key] - base) / base * 100, 2) if base else None,
        }
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--artifacts", type=Path, default=build.COMMITTED)
    parser.add_argument("--out", type=Path, default=Path("artifacts/p6-a1"))
    parser.add_argument("--built-at", default=date.today().isoformat())
    args = parser.parse_args(argv)

    # Guard chạy trước mọi thao tác ghi: bản lệch sha256 không được tạo ra output.
    try:
        digest = _WINDOWS.verify_provisions(args.artifacts / "provisions.jsonl")
    except WindowBuildError as exc:
        raise SystemExit(str(exc)) from exc

    rows = build.read_jsonl(args.artifacts / "provisions.jsonl")
    documents = {
        row["doc_id"]: row
        for row in build.read_jsonl(args.artifacts / "documents.jsonl")
    }
    chunks, status_stats = build_chunks(rows, documents)
    a0_chunks, a0_code = read_chunks(args.artifacts / CHUNKS_FILENAME)
    if a0_code != CORPUS_CODE:
        raise SystemExit(
            f"ABORT: {CHUNKS_FILENAME} A0 mang mã {a0_code!r} != {CORPUS_CODE!r}"
        )

    a1 = _token_stats(chunks)
    a0 = _token_stats(a0_chunks)
    config_digest = config_hash(CONFIG)
    report = {
        "arm": "A1",
        "corpus": CORPUS_CODE,
        "provisions_sha256": digest,
        "built_at": args.built_at,
        "chunk_config": asdict(CONFIG),
        "config_hash": config_digest,
        "chunks": a1["chunks"],
        "tokens": {key: a1[key] for key in ("median", "p90", "p99", "max", "sum")},
        "over_max_len": sum(1 for c in chunks if c["n_tokens"] > CONFIG.max_len),
        "status_stats": status_stats,
        "a0": a0,
        "delta": _delta(a1, a0),
    }

    args.out.mkdir(parents=True, exist_ok=True)
    provisions_path = (args.artifacts / "provisions.jsonl").resolve()
    try:
        shown_path = provisions_path.relative_to(REPO_ROOT)
    except ValueError:
        shown_path = provisions_path
    corpus_meta = {
        "arm": "A1",
        "corpus": CORPUS_CODE,
        "provisions_sha256": digest,
        "provisions": shown_path.as_posix(),
        "built_at": args.built_at,
        "chunk_config": asdict(CONFIG),
        "config_hash": config_digest,
    }

    _WINDOWS._copy_shared(args.artifacts, args.out)
    _WINDOWS._write_meta(args.out / "corpus.json", corpus_meta)
    write_chunks(chunks, args.out / CHUNKS_FILENAME, CORPUS_CODE)

    # Tiêu chí 5: chạy thật `_corpus_code` trên artifact vừa ghi (không suy luận).
    out_code = _corpus_code(args.out, build.read_jsonl(args.out / "provisions.jsonl"))
    if out_code != CORPUS_CODE:
        raise SystemExit(f"ABORT: artifact A1 mang mã {out_code!r} != {CORPUS_CODE!r}")
    kept, read_code = read_chunks(args.out / CHUNKS_FILENAME)
    if read_code != CORPUS_CODE or len(kept) != len(chunks):
        raise SystemExit(
            f"ABORT: đọc lại {args.out / CHUNKS_FILENAME} lệch "
            f"(mã {read_code!r}, {len(kept)} chunk != {len(chunks)})"
        )
    _WINDOWS._write_meta(args.out / "report.json", report)

    print(
        f"A1: {a1['chunks']} chunk sau trạng thái (thô {status_stats['chunks_in']}), "
        f"median {a1['median']} p90 {a1['p90']} p99 {a1['p99']} max {a1['max']}, "
        f"tổng {a1['sum']} token"
    )
    print(
        f"A0: {a0['chunks']} chunk, median {a0['median']} p90 {a0['p90']} "
        f"p99 {a0['p99']} max {a0['max']}, tổng {a0['sum']} token"
    )
    print(
        f"corpus={CORPUS_CODE} built_at={args.built_at} "
        f"config_hash={config_digest} sha256={digest[:8]}…{digest[-4:]}"
    )
    print(f"_corpus_code ok: {out_code}; read_chunks ok: {len(kept)} chunk")
    print(f"artifact -> {args.out}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
