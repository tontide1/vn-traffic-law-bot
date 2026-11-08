"""Đo RQ3: G0 (không kiểm) so với G1 (kiểm trích dẫn + cổng lớp 3) trên cùng Bằng chứng.

    # smoke (LLM thật cần khoá trong môi trường; dev trước, gold chỉ khi được phép)
    uv run python scripts/eval_answer.py --gold docs/gold/devset-v1.jsonl \\
        --model google/gemini-3.5-flash-lite --limit 5

    # lượt đo thật (ADR-0022): ghim provider, slug **nguyên dạng** của OpenRouter
    APP_PROFILE=benchmark LLM_ANALYZER_EFFORT=low LLM_GENERATOR_EFFORT=low \\
    uv run python scripts/eval_answer.py --gold docs/gold/gold-100.md \\
        --model deepseek/deepseek-v4.1-flash-1017 --pin-provider deepinfra

    # nhiều model: mỗi model một lượt chạy riêng, bằng chứng vẫn cache chung
    uv run python scripts/eval_answer.py --gold <gold> \\
        --model google/gemini-3.5-flash-lite,qwen/qwen3.7-flash

Mỗi câu: truy hồi **một lần** (bộ nhớ đệm theo (model, câu)), rồi chạy G0 và G1 trên
đúng Bằng chứng đó (ADR-0021). Analyzer vẫn chạy hai lần (mỗi chế độ một lần) nên câu
viết lại của hai chế độ có thể khác; Bằng chứng thì dùng chung.

Định nghĩa (ADR-0021; chuẩn hoá con số dùng **chung**
`citation_check.extract_legal_numbers`):
- **con số đúng**: con số (giá trị, đơn vị) của câu trả lời có nguyên văn trong text
  của một gold provision, gồm provision đó, provision cha (lời dẫn) và provision con.
  Provision con được tính vì gold ở cấp Khoản/Điều (ADR-0013) mà con số nằm ở Điểm;
  ADR-0021 chỉ nói "kèm lời dẫn của provision cha" — đây là một giả định, nới hơn chữ
  ADR. Metric là cận trên của độ đúng.
- **metric chính** (sửa 02/11/2026, ADR-0021 addendum): tập đo **cố định theo gold** —
  chỉ câu mà nhánh gold có ≥1 con số (gold-100: 28/100) — rồi trung bình **theo câu**
  của `n_correct / n_numbers` (câu không đưa ra số nào = 0). Micro
  `Σđúng/Σsố model sinh`
  chỉ còn để đối chiếu: mẫu số của nó do **model** quyết định nên đổi dấu kết quả —
  `.scratch/p4-answer-product/gold-100/RESULTS.md` §9.
- **citation P/R**: chunk `[n]` trong câu trả lời → provision; trúng gold theo nhánh
  (ADR-0013). P = trung bình trên câu có ≥1 trích dẫn; R = trung bình trên **mọi** câu
  (không trích = 0).
- **bỏ cuộc**: model trả câu cố định (`citation_check.CAU_CO_DINH`) nên vẫn ra
  `status="answer"` và **không** vào `từ chối`, đồng thời không có `[n]` nên bị loại
  khỏi cite P. Đếm riêng, chỉ khi `degraded=false` (thiếu dense thì bỏ cuộc là hợp lý).
  Khác lớp 3: ở đây model tự bỏ cuộc, không phải cổng chặn (`chan_boi`).
- **không có trong chunk được trích** (phụ): lỗi `con_so_*` của `check_citations`
  chia cho số con số.
- Số câu bị lớp 3 chuyển thành Từ chối (`chan_boi = 3`) và tỷ lệ sinh lại in riêng.
- **Tỷ lệ analyzer rơi về fallback** theo model; vượt `--max-fallback-rate` thì dừng
  (provider bị ghim từ chối `json_schema` làm mọi câu rơi fallback mà số vẫn ra).

Gold KHÔNG bị loại phần "không thể trúng" (khác harness truy hồi): quyết định mở, xem
báo cáo ticket 06. Gold chính thức chỉ chạy một lần khi kiến trúc sư cho phép
(ADR-0009).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

from traffic_law_chatbot.answer import llm, prompts, turn
from traffic_law_chatbot.answer.citation_check import (
    check_citations,
    extract_legal_numbers,
    has_valid_citation,
    passes_output_gate,
)
from traffic_law_chatbot.corpus import build
from traffic_law_chatbot.retrieval import eval as E
from traffic_law_chatbot.retrieval import rerank
from traffic_law_chatbot.retrieval.embed_index import EMBED_MODEL
from traffic_law_chatbot.retrieval.retriever import VARIANTS, Retriever

__all__ = ["FallbackTooHigh", "run", "summarize"]

_CITE = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")


class FallbackTooHigh(RuntimeError):
    """Analyzer rơi về fallback quá ngưỡng: số đo không còn nói về pipeline thật."""


class _EvidenceCache:
    """Bọc bộ truy hồi: `search` gọi thật một lần cho mỗi `key` (G0, G1 dùng chung)."""

    def __init__(self, inner) -> None:
        self.inner = inner
        self.key: object = None
        self.store: dict = {}
        self.calls = 0

    def __getattr__(self, name: str):
        return getattr(self.inner, name)

    def search(self, query, config=None):
        if self.key not in self.store:
            self.calls += 1
            self.store[self.key] = self.inner.search(query, config)
        return self.store[self.key]


def gold_numbers(
    golds: tuple[str, ...],
    text_of: dict[str, str],
    parent_of: dict[str, str | None],
    children_of: dict[str, list[str]],
) -> set[tuple[str, str]]:
    """Tập (giá trị, đơn vị) nguyên văn trong gold provision + cha + con."""
    nodes: set[str] = set()
    for gold in golds:
        stack = [gold]
        while stack:
            node = stack.pop()
            if node not in nodes:
                nodes.add(node)
                stack.extend(children_of.get(node, ()))
        if parent_of.get(gold):
            nodes.add(parent_of[gold])
    return {
        (num.value, num.unit)
        for node in nodes
        for num in extract_legal_numbers(text_of.get(node, ""))
    }


def _cited_provisions(text: str, evidence) -> list[str]:
    if evidence is None:
        return []
    out: dict[str, None] = {}
    for match in _CITE.finditer(text):
        for n in match.group(1).split(","):
            index = int(n)
            if 1 <= index <= len(evidence.chunks):
                out[evidence.chunks[index - 1].provision_id] = None
    return list(out)


def _score(question, result, ctx) -> dict:
    """Một dòng kết quả cho (câu, chế độ)."""
    trace = result.trace
    text = result.text if result.status in ("answer", "answer_warning") else ""
    numbers = extract_legal_numbers(text)
    gold_set = ctx["gold_numbers"][question.qid]
    correct = sum((n.value, n.unit) in gold_set for n in numbers)
    unsupported = 0
    if result.evidence is not None and text:
        unsupported = sum(
            e.kind.startswith("con_so")
            for e in check_citations(text, result.evidence.chunks).errors
        )
    cited = _cited_provisions(text, result.evidence)
    parent_of = ctx["parent_of"]
    hit_gold = {
        gold
        for gold in question.golds
        if any(E.branch_hit(p, gold, parent_of) for p in cited)
    }
    good_cited = [
        p for p in cited if any(E.branch_hit(p, g, parent_of) for g in question.golds)
    ]
    degraded = bool(result.evidence and result.evidence.degraded)
    chunks = result.evidence.chunks if result.evidence is not None else ()
    # Cổng lớp 3 đạt khi có `[n]` hợp lệ **hoặc** câu đầu là câu cố định, nên "đạt mà
    # không trích dẫn" = model tự bỏ cuộc (ticket 06).
    bo_cuoc = (
        not degraded
        and passes_output_gate(text, chunks)
        and not has_valid_citation(text, chunks)
    )
    return {
        "qid": question.qid,
        "tier": question.tier,
        "status": result.status,
        "y_dinh_dung": trace["y_dinh_dung"],
        "n_numbers": len(numbers),
        "n_correct": correct,
        # Tập đo của metric chính chọn theo **gold** (nhánh có con số hay không), không
        # theo model sinh bao nhiêu số ⇒ mẫu số không phụ thuộc điều trị.
        "gold_co_so": bool(gold_set),
        "so_dung_cau": correct / len(numbers) if numbers else 0.0,
        "dung_het_so": bool(numbers) and correct == len(numbers),
        "n_unsupported": unsupported,
        "cited": cited,
        # Chunk đã dùng (có `chunk_id` ⇒ tra lại text trong Bản corpus) để hậu kiểm
        # "model sai vì chunk nào"; lượt gold 31/10 chạy trước trường này nên thiếu.
        "chunks": list(trace.get("chunks", ())),
        "cite_p": len(good_cited) / len(cited) if cited else None,
        "cite_r": len(hit_gold) / len(question.golds) if question.golds else None,
        "regen": len(trace.get("generations", ())) > 1,
        "bo_cuoc": bo_cuoc,
        "chan_boi": trace.get("chan_boi"),
        # Jev luôn tắt khi đo (answer_turn không truyền cổng): trace luôn có "analyzer".
        "fallback": trace["analyzer"]["fallback_reason"] is not None,
        "ms_total": trace["ms"]["total"],
        "cost_usd": trace["chi_phi"]["total_usd"],
        "cost_unknown": trace["chi_phi"]["cost_unknown"],
        # Tài khoản token + finish_reason từng lần gọi: dùng để kiểm trần MAX_TOKENS
        # (thinking tính vào trần; finish_reason="length" = bị cắt).
        "usage": [
            {
                "role": role,
                "finish_reason": (u or {}).get("finish_reason"),
                "completion_tokens": (u or {}).get("completion_tokens"),
                "reasoning_tokens": (
                    ((u or {}).get("completion_tokens_details") or {}).get(
                        "reasoning_tokens"
                    )
                ),
            }
            for role, u in [
                ("analyzer", trace["analyzer"].get("usage")),
                *(("generator", g.get("usage")) for g in trace["generations"]),
            ]
        ],
        "degraded": degraded,
        "model": dict(trace["model"]),
        "prompt_sha256": dict(trace["prompt_sha256"]),
        "variant": trace["variant"],
        "config_hash": trace["config_hash"],
        "corpus": trace["corpus"],
    }


async def run(
    questions,
    retriever,
    *,
    models: list[str | None],
    modes: tuple[str, ...] = turn.MODES,
    config=None,
    artifacts: Path = build.COMMITTED,
    max_fallback_rate: float = 0.2,
    min_check: int = 5,
    pin_providers: tuple[str, ...] = (),
) -> dict:
    """Chạy mọi (model × câu × chế độ) → `{model: {"rows": {mode: [...]}, ...}}`."""
    provisions = build.read_jsonl(artifacts / "provisions.jsonl")
    text_of = {r["id"]: r["text"] or "" for r in provisions if r.get("id")}
    parent_of = {r["id"]: r.get("parent") for r in provisions if r.get("id")}
    children_of: dict[str, list[str]] = defaultdict(list)
    for node, parent in parent_of.items():
        if parent:
            children_of[parent].append(node)
    ctx = {
        "parent_of": parent_of,
        "gold_numbers": {
            q.qid: gold_numbers(q.golds, text_of, parent_of, children_of)
            for q in questions
        },
    }
    out: dict = {}
    for model in models:
        cache = _EvidenceCache(retriever)
        rows: dict[str, list[dict]] = {mode: [] for mode in modes}
        done = fallbacks = 0
        for question in questions:
            cache.key = (model, question.qid)
            for mode in modes:
                result = await turn.answer_turn(
                    question.question,
                    retriever=cache,
                    config=config,
                    mode=mode,
                    model=model,
                    pin_providers=pin_providers,
                )
                row = _score(question, result, ctx)
                rows[mode].append(row)
                fallbacks += row["fallback"]
                done += 1
            if done >= min_check * len(modes) and fallbacks / done > max_fallback_rate:
                raise FallbackTooHigh(
                    f"{model}: analyzer fallback {fallbacks}/{done} "
                    f"({fallbacks / done:.0%}) > {max_fallback_rate:.0%}"
                )
        out[model] = {"rows": rows, "retrieval_calls": cache.calls}
    return out


def _pct(values: list[float], p: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, max(0, round(p * len(ordered) + 0.5) - 1))]


def _mean(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None


def summarize(rows: list[dict]) -> dict:
    """Metric gộp của một (model, chế độ).

    `so_dung_macro`/`dung_het_so` là metric chính (tập đo = `gold_co_so`, câu bỏ cuộc
    tính 0); `so_dung` là micro trên **số model sinh** — giữ để đối chiếu, không
    dùng kết luận.
    `so_*` là nhóm câu có `SỐ` trong tầng.
    """

    def block(subset: list[dict]) -> dict:
        n_num = sum(r["n_numbers"] for r in subset)
        return {
            "n": len(subset),
            "n_numbers": n_num,
            "so_dung": sum(r["n_correct"] for r in subset) / n_num if n_num else None,
            "ngoai_chunk_trich": (
                sum(r["n_unsupported"] for r in subset) / n_num if n_num else None
            ),
            "cite_p": _mean([r["cite_p"] for r in subset if r["cite_p"] is not None]),
            "cite_r": _mean([r["cite_r"] for r in subset if r["cite_r"] is not None]),
            "tu_choi": _mean([r["status"] == "refusal" for r in subset]),
            "bo_cuoc": sum(r["bo_cuoc"] for r in subset),
            "loi": _mean([r["status"] == "error" for r in subset]),
        }

    lat = [r["ms_total"] for r in rows]
    co_so = [r for r in rows if r["gold_co_so"]]
    summary = block(rows)
    summary.update(
        {
            "n_gold_co_so": len(co_so),
            "so_dung_macro": _mean([r["so_dung_cau"] for r in co_so]),
            "dung_het_so": _mean([r["dung_het_so"] for r in co_so]),
            "so": block([r for r in rows if "SỐ" in r["tier"]]),
            "p50_ms": _pct(lat, 0.5),
            "p95_ms": _pct(lat, 0.95),
            "cost_per_q": _mean([r["cost_usd"] for r in rows]),
            "cost_unknown": sum(r["cost_unknown"] for r in rows),
            "regen": _mean([r["regen"] for r in rows]),
            "lop3_tu_choi": sum(r["chan_boi"] == 3 for r in rows),
            "analyzer_fallback": _mean([r["fallback"] for r in rows]),
            "degraded": sum(r["degraded"] for r in rows),
            "finish_length": sum(
                any(u["finish_reason"] == "length" for u in r["usage"]) for r in rows
            ),
            "completion_tokens_max": max(
                (u["completion_tokens"] or 0 for r in rows for u in r["usage"]),
                default=0,
            ),
            "reasoning_tokens_max": max(
                (u["reasoning_tokens"] or 0 for r in rows for u in r["usage"]),
                default=0,
            ),
        }
    )
    return summary


def y_dinh_khac(rows_by_mode: dict[str, list[dict]]) -> int | None:
    """Số câu có `y_dinh_dung` khác nhau giữa G0 và G1 (analyzer chạy hai lần)."""
    if "g0" not in rows_by_mode or "g1" not in rows_by_mode:
        return None
    g1 = {r["qid"]: r["y_dinh_dung"] for r in rows_by_mode["g1"]}
    return sum(
        g1.get(r["qid"], r["y_dinh_dung"]) != r["y_dinh_dung"]
        for r in rows_by_mode["g0"]
    )


def _fmt(value, spec: str = ".3f") -> str:
    return "—" if value is None else format(value, spec)


def _print(args, questions, results, summaries) -> None:
    first = next(iter(results.values()))["rows"]
    row0 = first[next(iter(first))][0]
    print(
        f"gold: {args.gold} ({len(questions)} câu) | Bản corpus: {row0['corpus']}"
        f" | biến thể: {row0['variant']} | mã băm cấu hình: {row0['config_hash']}"
    )
    print(
        f"embedding: {EMBED_MODEL} revision=? (không ghim) | reranker R1: "
        f"{rerank.R1_MODEL} revision={rerank.R1_REVISION} | R2: checkpoint-4500 "
        "cục bộ, không có revision"
    )
    # Mức thinking là phần của cấu hình đã đóng băng (ADR-0022 addendum 31/10) nhưng nằm
    # trong biến môi trường, không vào `config_hash` ⇒ phải in ra mới chứng minh được.
    efforts = {
        role: os.environ.get(f"LLM_{role.upper()}_EFFORT", "").strip() or "?"
        for role in ("analyzer", "generator")
    }
    print(
        f"thinking: analyzer={efforts['analyzer']} | generator={efforts['generator']}"
    )
    if "?" in efforts.values():
        print(
            "!! thiếu LLM_*_EFFORT: thinking là mặc định của provider, không phải "
            "cấu hình đã đóng băng (ADR-0022) — số đo không so sánh được"
        )
    chung = {role: prompts.prompt_for(role, None)[1] for role in efforts}
    for model, data in results.items():
        row = data["rows"][next(iter(data["rows"]))][0]
        sha = (row["prompt_sha256"]["analyzer"], row["prompt_sha256"]["generator"])
        print(
            f"model {model}: trả lời bởi {row['model']} | prompt sha256 analyzer="
            f"{(sha[0] or '?')[:16]} generator={(sha[1] or '?')[:16]}"
            f" | truy hồi gọi thật {data['retrieval_calls']} lần / {len(questions)} câu"
        )
        # Cảnh báo theo **từng** model: gộp cả bộ thì bỏ sót trường hợp trộn (một model
        # có tệp riêng, các model còn lại rơi về bản chung) — đúng lúc gold 3 model.
        thieu = [
            role for role, s in zip(("analyzer", "generator"), sha) if s == chung[role]
        ]
        if thieu:
            print(
                f"  !! {model} dùng prompt CHUNG cho {', '.join(thieu)}"
                " (chưa có tệp riêng, ADR-0022)"
            )
        khac = y_dinh_khac(data["rows"])
        if khac is not None:
            print(
                f"  câu có y_dinh_dung khác nhau giữa G0 và G1: {khac}/{len(questions)}"
            )
    degraded = sum(
        s["degraded"] for model in summaries for s in summaries[model].values()
    )
    if degraded:
        print(
            f"!! {degraded} lượt có Bằng chứng hạ cấp (thiếu dense): số đo là cận dưới"
        )
    head = (
        "model | chế độ | số đúng (macro) | đúng hết số | micro | ngoài chunk trích | "
        "cite P | cite R | từ chối | bỏ cuộc | sinh lại | lớp 3→Từ chối | fb analyzer "
        "| p50 ms | p95 ms | $/câu"
    )
    print(head)
    for model, by_mode in summaries.items():
        for mode, s in by_mode.items():
            print(
                f"{model} | {mode} | {_fmt(s['so_dung_macro'])}"
                f" ({s['n_gold_co_so']} câu gold-có-số)"
                f" | {_fmt(s['dung_het_so'])}"
                f" | {_fmt(s['so_dung'])} ({s['n_numbers']} số)"
                f" | {_fmt(s['ngoai_chunk_trich'])} | {_fmt(s['cite_p'])}"
                f" | {_fmt(s['cite_r'])} | {_fmt(s['tu_choi'])}"
                f" | {s['bo_cuoc']}/{s['n']} | {_fmt(s['regen'])}"
                f" | {s['lop3_tu_choi']} | {_fmt(s['analyzer_fallback'])}"
                f" | {_fmt(s['p50_ms'], '.0f')} | {_fmt(s['p95_ms'], '.0f')}"
                f" | {_fmt(s['cost_per_q'], '.5f')}"
                + (f" (+{s['cost_unknown']} không rõ giá)" if s["cost_unknown"] else "")
            )
            so = s["so"]
            if so["n"]:
                print(
                    f"  nhóm SỐ ({so['n']} câu): số đúng {_fmt(so['so_dung'])}"
                    f" | ngoài chunk trích {_fmt(so['ngoai_chunk_trich'])}"
                    f" | từ chối {_fmt(so['tu_choi'])}"
                    f" | bỏ cuộc {so['bo_cuoc']}/{so['n']}"
                )


def _bootstrap(results, samples: int) -> dict:
    """Paired bootstrap trên **tập đo cố định theo gold**, không theo output của model.

    `diff/lo/hi/p_value` ở tầng ngoài là metric chính (tỷ lệ số đúng macro theo câu, câu
    không đưa số nào tính 0); `nhi_phan` là metric phụ "đúng hết con số". Ghép cặp theo
    `gold_co_so` chứ không theo `n_numbers`: lọc theo `n_numbers` là chọn mẫu sau
    điều trị.
    """
    out = {}
    for model, data in results.items():
        rows = data["rows"]
        if "g0" not in rows or "g1" not in rows:
            continue
        cau = {
            mode: {r["qid"]: r for r in rows[mode] if r["gold_co_so"]}
            for mode in ("g0", "g1")
        }
        qids = set(cau["g0"]) & set(cau["g1"])
        out[model] = {
            **E.paired_bootstrap(
                {q: cau["g1"][q]["so_dung_cau"] for q in qids},
                {q: cau["g0"][q]["so_dung_cau"] for q in qids},
                samples=samples,
            ),
            "n_paired": len(qids),
            "nhi_phan": E.paired_bootstrap(
                {q: cau["g1"][q]["dung_het_so"] for q in qids},
                {q: cau["g0"][q]["dung_het_so"] for q in qids},
                samples=samples,
            ),
        }
    return out


def main(argv: list[str] | None = None, *, retriever=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument(
        "--gold", required=True, help="tệp gold/dev (md hoặc jsonl, cách ',')"
    )
    parser.add_argument(
        "--model",
        default="",
        help="model cách ','; trống = LLM_MODEL (prompt chọn riêng theo model)",
    )
    parser.add_argument("--modes", default="g0,g1")
    parser.add_argument(
        "--pin-provider",
        # `action="append"` cần default là list: default="" làm argparse gọi .append
        # lên str khi có tham số (đã gặp 31/10/2026, `--pin-provider` hỏng từ đầu).
        default=[],
        action="append",
        help="ghim thứ tự provider OpenRouter cho lượt đo (vd alibaba), cách ','",
    )
    parser.add_argument(
        "--variant",
        default="",
        help=(
            "trống = `b2s1s3a` (mốc của mọi số đã công bố — ADR-0020), KHÔNG theo "
            "profile sản phẩm; truyền `jev` để đo cấu hình mặc định mới (ADR-0030)"
        ),
    )
    parser.add_argument("--tier", default="")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--bootstrap", type=int, default=1000)
    parser.add_argument("--max-fallback-rate", type=float, default=0.2)
    parser.add_argument("--artifacts", type=Path, default=build.COMMITTED)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)

    questions = E.load_gold(args.gold)
    if args.tier:
        questions = [q for q in questions if args.tier.lower() in q.tier.lower()]
    if args.limit:
        questions = questions[: args.limit]
    if not questions:
        raise SystemExit(f"gold rỗng: {args.gold}")
    modes = tuple(m.strip() for m in args.modes.split(",") if m.strip())
    for mode in modes:
        if mode not in turn.MODES:
            raise SystemExit(f"chế độ lạ: {mode!r} (có: {list(turn.MODES)})")
    if args.variant and args.variant not in VARIANTS:
        raise SystemExit(
            f"biến thể lạ: {args.variant!r} (có: {','.join(sorted(VARIANTS))})"
        )
    if llm.response_cache_headers():
        raise SystemExit(
            "APP_PROFILE=demo đang bật bộ đệm phản hồi OpenRouter: lượt HIT trả "
            "usage=0 nên chi phí và latency đo sai. Chạy lại với APP_PROFILE=benchmark."
        )
    # Harness không đi theo profile sản phẩm: mặc định của lượt đo là `b2s1s3a`,
    # biến thể đã sinh mọi số công bố. Đổi mặc định sản phẩm (ADR-0030) mà không ghim
    # ở đây thì lần chạy lại để đối chiếu số cũ sẽ lặng lẽ ra số của biến thể khác.
    config = VARIANTS[args.variant] if args.variant else VARIANTS["b2s1s3a"]
    models: list[str | None] = [
        m.strip() for m in args.model.split(",") if m.strip()
    ] or [os.environ.get("LLM_MODEL") or None]

    pin_providers = tuple(
        p.strip() for raw in args.pin_provider for p in raw.split(",") if p.strip()
    )
    retriever = retriever or Retriever.build(args.artifacts)
    try:
        results = asyncio.run(
            run(
                questions,
                retriever,
                models=models,
                modes=modes,
                config=config,
                artifacts=args.artifacts,
                max_fallback_rate=args.max_fallback_rate,
                pin_providers=pin_providers,
            )
        )
    except FallbackTooHigh as exc:
        print(f"DỪNG: {exc}", file=sys.stderr)
        return 2

    summaries = {
        model: {mode: summarize(rows) for mode, rows in data["rows"].items()}
        for model, data in results.items()
    }
    _print(args, questions, results, summaries)
    boots = _bootstrap(results, args.bootstrap)
    for model, b in boots.items():
        print(
            f"paired bootstrap G1−G0 (số đúng macro, N ghép cặp={b['n_paired']}/"
            f"{len(questions)} câu, {b['samples']} mẫu) {model}:"
            f" {b['diff']:+.4f} [{b['lo']:+.4f}; {b['hi']:+.4f}] p={b['p_value']:.3f}"
        )
        n = b["nhi_phan"]
        print(
            f"  phụ — đúng hết con số: {n['diff']:+.4f}"
            f" [{n['lo']:+.4f}; {n['hi']:+.4f}] p={n['p_value']:.3f}"
        )
    if args.out:
        args.out.write_text(
            json.dumps(
                {"summaries": summaries, "bootstrap": boots, "results": results},
                ensure_ascii=False,
                indent=1,
                default=str,
            ),
            encoding="utf-8",
        )
        print(f"đã ghi {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
