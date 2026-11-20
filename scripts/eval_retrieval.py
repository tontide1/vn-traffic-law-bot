"""Đo baseline truy hồi mức provision trên Bản corpus chốt (P2 harness).

    # b0 (BM25) trên gold — CHỈ để smoke-test harness
    uv run python scripts/eval_retrieval.py --gold docs/gold/gold-100.md \\
        --variant b0 --k 5,10 --limit 20

    # so ba biến thể + paired bootstrap (b1/b2 cần Qdrant + GPU)
    uv run python scripts/eval_retrieval.py --gold <gold> \
        --variant b0,b1,b2 --baseline b0

Biến thể: **b0** = BM25 (`ChunkIndex`, ticket 18), **b1** = dense (`embed_index`,
ticket 19), **b2** = hybrid RRF hợp nhất b0+b1, **s1** = chỉ tra theo địa chỉ (mức
chunk), **b2s1** = hybrid + S1. Rerank (RQ2): **b2r1**/**b2r2** = rerank ứng viên
nội dung của b2, **r1**/**r2** = như b2r1/b2r2 rồi áp S1 (chunk S1 không bị chấm
lại) — R1 = AITeamVN gốc, R2 = checkpoint-4500 UIT-DSC (chưa có trọng số trên máy
này nên r2/b2r2 nổ rõ ràng). **Mọi biến thể chạy qua bộ truy hồi dùng chung**
(`retrieval.retriever`, ticket P3-09/12/13); không còn đường ghép thứ hai. Số đo ở
**mức provision** theo ADR-0013 (cùng nhánh trong cây provision tính là trúng), so
biến thể bằng **paired bootstrap** theo ADR-0009.

Gold có `*draft*` trong tên **không** phải số báo cáo: harness tự ghi rõ "số thăm dò
trên nháp". Gold chính thức (`docs/gold/gold-100.md`, duyệt 14/10/2026) không có cờ
này. Mọi kết quả in kèm **mã Bản corpus** (ADR-0009).

Gold **không thể trúng** (không chunk nào cùng nhánh trong index: bãi bỏ/annex/
`index = false`) bị loại khỏi mẫu số Recall/MRR/nDCG (ADR-0013, addendum
12/10/2026); danh sách in ra và ghi ở `excluded_unretrievable` trong `--out`.

Cờ `--group` in thêm metric **theo nhóm câu** ở cuối output (ticket P7-03): câu
thuộc `ref` khi **một** gold provision của nó có quan hệ `tham_chieu` đi ra trong
`relations.jsonl` (cả hai đầu khác rỗng), còn lại `plain`; nhóm chia theo **gold**,
không theo chữ câu hỏi và không đọc chunk ⇒ cùng luật cho mọi arm. Không có cờ thì
output (và tệp `--out`) y hệt trước — số đã công bố không đổi.

Cờ `--drop-gold <qid> <provision_id>` (lặp được, mỗi lần hai tham số) bỏ thêm gold
đăng ký trước **sau** luật trên để ép mẫu số chung giữa các arm — **chỉ** cho bảng
RQ4 (ADR-0013 addendum 04/11/2026), cấm dùng cho RQ1/RQ2/RQ3.

Cờ `--depth N` (mặc định `max(k)`) tách **độ sâu truy hồi** khỏi **ngân sách đo**:
A8 truy hồi 40 chunk rồi mới khử trùng parent và cắt metric ở 10 parent (ADR-0033
addendum B2). Cờ `--rank-by parent` đổi **đơn vị xếp hạng** sang parent (Khoản): parent
lấy hạng của chunk con tốt nhất, các con còn lại chỉ cộng dồn độ phủ; k đếm parent.
Không có cờ nào thì output y hệt trước (k = `max(k)`, đơn vị chunk).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter, defaultdict
from dataclasses import replace
from pathlib import Path

from traffic_law_chatbot.corpus import build
from traffic_law_chatbot.retrieval import eval as E
from traffic_law_chatbot.retrieval.chunk_file import CHUNKS_FILENAME, read_chunks
from traffic_law_chatbot.retrieval.embed_index import COLLECTION
from traffic_law_chatbot.retrieval.retriever import Query, Retriever, VARIANTS

__all__ = [
    "corpus_meta",
    "crossref_groups",
    "drop_golds",
    "rerank_base",
    "via_retriever",
]

# Ngưỡng phủ của guard mẫu số cho arm cửa sổ (ADR-0029 addendum 03/11/2026):
# provision chỉ được coi là "có trong index" khi chunk phủ ≥ X = 0,5.
INDEXED_COVERAGE = 0.5

# Cỡ nhóm dưới ngưỡng này thì chênh lệch giữa hai arm không diễn giải được (ADR-0019:
# ~800 câu mới thấy +3 điểm); vượt ngưỡng thì im, chưa đủ thì phải cảnh báo.
POWER_MIN_N = 100


def rerank_base(variant: str) -> tuple[str, str]:
    """(biến thể nền, khoá model) cho biến thể rerank. Thuần (để test).

    Bảng ánh xạ giữ nguyên từ trước ticket P3-13: `r1`/`r2` nền `b2s1`. Chạy thật
    không dùng hàm này nữa — `r1`/`r2` là biến thể của bộ truy hồi
    (`bm25,dense,rrf,rerank,s1`), trong đó rerank chỉ chấm ứng viên nội dung của
    hybrid rồi S1 ghim lên đầu, tức đúng "rerank trên danh sách b2s1".
    """
    if variant in ("b2r1", "b2r2"):
        return "b2", variant[-2:]
    if variant in ("r1", "r2"):
        return "b2s1", variant[-2:]
    raise SystemExit(f"biến thể lạ: {variant!r} (rerank: r1/r2/b2r1/b2r2)")


def _parts_by_qid(gold: str | Path | None) -> dict[str, list[str]]:
    """Danh sách câu thành phần theo qid (ticket P3-17).

    Đọc khoá `parts` trực tiếp từ tệp gold jsonl của `--gold` (do ticket 05 sinh;
    `GoldQuestion` không mang `parts` nên không đi qua `load_gold`). Nhiều tệp
    cách `,` ⇒ qid gắn tiền tố stem như `load_gold`. Thiếu tệp/khoá ⇒ rỗng (dòng
    đó chạy như một phần). Không phụ thuộc tệp của ticket 05.
    """
    if gold is None:
        return {}
    out: dict[str, list[str]] = {}
    paths = [Path(part.strip()) for part in str(gold).split(",") if part.strip()]
    for path in paths:
        try:
            text = path.read_text(encoding="utf-8")
        except OSError:
            continue
        if path.suffix != ".jsonl" and (
            not text.lstrip().startswith("{") or text.lstrip().startswith("|")
        ):
            continue
        for index, line in enumerate(text.splitlines(), start=1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if not isinstance(row, dict):
                continue
            parts = row.get("parts") or []
            if not isinstance(parts, list) or not any(
                isinstance(p, str) and p.strip() for p in parts
            ):
                continue
            qid = str(row.get("qid") or index)
            if len(paths) > 1:
                qid = f"{path.stem}:{qid}"
            out[qid] = [p for p in parts if isinstance(p, str) and p.strip()]
    return out


def _query_of(q: E.GoldQuestion, parts_of: dict[str, list[str]]) -> Query:
    """Câu hỏi con làm `Query` nhiều phần; không có danh sách ⇒ một phần."""
    parts = [p for p in parts_of.get(q.qid, ()) if p and p.strip()]
    if not parts:
        return Query.from_text(q.question)
    return Query(parts=tuple(parts), raw=q.question)


def _chunk_span(chunk_id: str) -> tuple[int, int]:
    """Offset `(start, end)` trong `chunk_id` tất định `<doc_id>:w<start>-<end>`."""
    _doc_id, separator, raw = chunk_id.rpartition(":w")
    if not separator:
        raise ValueError(f"chunk_id không đúng dạng w<start>-<end>: {chunk_id}")
    start, _, end = raw.partition("-")
    return int(start), int(end)


def _coverage(chunk_start: int, chunk_end: int, start: int, end: int) -> float:
    """Tỷ lệ span provision `[start, end)` nằm trong span chunk."""
    return (min(chunk_end, end) - max(chunk_start, start)) / (end - start)


def _span_map(artifacts: Path) -> dict[str, list[list]]:
    """Bản đồ `chunk_id → provision_spans` của artifact cửa sổ.

    Arm A0/A1 không có trường `provision_spans` nên không vào bản đồ; `chunks.jsonl`
    đã áp trạng thái và `chunk_id` là nguồn duy nhất của span chunk (ADR-0029).
    """
    chunks, _ = read_chunks(artifacts / CHUNKS_FILENAME)
    return {
        chunk["chunk_id"]: chunk["provision_spans"]
        for chunk in chunks
        if chunk.get("provision_spans")
    }


def _ranked_item(chunk, spans_by_chunk: dict[str, list[list]]) -> E.RankedItem:
    """Mục hạng mang độ phủ của chunk cửa sổ; chunk A0/A1 giữ `(id, 1.0)`."""
    spans = spans_by_chunk.get(chunk.chunk_id)
    if not spans:
        return ((chunk.provision_id, 1.0),)
    start, end = _chunk_span(chunk.chunk_id)
    covers: list[tuple[str, float]] = []
    for pid, extent_start, extent_end in spans:
        coverage = _coverage(start, end, extent_start, extent_end)
        if coverage > 0:
            covers.append((pid, coverage))
    return tuple(covers)


def _parent_map(artifacts: Path) -> dict[str, str]:
    """`chunk_id → parent_id` của artifact xếp hạng theo cha (A8); arm khác trả rỗng."""
    chunks, _ = read_chunks(artifacts / CHUNKS_FILENAME)
    return {
        chunk["chunk_id"]: chunk["parent_id"]
        for chunk in chunks
        if chunk.get("parent_id")
    }


def _parent_summary(rankings: dict[str, list[E.RankedItem]]) -> dict:
    """Phân bố **số parent thực có** sau khử trùng ở từng câu (ADR-0033 addendum B2)."""
    counts = [len(items) for items in rankings.values()]
    return {
        "questions": len(counts),
        "min": min(counts, default=0),
        "p50": round(_pct(counts, 0.5), 1) if counts else 0.0,
        "p90": round(_pct(counts, 0.9), 1) if counts else 0.0,
        "max": max(counts, default=0),
        "with_10": sum(1 for count in counts if count >= 10),
        "histogram": dict(sorted(Counter(counts).items())),
    }


def _pct(values: list[float], q: float) -> float:
    """Phân vị (nội suy tuyến tính) — một định nghĩa ở `retrieval.eval.percentile`."""
    return E.percentile(values, q)


def _jev_summary(config, evidences) -> dict | None:
    """Tổng hợp bước `rerank` của một biến thể RJ, cho khoá `jev` trong tệp `--out`.

    `None` khi biến thể không chạy Jev (R1/R2/không rerank) ⇒ tệp `--out` **không** có
    khoá `jev` và mọi tệp cũ vẫn y hệt. `cost_usd`/`retries`/`degraded` cộng dồn theo
    câu; `model`/`provider` là giá trị API trả về đầu tiên khác None; `ms_p50`/`ms_p95`
    là **bước rerank** (không phải cả lượt) — cổng p95 ≤ 2 s của ADR-0026 đọc từ đây.
    `degraded_reasons` = {qid: lý do} của đúng những câu hạ cấp ở bước rerank: cổng
    "< 1 %" của ADR-0026 chỉ hành động được nếu biết lý do (timeout / hết quota /
    schema), mà vết chỉ giữ **một** ô lý do cho cả lượt nên phải chép ra đây mới
    đọc lại được.
    """
    key = config.rerank
    parts = key.split(":")
    if len(parts) != 3 or parts[0] != "rj":
        return None
    steps = [e.trace["steps"].get("rerank", {}) for e in evidences.values()]
    reasons = {
        qid: e.trace.get("degraded_reason")
        for qid, e in evidences.items()
        if e.trace["steps"].get("rerank", {}).get("degraded")
        and e.trace.get("degraded_reason")
    }
    costs = [s["cost_usd"] for s in steps if s.get("cost_usd") is not None]
    ms = [s["ms"] for s in steps if isinstance(s.get("ms"), (int, float))]
    return {
        "mode": parts[1],
        "noul_sha": parts[2],
        "cost_usd": round(sum(costs), 8) if costs else None,
        "retries": sum(s.get("retries") or 0 for s in steps),
        "degraded": sum(1 for s in steps if s.get("degraded")),
        "questions": len(steps),
        "model": next((s["model"] for s in steps if s.get("model")), None),
        "provider": next((s["provider"] for s in steps if s.get("provider")), None),
        "ms_p50": round(_pct(ms, 0.5), 1) if ms else None,
        "ms_p95": round(_pct(ms, 0.95), 1) if ms else None,
        "degraded_reasons": reasons,
    }


def _print_step_gates(config, evidences) -> None:
    """In cổng đo của từng bước nội dung: số câu hạ cấp, ứng viên thực nhận, số thử lại.

    Cổng của lưới RQ4/RQ2: hạ cấp phải đếm **theo bước** (`steps[<bước>].degraded`) —
    dùng cờ chung `evidence.degraded` thì hạ cấp rerank bị báo thành "dense hỏng" và
    tiêu chí "tỷ lệ hạ cấp < 1 %" của ADR-0026 không đo được. Dòng `dense:` giữ **nguyên
    format** từ `5c95afb` (`artifacts/p6-pool/run.log`, `artifacts/p6-curve/run.log` mô
    tả đúng dòng này). Tách khỏi `via_retriever` để test được bằng Bằng chứng giả.
    """
    for step_name in ("dense", "rerank"):
        if step_name not in config.steps:
            continue
        steps = [e.trace["steps"].get(step_name, {}) for e in evidences.values()]
        degraded = sum(1 for info in steps if info.get("degraded"))
        candidates = Counter(info.get("candidates", 0) for info in steps)
        print(
            f"  {step_name}: hạ cấp {degraded}/{len(evidences)} câu, "
            f"ứng viên {dict(candidates)}"
        )
        retries = sum(info.get("retries", 0) for info in steps)
        if retries:
            print(f"  {step_name}: thử lại 429/529 {retries} lần")


def via_retriever(
    questions: list[E.GoldQuestion],
    artifacts: Path,
    variant: str,
    *,
    budget: int,
    rerank_pool: int | None = None,
    r2_weights: str = "",
    dense_url: str = "",
    dense_collection: str = "",
    gold: str | Path | None = None,
    s2_seeds: int = 0,
    cap_s2: int = 0,
    pool: int = 0,
    jev_out: dict | None = None,
    top10_out: dict | None = None,
    rank_by: str = "chunk",
    parent_out: dict | None = None,
) -> tuple[dict[str, list[str]], str, dict[str, float]]:
    """Mọi biến thể qua **bộ truy hồi dùng chung** (P3-09, P3-12, P3-13, P3-18).

    Đơn vị đo thống nhất: **k chunk đầu của Bằng chứng**, đổi sang provision rồi
    khử trùng, với k ≤ N = `budget` (ADR-0003, ADR-0013). Chunk của arm cửa sổ mang
    **độ phủ** dựng từ `provision_spans` trong `chunks.jsonl`; chunk A0/A1 giữ
    `(provision_id, 1.0)` nên số cũ không đổi (ADR-0029). `rerank_pool` ghi đè
    pool rerank của cấu hình (tách khỏi N/k); `r2_weights` ghi đè trọng số R2;
    `dense_url`/`dense_collection` truyền cờ `--url`/`--collection` xuống bước
    `dense` (ticket P3-13: trước đây bị bỏ qua im lặng). `gold` là đường dẫn tệp
    gold của lần đo: dòng có khoá `parts` chạy nhiều phần (ticket P3-17), dòng
    không có chạy như một phần. `s2_seeds` (m) và `cap_s2` (e) ghi đè lưới tune S2
    của ticket P3-18 (`0` = theo cấu hình). `pool` ghi đè pool hybrid mỗi nguồn
    (lưới RQ2, ticket P6-06; `0` = theo cấu hình). Trả thêm **độ trễ từng câu**
    (tổng `ms` các bước trong vết) để hàng ablation ghi được p50/p95.

    `jev_out`/`top10_out` là out-param **additive** cho tệp `--out` của lưới RQ2
    (ticket P6-07): chỉ điền khi biến thể chạy Jev, nên lượt không RJ vẫn y hệt cũ.
    `rank_by='parent'` đổi **đơn vị xếp hạng** sang parent (A8, ADR-0033 addendum B2):
    `budget` lúc này là **độ sâu chunk** (`--depth`), sau đó mới khử trùng parent; k của
    metric đếm parent. `parent_out` là out-param additive (phân bố parent thực có).
    """
    retriever = Retriever.build(
        artifacts, dense_url=dense_url, dense_collection=dense_collection
    )
    config = replace(VARIANTS[variant], budget=budget)
    if rerank_pool is not None:
        config = replace(config, rerank_pool=rerank_pool)
    if r2_weights:
        config = replace(config, r2_weights=r2_weights)
    if s2_seeds > 0:
        config = replace(config, s2_seeds=s2_seeds)
    if cap_s2 > 0:
        config = replace(config, cap_s2=cap_s2)
    if pool > 0:
        config = replace(config, pool=pool)
    parts_of = _parts_by_qid(gold)
    evidences = {
        q.qid: retriever.search(_query_of(q, parts_of), config) for q in questions
    }
    if "s1" in config.steps:
        counts = Counter(
            evidence.trace["steps"]["s1"]["resolution"]
            for evidence in evidences.values()
        )
        print(f"  S1 phân giải: {dict(counts)}")
    _print_step_gates(config, evidences)
    jev = _jev_summary(config, evidences)
    if jev is not None:
        if jev_out is not None:
            jev_out[variant] = jev
        if top10_out is not None:
            # Chunk id theo đúng thứ tự hạng (bằng `state.candidates[:budget]`) — để đo
            # top-10 trùng nhau giữa hai lượt rc=20 (ticket P6-07 mục 5d).
            top10_out[variant] = {
                qid: [chunk.chunk_id for chunk in evidence.chunks]
                for qid, evidence in evidences.items()
            }
    # Nạp một lần: arm cửa sổ mang độ phủ trong `chunks.jsonl`; A0/A1 không có.
    spans_by_chunk = _span_map(artifacts)
    parent_of_chunk = _parent_map(artifacts) if rank_by == "parent" else {}
    rankings: dict[str, list[E.RankedItem]] = {}
    for qid, evidence in evidences.items():
        items = [_ranked_item(chunk, spans_by_chunk) for chunk in evidence.chunks]
        if rank_by == "parent":
            parents = [parent_of_chunk.get(chunk.chunk_id) for chunk in evidence.chunks]
            items = E.group_by_parent(items, parents)
        rankings[qid] = items
    if rank_by == "parent":
        summary = _parent_summary(rankings)
        print(
            f"  parent thực có sau khử trùng: n={summary['questions']} "
            f"min={summary['min']} p50={summary['p50']} p90={summary['p90']} "
            f"max={summary['max']} | đủ 10 parent: {summary['with_10']}/"
            f"{summary['questions']}"
        )
        print(f"  phân bố số parent: {summary['histogram']}")
        if parent_out is not None:
            parent_out[variant] = {
                "summary": summary,
                "per_question": {qid: len(rows) for qid, rows in rankings.items()},
            }
    # Độ trễ từng câu = tổng `ms` các bước trong vết (không tính lúc dựng bộ truy hồi).
    latency = {
        qid: round(
            sum(step.get("ms", 0.0) for step in evidence.trace["steps"].values()), 3
        )
        for qid, evidence in evidences.items()
    }
    return rankings, f"N={budget} hash={config.config_hash}", latency


def corpus_meta(artifacts: Path) -> tuple[list[dict], str]:
    rows = build.read_jsonl(artifacts / "provisions.jsonl")
    code = ""
    documents = artifacts / "documents.jsonl"
    if documents.exists():
        doc_rows = build.read_jsonl(documents)
        code = doc_rows[0].get("corpus", "") if doc_rows else ""
    return rows, code


def indexed_provisions(artifacts: Path, *, rank_by: str = "chunk") -> set[str]:
    """Provision có chunk **trong index**: đọc tệp chunk đã áp trạng thái.

    Arm cửa sổ (có `provision_spans`): hợp mọi provision được phủ ≥
    `INDEXED_COVERAGE` — guard mẫu số đã chốt ở ADR-0029 addendum 03/11/2026.
    A0/A1 (không có trường): giữ nguyên `provision_id` của chunk.

    `rank_by='parent'` (A8) đo độ phủ **sau khi hợp các con của cùng parent**, đúng đơn
    vị xếp hạng của lượt đo: một lá bị tách thành nhiều mảnh vẫn phủ đủ provision của
    nó khi cộng các mảnh lại, nên không bị guard 0,5 đẩy ra khỏi mẫu số. Parent và
    root của mỗi con cũng vào tập này vì chữ của chúng nằm **trong header** của con —
    nhờ vậy mẫu số của A8 trùng mẫu số các arm khác (ADR-0033 addendum B1).
    """
    chunks, _ = read_chunks(artifacts / CHUNKS_FILENAME)
    indexed: set[str] = set()
    merged: dict[str, float] = defaultdict(float)
    for chunk in chunks:
        spans = chunk.get("provision_spans")
        if not spans:
            indexed.add(chunk["provision_id"])
            continue
        start, end = _chunk_span(chunk["chunk_id"])
        if rank_by == "parent":
            indexed.update(
                key for key in (chunk.get("parent_id"), chunk.get("root_id")) if key
            )
        for pid, extent_start, extent_end in spans:
            coverage = _coverage(start, end, extent_start, extent_end)
            if rank_by == "parent":
                merged[pid] = min(1.0, merged[pid] + coverage)
            elif coverage >= INDEXED_COVERAGE - 1e-9:
                indexed.add(pid)
    indexed.update(
        pid
        for pid, coverage in merged.items()
        if coverage >= INDEXED_COVERAGE - 1e-9
    )
    return indexed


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


def drop_golds(
    golds: dict[str, list[str]], pairs: list[tuple[str, str]]
) -> dict[str, list[str]]:
    """Bỏ gold đăng ký trước khỏi **đúng** câu, sau `scored_golds`; câu hết gold bị
    loại hẳn (ADR-0013 addendum 04/11/2026, ngoại lệ chỉ cho bảng RQ4).

    Mỗi lần hai tham số `<qid> <provision_id>` vì cả hai đều chứa `:`, ghép một chuỗi
    thì không parse chắc chắn được.
    """
    dropped: dict[str, set[str]] = {}
    for qid, provision_id in pairs:
        dropped.setdefault(qid, set()).add(provision_id)
    out: dict[str, list[str]] = {}
    for qid, kept in golds.items():
        rest = [g for g in kept if g not in dropped.get(qid, ())]
        if rest:
            out[qid] = rest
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
            *[f"hit@{k}" for k in ks],
            "mrr",
            "ndcg@10",
        )
        if key in mean
    )
    missed = len(result["no_gold_found"])
    print(f"  {name:10s} {parts}  | câu không trúng gold nào: {missed}")
    if baseline_result is None or name == baseline:
        return
    # Khoá Δ lấy từ `ks` như dòng điểm: `--k 3,10` phải có Δ cho recall@3.
    for key in (
        *[f"recall@{k}" for k in ks],
        *[f"hit@{k}" for k in ks],
        "mrr",
        "ndcg@10",
    ):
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


def crossref_groups(
    questions: list[E.GoldQuestion], relations: Path
) -> tuple[dict[str, str], int]:
    """Nhãn nhóm theo **gold** (spec P7 §9.6): `ref` khi một gold provision của câu có
    ≥1 quan hệ `tham_chieu` đi ra (cả `source_id` và `target_id` khác rỗng), còn lại
    `plain`. Câu nhiều gold: `ref` nếu **bất kỳ** gold nào có chiếu đi ra.

    Trả `(qid → nhóm, số câu có gold lẫn cả hai loại)`. Luật không đọc chữ câu hỏi
    và không đọc chunk: cùng một cách chia dùng được cho mọi arm.
    """
    outgoing = {
        row["source_id"]
        for row in build.read_jsonl(relations)
        if row.get("kind") == "tham_chieu"
        and row.get("source_id")
        and row.get("target_id")
    }
    groups: dict[str, str] = {}
    mixed = 0
    for q in questions:
        flags = [gold in outgoing for gold in q.golds]
        groups[q.qid] = "ref" if any(flags) else "plain"
        mixed += any(flags) and not all(flags)
    return groups, mixed


def _print_groups(
    name: str,
    result: dict,
    ks: list[int],
    bootstrap: int,
    baseline: str | None,
    baseline_result: dict | None,
) -> None:
    groups = result["groups"]
    order = [g for g in ("ref", "plain") if g in groups] + ["all"]
    for group in order:
        info = groups[group]
        mean = info["mean"]
        parts = "  ".join(
            f"{key}={mean[key]:.4f}"
            for key in (
                *[f"recall@{k}" for k in ks],
                *[f"hit@{k}" for k in ks],
                "mrr",
                "ndcg@10",
            )
            if key in mean
        )
        print(f"  {name}/{group:9s} n={info['n']}  {parts}")
        if info["n"] < POWER_MIN_N:
            print(
                f"nhóm {group} n={info['n']} ⇒ không đủ power "
                f"(ADR-0019 cần ~800 câu cho +3 điểm)"
            )
    if baseline_result is None or name == baseline:
        return
    base_groups = baseline_result["groups"]
    for group in order:
        if group not in base_groups:
            continue
        for key in (
            *[f"recall@{k}" for k in ks],
            *[f"hit@{k}" for k in ks],
            "mrr",
            "ndcg@10",
        ):
            if key not in groups[group]["mean"]:
                continue
            diff = E.paired_bootstrap(
                {q: r[key] for q, r in groups[group]["per_question"].items()},
                {q: r[key] for q, r in base_groups[group]["per_question"].items()},
                samples=bootstrap,
            )
            print(
                f"      {group}/{key:10s} chênh so {baseline}: {diff['diff']:+.4f} "
                f"[{diff['lo']:+.4f}, {diff['hi']:+.4f}] p={diff['p_value']:.3f}"
            )


def rerank_overrides(
    name: str, rerank_candidates: int | None, r2_weights: str | None
) -> dict:
    """Tham số ghi đè cho biến thể có bước `rerank`.

    `--rerank-candidates` chỉ ghi đè khi được truyền; thiếu cờ thì `rerank_pool` của
    Biến thể thắng (đó là cấu hình đã đăng ký trước — ADR-0009).
    """
    if not VARIANTS[name].rerank:
        return {}
    overrides: dict = {"r2_weights": r2_weights or ""}
    if rerank_candidates is not None:
        overrides["rerank_pool"] = rerank_candidates
    return overrides


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gold", type=Path, required=True)
    parser.add_argument(
        "--variant",
        default="b0",
        help="b0,b1,b2,s1,b2s1,b2s3b,r1,r2,b2r1,b2r2 (mặc định b0)",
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
        default=None,
        help=(
            "số ứng viên đưa vào rerank; không truyền thì dùng `rerank_pool` "
            "của Biến thể "
            "(P0 đo 12/20/50)"
        ),
    )
    parser.add_argument(
        "--r2-weights",
        default=os.environ.get("RERANK_R2_WEIGHTS"),
        help="đường dẫn trọng số checkpoint-4500 cho r2/b2r2 (chưa có: nổ rõ ràng)",
    )
    parser.add_argument(
        "--s2-seeds",
        type=int,
        default=0,
        help="ghi đè m của S2 (số hạt giống; 0 = theo cấu hình) — lưới tune ticket 18",
    )
    parser.add_argument(
        "--cap-s2",
        type=int,
        default=0,
        help="ghi đè e của S2 (trần ô; 0 = theo cấu hình) — lưới tune ticket 18",
    )
    parser.add_argument(
        "--pool",
        type=int,
        default=0,
        help="ghi đè pool hybrid mỗi nguồn (0 = theo cấu hình) — lưới RQ2",
    )
    parser.add_argument(
        "--drop-gold",
        action="append",
        nargs=2,
        metavar=("QID", "PROVISION_ID"),
        default=[],
        help="bỏ gold <provision_id> của câu <qid> khỏi mẫu số, áp sau luật gold "
        "không thể trúng (lặp được) — ép mẫu số chung giữa các arm, CHỈ cho bảng "
        "RQ4 (ADR-0013 addendum 04/11/2026)",
    )
    parser.add_argument(
        "--depth",
        type=int,
        default=0,
        help="độ sâu truy hồi tính bằng chunk (mặc định max(k)); A8 chạy --depth 40 "
        "rồi mới khử trùng parent (ADR-0033 addendum B2)",
    )
    parser.add_argument(
        "--rank-by",
        choices=("chunk", "parent"),
        default="chunk",
        help="đơn vị xếp hạng: chunk (mặc định) hoặc parent (A8 — k đếm parent)",
    )
    parser.add_argument("--out", type=Path, default=None, help="ghi JSON kết quả")
    parser.add_argument(
        "--group",
        action="store_true",
        help="in thêm metric theo nhóm câu (ref = gold có tham chiếu đi ra, "
        "plain = còn lại) ở cuối output; không đổi bảng chính hay tệp --out",
    )
    args = parser.parse_args(argv)
    # Δ chỉ in được khi baseline nằm trong lượt chạy: thiếu nó thì `results.get()`
    # = None và bảng Δ biến mất trong im lặng. Cảnh báo chứ không SystemExit vì
    # `--baseline` mặc định là b0: lệnh một biến thể vẫn hợp lệ, stdout phải giữ
    # nguyên. Đặt trước khi nạp gold để cảnh báo tới trước lượt chạy dài.
    if args.baseline not in [v.strip() for v in args.variant.split(",") if v.strip()]:
        print(
            f"cảnh báo: --baseline {args.baseline!r} không có trong --variant "
            f"{args.variant!r} ⇒ không in được Δ (thêm baseline vào --variant "
            "nếu cần Δ)",
            file=sys.stderr,
        )

    ks = [int(x) for x in args.k.split(",")]
    # `k <= 0` cắt danh sách âm thầm qua slice (`ranked[:0]`, `ranked[:-1]`)
    # nên số đo sai mà không báo; chặn ở cửa vào.
    if not ks or any(k < 1 for k in ks):
        raise SystemExit(f"--k phải là danh sách số nguyên >= 1, nhận {args.k!r}")
    # `--depth` mặc định `max(k)`: không có cờ thì mọi thứ như trước (ADR-0033 B2).
    depth = args.depth if args.depth > 0 else max(ks)
    if args.rank_by == "parent" and not _parent_map(args.artifacts):
        raise SystemExit(
            "--rank-by parent cần `chunks.jsonl` có `parent_id` (artifact A8); "
            f"{args.artifacts} không có"
        )
    questions = E.load_gold(args.gold)
    if args.tier:
        questions = [q for q in questions if args.tier.lower() in q.tier.lower()]
    if args.limit:
        questions = questions[: args.limit]
    if not questions:
        raise SystemExit(f"gold rỗng: {args.gold}")

    # Nhóm tính trên **gold đã nạp** (trước khi loại gold không thể trúng): nhóm là
    # thuộc tính của câu hỏi, không phải của mẫu số của lượt chạy.
    groups: dict[str, str] | None = None
    n_mixed = 0
    if args.group:
        relations = args.artifacts / "relations.jsonl"
        groups, n_mixed = crossref_groups(questions, relations)

    # Bắt lỗi gõ trước khi đo: cặp `--drop-gold` phải trỏ đúng một gold của câu (kiểm
    # trên gold đã nạp, vì `scored_golds` có thể đã bỏ gold đó ở arm đang chạy).
    if args.drop_gold:
        known = {q.qid: set(q.golds) for q in questions}
        for qid, provision_id in args.drop_gold:
            if provision_id not in known.get(qid, ()):
                raise SystemExit(
                    f"--drop-gold: câu {qid!r} không có gold {provision_id!r}"
                )

    rows, code = corpus_meta(args.artifacts)
    parent_of = {row["id"]: row.get("parent") for row in rows if row.get("id")}
    missing = unretrievable_golds(
        questions, indexed_provisions(args.artifacts, rank_by=args.rank_by), parent_of
    )
    golds = scored_golds(questions, missing)
    if args.drop_gold:
        golds = drop_golds(golds, args.drop_gold)
    if not golds:
        raise SystemExit(
            f"không còn câu nào để đo: mọi gold của {args.gold} đều "
            + ("bị --drop-gold loại" if args.drop_gold else "không thể trúng")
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
        f" | rrf-k={args.rrf_k}"
    )
    if args.depth or args.rank_by != "chunk":
        print(
            f"độ sâu truy hồi: depth={depth} (mặc định depth = max(k)) | "
            f"đơn vị xếp hạng: {args.rank_by}"
            + (" (k đếm parent sau khử trùng)" if args.rank_by == "parent" else "")
        )
    if args.drop_gold:
        gold_tuples = sum(len(v) for v in golds.values())
        unique_golds = len({g for v in golds.values() for g in v})
        print(
            "drop-gold (mẫu số chung, CHỈ bảng RQ4 — ADR-0013 addendum 04/11/2026): "
            + ", ".join(f"{qid}:{pid}" for qid, pid in args.drop_gold)
        )
        print(
            f"  mẫu số: {len(questions)} câu / {gold_tuples} gold tuple / "
            f"{unique_golds} provision gold duy nhất"
        )

    rankings: dict[str, dict[str, list[E.RankedItem]]] = {}
    configs: dict[str, str] = {}
    results: dict[str, dict] = {}
    latencies: dict[str, dict[str, float]] = {}
    jev_by_variant: dict[str, dict] = {}
    top10_by_variant: dict[str, dict[str, list[str]]] = {}
    parent_by_variant: dict[str, dict] = {}
    for name in [v.strip() for v in args.variant.split(",") if v.strip()]:
        # Mọi biến thể đi qua **bộ truy hồi dùng chung** ở cùng đơn vị (k chunk đầu
        # → provision khử trùng); không còn đường ghép thứ hai (ticket P3-13).
        if name not in VARIANTS:
            raise SystemExit(
                f"biến thể lạ: {name!r} (có: {','.join(sorted(VARIANTS))})"
            )
        # Biến thể **có** bước rerank thì `--r2-weights`/`--rerank-candidates` mới
        # có nghĩa;
        # suy từ cấu hình để thêm biến thể RJ (P4-15) không phải sửa danh sách.
        # `--rerank-candidates` chỉ ghi đè khi được truyền: mặc định 20 của cờ từng giết
        # `rerank_pool=10` đã đăng ký của `b2r2` (đính chính 08/11/2026 ở ticket P3-18).
        overrides = rerank_overrides(name, args.rerank_candidates, args.r2_weights)
        rankings[name], configs[name], latencies[name] = via_retriever(
            questions,
            args.artifacts,
            name,
            budget=depth,
            dense_url=args.url,
            dense_collection=args.collection,
            gold=args.gold,
            s2_seeds=args.s2_seeds,
            cap_s2=args.cap_s2,
            pool=args.pool,
            jev_out=jev_by_variant,
            top10_out=top10_by_variant,
            rank_by=args.rank_by,
            parent_out=parent_by_variant,
            **overrides,
        )
        results[name] = E.evaluate(
            rankings[name], golds, parent_of, ks=ks, groups=groups
        )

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

    unit = "parent" if args.rank_by == "parent" else "chunk"
    print(f"== mức provision, đơn vị k {unit} đầu → khử trùng (mọi biến thể) ==")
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
        payload = {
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
            # Ticket P3-18: điểm **từng câu** + tầng + độ trễ ms, đủ để cắt số
            # theo tầng sau **một** lần chạy. Chỉ thêm khoá, không đổi
            # `results`/`configs` của bất kỳ lần chạy nào trước đó.
            "tiers": {q.qid: q.tier for q in questions},
            "per_question": {n: r["per_question"] for n, r in results.items()},
            "latency_ms": latencies,
        }
        # Ticket P6-07: tổng hợp bước `rerank` của RJ (phí, retry, hạ cấp, p50/p95 của
        # **bước**, model API trả về). Khoá **additive**: chỉ có khi lượt chạy có biến
        # thể RJ, mọi so sánh cũ chỉ dùng khoá chung nên tệp cũ vẫn y hệt.
        if jev_by_variant:
            payload["jev"] = jev_by_variant
        # Chunk id top-N từng câu (chỉ RJ) để tính trùng top-10 giữa hai lượt; cùng
        # kiểu additive như `jev` — vắng khoá thì tệp cũ y hệt.
        if top10_by_variant:
            payload["top10"] = top10_by_variant
        # Không có cờ ⇒ tệp JSON y hệt lần chạy trước (không thêm khoá nào).
        if args.drop_gold:
            payload |= {
                "drop_gold": [f"{qid}:{pid}" for qid, pid in args.drop_gold],
                "gold_tuples": gold_tuples,
                "unique_gold_provisions": unique_golds,
            }
        # A8: đơn vị xếp hạng là parent, độ sâu truy hồi tách khỏi k (ADR-0033 B2).
        # Khoá **additive** — lượt không dùng cờ nào vẫn ghi tệp y hệt cũ.
        if args.rank_by != "chunk" or args.depth:
            payload |= {"rank_by": args.rank_by, "depth": depth}
        if parent_by_variant:
            payload["parents"] = parent_by_variant
        args.out.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"đã ghi {args.out}")
    if groups is not None:
        print(
            "== theo nhóm (ref = một gold provision có tham chiếu đi ra trong "
            "relations.jsonl; còn lại plain) =="
        )
        print(f"  câu có gold lẫn ref+plain: {n_mixed} — vẫn tính vào nhóm ref")
        for name, result in results.items():
            _print_groups(
                name,
                result,
                ks,
                args.bootstrap,
                args.baseline,
                results.get(args.baseline),
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
