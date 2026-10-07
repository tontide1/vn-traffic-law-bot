"""Chạy BM25 áp trạng thái trên **đủ 19 đơn vị** (ticket 18, phần còn lại).

    uv run python scripts/bm25_status_report.py
    uv run python scripts/bm25_status_report.py --provisions PATH

In ra: số chunk trước/sau khi áp trạng thái (kèm lý do rơi), kiểm bất biến
(provision `bi_bai_bo` không vào index, `bi_sua_doi` vào kèm `status`/`via`),
thời gian + RAM đỉnh khi dựng index, và top-5 của bộ truy vấn thật kèm cờ
"có provision bị bãi bỏ lọt vào kết quả hay không".
"""

import argparse
import re
import sys
import tempfile
import time
import tracemalloc
from collections import Counter
from datetime import date
from pathlib import Path

from traffic_law_chatbot.corpus import build, registry
from traffic_law_chatbot.corpus.chunker import chunk_document
from traffic_law_chatbot.retrieval.chunk_index import (
    STATUS_AMENDED,
    STATUS_REPEALED,
    ChunkIndex,
)

# ≥10 câu ngôn ngữ tự nhiên, trải theo loại (mức phạt / thủ tục / loại xe / tốc độ /
# đào tạo / vận tải / đăng ký xe / hàng không). Cố ý **không** dùng câu dạng
# "Điều X Nghị định Y": BM25 không tra theo địa chỉ pháp lý (bài học ticket 10, S1).
QUERIES = [
    "mức phạt tiền đối với người điều khiển xe ô tô vượt đèn đỏ",
    "không đội mũ bảo hiểm khi đi xe máy bị phạt bao nhiêu tiền",
    "xử phạt người lái xe có nồng độ cồn vượt quá 0,25 miligam trên một lít khí thở",
    "trình tự thủ tục cấp lại giấy phép lái xe bị mất",
    "thời hạn kiểm định xe ô tô chở người đến 09 chỗ không kinh doanh vận tải",
    "xe bốn bánh có gắn động cơ chở hàng được tham gia giao thông trong phạm vi nào",
    "tốc độ tối đa cho phép của xe ô tô trong khu vực đông dân cư",
    "khối lượng chương trình đào tạo nâng hạng giấy phép lái xe",
    "trừ điểm giấy phép lái xe đối với hành vi vi phạm",
    "điều kiện kinh doanh vận tải hành khách theo tuyến cố định",
    "thủ tục đăng ký xe tạm thời cho xe nhập khẩu",
    "sửa đổi quy định về nhân viên hàng không",
    "quy định về tốc độ khai thác tối đa trên đường cao tốc",
    "trình tự giải quyết tai nạn giao thông đường bộ",
]


def _load_rows(provisions: Path | None) -> list[dict]:
    if provisions is not None:
        return build.read_jsonl(provisions)
    out = Path(tempfile.mkdtemp(prefix="bm25-status-"))
    files = build.build_corpus(
        out_dir=out / "committed",
        local_dir=out / "local",
        built_at=date.today(),
        commit=build.current_commit(),
    )
    return build.read_jsonl(files["provisions"])


def _chunks(rows: list[dict]) -> list[dict]:
    labels = {doc.doc_id: doc.label for doc in registry.load_documents()}
    by_doc: dict[str, list[dict]] = {}
    for row in rows:
        by_doc.setdefault(row["doc_id"], []).append(row)
    chunks: list[dict] = []
    for doc_id, doc_rows in by_doc.items():
        chunks += chunk_document(doc_rows, labels.get(doc_id, doc_id))
    return chunks


def _repealed_texts(rows: list[dict]) -> list[str]:
    out = []
    for row in rows:
        if row.get("status") == STATUS_REPEALED and (row.get("text") or "").strip():
            normalized = re.sub(r"\s+", " ", row["text"]).strip()
            if len(normalized) >= 25:
                out.append(normalized)
    return out


def _leak_report(
    index: ChunkIndex, rows: list[dict]
) -> tuple[int, int, list[str]]:
    """Kiểm rò văn bản đã bãi bỏ theo **danh tính provision**, không theo câu chữ.

    Trả (dòng payload còn sót, ca trùng câu với provision sống, ca không giải thích).
    Quét câu chữ thô sinh dương tính giả khi văn bản nguồn **lặp nguyên câu**: 236/2026
    thêm lại đúng câu của Điểm b Khoản 3 (đã bãi bỏ) vào Điểm b Khoản 9 còn hiệu lực
    của 151/2024 — câu đó trong chunk Khoản 9 là của provision sống.
    """
    by_id = {row["id"]: row for row in rows if row.get("id")}
    norm = lambda text: re.sub(r"\s+", " ", text).strip()  # noqa: E731
    live_texts = {
        norm(row["text"])
        for row in rows
        if row.get("status") != STATUS_REPEALED and (row.get("text") or "").strip()
    }
    payload_left = 0
    collisions = 0
    unexplained: list[str] = []
    for chunk in index.chunks:
        for pid in chunk.get("repealed_payload") or ():
            node = by_id.get(pid)
            if not node:
                continue
            for line in node["text"].splitlines():
                if line.strip() and line in chunk["text"]:
                    payload_left += 1
        for pid, row in by_id.items():
            if row.get("status") != STATUS_REPEALED:
                continue
            text = norm(row.get("text") or "")
            if len(text) < 25 or text not in norm(chunk["text"]):
                continue
            if text in live_texts:
                collisions += 1
            else:
                unexplained.append(f"{chunk['chunk_id']} ← {pid}")
    return payload_left, collisions, unexplained


def _leaks(text: str, repealed: list[str]) -> list[str]:
    normalized = re.sub(r"\s+", " ", text)
    return [item for item in repealed if item in normalized]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provisions", type=Path, default=None)
    parser.add_argument("--top", type=int, default=5)
    args = parser.parse_args(argv)

    rows = _load_rows(args.provisions)
    chunks = _chunks(rows)
    docs = len({row["doc_id"] for row in rows})
    print(f"văn bản có dòng: {docs}; chunk (chưa áp trạng thái): {len(chunks)}")

    tracemalloc.start()
    started = time.perf_counter()
    index = ChunkIndex.build(chunks, rows=rows)
    elapsed = time.perf_counter() - started
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    stats = index.stats
    print("\n== áp trạng thái (ChunkIndex.build) ==")
    for key in (
        "chunks_in",
        "chunks_out",
        "dropped_not_indexed_document",
        "dropped_repealed",
        "dropped_repealed_payload",
        "dropped_empty_after_trim",
        "trimmed",
        "trimmed_lines",
        "amended",
        "live",
    ):
        print(f"  {key:32s} {stats.get(key)}")
    delta = stats["chunks_in"] - stats["chunks_out"]
    print(f"  {'chênh (chunks_in - chunks_out)':32s} {delta}")
    print(f"\nthời gian dựng index: {elapsed:.2f} s; RAM đỉnh: {peak / 1e6:.1f} MB")

    # --- bất biến ---
    by_id = {row["id"]: row for row in rows if row.get("id")}
    repealed_ids = {
        pid for pid, row in by_id.items() if row.get("status") == STATUS_REPEALED
    }
    kept_ids = {chunk["chunk_id"] for chunk in index.chunks}
    kept_provisions = {chunk["provision_id"] for chunk in index.chunks}
    bad_repealed = sorted(repealed_ids & kept_provisions)
    statuses = Counter(chunk["status"] for chunk in index.chunks)
    amended_without_via = [
        chunk["chunk_id"]
        for chunk in index.chunks
        if chunk["status"] == STATUS_AMENDED and not chunk.get("via")
    ]
    repealed = _repealed_texts(rows)
    print("\n== bất biến ==")
    print(f"  provision bi_bai_bo vào index: {len(bad_repealed)} {bad_repealed[:3]}")
    print(f"  trạng thái chunk: {dict(statuses)}")
    print(f"  chunk bi_sua_doi thiếu `via`: {len(amended_without_via)}")
    payload_left, collisions, unexplained = _leak_report(index, rows)
    print(
        "  dòng của provision trong `repealed_payload` còn sót: "
        f"{payload_left}"
    )
    print(f"  ca trùng câu với provision SỐNG (không phải rò): {collisions}")
    print(f"  ca KHÔNG giải thích (rò thật): {len(unexplained)} {unexplained[:3]}")

    # --- truy vấn ---
    print(f"\n== {len(QUERIES)} truy vấn (top-{args.top}) ==")
    leaked_queries = 0
    for query in QUERIES:
        hits = index.search(query, k=args.top)
        print(f"\nQ: {query}")
        query_leak = False
        for chunk, score in hits:
            leak = _leaks(chunk["text"], repealed)
            query_leak = query_leak or bool(leak)
            print(
                f"   {score:6.2f}  [{chunk['status']:11s}] {chunk['chunk_id']}"
                + (f"  ← có câu của provision bãi bỏ: {leak[0][:36]}!" if leak else "")
            )
        leaked_queries += query_leak
    print(
        "\ntruy vấn có provision bị bãi bỏ lọt vào kết quả: "
        f"{leaked_queries}/{len(QUERIES)}"
    )
    print(f"tổng chunk trong index: {len(kept_ids)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
