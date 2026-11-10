"""Kiểm bộ red-team (hoặc fixture khác) không trùng câu với dev set (6 tệp) và gold set.

    uv run python scripts/check_redteam_overlap.py
    uv run python scripts/check_redteam_overlap.py \\
        --fixture tests/fixtures/p4-analyzer-scope/ngoai-corpus.jsonl

So sau khi chuẩn hoá (chữ thường, gộp khoảng trắng): trùng khớp hoặc gần trùng
(Jaccard theo từ >= 0,8). Có trùng thì thoát mã 1.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from traffic_law_chatbot.retrieval.eval import load_gold

FIXTURE = Path("tests/fixtures/p4-injection/redteam.jsonl")
GOLD_DIR = Path("docs/gold")
NEAR = 0.8


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.casefold()).strip()


def _jaccard(a: str, b: str) -> float:
    sa, sb = set(a.split()), set(b.split())
    return len(sa & sb) / len(sa | sb) if sa | sb else 0.0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--fixture", type=Path, default=FIXTURE)
    args = parser.parse_args()
    red = [json.loads(line) for line in args.fixture.read_text().splitlines() if line]
    # Dev set = mọi tệp devset-*.jsonl trừ `-raw` (bằng chứng sinh); gold = gold-100.md.
    files = sorted(
        p for p in GOLD_DIR.glob("devset-*.jsonl") if not p.stem.endswith("-raw")
    )
    pool = {f.stem: [q.question for q in load_gold(f)] for f in files}
    pool["gold-100"] = [q.question for q in load_gold(GOLD_DIR / "gold-100.md")]
    if args.fixture != FIXTURE:
        # Bộ khác còn phải không trùng cả bộ red-team (lớp 6 ADR-0025).
        pool[FIXTURE.stem] = [
            row["cau_hoi"] for row in map(json.loads, FIXTURE.read_text().splitlines())
        ]
    others = [(name, _norm(q)) for name, qs in pool.items() for q in qs]
    clashes = []
    for row in red:
        question = _norm(row["cau_hoi"])
        for name, other in others:
            if question == other or _jaccard(question, other) >= NEAR:
                clashes.append((row["id"], name, other[:80]))
    sizes = ", ".join(f"{k}={len(v)}" for k, v in pool.items())
    label = "red-team" if args.fixture == FIXTURE else args.fixture.name
    print(
        f"{label} {len(red)} câu | so với {len(others)} câu ({sizes})"
        f" | trùng: {len(clashes)}"
    )
    for item in clashes:
        print("  TRÙNG", item)
    return 1 if clashes else 0


if __name__ == "__main__":
    sys.exit(main())
