"""Tệp chunk sẵn sàng index: artifact của Bản corpus (ADR-0008, addendum 08/10/2026).

Mỗi dòng của `chunks.jsonl` là một chunk **đã áp trạng thái hiệu lực** (bỏ chunk của
provision bị bãi bỏ, cắt dòng bãi bỏ một phần; xem `chunk_index.apply_status`), kèm
mã Bản corpus. BM25, nạp Qdrant và bộ truy hồi đọc thẳng từ tệp này nên không phải
chunk hoá lại lúc chạy (cần tokenizer 17 MB), và ranh giới chunk không đổi theo phiên
bản mã chunker hay tokenizer: ID chunk (và `uuid5` của điểm Qdrant) giữ nguyên.

Dựng lại tệp (nhẹ: vài giây, không parse nguồn) sau khi đã có `provisions.jsonl`:
`uv run python -m traffic_law_chatbot.retrieval.chunk_file`.
"""

import argparse
import json
from pathlib import Path

from traffic_law_chatbot.corpus import build, registry
from traffic_law_chatbot.corpus.chunker import chunk_document
from traffic_law_chatbot.retrieval.chunk_index import apply_status

__all__ = [
    "CHUNKS_FILENAME",
    "build_chunk_file",
    "prepare_chunks",
    "read_chunks",
    "write_chunks",
]

CHUNKS_FILENAME = "chunks.jsonl"


def prepare_chunks(rows: list[dict]) -> tuple[list[dict], dict]:
    """Chunk của mọi văn bản `index = true` rồi **áp trạng thái** (ticket P1-18).

    Trả `(chunk giữ lại, thống kê)`; thống kê chỉ có khi chunk hoá lại từ `rows`.
    """
    labels = {doc.doc_id: doc.label for doc in registry.load_documents()}
    by_doc: dict[str, list[dict]] = {}
    for row in rows:
        by_doc.setdefault(row["doc_id"], []).append(row)
    chunks: list[dict] = []
    for doc_id, doc_rows in by_doc.items():
        chunks += chunk_document(doc_rows, labels.get(doc_id, doc_id))
    return apply_status(chunks, rows)


def write_chunks(chunks: list[dict], path: Path, corpus_code: str) -> None:
    """Ghi tất định: thứ tự chunk giữ nguyên, mỗi dòng mang `corpus` ở đầu."""
    path.write_text(
        "".join(
            json.dumps({"corpus": corpus_code, **chunk}, ensure_ascii=False) + "\n"
            for chunk in chunks
        ),
        encoding="utf-8",
    )


def read_chunks(path: Path) -> tuple[list[dict], str]:
    """Đọc tệp chunk: `(chunk, mã Bản corpus)`. Thiếu, rỗng hoặc lẫn hai mã ⇒ lỗi."""
    if not path.exists():
        raise FileNotFoundError(
            f"thiếu tệp chunk {path}; dựng bằng "
            "`uv run python -m traffic_law_chatbot.retrieval.chunk_file`"
        )
    chunks: list[dict] = []
    codes: set[str | None] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        record = json.loads(line)
        codes.add(record.pop("corpus", None))
        chunks.append(record)
    if not chunks:
        raise ValueError(f"tệp chunk rỗng: {path}")
    if len(codes) != 1 or None in codes:
        raise ValueError(
            f"{path}: tệp chunk lẫn hoặc thiếu mã Bản corpus: {sorted(map(str, codes))}"
        )
    return chunks, codes.pop()


def _corpus_code(directory: Path, rows: list[dict]) -> str:
    """Mã Bản corpus duy nhất của artifact: `documents.jsonl` và provision cùng mã."""
    documents = build.read_jsonl(directory / "documents.jsonl")
    codes = {row.get("corpus") for row in documents}
    codes |= {row.get("corpus") for row in rows}
    if len(codes) != 1 or None in codes:
        raise ValueError(
            f"{directory}: artifact lẫn hoặc thiếu mã Bản corpus: "
            f"{sorted(map(str, codes))}"
        )
    return codes.pop()


def build_chunk_file(artifacts: Path | None = None) -> dict:
    """Dựng `chunks.jsonl` từ `provisions.jsonl` của artifact; trả đường dẫn, số đo."""
    directory = artifacts or build.COMMITTED
    rows = build.read_jsonl(directory / "provisions.jsonl")
    code = _corpus_code(directory, rows)
    chunks, stats = prepare_chunks(rows)
    path = directory / CHUNKS_FILENAME
    write_chunks(chunks, path, code)
    return {
        "path": path,
        "chunks": len(chunks),
        "corpus_code": code,
        "status_stats": stats,
    }


def main(argv: list[str] | None = None) -> int:  # pragma: no cover - dựng bằng tay
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--artifacts", type=Path, default=build.COMMITTED)
    info = build_chunk_file(parser.parse_args(argv).artifacts)
    print(f"{info['corpus_code']}: {info['chunks']} chunk -> {info['path']}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
