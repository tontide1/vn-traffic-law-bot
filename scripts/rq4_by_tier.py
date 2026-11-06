"""Cắt số RQ4 (A0–A3 + A3b) theo tầng — nợ ở ticket `05:158`, việc K3-3.

Chỉ **đọc** JSON của `scripts/eval_retrieval.py --out` (mỗi tệp một arm × một ngân
sách), cắt `per_question` theo trường `tiers`, in bảng theo tầng + Δ paired bootstrap
so A0. Không GPU, không Qdrant, không API, không chạy lại lượt nào.

- `n10`: metric `recall@10` (mọi arm cùng N=10).
- `eq` (equal-token): mỗi arm một `k` riêng ⇒ metric là `recall@<k_arm>` (b2→12, a1→7,
  …), **không** đọc như R@10.
- Δ chỉ in khi tầng có ≥ `--min-questions` câu **và** hai arm có mặt ở mọi câu của tầng;
  dưới ngưỡng thì ghi "không đủ lực, chỉ báo mô tả".

`artifacts/` bị gitignore ⇒ các tệp `a0-n10.json` … `a3b-eq.json` **không nằm trong
repo**; ai chạy lại phải có chúng (đường dẫn ghi ở dòng "- `a0`: … tệp …").

    uv run python scripts/rq4_by_tier.py
    uv run python scripts/rq4_by_tier.py --artifacts artifacts/p6-rq4 --out /tmp/t.json
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

from traffic_law_chatbot.retrieval import eval as E

BUDGETS = ("n10", "eq")
DEFAULT_ARTIFACTS = "artifacts/p6-rq4"


def load_budget(directory: Path, budget: str) -> dict[str, dict]:
    """arm → điểm từng câu của một ngân sách (mỗi tệp một biến thể duy nhất)."""
    arms: dict[str, dict] = {}
    for path in sorted(directory.glob(f"*-{budget}.json")):
        if path.stem.startswith("gold-"):
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        variant = next(iter(data["per_question"]))
        per_question = data["per_question"][variant]
        recalls = sorted(
            key
            for key in next(iter(per_question.values()))
            if key.startswith("recall@") and not key.endswith("@0.5")
        )
        if not recalls:
            raise SystemExit(f"{path}: không có metric recall@N")
        metric = "recall@10" if "recall@10" in recalls else recalls[-1]
        arms[path.stem.split("-")[0]] = {
            "tep": path.name,
            "metric": metric,
            "tiers": data["tiers"],
            "diem": {qid: row[metric] for qid, row in per_question.items()},
            "trung_binh_tep": data["results"][variant].get(metric),
            "so_cau": data["questions_scored"],
        }
    return arms


def tier_rows(arms: dict[str, dict]) -> list[dict]:
    """Bảng theo tầng: mỗi tầng là tập câu có trong **mọi** arm đang đọc."""
    tiers: dict[str, set[str]] = {}
    for info in arms.values():
        for qid, tier in info["tiers"].items():
            if qid in info["diem"]:
                tiers.setdefault(tier, set()).add(qid)
    rows = []
    for tier in sorted(tiers):
        qids = sorted(tiers[tier])
        row = {"tang": tier, "so_cau": len(qids), "arms": {}}
        for arm, info in sorted(arms.items()):
            values = [info["diem"][qid] for qid in qids if qid in info["diem"]]
            row["arms"][arm] = {
                "co_mat": len(values),
                "trung_binh": round(statistics.mean(values), 4) if values else None,
            }
        rows.append(row)
    return rows


def delta_rows(
    arms: dict[str, dict], rows: list[dict], min_q: int, samples: int
) -> list[dict]:
    """Δ và CI so A0; tầng dưới `min_q` câu ⇒ chỉ mô tả, không in Δ."""
    base = arms.get("a0")
    out = []
    for row in rows:
        tier = row["tang"]
        qids = sorted(
            qid
            for qid, name in base["tiers"].items()
            if name == tier and qid in base["diem"]
        )
        for arm, info in sorted(arms.items()):
            if arm == "a0" or not qids:
                continue
            a = {qid: info["diem"][qid] for qid in qids if qid in info["diem"]}
            b = {qid: base["diem"][qid] for qid in qids}
            entry = {"tang": tier, "arm": arm, "so_cau": len(a)}
            if len(a) < min_q or len(a) != len(b):
                entry["nhan"] = "không đủ lực, chỉ báo mô tả"
                if a:
                    entry["trung_binh"] = round(statistics.mean(a.values()), 4)
                out.append(entry)
                continue
            stats = E.paired_bootstrap(a, b, samples=samples)
            entry.update(stats)
            entry["nhan"] = (
                "trong nhiễu" if stats["lo"] <= 0 <= stats["hi"] else "ngoài nhiễu"
            )
            out.append(entry)
    return out


def print_budget(budget: str, arms: dict[str, dict], rows: list[dict]) -> None:
    print(f"\n## Ngân sách `{budget}`")
    for arm, info in sorted(arms.items()):
        print(
            f"- `{arm}`: {info['metric']} · {info['so_cau']} câu · tệp `{info['tep']}` "
            f"· trung bình tệp {info['trung_binh_tep']}"
        )
    print()
    print("| tầng | n | " + " | ".join(sorted(arms)) + " |")
    print("|---" * (len(arms) + 2) + "|")
    for row in rows:
        cells = [
            f"{row['arms'][arm]['trung_binh']}"
            if row["arms"][arm]["trung_binh"] is not None
            else "—"
            for arm in sorted(arms)
        ]
        print(f"| `{row['tang']}` | {row['so_cau']} | " + " | ".join(cells) + " |")


def print_deltas(budget: str, deltas: list[dict]) -> None:
    print(f"\n### Δ so A0 theo tầng — `{budget}`")
    print("| tầng | arm | n | Δ | CI 95% | p | nhãn |")
    print("|---|---|---:|---:|---|---:|---|")
    for entry in deltas:
        if "diff" not in entry:
            print(
                f"| `{entry['tang']}` | {entry['arm']} | {entry['so_cau']} | — | — | — "
                f"| {entry['nhan']} |"
            )
            continue
        print(
            f"| `{entry['tang']}` | {entry['arm']} | {entry['so_cau']} "
            f"| {entry['diff']:+.4f} | [{entry['lo']:+.4f}, {entry['hi']:+.4f}] "
            f"| {entry['p_value']:.3f} | {entry['nhan']} |"
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Cắt số RQ4 theo tầng (chỉ đọc JSON).")
    parser.add_argument(
        "--artifacts", default=DEFAULT_ARTIFACTS, help="thư mục JSON RQ4"
    )
    parser.add_argument("--out", default=None, help="ghi JSON tổng hợp (tuỳ chọn)")
    parser.add_argument("--min-questions", type=int, default=20, help="ngưỡng đủ lực")
    parser.add_argument("--samples", type=int, default=1000, help="số mẫu bootstrap")
    args = parser.parse_args(argv)
    directory = Path(args.artifacts)
    payload: dict = {
        "nguong_du_luc": args.min_questions,
        "samples": args.samples,
        "ngan_sach": {},
    }
    for budget in BUDGETS:
        arms = load_budget(directory, budget)
        if not arms:
            continue
        rows = tier_rows(arms)
        deltas = delta_rows(arms, rows, args.min_questions, args.samples)
        print_budget(budget, arms, rows)
        print_deltas(budget, deltas)
        payload["ngan_sach"][budget] = {
            "metrics": {arm: info["metric"] for arm, info in sorted(arms.items())},
            "theo_tang": rows,
            "delta": deltas,
        }
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(
            json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
        )
        print(f"\nđã ghi {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
