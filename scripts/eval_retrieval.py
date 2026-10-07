"""Đo baseline truy hồi mức provision trên Bản corpus chốt (P2 harness).

    # b0 (BM25) trên gold nháp — CHỈ để smoke-test harness
    uv run python scripts/eval_retrieval.py --gold docs/gold/gold-100-draft.md \\
        --variant b0 --k 5,10 --limit 20

    # so ba biến thể + paired bootstrap (b1/b2 cần Qdrant + GPU)
    uv run python scripts/eval_retrieval.py --gold <gold> \
        --variant b0,b1,b2 --baseline b0

Biến thể: **b0** = BM25 (`ChunkIndex`, ticket 18), **b1** = dense (`embed_index`,
ticket 19), **b2** = hybrid RRF hợp nhất b0+b1. Số đo ở **mức provision** theo ADR-0013
(cùng nhánh trong cây provision tính là trúng), so biến thể bằng **paired bootstrap**
theo ADR-0009.

Gold nháp (`*draft*`) **không** phải số báo cáo: harness tự ghi rõ
"số thăm dò trên nháp". Mọi kết quả in kèm **mã Bản corpus** (ADR-0009).
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from traffic_law_chatbot.corpus import build, registry
from traffic_law_chatbot.corpus.chunker import chunk_document
from traffic_law_chatbot.retrieval import eval as E
from traffic_law_chatbot.retrieval.address_lookup import AddressIndex
from traffic_law_chatbot.retrieval.chunk_index import ChunkIndex

__all__ = ["bm25_rankings", "corpus_meta", "dense_rankings", "load_chunks"]


def corpus_meta(artifacts: Path) -> tuple[list[dict], str]:
    rows = build.read_jsonl(artifacts / "provisions.jsonl")
    code = ""
    documents = artifacts / "documents.jsonl"
    if documents.exists():
        doc_rows = build.read_jsonl(documents)
        code = doc_rows[0].get("corpus", "") if doc_rows else ""
    return rows, code


def load_chunks(rows: list[dict]) -> list[dict]:
    labels = {doc.doc_id: doc.label for doc in registry.load_documents()}
    by_doc: dict[str, list[dict]] = {}
    for row in rows:
        by_doc.setdefault(row["doc_id"], []).append(row)
    chunks: list[dict] = []
    for doc_id, doc_rows in by_doc.items():
        chunks += chunk_document(doc_rows, labels.get(doc_id, doc_id))
    return chunks


def s1_rankings(
    questions: list[E.GoldQuestion], rows: list[dict]
) -> tuple[dict[str, list[str]], dict[str, str]]:
    """S1: tra theo **địa chỉ pháp lý** trong câu hỏi → ID provision thật.

    Trả `(rankings, resolutions)`; câu không có địa chỉ nhận danh sách rỗng.
    """
    index = AddressIndex.from_corpus(rows)
    rankings: dict[str, list[str]] = {}
    resolutions: dict[str, str] = {}
    for question in questions:
        result = index.lookup(question.question)
        rankings[question.qid] = list(result.provision_ids)
        resolutions[question.qid] = result.resolution
    return rankings, resolutions


def combine_s1_first(
    s1: dict[str, list[str]], other: dict[str, list[str]], *, depth: int
) -> dict[str, list[str]]:
    """`s1-mode first`: ứng viên S1 trước, rồi phần còn lại của retriever nội dung."""
    out: dict[str, list[str]] = {}
    for qid in set(s1) | set(other):
        merged: list[str] = []
        for pid in list(s1.get(qid, ())) + list(other.get(qid, ())):
            if pid not in merged:
                merged.append(pid)
        out[qid] = merged[:depth]
    return out


def indexed_provisions(rows: list[dict]) -> set[str]:
    """Provision có chunk **trong index** sau khi áp trạng thái (ticket 18)."""
    from traffic_law_chatbot.retrieval.chunk_index import apply_status

    kept, _ = apply_status(load_chunks(rows), rows)
    return {chunk["provision_id"] for chunk in kept}


def unretrievable_golds(
    questions: list[E.GoldQuestion],
    indexed: set[str],
    parent_of: dict[str, str | None],
) -> dict[str, list[str]]:
    """Gold mà **không chunk nào trong index nằm cùng nhánh** ⇒ không thể trúng.

    Khác với "trượt": gold bị bãi bỏ (không vào index), gold thuộc Phụ lục/annex,
    hoặc văn bản `index = false`. Dùng để rà lại gold, không phải lỗi retriever.
    """
    out: dict[str, list[str]] = {}
    for q in questions:
        missing = [
            gold
            for gold in q.golds
            if not any(E.branch_hit(pid, gold, parent_of) for pid in indexed)
        ]
        if missing:
            out[q.qid] = missing
    return out


def bm25_rankings(
    questions: list[E.GoldQuestion], rows: list[dict], *, depth: int
) -> dict[str, list[str]]:
    """b0: BM25 trên chunk, trả `provision_id` theo thứ tự điểm."""
    chunks = load_chunks(rows)
    index = ChunkIndex.build(chunks, rows=rows)
    return {
        q.qid: [chunk["provision_id"] for chunk, _ in index.search(q.question, k=depth)]
        for q in questions
    }


def dense_rankings(
    questions: list[E.GoldQuestion], *, depth: int, collection: str, url: str
) -> dict[str, list[str]]:
    """b1: dense (Qdrant + model nhúng). Cần GPU/Qdrant — ném lỗi nếu thiếu."""
    from traffic_law_chatbot.retrieval import embed_index as EI

    client = EI._client(url)
    model = EI.load_model()
    out: dict[str, list[str]] = {}
    for q in questions:
        hits = EI.search_dense(
            client, model, q.question, k=depth, collection=collection
        )
        out[q.qid] = [hit["payload"]["provision_id"] for hit in hits]
    return out


def _print_metrics(
    name: str,
    result: dict,
    ks: list[int],
    bootstrap: int,
    baseline: str | None,
    baseline_result: dict | None,
) -> None:
    mean = result["mean"]
    parts = "  ".join(
        f"{key}={mean[key]:.4f}"
        for key in (
            *[f"recall@{k}" for k in ks],
            "mrr",
            "ndcg@10",
        )
        if key in mean
    )
    missed = len(result["no_gold_found"])
    print(f"  {name:10s} {parts}  | câu không trúng gold nào: {missed}")
    if baseline_result is None or name == baseline:
        return
    for key in ("recall@5", "recall@10", "mrr", "ndcg@10"):
        if key not in mean:
            continue
        diff = E.paired_bootstrap(
            {q: r[key] for q, r in result["per_question"].items()},
            {q: r[key] for q, r in baseline_result["per_question"].items()},
            samples=bootstrap,
        )
        print(
            f"      {key:10s} chênh so {baseline}: {diff['diff']:+.4f} "
            f"[{diff['lo']:+.4f}, {diff['hi']:+.4f}] p={diff['p_value']:.3f}"
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gold", type=Path, required=True)
    parser.add_argument(
        "--variant", default="b0", help="b0,b1,b2,s1,b2s1 (mặc định b0)"
    )
    parser.add_argument(
        "--s1-mode",
        default="first",
        choices=("first", "fuse"),
        help="cách ghép S1 với retriever nội dung (mặc định first: S1 lên trước)",
    )
    parser.add_argument("--k", default="5,10")
    parser.add_argument("--baseline", default="b0")
    parser.add_argument("--bootstrap", type=int, default=1000)
    parser.add_argument("--artifacts", type=Path, default=build.COMMITTED)
    parser.add_argument("--collection", default="traffic_law_chunks")
    parser.add_argument("--url", default="http://127.0.0.1:6333")
    parser.add_argument("--limit", type=int, default=0, help="chỉ chạy N câu đầu")
    parser.add_argument(
        "--tier",
        default="",
        help="chỉ chạy câu có tầng chứa chuỗi này (ví dụ S1, L3, S3)",
    )
    parser.add_argument("--out", type=Path, default=None, help="ghi JSON kết quả")
    args = parser.parse_args(argv)

    ks = [int(x) for x in args.k.split(",")]
    depth = max(ks)
    questions = E.load_gold(args.gold)
    if args.tier:
        questions = [q for q in questions if args.tier.lower() in q.tier.lower()]
    if args.limit:
        questions = questions[: args.limit]
    if not questions:
        raise SystemExit(f"gold rỗng: {args.gold}")

    rows, code = corpus_meta(args.artifacts)
    parent_of = {row["id"]: row.get("parent") for row in rows if row.get("id")}
    golds = {q.qid: q.golds for q in questions}
    draft = "draft" in args.gold.name.lower()

    scope = f" | tầng chứa {args.tier!r}" if args.tier else ""
    print(
        f"gold: {args.gold.name} ({len(questions)} câu){scope} | "
        f"Bản corpus: {code or '?'}"
    )
    if draft:
        print(
            "!! gold NHÁP chưa duyệt — số dưới đây là SỐ THĂM DÒ TRÊN NHÁP, "
            "không phải số báo cáo"
        )
    print(
        f"biến thể: {args.variant} | k={ks} | baseline={args.baseline}"
        f" | s1-mode={args.s1_mode}"
    )

    rankings: dict[str, dict[str, list[str]]] = {}
    results: dict[str, dict] = {}
    for name in [v.strip() for v in args.variant.split(",") if v.strip()]:
        if name == "b0":
            rankings[name] = bm25_rankings(questions, rows, depth=depth)
        elif name == "b1":
            rankings[name] = dense_rankings(
                questions, depth=depth, collection=args.collection, url=args.url
            )
        elif name in ("s1", "b2s1"):
            rankings["s1"], resolutions = s1_rankings(questions, rows)
            s1_stats = Counter(resolutions.values())
            print(f"  S1 phân giải: {dict(s1_stats)}")
            if name == "s1":
                rankings[name] = rankings["s1"]
            else:
                if "b2" not in rankings:
                    if "b0" not in rankings:
                        rankings["b0"] = bm25_rankings(questions, rows, depth=depth)
                    if "b1" not in rankings:
                        rankings["b1"] = dense_rankings(
                            questions,
                            depth=depth,
                            collection=args.collection,
                            url=args.url,
                        )
                    rankings["b2"] = E.rrf_fuse(
                        {"b0": rankings["b0"], "b1": rankings["b1"]}, top=depth
                    )
                rankings[name] = (
                    combine_s1_first(rankings["s1"], rankings["b2"], depth=depth)
                    if args.s1_mode == "first"
                    else E.rrf_fuse(
                        {"s1": rankings["s1"], "b2": rankings["b2"]}, top=depth
                    )
                )
        elif name == "b2":
            for need in ("b0", "b1"):
                if need not in rankings:
                    if need == "b0":
                        rankings[need] = bm25_rankings(questions, rows, depth=depth)
                    else:
                        rankings[need] = dense_rankings(
                            questions,
                            depth=depth,
                            collection=args.collection,
                            url=args.url,
                        )
            rankings[name] = E.rrf_fuse(
                {"b0": rankings["b0"], "b1": rankings["b1"]}, top=depth
            )
        else:
            raise SystemExit(f"biến thể lạ: {name!r} (chỉ b0/b1/b2)")
        results[name] = E.evaluate(rankings[name], golds, parent_of, ks=ks)

    indexed = indexed_provisions(rows)
    missing = unretrievable_golds(questions, indexed, parent_of)
    n_missing = sum(len(v) for v in missing.values())
    print(
        f"gold KHÔNG THỂ trúng (không chunk nào cùng nhánh trong index: bãi bỏ/annex/"
        f"index=false): {n_missing} provision thuộc {len(missing)} câu"
    )
    if missing:
        sample = list(missing.items())[:3]
        print(f"  ví dụ: {sample}")

    print("== mức provision ==")
    for name, result in results.items():
        _print_metrics(
            name,
            result,
            ks,
            args.bootstrap,
            args.baseline,
            results.get(args.baseline),
        )

    if args.out:
        args.out.write_text(
            json.dumps(
                {
                    "corpus": code,
                    "gold": str(args.gold),
                    "gold_is_draft": draft,
                    "questions": len(questions),
                    "k": ks,
                    "bootstrap": args.bootstrap,
                    "results": {n: r["mean"] for n, r in results.items()},
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        print(f"đã ghi {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
