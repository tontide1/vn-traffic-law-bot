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

Gold **không thể trúng** (không chunk nào cùng nhánh trong index: bãi bỏ/annex/
`index = false`) bị loại khỏi mẫu số Recall/MRR/nDCG (ADR-0013, addendum
12/10/2026); danh sách in ra và ghi ở `excluded_unretrievable` trong `--out`.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter
from dataclasses import replace
from pathlib import Path

from traffic_law_chatbot.corpus import build
from traffic_law_chatbot.retrieval import eval as E
from traffic_law_chatbot.retrieval import rerank as R
from traffic_law_chatbot.retrieval.chunk_file import CHUNKS_FILENAME, read_chunks
from traffic_law_chatbot.retrieval.compose import (
    S1_MODES,
    combine_s1,
    combine_s1_auto,
    combine_s1_first,
    doc_of,
    reranked_rankings,
    s1_rankings,
)
from traffic_law_chatbot.retrieval.embed_index import COLLECTION
from traffic_law_chatbot.retrieval.retriever import Query, Retriever, VARIANTS

# Phép ghép nằm ở `retrieval.compose` (ticket P3-01); script giữ các tên cũ để các
# test nạp script theo đường dẫn không phải sửa.
__all__ = [
    "combine_s1_auto",
    "combine_s1_first",
    "corpus_meta",
    "doc_of",
    "rerank_base",
    "reranked_rankings",
    "s1_rankings",
]


def rerank_base(variant: str) -> tuple[str, str]:
    """(biến thể nền, khoá model) cho biến thể rerank. Thuần (để test)."""
    if variant in ("b2r1", "b2r2"):
        return "b2", variant[-2:]
    if variant in ("r1", "r2"):
        return "b2s1", variant[-2:]
    raise SystemExit(f"biến thể lạ: {variant!r} (rerank: r1/r2/b2r1/b2r2)")


def via_retriever(
    questions: list[E.GoldQuestion],
    artifacts: Path,
    variant: str,
    *,
    budget: int,
    rerank_pool: int | None = None,
    r2_weights: str = "",
) -> tuple[dict[str, list[str]], str]:
    """B0/B1/B2 và b2r1/b2r2 qua **bộ truy hồi dùng chung** (P3-09, P3-12).

    Đơn vị đo thống nhất: **k chunk đầu của Bằng chứng**, đổi sang provision rồi
    khử trùng, với k ≤ N = `budget` (ADR-0003, ADR-0013). `rerank_pool` ghi đè
    pool rerank của cấu hình (tách khỏi N/k); `r2_weights` ghi đè trọng số R2.
    """
    retriever = Retriever.build(artifacts)
    config = replace(VARIANTS[variant], budget=budget)
    if rerank_pool is not None:
        config = replace(config, rerank_pool=rerank_pool)
    if r2_weights:
        config = replace(config, r2_weights=r2_weights)
    chunks_of = {
        q.qid: retriever.search(Query.from_text(q.question), config).chunks
        for q in questions
    }
    rankings = {
        qid: [chunk.provision_id for chunk in chunks]
        for qid, chunks in chunks_of.items()
    }
    return rankings, f"N={budget} hash={config.config_hash}"


def corpus_meta(artifacts: Path) -> tuple[list[dict], str]:
    rows = build.read_jsonl(artifacts / "provisions.jsonl")
    code = ""
    documents = artifacts / "documents.jsonl"
    if documents.exists():
        doc_rows = build.read_jsonl(documents)
        code = doc_rows[0].get("corpus", "") if doc_rows else ""
    return rows, code


def indexed_provisions(artifacts: Path) -> set[str]:
    """Provision có chunk **trong index**: đọc tệp chunk đã áp trạng thái."""
    chunks, _ = read_chunks(artifacts / CHUNKS_FILENAME)
    return {chunk["provision_id"] for chunk in chunks}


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


def scored_golds(
    questions: list[E.GoldQuestion], missing: dict[str, list[str]]
) -> dict[str, list[str]]:
    """Gold vào mẫu số Recall/MRR/nDCG (ADR-0013, addendum 12/10/2026): bỏ gold
    không thể trúng khỏi từng câu; câu hết gold bị loại hẳn."""
    out: dict[str, list[str]] = {}
    for q in questions:
        kept = [g for g in q.golds if g not in missing.get(q.qid, ())]
        if kept:
            out[q.qid] = kept
    return out


def _ensure_b2(rankings, questions, rows, args) -> None:
    """Có `rankings["b2"]` (B2 qua bộ truy hồi, fuse ở mức chunk); dùng chung cho
    nhánh b2, b2s1 và rerank. Nền của b2s1/rerank từ đây cũng theo đơn vị mới."""
    if "b2" not in rankings:
        depth = max(int(x) for x in args.k.split(","))
        rankings["b2"], _ = via_retriever(
            questions, args.artifacts, "b2", budget=depth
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
    rankings["b2s1"] = combine_s1(
        args.s1_mode,
        rankings["s1"],
        rankings["b2"],
        rankings.get("s1_docs") or {},  # type: ignore[arg-type]
        rrf_k=args.rrf_k,
        depth=max(int(x) for x in args.k.split(",")),
    )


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
        choices=S1_MODES,
        help=(
            "cách ghép S1 với retriever nội dung (mặc định auto-boost): "
            "auto-boost = prepend khi địa chỉ tới provision cụ thể, câu chỉ nêu "
            "văn bản thì ưu tiên chunk của văn bản đó; auto = như auto-boost "
            "nhưng không ưu tiên theo văn bản; first = S1 lên trước; "
            "fuse = RRF của S1 với b2"
        ),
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
    parser.add_argument("--collection", default=COLLECTION)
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
    missing = unretrievable_golds(
        questions, indexed_provisions(args.artifacts), parent_of
    )
    golds = scored_golds(questions, missing)
    if not golds:
        raise SystemExit(
            f"không còn câu nào để đo: mọi gold của {args.gold} đều không thể trúng"
        )
    n_loaded = len(questions)
    questions = [q for q in questions if q.qid in golds]
    draft = "draft" in args.gold.name.lower()
    subset = "+".join(
        Path(part).stem for part in str(args.gold).split(",") if part.strip()
    )

    scope = f" | tầng chứa {args.tier!r}" if args.tier else ""
    print(
        f"gold: {subset} ({n_loaded} câu, tính điểm {len(questions)}){scope}"
        f" | Bản corpus: {code or '?'}"
    )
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
    configs: dict[str, str] = {}
    results: dict[str, dict] = {}
    for name in [v.strip() for v in args.variant.split(",") if v.strip()]:
        if name in ("b0", "b1", "b2"):
            # B0/B1/B2 đi qua bộ truy hồi dùng chung, đơn vị mới: k chunk đầu →
            # provision khử trùng (k ≤ N = budget). S1/b2s1 giữ đơn vị cũ
            # (provision, ticket 13 thay) và ghi rõ khi in.
            rankings[name], configs[name] = via_retriever(
                questions, args.artifacts, name, budget=depth
            )
        elif name in ("s1", "b2s1"):
            _ensure_b2s1(rankings, questions, rows, args)
            if name == "s1":
                rankings[name] = rankings["s1"]
        elif name in ("b2r1", "b2r2"):
            # Rerank trong bộ truy hồi (P3-12): chấm text chunk, pool tách khỏi
            # N/k qua --rerank-candidates, model nạp một lần mỗi tiến trình.
            rankings[name], configs[name] = via_retriever(
                questions,
                args.artifacts,
                name,
                budget=depth,
                rerank_pool=args.rerank_candidates,
                r2_weights=args.r2_weights or "",
            )
        elif name in ("r1", "r2"):
            base_name, model_key = rerank_base(name)
            if base_name not in rankings:
                _ensure_b2s1(rankings, questions, rows, args)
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
        results[name] = E.evaluate(rankings[name], golds, parent_of, ks=ks)

    n_missing = sum(len(v) for v in missing.values())
    for name, info in configs.items():
        print(f"cấu hình {name}: {info}")
    print(
        f"gold KHÔNG THỂ trúng (không chunk nào cùng nhánh trong index: bãi bỏ/annex/"
        f"index=false): {n_missing} provision thuộc {len(missing)} câu — đã loại khỏi "
        f"mẫu số Recall/MRR/nDCG (ADR-0013 addendum)"
    )
    if missing:
        sample = list(missing.items())[:3]
        print(f"  ví dụ: {sample}")

    print("== mức provision, đơn vị k chunk đầu → khử trùng (b0/b1/b2/b2r1/b2r2);")
    print("   s1/b2s1/r1/r2 vẫn đơn vị cũ provision (ticket 13 thay) ==")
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
                    "questions": n_loaded,
                    "questions_scored": len(questions),
                    "excluded_unretrievable": missing,
                    "k": ks,
                    "bootstrap": args.bootstrap,
                    "configs": configs,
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
