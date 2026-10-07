"""Nhúng chunk (AITeamVN/Vietnamese_Embedding) và nạp vào Qdrant (ticket 19).

Luật trạng thái hiệu lực **không chép lại ở đây**: mô-đun gọi thẳng
`chunk_index.apply_status` của ticket 18 (một chỗ duy nhất cho luật đó).

Cấu hình model (theo `## Comments` ticket 19 — nghiên cứu đã đối chiếu model card,
`sentence_bert_config.json`, `1_Pooling/config.json`, `modules.json`):

- **không tách từ**, không tiền tố/instruction: đưa **chữ thô** của chunk vào model;
- phải **đặt tường minh `max_seq_length = 2048`** (mặc định của repo model là 8192,
  di sản BGE-M3; trần đã train/khuyên dùng là 2048);
- pooling **CLS** rồi **Normalize L2** (modules: Transformer → Pooling → Normalize)
  ⇒ dot == cosine; **1024 chiều**; chỉ dense;
- fp16 trên GPU.

Điểm Qdrant id = `uuid5(NAMESPACE, chunk_id)` ⇒ nạp lại **idempotent**.

CLI::

    uv run python -m traffic_law_chatbot.retrieval.embed_index index --recreate
    uv run python -m traffic_law_chatbot.retrieval.embed_index search "câu hỏi" -k 5
    uv run python -m traffic_law_chatbot.retrieval.embed_index report
    uv run python -m traffic_law_chatbot.retrieval.embed_index rerank

Tài liệu đã tra bằng ctx7 theo phiên bản pin (`/qdrant/qdrant-client`,
`/huggingface/sentence-transformers`): `create_collection(vectors_config=VectorParams(
size, distance=Distance.COSINE))`, `upsert(points=[PointStruct(id, vector, payload)],
wait=True)`, `query_points(query=..., limit=...)` → `.points`, và `SentenceTransformer(
..., model_kwargs={"torch_dtype": ...})` + `encode(..., normalize_embeddings=True)`.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import uuid
from pathlib import Path
from typing import Any

from traffic_law_chatbot.corpus import build, registry
from traffic_law_chatbot.corpus.chunker import chunk_document
from traffic_law_chatbot.retrieval.chunk_index import ChunkIndex, apply_status

__all__ = [
    "COLLECTION",
    "EMBED_MODEL",
    "MAX_SEQ_LENGTH",
    "NAMESPACE",
    "VECTOR_SIZE",
    "embed_texts",
    "index_chunks",
    "load_model",
    "payload_of",
    "point_id",
    "prepare_chunks",
    "search_dense",
]

EMBED_MODEL = "AITeamVN/Vietnamese_Embedding"
RERANK_MODEL = "AITeamVN/Vietnamese_Reranker"
MAX_SEQ_LENGTH = 2048
RERANK_MAX_LENGTH = 2304  # P0-08: reranker dùng MAX_LENGTH này
VECTOR_SIZE = 1024
COLLECTION = "traffic_law_chunks"
# Cố định để `uuid5` cho cùng id ở mọi lần chạy (nạp lại idempotent).
NAMESPACE = uuid.UUID("6f1d4c2a-0b7e-4c58-9f7d-1c2b3a4d5e6f")

# Bộ 14 truy vấn dùng chung với ticket 18 (để so BM25 ↔ dense trên cùng câu).
QUERIES = (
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
)


# --- model + vector ---------------------------------------------------------


def load_model(device: str = "cuda", *, dtype: str = "float16"):
    """Nạp model nhúng fp16 và **đặt tường minh** `max_seq_length = 2048`."""
    import torch
    from sentence_transformers import SentenceTransformer

    torch_dtype = getattr(torch, dtype)
    model = SentenceTransformer(
        EMBED_MODEL, device=device, model_kwargs={"torch_dtype": torch_dtype}
    )
    model.max_seq_length = MAX_SEQ_LENGTH
    return model


def embed_texts(
    model, texts: list[str], *, batch_size: int = 32
) -> list[list[float]]:
    """Nhúng chữ thô (không tách từ, không tiền tố), đã Normalize L2."""
    vectors = model.encode(
        texts,
        batch_size=batch_size,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=len(texts) > 200,
    )
    return vectors.astype("float32").tolist()


# --- Qdrant -----------------------------------------------------------------


def point_id(chunk_id: str) -> str:
    """ID điểm = `uuid5(NAMESPACE, chunk_id)` — nạp lại không tạo bản trùng."""
    return str(uuid.uuid5(NAMESPACE, chunk_id))


def payload_of(chunk: dict, corpus_code: str) -> dict[str, Any]:
    """Payload theo ticket 19 (+ `via` khi chunk bị sửa đổi)."""
    payload = {
        "provision_id": chunk["provision_id"],
        "doc_id": chunk["doc_id"],
        "text": chunk["text"],
        "kind": chunk["kind"],
        "status": chunk["status"],
        "clause_id": chunk["clause_id"],
        "part": chunk["part"],
        "corpus": corpus_code,
    }
    if chunk.get("via"):
        payload["via"] = list(chunk["via"])
    return payload


def _client(url: str):
    from qdrant_client import QdrantClient

    return QdrantClient(url=url)


def ensure_collection(client, *, collection: str = COLLECTION, recreate: bool) -> None:
    """Tạo collection cosine 1024 chiều; `recreate` thì xoá trước khi tạo."""
    from qdrant_client.models import Distance, VectorParams

    exists = client.collection_exists(collection)
    if exists and not recreate:
        return
    if exists:
        client.delete_collection(collection)
    client.create_collection(
        collection_name=collection,
        vectors_config=VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE),
    )


def upsert_points(
    client,
    chunks: list[dict],
    vectors: list[list[float]],
    corpus_code: str,
    *,
    collection: str = COLLECTION,
    batch_size: int = 128,
) -> int:
    from qdrant_client.models import PointStruct

    total = 0
    for start in range(0, len(chunks), batch_size):
        window = chunks[start : start + batch_size]
        points = [
            PointStruct(
                id=point_id(chunk["chunk_id"]),
                vector=vector,
                payload=payload_of(chunk, corpus_code),
            )
            for chunk, vector in zip(
                window, vectors[start : start + batch_size], strict=True
            )
        ]
        client.upsert(collection_name=collection, points=points, wait=True)
        total += len(points)
    return total


def count_points(client, *, collection: str = COLLECTION) -> int:
    return client.count(collection_name=collection, exact=True).count


def scroll_payloads(
    client, *, collection: str = COLLECTION, limit: int = 100_000
) -> dict[str, dict]:
    """Toàn bộ `{point_id: payload}` để so payload giữa hai lần nạp."""
    out: dict[str, dict] = {}
    offset = None
    while True:
        points, offset = client.scroll(
            collection_name=collection,
            limit=1000,
            offset=offset,
            with_payload=True,
            with_vectors=False,
        )
        for point in points:
            out[str(point.id)] = point.payload or {}
        if offset is None:
            break
        if len(out) >= limit:
            break
    return out


def search_dense(
    client, model, query: str, *, k: int = 5, collection: str = COLLECTION
) -> list[dict]:
    vector = embed_texts(model, [query], batch_size=1)[0]
    result = client.query_points(
        collection_name=collection, query=vector, limit=k, with_payload=True
    )
    return [
        {"id": str(point.id), "score": point.score, "payload": point.payload or {}}
        for point in result.points
    ]


# --- dựng chunk từ corpus ---------------------------------------------------


def corpus_rows(artifacts: Path | None = None) -> tuple[list[dict], str]:
    """Dòng `provisions.jsonl` + mã Bản corpus của artifact đã dựng."""
    directory = artifacts or build.COMMITTED
    rows = build.read_jsonl(directory / "provisions.jsonl")
    code = ""
    documents = directory / "documents.jsonl"
    if documents.exists():
        doc_rows = build.read_jsonl(documents)
        code = doc_rows[0].get("corpus", "") if doc_rows else ""
    return rows, code


def prepare_chunks(rows: list[dict]) -> list[dict]:
    """Chunk của mọi văn bản `index = true` rồi **áp trạng thái** (ticket 18)."""
    labels = {doc.doc_id: doc.label for doc in registry.load_documents()}
    by_doc: dict[str, list[dict]] = {}
    for row in rows:
        by_doc.setdefault(row["doc_id"], []).append(row)
    chunks: list[dict] = []
    for doc_id, doc_rows in by_doc.items():
        chunks += chunk_document(doc_rows, labels.get(doc_id, doc_id))
    kept, stats = apply_status(chunks, rows)
    return kept, stats


def index_chunks(
    client,
    model,
    *,
    rows: list[dict] | None = None,
    corpus_code: str | None = None,
    collection: str = COLLECTION,
    recreate: bool = False,
    batch_size: int = 32,
    artifacts: Path | None = None,
) -> dict[str, Any]:
    """Nhúng + nạp toàn bộ chunk đã áp trạng thái; trả số đo để báo cáo."""
    import torch

    if rows is None:
        rows, code_from_artifacts = corpus_rows(artifacts)
        corpus_code = corpus_code or code_from_artifacts
    chunks, status_stats = prepare_chunks(rows)
    ensure_collection(client, collection=collection, recreate=recreate)
    torch.cuda.reset_peak_memory_stats()
    started = time.perf_counter()
    texts = [chunk["text"] for chunk in chunks]
    vectors = embed_texts(model, texts, batch_size=batch_size)
    embed_seconds = time.perf_counter() - started
    peak_bytes = torch.cuda.max_memory_allocated()
    upserted = upsert_points(
        client, chunks, vectors, corpus_code or "", collection=collection
    )
    return {
        "chunks": len(chunks),
        "status_stats": status_stats,
        "upserted": upserted,
        "embed_seconds": round(embed_seconds, 2),
        "peak_vram_mb": round(peak_bytes / 1e6, 1),
        "corpus": corpus_code or "",
        "collection": collection,
        "points": count_points(client, collection=collection),
    }


# --- CLI --------------------------------------------------------------------


def _bm25_top(chunks: list[dict], rows: list[dict], query: str, k: int) -> list[str]:
    index = ChunkIndex.build(chunks, rows=rows)
    return [chunk["chunk_id"] for chunk, _ in index.search(query, k=k)]


def _cmd_index(args) -> int:
    client = _client(args.url)
    model = load_model(args.device)
    stats = index_chunks(
        client,
        model,
        collection=args.collection,
        recreate=args.recreate,
        batch_size=args.batch_size,
        artifacts=args.artifacts,
    )
    print(json.dumps(stats, ensure_ascii=False, indent=2))
    return 0


def _cmd_search(args) -> int:
    client = _client(args.url)
    model = load_model(args.device)
    for hit in search_dense(
        client, model, args.query, k=args.k, collection=args.collection
    ):
        payload = hit["payload"]
        print(
            f"{hit['score']:.4f}  [{payload.get('status')}] "
            f"{payload.get('provision_id')} ({payload.get('doc_id')})"
        )
    return 0


def _cmd_report(args) -> int:
    """Toàn bộ bằng chứng ticket 19: nạp 2 lần (idempotent) + 14 truy vấn + so BM25.

    Nhúng **một lần**, `upsert` **hai lần** cùng vector: điều cần chứng minh là nạp lại
    không tạo bản trùng / không đổi payload (nhờ `uuid5`), không phải nhúng lại.
    """
    import torch

    rows, corpus_code = corpus_rows(args.artifacts)
    client = _client(args.url)
    model = load_model(args.device)
    chunks, status_stats = prepare_chunks(rows)

    ensure_collection(client, collection=args.collection, recreate=True)
    torch.cuda.reset_peak_memory_stats()
    started = time.perf_counter()
    vectors = embed_texts(
        model, [chunk["text"] for chunk in chunks], batch_size=args.batch_size
    )
    embed_seconds = round(time.perf_counter() - started, 2)
    peak_vram_mb = round(torch.cuda.max_memory_allocated() / 1e6, 1)

    first_upserted = upsert_points(
        client, chunks, vectors, corpus_code, collection=args.collection
    )
    points_first = count_points(client, collection=args.collection)
    payloads_first = scroll_payloads(client, collection=args.collection)
    second_upserted = upsert_points(
        client, chunks, vectors, corpus_code, collection=args.collection
    )
    points_second = count_points(client, collection=args.collection)
    payloads_second = scroll_payloads(client, collection=args.collection)

    print("== nhúng + nạp lần 1 ==")
    print(
        json.dumps(
            {
                "chunks": len(chunks),
                "upserted": first_upserted,
                "embed_seconds": embed_seconds,
                "peak_vram_mb": peak_vram_mb,
                "corpus": corpus_code,
                "collection": args.collection,
                "points": points_first,
            },
            ensure_ascii=False,
        )
    )
    print("== nạp lần 2 (idempotent) ==")
    print(
        json.dumps(
            {
                "upserted_lần_2": second_upserted,
                "points_lần_1": points_first,
                "points_lần_2": points_second,
                "số_điểm_không_đổi": points_first == points_second,
                "payload_không_đổi": payloads_first == payloads_second,
                "số_payload": len(payloads_second),
            },
            ensure_ascii=False,
        )
    )
    print("== trạng thái (ticket 18) ==")
    print(json.dumps(status_stats, ensure_ascii=False))

    wins = loses = ties = 0
    print(f"\n== {len(QUERIES)} truy vấn: dense top-{args.top} vs BM25 ==")
    for query in QUERIES:
        dense = search_dense(
            client, model, query, k=args.top, collection=args.collection
        )
        dense_ids = [hit["payload"]["provision_id"] for hit in dense]
        bm25_ids = _bm25_top(chunks, rows, query, args.top)
        overlap = len(set(dense_ids) & set(bm25_ids))
        print(f"\nQ: {query}")
        for rank, (hit, dense_id) in enumerate(zip(dense, dense_ids), start=1):
            mark = "" if dense_id in bm25_ids else "  ← chỉ dense"
            print(
                f"   {rank}. {hit['score']:.4f} [{hit['payload'].get('status')}] "
                f"{dense_id}{mark}"
            )
        print(f"   trùng BM25 top-{args.top}: {overlap}/{args.top} | BM25: {bm25_ids}")
        if dense_ids[0] in bm25_ids and bm25_ids[0] in dense_ids:
            ties += 1
        elif dense_ids[0] not in bm25_ids:
            wins += 1
        else:
            loses += 1
    print(f"\ntop-1: dense chỉ có {wins}, BM25 chỉ có {loses}, cả hai {ties}")
    return 0


def _cmd_rerank(args) -> int:
    """Đo độ trễ rerank với **chunk thật** (ADR-0016: trung vị 164 / p90 377 token).

    Đếm token bằng `corpus.embed_tokenizer.count_tokens` (tokenizer thật của model
    nhúng) để cùng đơn vị với số ADR, không dùng số từ. Có 1 lượt warmup rồi đo 3 lượt,
    báo trung vị (lượt đầu bao gồm nạp model/CUDA nên không dùng làm số chính).
    """
    import statistics

    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    from traffic_law_chatbot.corpus.embed_tokenizer import count_tokens

    rows, _ = corpus_rows(args.artifacts)
    chunks, _ = prepare_chunks(rows)
    tokens = sorted(count_tokens(chunk["text"]) for chunk in chunks)
    client = _client(args.url)
    model = load_model(args.device)
    query = QUERIES[0]
    candidates = search_dense(
        client, model, query, k=args.candidates, collection=args.collection
    )
    texts = [hit["payload"]["text"] for hit in candidates]
    # Reranker của cùng tác giả chỉ có `sentencepiece.bpe.model`; thiếu `sentencepiece`
    # thì transformers rơi sang TikToken extractor và nổ khi đọc file BPE.
    tokenizer = AutoTokenizer.from_pretrained(RERANK_MODEL)
    reranker = AutoModelForSequenceClassification.from_pretrained(
        RERANK_MODEL, dtype=torch.float16
    ).to("cuda")
    reranker.eval()
    pairs = [[query, text] for text in texts]
    inputs = tokenizer(
        pairs,
        padding=True,
        truncation=True,
        max_length=RERANK_MAX_LENGTH,
        return_tensors="pt",
    ).to("cuda")

    def run() -> tuple[float, object]:
        # CUDA chạy bất đồng bộ: không `synchronize` thì số đo chỉ là thời gian xếp
        # kernel vào hàng đợi, không phải thời gian tính thật.
        torch.cuda.synchronize()
        started = time.perf_counter()
        with torch.inference_mode():
            scores = reranker(**inputs).logits.squeeze(-1)
        torch.cuda.synchronize()
        return time.perf_counter() - started, scores

    run()  # warmup
    torch.cuda.reset_peak_memory_stats()
    timings = []
    for _ in range(args.repeat):
        elapsed, scores = run()
        timings.append(elapsed)
    print(
        json.dumps(
            {
                "candidates": len(candidates),
                "lần_đo": args.repeat,
                "giây_trung_vị": round(statistics.median(timings), 3),
                "giây_min": round(min(timings), 3),
                "giây_mỗi_ứng_viên": round(
                    statistics.median(timings) / len(candidates), 4
                ),
                "peak_vram_mb": round(torch.cuda.max_memory_allocated() / 1e6, 1),
                "token_chunk_trung_vị": tokens[len(tokens) // 2],
                "token_chunk_p90": tokens[int(0.9 * (len(tokens) - 1))],
                "token_cặp_đưa_vào_rerank": int(inputs["input_ids"].shape[1]),
                "điểm_5_đầu": [round(float(s), 4) for s in scores[:5]],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:6333")
    parser.add_argument("--collection", default=COLLECTION)
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--artifacts", type=Path, default=None)
    sub = parser.add_subparsers(dest="command", required=True)

    p_index = sub.add_parser("index", help="nhúng + nạp (idempotent)")
    p_index.add_argument("--recreate", action="store_true")
    p_index.set_defaults(func=_cmd_index)

    p_search = sub.add_parser("search", help="truy vấn dense")
    p_search.add_argument("query")
    p_search.add_argument("-k", type=int, default=5)
    p_search.set_defaults(func=_cmd_search)

    p_report = sub.add_parser(
        "report", help="bằng chứng đầy đủ (2 lần nạp + 14 truy vấn)"
    )
    p_report.add_argument("--top", type=int, default=5)
    p_report.set_defaults(func=_cmd_report)

    p_rerank = sub.add_parser("rerank", help="đo độ trễ rerank với chunk thật")
    p_rerank.add_argument("--candidates", type=int, default=20)
    p_rerank.add_argument("--repeat", type=int, default=3)
    p_rerank.set_defaults(func=_cmd_rerank)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
