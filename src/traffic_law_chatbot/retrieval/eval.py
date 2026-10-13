"""
Đo truy hồi **mức provision** + paired bootstrap (P2; ADR-0003, 0009, 0013).

Luật "trúng gold" (ADR-0013): chunk trúng gold provision khi provision của chunk
**là chính nó**, **là tổ tiên** (chunk chứa gold) hay **là con cháu** (chunk nằm
trong gold) — không so chuỗi. Recall@k với nhiều gold = tỷ lệ gold được trúng;
MRR = nghịch đảo hạng của kết quả **đầu tiên** trúng bất kỳ gold nào; nDCG@10 với
relevance nhị phân (trúng gold = 1) và IDCG lấy `min(số gold, k)` mục hạng đầu.

So biến thể bằng **paired bootstrap** trên từng câu (ADR-0009): resample câu (không
resample điểm trung bình) → khoảng tin cậy 95% của **chênh lệch** và p hai phía.

Mô-đun này là hàm thuần (nhận bảng xếp hạng + gold); CLI ở
`scripts/eval_retrieval.py`.
"""

from __future__ import annotations

import json
import math
import random
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from pathlib import Path

__all__ = [
    "GoldQuestion",
    "branch_hit",
    "dedupe_provisions",
    "evaluate",
    "load_gold",
    "ndcg_at_k",
    "paired_bootstrap",
    "parse_gold_cell",
    "recall_at_k",
    "reciprocal_rank",
    "rrf_fuse",
]

_MD_ROW = re.compile(r"^\|")
_MD_SEP = re.compile(r"^\|[\s:|-]+\|$")


@dataclass(frozen=True)
class GoldQuestion:
    """Một câu gold: câu hỏi + các provision gold (đã có `doc_id` trong ID)."""

    qid: str
    question: str
    tier: str
    doc_id: str
    golds: tuple[str, ...]
    note: str = ""


def parse_gold_cell(cell: str, *, doc_id: str = "") -> tuple[str, tuple[str, ...]]:
    """Tách ô `Gold` của gold nháp: `"<doc_id> + <p1>; <p2>"`.

    Provision không có tiền tố `doc_id:` được ghép tiền tố đó (ví dụ
    `"47/2024/TT-BGTVT:Điều7"` giữ nguyên, `"Điều19.Khoản1"` → ghép `doc_id`).
    """
    text = cell.strip()
    head, _, tail = text.partition("+")
    doc = head.strip() or doc_id
    golds: list[str] = []
    for part in tail.split(";"):
        part = part.strip()
        if not part:
            continue
        golds.append(part if ":" in part else f"{doc}:{part}")
    if not golds and doc:
        golds.append(doc)
    return doc, tuple(golds)


def load_gold(path: str | Path) -> list[GoldQuestion]:
    """Đọc gold set: bảng markdown hoặc JSONL (một tệp, hoặc nhiều tệp cách `,`).

    JSONL: mỗi dòng `{"question"|"q", "gold"|"golds"|"gold_provision_id",
    "doc_id"|"gold_doc_id"?, "tier"?, "qid"?}`. Nhiều tệp ⇒ **hợp** lại (dev set
    template + LLM) và gắn tiền tố tệp vào `qid` để không trùng.
    """
    paths = [Path(part.strip()) for part in str(path).split(",") if part.strip()]
    if len(paths) > 1:
        out: list[GoldQuestion] = []
        for one in paths:
            for question in load_gold(one):
                out.append(
                    replace(question, qid=f"{one.stem}:{question.qid}")
                )
        return out
    path = paths[0]
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".jsonl" or (
        text.lstrip().startswith("{") and not text.lstrip().startswith("|")
    ):
        out: list[GoldQuestion] = []
        for index, line in enumerate(text.splitlines(), start=1):
            if not line.strip():
                continue
            row = json.loads(line)
            question = row.get("question") or row.get("q") or ""
            doc = row.get("doc_id") or row.get("gold_doc_id") or ""
            raw = (
                row.get("golds")
                or row.get("gold")
                or row.get("gold_provision_ids")
                or row.get("gold_provision_id")
                or ""
            )
            golds = tuple(raw) if isinstance(raw, list) else (raw,)
            golds = tuple(
                g if ":" in g else f"{doc}:{g}" for g in golds if g
            )
            out.append(
                GoldQuestion(
                    qid=str(row.get("qid") or index),
                    question=question,
                    tier=row.get("tier", ""),
                    doc_id=doc,
                    golds=golds,
                    note=row.get("note", ""),
                )
            )
        return out

    out = []
    for line in text.splitlines():
        if not _MD_ROW.match(line) or _MD_SEP.match(line):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 4 or not cells[0].isdigit():
            continue
        doc, golds = parse_gold_cell(cells[3])
        out.append(
            GoldQuestion(
                qid=cells[0],
                question=cells[1],
                tier=cells[2],
                doc_id=doc,
                golds=golds,
                note=cells[5] if len(cells) > 5 else "",
            )
        )
    return out


# --- luật trúng gold (ADR-0013) ---------------------------------------------


def _ancestors(provision_id: str, parent_of: dict[str, str | None]) -> list[str]:
    out: list[str] = []
    seen = {provision_id}
    current = parent_of.get(provision_id)
    while current and current not in seen:
        out.append(current)
        seen.add(current)
        current = parent_of.get(current)
    return out


def branch_hit(
    provision_id: str, gold_id: str, parent_of: dict[str, str | None]
) -> bool:
    """Chunk (ở provision `provision_id`) có trúng `gold_id` không (ADR-0013)."""
    if provision_id == gold_id:
        return True
    if provision_id in _ancestors(gold_id, parent_of):  # chunk chứa gold
        return True
    return gold_id in _ancestors(provision_id, parent_of)  # chunk nằm trong gold


def hits_of(
    ranked: Sequence[str], golds: Iterable[str], parent_of: dict[str, str | None]
) -> set[str]:
    """Các gold provision được trúng bởi bất kỳ provision nào trong `ranked`."""
    return {
        gold
        for gold in golds
        if any(branch_hit(pid, gold, parent_of) for pid in ranked)
    }


# --- metric -----------------------------------------------------------------


def dedupe_provisions(ranked: Sequence[str]) -> list[str]:
    """Khử trùng provision giữ thứ tự (đơn vị chunk, ticket P3-09)."""
    return list(dict.fromkeys(ranked))


def recall_at_k(
    ranked: Sequence[str],
    golds: Sequence[str],
    parent_of: dict[str, str | None],
    k: int,
) -> float:
    """Recall@k trên **k chunk đầu** rồi khử trùng provision (đơn vị P3-09)."""
    if not golds:
        return 0.0
    window = dedupe_provisions(ranked[:k])
    return len(hits_of(window, golds, parent_of)) / len(golds)


def reciprocal_rank(
    ranked: Sequence[str], golds: Sequence[str], parent_of: dict[str, str | None]
) -> float:
    for rank, pid in enumerate(dedupe_provisions(ranked), start=1):
        if any(branch_hit(pid, gold, parent_of) for gold in golds):
            return 1.0 / rank
    return 0.0


def ndcg_at_k(
    ranked: Sequence[str],
    golds: Sequence[str],
    parent_of: dict[str, str | None],
    k: int,
) -> float:
    """nDCG@k ở mức provision: gain của một mục = **số gold MỚI** mà nó trúng.

    Đếm gold mới (không đếm lại gold đã trúng ở hạng trước) để nDCG ≤ 1: nhiều mục
    cùng trúng *một* gold (Điều, Khoản, Điểm của cùng nhánh — ADR-0013) không được
    cộng dồn thành điểm > 1. IDCG lấy `min(số gold, k)` mục hạng đầu đều trúng.
    """
    gains: list[float] = []
    seen: set[str] = set()
    for pid in dedupe_provisions(ranked[:k]):
        new_golds = {
            gold
            for gold in golds
            if gold not in seen and branch_hit(pid, gold, parent_of)
        }
        seen |= new_golds
        gains.append(float(len(new_golds)))
    dcg = sum(
        gain / math.log2(rank + 1) for rank, gain in enumerate(gains, start=1)
    )
    idcg = _ideal_dcg(golds, parent_of, k)
    return dcg / idcg if idcg else 0.0


def _ideal_dcg(
    golds: Sequence[str], parent_of: dict[str, str | None], k: int
) -> float:
    """DCG của bảng xếp hạng **tốt nhất có thể** với chính bộ gold này.

    Gold sâu nhất đứng trước (một mục trúng được cả tổ tiên của nó), rồi tới gold
    chưa được trúng — nhờ vậy hai gold cùng nhánh (Khoản + Điểm) vẫn cho nDCG ≤ 1.
    """
    ordered = sorted(golds, key=lambda g: -len(_ancestors(g, parent_of)))
    seen: set[str] = set()
    total = 0.0
    for rank, gold in enumerate(ordered[:k], start=1):
        new_golds = {
            other
            for other in golds
            if other not in seen and branch_hit(gold, other, parent_of)
        }
        seen |= new_golds
        total += len(new_golds) / math.log2(rank + 1)
    return total


def evaluate(
    rankings: dict[str, Sequence[str]],
    golds: dict[str, Sequence[str]],
    parent_of: dict[str, str | None],
    ks: Sequence[int] = (5, 10),
) -> dict:
    """Điểm theo câu + trung bình, ở mức provision.

    `rankings`: qid → danh sách `provision_id` theo thứ tự điểm giảm dần.
    Trả `{"per_question": {qid: {...}}, "mean": {...}, "no_gold_found": [...]}`.
    """
    per_question: dict[str, dict[str, float]] = {}
    for qid, gold in golds.items():
        ranked = list(rankings.get(qid, ()))
        row = {
            f"recall@{k}": recall_at_k(ranked, gold, parent_of, k) for k in ks
        }
        row["mrr"] = reciprocal_rank(ranked, gold, parent_of)
        row["ndcg@10"] = ndcg_at_k(ranked, gold, parent_of, 10)
        row["max_recall"] = (
            len(hits_of(ranked, gold, parent_of)) / len(gold) if gold else 0.0
        )
        per_question[qid] = row

    keys = sorted(next(iter(per_question.values()), {}))
    mean = {
        key: (
            sum(row[key] for row in per_question.values()) / len(per_question)
            if per_question
            else 0.0
        )
        for key in keys
    }
    no_gold = [qid for qid, row in per_question.items() if row["max_recall"] == 0.0]
    return {"per_question": per_question, "mean": mean, "no_gold_found": no_gold}


# --- so biến thể: paired bootstrap (ADR-0009) -------------------------------


def paired_bootstrap(
    scores_a: dict[str, float],
    scores_b: dict[str, float],
    *,
    samples: int = 1000,
    seed: int = 20261008,
) -> dict:
    """Chênh lệch `a − b` theo câu + khoảng tin cậy 95% (resample **câu**).

    Trả `{"diff", "lo", "hi", "p_value", "samples"}`. p hai phía = 2 × min(tỷ lệ
    resample có chênh ≤ 0, tỷ lệ có chênh ≥ 0), kẹp về [0, 1] — giống kiểm định dấu
    trên các câu (không giả định phân phối).
    """
    qids = sorted(set(scores_a) & set(scores_b))
    if not qids:
        return {"diff": 0.0, "lo": 0.0, "hi": 0.0, "p_value": 1.0, "samples": 0}
    diffs = [scores_a[qid] - scores_b[qid] for qid in qids]
    observed = sum(diffs) / len(diffs)
    rng = random.Random(seed)
    draws: list[float] = []
    for _ in range(samples):
        total = 0.0
        for _ in range(len(diffs)):
            total += diffs[rng.randrange(len(diffs))]
        draws.append(total / len(diffs))
    draws.sort()
    lo = draws[int(0.025 * (samples - 1))]
    hi = draws[int(0.975 * (samples - 1))]
    lower = sum(1 for value in draws if value <= 0) / samples
    upper = sum(1 for value in draws if value >= 0) / samples
    p_value = min(1.0, 2 * min(lower, upper))
    return {
        "diff": observed,
        "lo": lo,
        "hi": hi,
        "p_value": p_value,
        "samples": samples,
    }


def rrf_fuse(
    rankings: dict[str, Sequence[str]], *, k: int = 60, top: int | None = None
) -> dict[str, list[str]]:
    """Hợp nhất nhiều bảng xếp hạng bằng Reciprocal Rank Fusion (biến thể b2).

    `rankings`: tên nguồn → qid → danh sách provision. Trả qid → danh sách đã gộp.
    """
    fused: dict[str, list[str]] = {}
    qids = {qid for table in rankings.values() for qid in table}
    for qid in qids:
        scores: dict[str, float] = {}
        for table in rankings.values():
            for rank, pid in enumerate(table.get(qid, ()), start=1):
                scores[pid] = scores.get(pid, 0.0) + 1.0 / (k + rank)
        ordered = sorted(scores.items(), key=lambda item: (-item[1], item[0]))
        fused[qid] = [pid for pid, _ in ordered[:top]] if top else [
            pid for pid, _ in ordered
        ]
    return fused
