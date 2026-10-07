"""Thống kê chunk toàn corpus (ticket 17 mục 4) — công cụ NGOÀI `build.py`.

Chạy trên artifact đã dựng (mặc định, chạy được ngay cả khi nhánh PDF chưa nối
vào bộ dựng)::

    uv run python scripts/chunk_stats.py
    uv run python scripts/chunk_stats.py --artifacts /tmp/corpus-a

Hoặc dựng thẳng từ registry (đủ 19 đơn vị sau khi `loaded = true` cho nhóm PDF)::

    uv run python scripts/chunk_stats.py --build
    uv run python scripts/chunk_stats.py --build --json

Số đo dùng để so với ADR-0016 và chốt/đóng băng trần chunk (ticket 17).
"""

import argparse
import json
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

from traffic_law_chatbot.corpus import build, registry
from traffic_law_chatbot.corpus.chunker import ChunkConfig, chunk_document, chunk_stats

__all__ = ["collect_chunks", "report"]

# Trạng thái per văn bản — in ra cả khi chưa đo được để thấy độ phủ 19 đơn vị.
MEASURED = "measured"
SKIPPED_UNLOADED = "skipped (loaded=false)"
SKIPPED_PARSER = "skipped (parser not wired)"
SKIPPED_MISSING = "skipped (không có trong artifact)"
EMPTY = "no chunk"


def _chunks_from_artifacts(artifacts: Path) -> dict[str, list[dict]]:
    """Nhóm dòng `provisions.jsonl` theo `doc_id` rồi chunk từng văn bản."""
    rows_by_doc: dict[str, list[dict]] = defaultdict(list)
    for row in build.read_jsonl(artifacts / "provisions.jsonl"):
        rows_by_doc[row["doc_id"]].append(row)
    labels = {doc.doc_id: doc.label for doc in registry.load_documents()}
    return {
        doc_id: chunk_document(rows, labels.get(doc_id, doc_id))
        for doc_id, rows in rows_by_doc.items()
    }


def _chunks_from_registry() -> dict[str, list[dict]]:
    """Dựng rows từ registry cho mọi văn bản `loaded` rồi chunk (đủ 19 đơn vị)."""
    built_at, commit = date.today(), build.current_commit()
    out: dict[str, list[dict]] = {}
    for document in registry.load_documents():
        if not document.loaded:
            continue
        rows = build.build_rows(document, built_at=built_at, commit=commit)
        out[document.doc_id] = chunk_document(rows, document.label)
    return out


def collect_chunks(*, artifacts: Path | None, from_registry: bool) -> dict:
    """Chunk của mọi văn bản đo được, kèm trạng thái các văn bản index chưa đo."""
    documents = registry.load_documents()
    status = {}
    chunks_by_doc: dict[str, list[dict]] = {}
    if from_registry:
        for document in documents:
            if not document.loaded:
                status[document.doc_id] = SKIPPED_UNLOADED
        chunks_by_doc = _chunks_from_registry()
    else:
        chunks_path = (artifacts or build.COMMITTED) / "provisions.jsonl"
        if not chunks_path.exists():
            raise SystemExit(f"chưa có {chunks_path} — chạy build rồi thử lại")
        chunks_by_doc = _chunks_from_artifacts(artifacts or build.COMMITTED)
    for document in documents:
        if not document.index:
            continue
        if document.doc_id in chunks_by_doc:
            status[document.doc_id] = (
                MEASURED if chunks_by_doc[document.doc_id] else EMPTY
            )
        elif not document.loaded:
            status[document.doc_id] = SKIPPED_UNLOADED
        else:
            status[document.doc_id] = SKIPPED_MISSING
    return {
        "documents": documents,
        "status": status,
        "chunks": chunks_by_doc,
    }


def _over_cap(chunks: list[dict], config: ChunkConfig) -> dict:
    """Chunk vượt trần mềm (`max_tokens`, chỉ lá không tách được mới được vượt)
    và vượt trần cứng (`leaf_max_tokens`, không được phép có)."""
    return {
        "over_max_tokens": sum(
            1 for c in chunks if c["n_tokens"] > config.max_tokens
        ),
        "over_leaf_max_tokens": sum(
            1 for c in chunks if c["n_tokens"] > config.leaf_max_tokens
        ),
    }


def _expanded_clauses(chunks: list[dict]) -> int:
    """Số Khoản bị tách thành nhiều chunk (số đo "64 Khoản bị tách" của ADR-0016):
    đếm `clause_id` xuất hiện trong ≥ 2 chunk."""
    per_clause = Counter(c["clause_id"] for c in chunks if c["clause_id"])
    return sum(1 for n in per_clause.values() if n >= 2)


def report(result: dict, config: ChunkConfig) -> dict:
    """Bảng số đo theo văn bản + tổng, dùng chung cho bản in và `--json`.

    Chỉ liệt kê văn bản sinh được chunk (`n_chunks > 0`); văn bản có rows nhưng
    `index = false` hoặc chỉ annex đưa vào `empty_documents`.
    """
    labels = {doc.doc_id: doc.label for doc in result["documents"]}
    per_doc = []
    empty = []
    for doc_id, chunks in sorted(result["chunks"].items()):
        if not chunks:
            empty.append(doc_id)
            continue
        stats = chunk_stats(chunks)
        stats.update(_over_cap(chunks, config))
        stats["expanded_clauses"] = _expanded_clauses(chunks)
        per_doc.append({"doc_id": doc_id, "label": labels.get(doc_id, doc_id), **stats})
    all_chunks = [c for chunks in result["chunks"].values() for c in chunks]
    totals = chunk_stats(all_chunks) if all_chunks else {"n_chunks": 0}
    if all_chunks:
        totals.update(_over_cap(all_chunks, config))
        totals["expanded_clauses"] = _expanded_clauses(all_chunks)
    return {
        "config": {
            "max_tokens": config.max_tokens,
            "leaf_max_tokens": config.leaf_max_tokens,
        },
        "status": result["status"],
        "per_document": per_doc,
        "empty_documents": empty,
        "totals": totals,
    }


_COLUMNS = (
    ("doc_id", 34),
    ("n_chunks", 8),
    ("median", 7),
    ("p90", 6),
    ("p99", 6),
    ("max", 6),
    ("header>2x", 10),
    ("split", 7),
    ("over_cap", 9),
    ("over_leaf", 9),
)


def _print_table(data: dict) -> None:
    head = " ".join(name.ljust(width) for name, width in _COLUMNS)
    print(head)
    print("-" * len(head))
    for row in data["per_document"]:
        values = {
            "doc_id": row["doc_id"],
            "n_chunks": row["n_chunks"],
            "median": row.get("median", 0),
            "p90": row.get("p90", 0),
            "p99": row.get("p99", 0),
            "max": row.get("max", 0),
            "header>2x": f"{row.get('header_heavy_ratio', 0):.3f}",
            "split": row.get("split_parts", 0),
            "over_cap": row.get("over_max_tokens", 0),
            "over_leaf": row.get("over_leaf_max_tokens", 0),
        }
        print(" ".join(str(values[name]).ljust(width) for name, width in _COLUMNS))
    totals = data["totals"]
    print("-" * len(head))
    print(
        " ".join(
            str(v).ljust(w)
            for v, (_, w) in zip(
                (
                    f"TỔNG ({len(data['per_document'])} văn bản)",
                    totals.get("n_chunks", 0),
                    totals.get("median", 0),
                    totals.get("p90", 0),
                    totals.get("p99", 0),
                    totals.get("max", 0),
                    f"{totals.get('header_heavy_ratio', 0):.3f}",
                    totals.get("split_parts", 0),
                    totals.get("over_max_tokens", 0),
                    totals.get("over_leaf_max_tokens", 0),
                ),
                _COLUMNS,
            )
        )
    )
    print()
    print(
        f"trần: max_tokens={data['config']['max_tokens']} "
        f"leaf_max_tokens={data['config']['leaf_max_tokens']}"
    )
    if data["totals"].get("n_chunks"):
        print(
            f"Khoản bị tách (≥2 chunk): {data['totals'].get('expanded_clauses', 0)}; "
            f"chunk sinh do tách lá (`split`): {data['totals'].get('split_parts', 0)}"
            f" trên {data['totals'].get('split_leaves', 0)} lá; "
            f"chunk đuôi (tail): {data['totals'].get('tails', 0)}; "
            f"thân rỗng: {data['totals'].get('empty_bodies', 0)}"
        )
    if data["empty_documents"]:
        print(f"văn bản có rows nhưng 0 chunk: {len(data['empty_documents'])}")
    skipped = {k: v for k, v in data["status"].items() if v != MEASURED}
    if skipped:
        print("\nvăn bản index chưa đo:")
        for doc_id, why in sorted(skipped.items()):
            print(f"  {doc_id}: {why}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--artifacts",
        type=Path,
        default=None,
        help="thư mục artifact (mặc định docs/corpus/artifacts)",
    )
    parser.add_argument(
        "--build",
        action="store_true",
        help="dựng rows từ registry thay vì đọc provisions.jsonl",
    )
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)

    result = collect_chunks(artifacts=args.artifacts, from_registry=args.build)
    data = report(result, ChunkConfig())
    if args.as_json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        _print_table(data)
    return 0


if __name__ == "__main__":
    sys.exit(main())
