"""Ma trận so **mọi cặp** arm của lưới chunking + hiệu chỉnh Holm (P10-01).

    # ngân sách N = 10 chunk (11 cấu hình ⇒ 55 cặp, A8 vắng — ADR-0033 B2)
    uv run python scripts/pairwise_matrix.py --budget n10 \\
        A0=artifacts/p6-rq4/a0-n10.json A1=artifacts/p6-rq4/a1-n10.json ...

    # ngân sách equal-token (12 cấu hình ⇒ 66 cặp)
    uv run python scripts/pairwise_matrix.py --budget equal-token \\
        A0=artifacts/p6-rq4/a0-eq.json A1=artifacts/p6-rq4/a1-eq.json ...

Mỗi tệp là một lượt `scripts/eval_retrieval.py --out` của **đúng một** arm; điểm
từng câu trong `per_question` nên so được bằng `eval.paired_bootstrap` (ADR-0009,
resample **câu**), seed 20261008 và 1 000 mẫu như đã đăng ký. Holm hiệu chỉnh **riêng
từng metric và từng ngân sách** (ADR-0033 B5) ⇒ mỗi họ in `family_size` của chính nó.

Đọc số (ADR-0033 B5): nhãn `hơn`/`kém` **chỉ** khi p sau Holm < 0,05; cặp còn lại mang
nhãn `không tách được ở n = <số câu>`. CI95 in **thô** — Holm hiệu chỉnh p, không hiệu
chỉnh khoảng tin cậy, nên cấm gọi CI đó là "CI sau hiệu chỉnh".

Từ chối chạy khi thiếu cấu hình đã đăng ký: họ Holm phải đúng bằng họ đăng ký trước,
thiếu một arm là hiệu chỉnh khác đi. `--allow-subset` chỉ dùng cho fixture và tự in
`subset: true` kèm danh sách thiếu. Abort khi mẫu số lệch (`questions_scored`,
`gold_tuples`, `unique_gold_provisions`) hoặc **thiếu** khoá mẫu số — thiếu khoá là
tệp chạy không `--drop-gold`, tức không cùng phép so (ADR-0033 B1), không phải "bằng
nhau".

Ngân sách equal-token: mỗi arm có `k_arm` riêng (equal-token ~2.000 token ⇒ `k` khác
nhau), nên họ `recall@k_arm`/`hit@k_arm` đọc khoá `recall@<max(k)>`/`hit@<max(k)>`
của **từng tệp** — cùng cách đặt tên với `scripts/compare_arms.py --recall-at-k`.
JSON ghi `key_a`/`key_b` của từng cặp để đọc lại được đã so khoá nào.
"""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import sys
from pathlib import Path
from typing import Any

from traffic_law_chatbot.retrieval import eval as E

__all__ = [
    "DENOMINATOR_KEYS",
    "FAMILIES",
    "REGISTERED",
    "holm",
    "load_run",
    "main",
    "metric_key",
]

# Đăng ký trước (ADR-0033 B5, B10): seed + số mẫu bootstrap và mức ý nghĩa của nhãn.
SEED = 20261008
SAMPLES = 1000
ALPHA = 0.05

# Ba khoá đếm mẫu số phải trùng giữa mọi tệp. `gold_tuples`/`unique_gold_provisions`
# chỉ có ở lượt chạy `--drop-gold`, mà bảng RQ4 bắt buộc chạy `--drop-gold`
# (ADR-0033 B1) ⇒ thiếu khoá là tệp không thuộc cùng một phép so.
DENOMINATOR_KEYS = ("questions_scored", "gold_tuples", "unique_gold_provisions")

# Họ đăng ký trước (ADR-0033 B5): A8 vắng ở ngân sách `N = 10` chunk vì nó xếp hạng
# theo parent, không cùng đơn vị với 10 chunk (B2) ⇒ họ 55 cặp, không phải 66.
REGISTERED: dict[str, tuple[str, ...]] = {
    "n10": ("A0", "A1", "A2", "A3", "A3b", "A4", "A5", "A6", "A7", "A9", "A10"),
    "equal-token": (
        "A0",
        "A1",
        "A2",
        "A3",
        "A3b",
        "A4",
        "A5",
        "A6",
        "A7",
        "A8",
        "A9",
        "A10",
    ),
}

# Chín metric: bảy họ của ADR-0033 B5 + addendum 19/11/2026 (`recall@1`/`recall@3`)
# + K12-4 19/11/2026 (`hit@10`/`hit@k_arm`), mỗi metric một họ Holm riêng
# (× hai ngân sách).
# `recall@5` vắng ở arm có `k_arm < 5`, và `recall@1`/`recall@3` vắng ở mọi lượt chạy
# cũ (mặc định `--k 5,10`): lượt chạy chỉ tính `recall@k` cho `k` trong `--k` của nó,
# nên họ đó bị bỏ qua kèm lý do thay vì so khoá khác tên.
FAMILIES: dict[str, tuple[str, ...]] = {
    "n10": (
        "recall@10",
        "recall@5",
        "recall@3",
        "recall@1",
        "mrr",
        "ndcg@10",
        "recall@10@0.5",
        "hit@10",
        "hit@10@0.5",
    ),
    "equal-token": (
        "recall@k_arm",
        "recall@5",
        "recall@3",
        "recall@1",
        "mrr",
        "ndcg@10",
        "recall@k_arm@0.5",
        # equal-token dùng `hit@k_arm` chứ không `hit@10`: `k_arm` của các arm là
        # 5/6/7/12/25 nên `hit@10` không tồn tại trong tệp (họ sẽ bị bỏ qua oan).
        "hit@k_arm",
        "hit@k_arm@0.5",
    ),
}


def load_run(path: Path) -> dict[str, Any]:
    """Đọc một tệp `--out`; đòi **đúng một** arm để mỗi tệp là một cấu hình."""
    payload = json.loads(path.read_text(encoding="utf-8"))
    variants = payload.get("per_question") or {}
    if len(variants) != 1:
        raise SystemExit(f"{path}: cần đúng một biến thể, tệp có {sorted(variants)}")
    name = next(iter(variants))
    payload["variant"] = name
    payload["scores"] = variants[name]
    payload["path"] = str(path)
    return payload


def metric_key(family: str, run: dict[str, Any]) -> str:
    """Khoá metric thực trong một tệp cho họ `family`.

    Chỉ họ `*@k_arm*` cần dịch: điểm truy hồi của arm equal-token nằm ở
    `recall@<k_arm>`/`hit@<k_arm>` với `k_arm = max(k)` của chính tệp đó.
    """
    stem, marker, suffix = family.partition("@k_arm")
    if not marker:
        return family
    return f"{stem}@{max(run['k'])}{suffix}"


def holm(p_values: list[float]) -> list[float]:
    """p hiệu chỉnh Holm, giữ nguyên thứ tự đầu vào.

    Sắp tăng dần rồi lấy cực đại chạy (`max((m − hạng) × p)`): nhờ vậy p Holm không
    giảm theo hạng và luôn ≥ p thô — điều kiện để hiệu chỉnh không làm một cặp "chắc
    hơn" so với trước khi hiệu chỉnh.
    """
    total = len(p_values)
    order = sorted(range(total), key=lambda index: p_values[index])
    adjusted = [1.0] * total
    running = 0.0
    for rank, index in enumerate(order):
        running = max(running, min(1.0, (total - rank) * p_values[index]))
        adjusted[index] = running
    return adjusted


def _label(diff: float, p_holm: float, n_questions: int) -> str:
    """Nhãn một cặp theo luật đọc số đã đăng ký (ADR-0033 B5)."""
    if p_holm < ALPHA and diff != 0.0:
        return "hơn" if diff > 0 else "kém"
    return f"không tách được ở n = {n_questions}"


def _sha256(path: Path) -> str:
    """Hash công cụ: bảng số phải trích được đúng bản script sinh ra nó."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _check_denominators(arms: dict[str, dict[str, Any]]) -> None:
    """Cùng mẫu số là điều kiện của phép so (ADR-0033 B1, ADR-0013 addendum).

    Kiểm **thiếu khoá** trước: lượt chạy không `--drop-gold` không có
    `gold_tuples`/`unique_gold_provisions`, và hai tệp "cùng thiếu" **không** phải
    cùng mẫu số. Tên khoá + tệp phải nằm trong thông điệp để sửa được ngay.
    """
    for name, run in arms.items():
        for key in DENOMINATOR_KEYS:
            if key not in run:
                raise SystemExit(
                    f"{name}: thiếu khoá mẫu số {key!r} ({run['path']}) — tệp chạy "
                    "không `--drop-gold`, không so được với bảng RQ4 (ADR-0033 B1)"
                )
    reference_name = next(iter(arms))
    reference = arms[reference_name]
    for key in DENOMINATOR_KEYS:
        wrong = {
            name: f"{run[key]} ({run['path']})"
            for name, run in arms.items()
            if run[key] != reference[key]
        }
        if wrong:
            raise SystemExit(
                f"mẫu số lệch ({key}): {reference_name}={reference[key]} "
                f"({reference['path']}), {wrong}"
            )
    for name, run in arms.items():
        if set(run["scores"]) != set(reference["scores"]):
            shared = len(set(run["scores"]) & set(reference["scores"]))
            raise SystemExit(
                f"tập câu của {name} ({run['path']}) khác {reference_name} "
                f"({reference['path']}): {shared} câu chung"
            )


def _pair(
    arms: dict[str, dict[str, Any]],
    keys: dict[str, str],
    left: str,
    right: str,
    *,
    samples: int,
    seed: int,
) -> dict[str, Any]:
    """Một cặp `left − right` trên đúng khoá metric của từng tệp."""
    scores_left = {qid: row[keys[left]] for qid, row in arms[left]["scores"].items()}
    scores_right = {qid: row[keys[right]] for qid, row in arms[right]["scores"].items()}
    result = E.paired_bootstrap(
        scores_left, scores_right, samples=samples, seed=seed
    )
    return {
        "a": left,
        "b": right,
        "key_a": keys[left],
        "key_b": keys[right],
        **result,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "arms",
        nargs="+",
        metavar="NAME=PATH",
        help="một lượt chạy một arm, tên trước dấu `=` (tên phải thuộc họ đăng ký)",
    )
    parser.add_argument(
        "--budget",
        required=True,
        choices=sorted(REGISTERED),
        help="ngân sách của lượt so; quyết định họ cấu hình đăng ký và khoá metric "
        "(n10 = 11 cấu hình/55 cặp, equal-token = 12 cấu hình/66 cặp)",
    )
    parser.add_argument(
        "--allow-subset",
        action="store_true",
        help="CHỈ cho fixture: cho phép thiếu cấu hình đăng ký, in `subset: true` + "
        "danh sách thiếu",
    )
    parser.add_argument("--samples", type=int, default=SAMPLES)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--out", type=Path, default=None, help="ghi JSON kết quả")
    args = parser.parse_args(argv)

    arms: dict[str, dict[str, Any]] = {}
    for spec in args.arms:
        name, separator, raw = spec.partition("=")
        name, raw = name.strip(), raw.strip()
        if not separator or not name or not raw:
            raise SystemExit(f"cần dạng NAME=PATH, nhận {spec!r}")
        if name in arms:
            raise SystemExit(f"arm trùng tên: {name!r}")
        arms[name] = load_run(Path(raw))

    registered = REGISTERED[args.budget]
    canonical = {label.casefold(): label for label in registered}
    unknown = [name for name in arms if name.casefold() not in canonical]
    if unknown:
        raise SystemExit(
            f"cấu hình không thuộc họ đăng ký của ngân sách {args.budget}: "
            f"{unknown} (họ đăng ký: {', '.join(registered)}) — thêm arm là đổi "
            "hiệu chỉnh Holm, phải đăng ký trước (ADR-0033 B5)"
        )
    arms = {canonical[name.casefold()]: run for name, run in arms.items()}

    missing = [label for label in registered if label not in arms]
    pairs_total = len(registered) * (len(registered) - 1) // 2
    if missing and not args.allow_subset:
        raise SystemExit(
            f"thiếu {len(missing)}/{len(registered)} cấu hình đăng ký của ngân sách "
            f"{args.budget}: {', '.join(missing)} ⇒ họ Holm đăng ký là "
            f"C({len(registered)},2) = {pairs_total} cặp; chỉ chạy tập con khi có "
            "--allow-subset (chỉ dùng cho fixture)"
        )
    names = [label for label in registered if label in arms]
    _check_denominators(arms)
    n_questions = arms[names[0]]["questions_scored"]

    print(
        f"ngân sách: {args.budget} | cấu hình: {len(names)}/{len(registered)}"
        f" | cặp: {len(names) * (len(names) - 1) // 2} (họ đăng ký {pairs_total})"
        f" | seed={args.seed} mẫu={args.samples}"
    )
    if missing:
        print(f"subset: true — thiếu {', '.join(missing)}")
    print(
        "mẫu số: "
        + ", ".join(
            f"{name}={arms[name]['questions_scored']} câu"
            f" / {arms[name]['gold_tuples']} gold tuple"
            f" / {arms[name]['unique_gold_provisions']} provision"
            for name in names
        )
    )
    print("k: " + ", ".join(f"{name}={arms[name]['k']}" for name in names))
    print("cấu hình: " + ", ".join(f"{name}={arms[name]['configs']}" for name in names))
    print(f"công cụ: {Path(__file__).name} sha256={_sha256(Path(__file__))}")

    families: list[dict[str, Any]] = []
    for family in FAMILIES[args.budget]:
        keys = {name: metric_key(family, arms[name]) for name in names}
        absent = [
            name
            for name in names
            if keys[name] not in next(iter(arms[name]["scores"].values()))
        ]
        if absent:
            print(
                f"\n== {family} — bỏ qua họ: "
                + ", ".join(f"{name} thiếu khoá {keys[name]!r}" for name in absent),
                file=sys.stderr,
            )
            continue
        pairs = [
            _pair(
                arms,
                keys,
                left,
                right,
                samples=args.samples,
                seed=args.seed,
            )
            for left, right in itertools.combinations(names, 2)
        ]
        adjusted = holm([pair["p_value"] for pair in pairs])
        for pair, p_holm in zip(pairs, adjusted):
            pair["p_holm"] = p_holm
            pair["label"] = _label(pair["diff"], p_holm, n_questions)
        means = {
            name: sum(row[keys[name]] for row in arms[name]["scores"].values())
            / len(arms[name]["scores"])
            for name in names
        }

        print(f"\n== {family} | ngân sách {args.budget} | family_size={len(pairs)} ==")
        print("trung bình: " + "  ".join(f"{n}={means[n]:.4f}" for n in names))
        print("| cặp | Δ (a−b) | CI95 thô | p thô | p Holm | nhãn |")
        print("|---|---:|---|---:|---:|---|")
        for pair in pairs:
            print(
                f"| {pair['a']} − {pair['b']} | {pair['diff']:+.4f} "
                f"| [{pair['lo']:+.4f}, {pair['hi']:+.4f}] "
                f"| {pair['p_value']:.3f} | {pair['p_holm']:.3f} "
                f"| {pair['label']} |"
            )
        families.append(
            {
                "metric": family,
                "keys": keys,
                "family_size": len(pairs),
                "n_questions": n_questions,
                "mean": means,
                "pairs": pairs,
            }
        )

    if args.out:
        payload = {
            "budget": args.budget,
            "registered": list(registered),
            "subset": bool(missing),
            "missing": missing,
            "seed": args.seed,
            "samples": args.samples,
            "tool": {
                "path": "scripts/pairwise_matrix.py",
                "sha256": _sha256(Path(__file__)),
            },
            "arms": {
                name: {
                    "path": arms[name]["path"],
                    "variant": arms[name]["variant"],
                    "k": arms[name]["k"],
                    "questions_scored": arms[name]["questions_scored"],
                    "gold_tuples": arms[name]["gold_tuples"],
                    "unique_gold_provisions": arms[name]["unique_gold_provisions"],
                }
                for name in names
            },
            "families": families,
        }
        args.out.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"\nđã ghi {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
