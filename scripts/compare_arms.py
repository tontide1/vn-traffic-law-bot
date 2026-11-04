"""So từng câu giữa các lượt `scripts/eval_retrieval.py --out` (paired bootstrap).

    uv run python scripts/compare_arms.py A0=artifacts/p6-rq4/a0-n10.json \\
        A1=artifacts/p6-rq4/a1-n10.json A3=artifacts/p6-rq4/a3-n10.json

Mỗi tệp là một lượt chạy **một** biến thể; `per_question` là điểm từng câu nên so
được bằng `eval.paired_bootstrap` (ADR-0009, resample **câu**). Bảng ablation RQ4 ép
mẫu số chung (ADR-0013 addendum 04/11/2026) ⇒ script **thoát mã 1** khi mẫu số hoặc
tập câu khác nhau, vì Δ khi đó vô nghĩa. Thuần: không GPU, không Qdrant.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from traffic_law_chatbot.retrieval import eval as E

__all__ = ["load_run"]

# Ba khoá đếm mẫu số phải trùng giữa các lượt; `gold_tuples`/`unique_gold_provisions`
# chỉ có ở lượt chạy `--drop-gold`.
DENOMINATOR_KEYS = ("questions_scored", "gold_tuples", "unique_gold_provisions")


def load_run(path: Path) -> dict[str, Any]:
    """Đọc một tệp `--out`; đòi **đúng một** biến thể để mỗi cột là một arm."""
    payload = json.loads(path.read_text(encoding="utf-8"))
    variants = payload.get("per_question") or {}
    if len(variants) != 1:
        raise SystemExit(f"{path}: cần đúng một biến thể, tệp có {sorted(variants)}")
    name = next(iter(variants))
    payload["variant"] = name
    payload["scores"] = variants[name]
    return payload


def _mean(run: dict[str, Any], metric: str) -> float:
    rows = list(run["scores"].values())
    return sum(row[metric] for row in rows) / len(rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "arms",
        nargs="+",
        metavar="NAME=PATH",
        help="một lượt chạy một arm, tên trước dấu `=`",
    )
    parser.add_argument("--baseline", default="", help="arm mốc (mặc định: arm đầu)")
    parser.add_argument(
        "--metric",
        action="append",
        default=[],
        help="metric cần in (lặp được; mặc định recall@10, mrr, ndcg@10)",
    )
    parser.add_argument("--samples", type=int, default=1000)
    parser.add_argument(
        "--recall-at-k",
        action="store_true",
        help="dùng `recall@<k lớn nhất của tệp>` của từng arm (cột equal-token: mỗi "
        "arm một k_arm) và in dưới tên `recall@k_arm`",
    )
    args = parser.parse_args(argv)

    arms: dict[str, dict[str, Any]] = {}
    for spec in args.arms:
        name, separator, raw = spec.partition("=")
        if not separator or not name or not raw:
            raise SystemExit(f"cần dạng NAME=PATH, nhận {spec!r}")
        arms[name] = load_run(Path(raw))
    baseline = args.baseline or next(iter(arms))
    if baseline not in arms:
        raise SystemExit(f"--baseline {baseline!r} không có trong {sorted(arms)}")

    if args.recall_at_k:
        # Equal-token: mỗi arm một k_arm nên không có khoá recall chung — đổi tên khoá
        # `recall@k_arm` của chính arm đó để Δ vẫn ghép được theo câu.
        for run in arms.values():
            key = f"recall@{max(run['k'])}"
            run["scores"] = {
                q: {"recall@k_arm": row[key]}
                | (
                    {"recall@k_arm@0.5": row[f"{key}@0.5"]}
                    if f"{key}@0.5" in row
                    else {}
                )
                | {
                    m: v
                    for m, v in row.items()
                    if m.startswith(("mrr", "ndcg", "max_recall"))
                }
                for q, row in run["scores"].items()
            }

    metrics = args.metric or ["recall@10", "mrr", "ndcg@10"]
    reference = arms[baseline]
    for name, run in arms.items():
        unknown = [m for m in metrics if m not in next(iter(run["scores"].values()))]
        if unknown:
            raise SystemExit(f"{name}: không có metric {unknown}")

    print("biến thể: " + ", ".join(f"{n}={r['variant']}" for n, r in arms.items()))
    print("k: " + ", ".join(f"{n}={r['k']}" for n, r in arms.items()))
    print(
        "mẫu số: "
        + ", ".join(
            f"{n}={r['questions_scored']} câu"
            + (
                f" / {r['gold_tuples']} gold tuple / "
                f"{r['unique_gold_provisions']} provision"
                if "gold_tuples" in r
                else ""
            )
            for n, r in arms.items()
        )
    )
    print("cấu hình: " + ", ".join(f"{n}={r['configs']}" for n, r in arms.items()))

    # Cùng mẫu số là điều kiện của phép so (ADR-0013 addendum 04/11/2026).
    for key in DENOMINATOR_KEYS:
        if key not in reference:
            continue
        wrong = {n: r.get(key) for n, r in arms.items() if r.get(key) != reference[key]}
        if wrong:
            print(
                f"!! mẫu số lệch ({key}): {baseline}={reference[key]} {wrong}",
                file=sys.stderr,
            )
            return 1
    for name, run in arms.items():
        if set(run["scores"]) != set(reference["scores"]):
            print(
                f"!! tập câu của {name} khác {baseline} "
                f"({len(set(run['scores']) & set(reference['scores']))} câu chung)",
                file=sys.stderr,
            )
            return 1

    for metric in metrics:
        print(f"\n== {metric} ==")
        for name, run in arms.items():
            if name == baseline:
                print(f"  {name:4s} {_mean(run, metric):.4f}   (mốc)")
                continue
            diff = E.paired_bootstrap(
                {q: row[metric] for q, row in run["scores"].items()},
                {q: row[metric] for q, row in reference["scores"].items()},
                samples=args.samples,
            )
            print(
                f"  {name:4s} {_mean(run, metric):.4f}   "
                f"Δ={diff['diff']:+.4f}  "
                f"CI 95% [{diff['lo']:+.4f}, {diff['hi']:+.4f}]  "
                f"p={diff['p_value']:.3f}"
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
