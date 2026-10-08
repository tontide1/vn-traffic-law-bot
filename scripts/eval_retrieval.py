"""Đo baseline truy hồi mức provision trên Bản corpus chốt (P2 harness).

    # b0 (BM25) trên gold nháp — CHỈ để smoke-test harness
    uv run python scripts/eval_retrieval.py --gold docs/gold/gold-100-draft.md \\
        --variant b0 --k 5,10 --limit 20

    # so ba biến thể + paired bootstrap (b1/b2 cần Qdrant + GPU)
    uv run python scripts/eval_retrieval.py --gold <gold> \
        --variant b0,b1,b2 --baseline b0

Biến thể: **b0** = BM25 (`ChunkIndex`, ticket 18), **b1** = dense (`embed_index`,
ticket 19), **b2** = hybrid RRF hợp nhất b0+b1. Rerank (RQ2): **r1**/**r2** =
rerank top-N ứng viên của b2s1 bằng model R1/R2, **b2r1**/**b2r2** = rerank ứng
viên của b2 (R1 = AITeamVN gốc, R2 = checkpoint-4500 UIT-DSC — chưa có trọng số
trên máy này nên r2/b2r2 nổ rõ ràng). Số đo ở **mức provision** theo ADR-0013
(cùng nhánh trong cây provision tính là trúng), so biến thể bằng **paired bootstrap**
theo ADR-0009.

Gold nháp (`*draft*`) **không** phải số báo cáo: harness tự ghi rõ
"số thăm dò trên nháp". Mọi kết quả in kèm **mã Bản corpus** (ADR-0009).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter
from pathlib import Path

from traffic_law_chatbot.corpus import build, registry
from traffic_law_chatbot.corpus.chunker import chunk_document
from traffic_law_chatbot.retrieval import eval as E
from traffic_law_chatbot.retrieval import rerank as R
from traffic_law_chatbot.retrieval.address_lookup import AddressIndex
from traffic_law_chatbot.retrieval.chunk_index import ChunkIndex

__all__ = [
    "bm25_rankings",
    "corpus_meta",
    "dense_rankings",
    "load_chunks",
    "rerank_base",
    "reranked_rankings",
]


def rerank_base(variant: str) -> tuple[str, str]:
    """(biến thể nền, khoá model) cho biến thể rerank. Thuần (để test)."""
    if variant in ("b2r1", "b2r2"):
        return "b2", variant[-2:]
    if variant in ("r1", "r2"):
        return "b2s1", variant[-2:]
    raise SystemExit(f"biến thể lạ: {variant!r} (rerank: r1/r2/b2r1/b2r2)")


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
    docs: dict[str, list[str]] = {}
    for question in questions:
        result = index.lookup(question.question)
        rankings[question.qid] = list(result.provision_ids)
        resolutions[question.qid] = result.resolution
        docs[question.qid] = sorted(
            {m.doc_id for m in result.mentions if m.doc_id}
        )
    return rankings, resolutions, docs


def doc_of(provision_id: str) -> str:
    """Văn bản của một provision (bỏ hậu tố part `#pN`)."""
    return provision_id.split(":", 1)[0].split("#", 1)[0]


def combine_s1_auto(
    s1: dict[str, list[str]],
    other: dict[str, list[str]],
    docs: dict[str, list[str]],
    *,
    depth: int,
    boost: bool,
) -> dict[str, list[str]]:
    """`s1-mode auto`: prepend **chỉ khi** địa chỉ tới provision cụ thể.

    `boost=False` (auto): câu chỉ nêu văn bản ⇒ **lùi về base** (S1 không có kết
    quả). `boost=True` (auto-boost): vẫn ưu tiên chunk thuộc văn bản được nêu
    nhưng **giữ nguyên thứ tự của retriever nội dung** (phân hoạch ổn định) —
    không nhồi danh sách Điều như `first` cũ.
    """
    out: dict[str, list[str]] = {}
    for qid in set(s1) | set(other):
        base = list(other.get(qid, ()))
        specific = list(s1.get(qid, ()))
        if specific:
            merged: list[str] = []
            for pid in specific + base:
                if pid not in merged:
                    merged.append(pid)
            out[qid] = merged[:depth]
            continue
        if boost and docs.get(qid):
            wanted = set(docs[qid])
            preferred = [pid for pid in base if doc_of(pid) in wanted]
            rest = [pid for pid in base if doc_of(pid) not in wanted]
            out[qid] = (preferred + rest)[:depth]
            continue
        out[qid] = base[:depth]
    return out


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


def _ensure_b2(rankings, questions, rows, args) -> None:
    """Có `rankings["b2"]` (RRF của b0+b1); dùng chung cho nhánh b2 và rerank."""
    for need in ("b0", "b1"):
        if need not in rankings:
            if need == "b0":
                rankings[need] = bm25_rankings(
                    questions, rows, depth=max(int(x) for x in args.k.split(","))
                )
            else:
                rankings[need] = dense_rankings(
                    questions,
                    depth=max(int(x) for x in args.k.split(",")),
                    collection=args.collection,
                    url=args.url,
                )
    rankings["b2"] = E.rrf_fuse(
        {"b0": rankings["b0"], "b1": rankings["b1"]},
        k=args.rrf_k,
        top=max(int(x) for x in args.k.split(",")),
    )


def _ensure_b2s1(rankings, questions, rows, args) -> None:
    """Có `rankings["b2s1"]` (S1 lên trước rồi B2); dùng chung cho nhánh s1/b2s1
    và rerank (r1/r2)."""
    if "s1" not in rankings:
        rankings["s1"], resolutions, s1_docs = s1_rankings(questions, rows)
        rankings["s1_docs"] = s1_docs  # type: ignore[assignment]
        counts = Counter(resolutions.values())
        print(f"  S1 phân giải: {dict(counts)}")
    if "b2" not in rankings:
        _ensure_b2(rankings, questions, rows, args)
    depth = max(int(x) for x in args.k.split(","))
    if args.s1_mode == "first":
        rankings["b2s1"] = combine_s1_first(
            rankings["s1"], rankings["b2"], depth=depth
        )
    elif args.s1_mode == "fuse":
        rankings["b2s1"] = E.rrf_fuse(
            {"s1": rankings["s1"], "b2": rankings["b2"]},
            k=args.rrf_k,
            top=depth,
        )
    else:  # auto | auto-boost
        rankings["b2s1"] = combine_s1_auto(
            rankings["s1"],
            rankings["b2"],
            rankings.get("s1_docs") or {},  # type: ignore[arg-type]
            depth=depth,
            boost=args.s1_mode == "auto-boost",
        )


def reranked_rankings(
    questions: list[E.GoldQuestion],
    base: dict[str, list[str]],
    rows: list[dict],
    *,
    model_key: str,
    candidates: int,
    r2_weights: str | None = None,
) -> dict[str, list[str]]:
    """Rerank top-N ứng viên (provision ID phân biệt) bằng text provision.

    `model_key`: "r1" (AITeamVN gốc) hoặc "r2" (checkpoint UIT-DSC — cần
    `--r2-weights`, thiếu thì nổ rõ ràng chứ không bịa điểm). Chấm ở mức
    provision (cùng không gian với gold); số độ trễ đo riêng trên chunk thật.
    """
    if model_key == "r1":
        bundle = R.load_reranker(R.R1_MODEL, revision=R.R1_REVISION)
    elif model_key == "r2":
        if not r2_weights:
            raise SystemExit(
                "r2 cần trọng số checkpoint-4500 (--r2-weights): chưa có trên "
                "máy này (thư mục UIT-DSC chỉ còn config/tokenizer, chưa "
                "publish Hub, không có Kaggle creds)"
            )
        bundle = R.load_reranker(r2_weights)
    else:
        raise SystemExit(f"model rerank lạ: {model_key!r} (chỉ r1/r2)")
    texts = {row["id"]: row["text"] for row in rows if row.get("id")}
    out: dict[str, list[str]] = {}
    for question in questions:
        unique = list(dict.fromkeys(base.get(question.qid, ())))[:candidates]
        present = [pid for pid in unique if pid in texts]
        scores = (
            R.score_pairs(bundle, question.question, [texts[pid] for pid in present])
            if present
            else []
        )
        ordered = R.reranked_order(present, scores)
        ordered += [pid for pid in unique if pid not in texts]
        out[question.qid] = ordered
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
        "--variant", default="b0", help="b0,b1,b2,s1,b2s1,r1,r2,b2r1,b2r2 (mặc định b0)"
    )
    parser.add_argument(
        "--s1-mode",
        default="auto-boost",
        choices=("auto", "auto-boost", "first", "fuse"),
        help="cách ghép S1 với retriever nội dung (mặc định first: S1 lên trước)",
    )
    parser.add_argument("--k", default="5,10")
    parser.add_argument("--baseline", default="b0")
    parser.add_argument("--bootstrap", type=int, default=1000)
    parser.add_argument(
        "--rrf-k",
        type=int,
        default=60,
        help="hằng số RRF cho b2/b2s1 (mặc định 60)",
    )
    parser.add_argument("--artifacts", type=Path, default=build.COMMITTED)
    parser.add_argument("--collection", default="traffic_law_chunks")
    parser.add_argument("--url", default="http://127.0.0.1:6333")
    parser.add_argument("--limit", type=int, default=0, help="chỉ chạy N câu đầu")
    parser.add_argument(
        "--tier",
        default="",
        help="chỉ chạy câu có tầng chứa chuỗi này (ví dụ S1, L3, S3)",
    )
    parser.add_argument(
        "--rerank-candidates",
        type=int,
        default=20,
        help="số ứng viên đưa vào rerank (mặc định 20; P0 đo 12/20/50)",
    )
    parser.add_argument(
        "--r2-weights",
        default=os.environ.get("RERANK_R2_WEIGHTS"),
        help="đường dẫn trọng số checkpoint-4500 cho r2/b2r2 (chưa có: nổ rõ ràng)",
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
    subset = "+".join(
        Path(part).stem for part in str(args.gold).split(",") if part.strip()
    )

    scope = f" | tầng chứa {args.tier!r}" if args.tier else ""
    print(f"gold: {subset} ({len(questions)} câu){scope} | Bản corpus: {code or '?'}")
    if draft:
        print(
            "!! gold NHÁP chưa duyệt — số dưới đây là SỐ THĂM DÒ TRÊN NHÁP, "
            "không phải số báo cáo"
        )
    print(
        f"biến thể: {args.variant} | k={ks} | baseline={args.baseline}"
        f" | s1-mode={args.s1_mode} | rrf-k={args.rrf_k}"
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
            _ensure_b2s1(rankings, questions, rows, args)
            if name == "s1":
                rankings[name] = rankings["s1"]
        elif name == "b2":
            _ensure_b2(rankings, questions, rows, args)
        elif name in ("r1", "r2", "b2r1", "b2r2"):
            base_name, model_key = rerank_base(name)
            if base_name not in rankings:
                if base_name == "b2s1":
                    _ensure_b2s1(rankings, questions, rows, args)
                else:
                    _ensure_b2(rankings, questions, rows, args)
            try:
                rankings[name] = reranked_rankings(
                    questions,
                    rankings[base_name],
                    rows,
                    model_key=model_key,
                    candidates=args.rerank_candidates,
                    r2_weights=args.r2_weights,
                )
            except R.ModelUnavailable as exc:
                raise SystemExit(f"{name}: {exc}")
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
                    "subset": subset,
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
