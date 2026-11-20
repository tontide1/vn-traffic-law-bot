"""
Đo truy hồi **mức provision** + paired bootstrap (P2; ADR-0003, 0009, 0013).

Luật "trúng gold" (ADR-0013): chunk trúng gold provision khi provision của chunk
**là chính nó**, **là tổ tiên** (chunk chứa gold) hay **là con cháu** (chunk nằm
trong gold) — không so chuỗi. Recall@k với nhiều gold = tỷ lệ gold được trúng;
MRR = nghịch đảo hạng của kết quả **đầu tiên** trúng bất kỳ gold nào; nDCG@10 với
relevance nhị phân (trúng gold = 1) và IDCG lấy `min(số gold, k)` mục hạng đầu.

So biến thể bằng **paired bootstrap** trên từng câu (ADR-0009): resample câu (không
resample điểm trung bình) → khoảng tin cậy 95% của **chênh lệch** và p hai phía.

`evaluate` còn cắt được điểm theo **nhóm câu** (`groups`): hàm chỉ nhận nhãn nhóm,
không biết cách chia — cách chia (luật gold + `relations.jsonl`, ticket P7-03) nằm ở
CLI, nhờ vậy cùng một cách chia dùng được cho mọi arm.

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
    "RankedItem",
    "branch_hit",
    "dedupe_provisions",
    "evaluate",
    "group_by_parent",
    "hit_at_k",
    "hits_of",
    "load_gold",
    "ndcg_at_k",
    "paired_bootstrap",
    "parse_gold_cell",
    "percentile",
    "recall_at_k",
    "reciprocal_rank",
    "rrf_fuse",
]

_MD_ROW = re.compile(r"^\|")
_MD_SEP = re.compile(r"^\|[\s:|-]+\|$")

# Một mục hạng = một chunk: các `(provision_id, độ phủ)` mà span của chunk phủ.
# Không mang `chunk_id`: ADR-0029 viết "khử trùng theo `chunk_id`", nhưng A0 có
# provision bị cắt nhiều chunk nên khử theo chunk_id phá bất biến "A0 tái lập được"
# (test parity `test_cli_parity_union_b2_b2s1_tren_devset`: MRR 0,1961 → 0,19599).
# Khử theo **vệt phủ** cho A0 đúng số cũ; với cửa sổ, hai mục cùng vệt phủ là hai
# cửa sổ gần trùng nội dung.
RankedItem = tuple[tuple[str, float], ...]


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
    """Tách ô `Gold` của gold set: `"<doc_id> + <p1>; <p2>"`.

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
    ranked: Sequence["RankedItem"],
    golds: Iterable[str],
    parent_of: dict[str, str | None],
    *,
    min_coverage: float = 1.0,
) -> set[str]:
    """Các gold provision được trúng bởi bất kỳ mục hạng nào trong `ranked`."""
    return {
        gold
        for gold in golds
        if any(_item_hits(item, gold, parent_of, min_coverage) for item in ranked)
    }


def _span_in_branch(
    item: "RankedItem", gold_id: str, parent_of: dict[str, str | None]
) -> bool:
    """Span của chunk nằm **trọn** trong nhánh `gold_id` (mọi provision phủ đều là gold
    hoặc hậu duệ) — luật con cháu ADR-0013. Rỗng ⇒ không kết luận."""
    return bool(item) and all(
        pid == gold_id or gold_id in _ancestors(pid, parent_of) for pid, _ in item
    )


def _item_hits(
    item: "RankedItem",
    gold_id: str,
    parent_of: dict[str, str | None],
    min_coverage: float,
) -> bool:
    """Một mục hạng có trúng `gold_id` không: (a) phủ ≥ X cùng nhánh, hoặc (b) span
    nằm trọn trong nhánh gold (ADR-0029). A0/A1 (một provision, phủ 1,0) cho kết quả
    **y hệt** `branch_hit`."""
    # Sai số 1 ulp khi ticket 02 chia độ phủ bằng float: "phủ đủ" không được trượt
    # ngưỡng 1,0 vì 0,9999999999999999.
    covered = any(
        coverage >= min_coverage - 1e-9 and branch_hit(pid, gold_id, parent_of)
        for pid, coverage in item
    )
    return covered or _span_in_branch(item, gold_id, parent_of)


def dedupe_provisions(ranked: Sequence["RankedItem"]) -> list["RankedItem"]:
    """Khử trùng mục hạng theo **vệt phủ**, giữ thứ tự.

    A0/A1: mỗi mục một tuple ⇒ khử theo provision y như trước (P3-09), nên số đã công bố
    không đổi. Mục rỗng (chunk không phủ provision nào) **vẫn chiếm** suất hạng vì
    `recall_at_k` cắt `ranked[:k]` theo chunk; harness phải lọc chúng lúc dựng rankings
    nếu ticket 02 sinh ra chunk như vậy.
    """
    out: list[RankedItem] = []
    seen: set[RankedItem] = set()
    for item in ranked:
        key = tuple(item)
        if key in seen:
            continue
        seen.add(key)
        out.append(key)
    return out


def group_by_parent(
    items: Sequence["RankedItem"],
    parents: Sequence[str | None],
) -> list["RankedItem"]:
    """Gộp các mục hạng của **cùng một** parent (Khoản) thành một mục, giữ thứ tự.

    A8 xếp hạng theo đơn vị cha (ADR-0033 addendum B2/B3): parent lấy hạng của chunk
    con tốt nhất, các con còn lại của cùng parent chỉ **cộng dồn độ phủ** để mục hạng
    đại diện cho cả parent. Span của các con trong một parent rời nhau nên cộng độ phủ
    (kẹp 1,0) là hợp chính xác, không phải xấp xỉ. Gold vẫn ở mức provision.

    `parents[i]` là parent của `items[i]`; `None` (chunk không mang `parent_id`, ví dụ
    arm không phải A8) ⇒ mỗi chunk là một đơn vị riêng, không gộp bừa.
    """
    order: list[str] = []
    merged: dict[str, dict[str, float]] = {}
    for index, (item, parent) in enumerate(zip(items, parents)):
        key = parent if parent is not None else f"#chunk{index}"
        if key not in merged:
            order.append(key)
            merged[key] = {}
        bucket = merged[key]
        for provision_id, coverage in item:
            bucket[provision_id] = min(1.0, bucket.get(provision_id, 0.0) + coverage)
    return [tuple(merged[key].items()) for key in order]


def recall_at_k(
    ranked: Sequence["RankedItem"],
    golds: Sequence[str],
    parent_of: dict[str, str | None],
    k: int,
    *,
    min_coverage: float = 1.0,
) -> float:
    """Recall@k trên **k mục hạng đầu** rồi hợp provision được phủ (đơn vị P3-09).

    Với A8, mỗi mục hạng là một parent nên `k` đếm **parent**, không đếm chunk.
    """
    if not golds:
        return 0.0
    window = dedupe_provisions(ranked[:k])
    hits = hits_of(window, golds, parent_of, min_coverage=min_coverage)
    return len(hits) / len(golds)


def hit_at_k(
    ranked: Sequence["RankedItem"],
    golds: Sequence[str],
    parent_of: dict[str, str | None],
    k: int,
    *,
    min_coverage: float = 1.0,
) -> float:
    """Hit@k: 1,0 nếu **ít nhất một** gold được trúng trong `k` mục hạng đầu.

    Khác `recall_at_k` (coverage **toàn bộ** gold, ADR-0013): câu 2 gold chỉ trúng 1
    gold cho `recall@10 = 0,5` nhưng `hit@10 = 1,0`. Cùng luật trúng (`hits_of`,
    `min_coverage`) nên hit@1 trùng recall@1 về tập trúng, và với A8 `k` đếm parent.
    """
    if not golds:
        return 0.0
    window = dedupe_provisions(ranked[:k])
    hits = hits_of(window, golds, parent_of, min_coverage=min_coverage)
    return 1.0 if hits else 0.0


def reciprocal_rank(
    ranked: Sequence["RankedItem"],
    golds: Sequence[str],
    parent_of: dict[str, str | None],
    *,
    min_coverage: float = 1.0,
) -> float:
    for rank, item in enumerate(dedupe_provisions(ranked), start=1):
        if any(_item_hits(item, gold, parent_of, min_coverage) for gold in golds):
            return 1.0 / rank
    return 0.0


def ndcg_at_k(
    ranked: Sequence["RankedItem"],
    golds: Sequence[str],
    parent_of: dict[str, str | None],
    k: int,
    *,
    min_coverage: float = 1.0,
) -> float:
    """nDCG@k ở mức provision: gain của một mục = **số gold MỚI** mà nó trúng.

    Đếm gold mới (không đếm lại gold đã trúng ở hạng trước) để nDCG ≤ 1: nhiều mục
    cùng trúng *một* gold (Điều, Khoản, Điểm của cùng nhánh — ADR-0013) không được
    cộng dồn thành điểm > 1. IDCG lấy `min(số gold, k)` mục hạng đầu đều trúng.
    """
    gains: list[float] = []
    seen: set[str] = set()
    for item in dedupe_provisions(ranked[:k]):
        new_golds = {
            gold
            for gold in golds
            if gold not in seen and _item_hits(item, gold, parent_of, min_coverage)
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


# Mức phủ báo cáo: `1,0` là metric chính (ADR-0029), `0,5` là metric phụ.
COVERAGES: tuple[float, ...] = (1.0, 0.5)


def percentile(values: list[float], q: float) -> float:
    """Phân vị **nội suy tuyến tính** (cùng công thức `artifacts/p6-*/phan-tich.py`).

    Một định nghĩa cho mọi chỗ cần phân vị liên tục: harness đo (`eval_retrieval._pct`)
    và ngưỡng cắt Q90 của arm semantic A7 (`build_window_artifacts`), để ngưỡng đăng
    ký trước ở ADR-0033 addendum B9 không lệch theo bản sao công thức.
    """
    ordered = sorted(values)
    pos = q * (len(ordered) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(ordered) - 1)
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (pos - lo)


def _mean(rows: dict[str, dict[str, float]]) -> dict[str, float]:
    """Trung bình theo câu; dùng chung cho cả lượt lẫn từng nhóm nên `all` của lượt
    có nhóm trùng từng chữ số với lượt không nhóm."""
    keys = sorted(next(iter(rows.values()), {}))
    return {
        key: (sum(row[key] for row in rows.values()) / len(rows) if rows else 0.0)
        for key in keys
    }


def evaluate(
    rankings: dict[str, Sequence["RankedItem"]],
    golds: dict[str, Sequence[str]],
    parent_of: dict[str, str | None],
    ks: Sequence[int] = (5, 10),
    *,
    coverages: Sequence[float] = COVERAGES,
    groups: dict[str, str] | None = None,
) -> dict:
    """Điểm theo câu + trung bình, ở mức provision.

    `rankings`: qid → danh sách **mục hạng** (một chunk mang độ phủ, ADR-0029) theo
    thứ tự điểm giảm dần; A0/A1 mỗi mục một tuple `(provision_id, 1.0)`.
    `coverages`: các mức X cần báo; mức 1,0 giữ tên cũ (`recall@5`, `hit@5`, `mrr`, …)
    — bất biến A0 — mức khác mang hậu tố (`recall@5@0.5`).
    `groups`: qid → nhãn nhóm; có nhãn thì trả thêm khoá `groups` (nhãn → `n`, `mean`,
    `per_question`) và nhóm `all` = toàn bộ câu tính điểm.
    Trả `{"per_question": {qid: {...}}, "mean": {...}, "no_gold_found": [...]}`.
    """
    per_question: dict[str, dict[str, float]] = {}
    for qid, gold in golds.items():
        ranked = list(rankings.get(qid, ()))
        row: dict[str, float] = {}
        for coverage in coverages:
            suffix = "" if coverage >= 1.0 else f"@{coverage:g}"
            row.update(
                {
                    f"recall@{k}{suffix}": recall_at_k(
                        ranked, gold, parent_of, k, min_coverage=coverage
                    )
                    for k in ks
                }
            )
            row.update(
                {
                    f"hit@{k}{suffix}": hit_at_k(
                        ranked, gold, parent_of, k, min_coverage=coverage
                    )
                    for k in ks
                }
            )
            row[f"mrr{suffix}"] = reciprocal_rank(
                ranked, gold, parent_of, min_coverage=coverage
            )
            row[f"ndcg@10{suffix}"] = ndcg_at_k(
                ranked, gold, parent_of, 10, min_coverage=coverage
            )
            row[f"max_recall{suffix}"] = (
                len(hits_of(ranked, gold, parent_of, min_coverage=coverage))
                / len(gold)
                if gold
                else 0.0
            )
        per_question[qid] = row

    mean = _mean(per_question)
    # `no_gold_found` chỉ có nghĩa ở mức X = 1,0; `coverages` không chứa 1,0 thì không
    # kết luận thay vì gán nhãn sai cho mọi câu.
    primary = any(coverage >= 1.0 for coverage in coverages)
    no_gold = [
        qid
        for qid, row in per_question.items()
        if primary and row.get("max_recall", 0.0) == 0.0
    ]
    result = {"per_question": per_question, "mean": mean, "no_gold_found": no_gold}
    if groups:
        by_group: dict[str, dict[str, dict[str, float]]] = {}
        for qid, row in per_question.items():
            by_group.setdefault(groups.get(qid, "plain"), {})[qid] = row
        # `all` lấy **toàn bộ** câu tính điểm chứ không hợp các nhóm in ra: nhờ vậy
        # dòng `all` khớp từng chữ số với lượt không chia nhóm (bất biến P7-03).
        by_group["all"] = per_question
        result["groups"] = {
            name: {"n": len(rows), "mean": _mean(rows), "per_question": rows}
            for name, rows in by_group.items()
        }
    return result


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
