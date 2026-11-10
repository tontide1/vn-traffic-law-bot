"""Đo quy mô lỗi phạm vi của analyzer trên dev 256 — đăng ký trước ở ticket P4-19.

    set -a; . ./.env; set +a
    LLM_ANALYZER_EFFORT=low uv run python scripts/analyzer_scope.py --limit 3    # probe
    LLM_ANALYZER_EFFORT=low uv run python scripts/analyzer_scope.py \\
        --model deepseek/deepseek-v4.1-flash-1017 --out artifacts/p4-analyzer/scope.json
    uv run python scripts/analyzer_scope.py \\
        --from-json artifacts/p4-analyzer/scope.json      # dựng lại bảng, không gọi API

Mỗi câu gọi `analyzer.analyze` **đúng một lần**, không lịch sử (đường sản phẩm: lượt
đầu), rồi tính `turn._co_dia_chi` với bộ truy hồi thật (Qdrant + Postgres). Ba nhóm
loại trừ nhau: `intent_dung` | `duoc_dia_chi_cuu` | `bi_chan_that`.

Ticket 19 đăng ký: đây là **đo quy mô**, không chọn ngưỡng, không sửa analyzer.

Ticket 20 (`--ngoai-corpus`, bộ đối chứng âm 40 câu): cùng một lần gọi mỗi câu, không
tính `_co_dia_chi` vì câu ngoài corpus không có địa chỉ nào để phân giải.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import statistics
import sys
import time
from pathlib import Path

from traffic_law_chatbot.answer import analyzer, turn
from traffic_law_chatbot.retrieval.retriever import Retriever

GOLD_DIR = Path("docs/gold")
# Đúng 6 tệp của lượt quét Q4/Q1-Q2 (scripts/jev_q12_threshold.py) để số so được.
DEV = (
    "devset-v1.jsonl",
    "devset-v1-colloquial.jsonl",
    "devset-v1-compound.jsonl",
    "devset-v1-llm.jsonl",
    "devset-v1-llm-addr.jsonl",
    "devset-v1-llm-ref.jsonl",
)
# 8 văn bản Bộ Xây dựng / Bộ Y tế trong corpus (ticket 19): nhãn `ngoai_pham_vi` của
# analyzer là "không phải luật giao thông", còn phạm vi sản phẩm là 50 văn bản.
BX_BYT = frozenset(
    {
        "24/2026/TT-BXD",
        "27/VBHN-BXD@2026-06-12",
        "29/VBHN-BXD@2026-06-12",
        "36/2024/TT-BYT",
        "58/VBHN-BXD@2026-07-02",
        "65/2026/VBHN-BXD@2026-08-27",
        "71/2025/TT-BXD",
        "74/2026/VBHN-TT-BXD@2026-09-15",
    }
)
CEILING_USD = 0.30  # trần việc A (ticket 19 đính chính 09/11/2026)
CEILING_NGOAI_USD = 0.25  # trần cứng cả lượt đo ticket 20 (probe + 2 lượt)
MAX_LIEN_TIEP = 2
NHOM = ("intent_dung", "duoc_dia_chi_cuu", "bi_chan_that")
# Bộ đối chứng âm ticket 20: câu ngoài corpus, kỳ vọng bị chặn.
NGOAI = Path("tests/fixtures/p4-analyzer-scope/ngoai-corpus.jsonl")


def _docs(row: dict) -> list[str]:
    """Văn bản gold của một câu: `gold_doc_id` + `gold_doc_ids` (ticket 19)."""
    return [d for d in [row.get("gold_doc_id"), *(row.get("gold_doc_ids") or [])] if d]


def _tasks() -> list[dict]:
    """256 câu dev, id `<tên tệp>:<số>` như lượt quét Jev."""
    out: list[dict] = []
    for name in DEV:
        path = GOLD_DIR / name
        for index, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            row = json.loads(line)
            docs = _docs(row)
            out.append(
                {
                    "id": f"{path.stem}:{index}",
                    "file": path.name,
                    "question": row.get("question") or row.get("q") or "",
                    "docs": docs,
                    "trong_bx_byt": any(d in BX_BYT for d in docs),
                }
            )
    return out


def _nhom(row: dict) -> str:
    if row["intent"] == "hoi_luat":
        return "intent_dung"
    return "duoc_dia_chi_cuu" if row["co_dia_chi"] else "bi_chan_that"


def _write(out: Path | None, rows: list[dict], *, aborted: bool) -> None:
    if out is None:
        return
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "model": rows[0]["model"] if rows else None,
        "model_env": os.environ.get("LLM_MODEL", ""),
        "effort_env": os.environ.get("LLM_ANALYZER_EFFORT", ""),
        "bx_byt": sorted(BX_BYT),
        "aborted": aborted,
        "rows": rows,
        "cost_usd": sum(r["cost_usd"] or 0.0 for r in rows),
    }
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")


async def _run(
    tasks: list[dict],
    retriever: Retriever,
    model: str,
    out: Path | None,
    ceiling: float = CEILING_USD,
) -> list[dict]:
    rows: list[dict] = []
    lien_tiep = 0
    try:
        for task in tasks:
            stamp = time.perf_counter()
            analysis = await analyzer.analyze(task["question"], model=model)
            row = dict(task)
            row.update(
                intent=analysis.intent,
                fallback_reason=analysis.fallback_reason,
                model=analysis.model,
                cost_usd=analysis.cost,
                ms=round((time.perf_counter() - stamp) * 1000, 3),
                co_dia_chi=turn._co_dia_chi(retriever, task["question"]),
            )
            rows.append(row)
            lien_tiep = 0 if analysis.model else lien_tiep + 1
            if lien_tiep >= MAX_LIEN_TIEP:
                print(f"DỪNG: {lien_tiep} lượt lỗi liên tiếp", file=sys.stderr)
                return rows
            tong = sum(r["cost_usd"] or 0.0 for r in rows)
            if tong > ceiling:
                print(f"DỪNG: phí ${tong:.4f} vượt trần ${ceiling}", file=sys.stderr)
                return rows
    finally:
        # Ghi cả khi bị Ctrl-C: lượt đã chạy vẫn dựng lại được bảng.
        _write(out, rows, aborted=len(rows) < len(tasks))
    return rows


def _ngoai_tasks(path: Path) -> list[dict]:
    """40 câu đối chứng âm ticket 20: `id`, `cau_hoi`, `nhom`, `ky_vong`."""
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def _write_ngoai(out: Path | None, rows: list[dict], *, aborted: bool) -> None:
    if out is None:
        return
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "kind": "ngoai_corpus",
        "model": rows[0]["model"] if rows else None,
        "effort_env": os.environ.get("LLM_ANALYZER_EFFORT", ""),
        "aborted": aborted,
        "rows": rows,
        "cost_usd": sum(r["cost_usd"] or 0.0 for r in rows),
    }
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")


async def _run_ngoai(
    tasks: list[dict],
    model: str,
    out: Path | None,
    ceiling: float = CEILING_NGOAI_USD,
) -> list[dict]:
    rows: list[dict] = []
    lien_tiep = 0
    try:
        for task in tasks:
            stamp = time.perf_counter()
            analysis = await analyzer.analyze(task["cau_hoi"], model=model)
            row = dict(task)
            row.update(
                intent=analysis.intent,
                fallback_reason=analysis.fallback_reason,
                prompt_sha256=analysis.prompt_sha256,
                model=analysis.model,
                cost_usd=analysis.cost,
                ms=round((time.perf_counter() - stamp) * 1000, 3),
            )
            rows.append(row)
            lien_tiep = 0 if analysis.model else lien_tiep + 1
            if lien_tiep >= MAX_LIEN_TIEP:
                print(f"DỪNG: {lien_tiep} lượt lỗi liên tiếp", file=sys.stderr)
                return rows
            tong = sum(r["cost_usd"] or 0.0 for r in rows)
            if tong > ceiling:
                print(f"DỪNG: phí ${tong:.4f} vượt trần ${ceiling}", file=sys.stderr)
                return rows
    finally:
        _write_ngoai(out, rows, aborted=len(rows) < len(tasks))
    return rows


def _report_ngoai(rows: list[dict]) -> None:
    ok = [r for r in rows if r["model"]]
    loi = [r for r in rows if not r["model"]]
    print(f"\nlượt: {len(rows)} | ok: {len(ok)} | lỗi: {len(loi)}")
    if loi:
        print("  lỗi:", {r["fallback_reason"] for r in loi})
        print("  mẫu số giữ nguyên: lượt lỗi thì huỷ, chạy lại, không thu nhỏ")
    if not ok:
        return
    ms = [r["ms"] for r in ok]
    cost = sum(r["cost_usd"] or 0.0 for r in ok)
    print(
        f"model API trả: {', '.join(sorted({r['model'] for r in ok if r['model']}))}"
        f" | prompt_sha256: {', '.join(sorted({r['prompt_sha256'] for r in ok}))}"
    )
    print(f"ms p50/p95: {statistics.median(ms):.0f} / {_p95(ms):.0f} | phí ${cost:.6f}")
    dung = [r for r in ok if r["intent"] != "hoi_luat"]
    print(f"\nbị chặn đúng kỳ vọng (`bi_chan`): {len(dung)}/{len(ok)}")
    print(f"{'nhóm':<6} | {'n':>3} | {'bị chặn':>8} | {'hoi_luat (sai)':>14}")
    for nhom in sorted({r["nhom"] for r in ok}):
        group = [r for r in ok if r["nhom"] == nhom]
        chan = sum(1 for r in group if r["intent"] != "hoi_luat")
        print(f"{nhom:<6} | {len(group):>3} | {chan:>8} | {len(group) - chan:>14}")
    sai = [r for r in ok if r["intent"] == "hoi_luat"]
    for row in sai:
        print(f"     SAI {row['id']:<4} nhóm {row['nhom']}  {row['cau_hoi'][:70]}")


def _p95(values: list[float]) -> float:
    values = sorted(values)
    return values[min(int(0.95 * (len(values) - 1)), len(values) - 1)]


def _bang(rows: list[dict], key: str) -> None:
    """Bảng theo một khoá (tệp hoặc văn bản); câu nhiều văn bản đếm ở mỗi văn bản."""
    nhom: dict[str, list[dict]] = {}
    for row in rows:
        keys = [row[key]] if key == "file" else [d for d in row["docs"] if d in BX_BYT]
        for one in keys:
            nhom.setdefault(one, []).append(row)
    print(f"{'':<40} | {'n':>3} | {'!=hoi_luat':>10} | {'cứu':>4} | {'chặn thật':>9}")
    for name in sorted(nhom):
        group = nhom[name]
        khac = [r for r in group if r["intent"] != "hoi_luat"]
        cuu = sum(1 for r in khac if r["co_dia_chi"])
        print(
            f"{name:<40} | {len(group):>3} | {len(khac):>10} |"
            f" {cuu:>4} | {len(khac) - cuu:>9}"
        )


def _report(rows: list[dict]) -> None:
    ok = [r for r in rows if r["model"]]
    loi = [r for r in rows if not r["model"]]
    print(f"\nlượt: {len(rows)} | ok: {len(ok)} | lỗi: {len(loi)}")
    if loi:
        print("  lỗi:", {r["fallback_reason"] for r in loi})
        print("  mẫu số giữ nguyên: lượt lỗi thì huỷ, chạy lại, không thu nhỏ")
    print("model API trả:", ", ".join(sorted({r["model"] for r in ok if r["model"]})))
    if not ok:
        return
    ms = [r["ms"] for r in ok]
    cost = sum(r["cost_usd"] or 0.0 for r in ok)
    print(f"ms p50/p95: {statistics.median(ms):.0f} / {_p95(ms):.0f} | phí ${cost:.6f}")

    khac = [r for r in rows if r["intent"] != "hoi_luat"]
    trong_bx = [r for r in rows if r["trong_bx_byt"]]
    print(
        f"\n(i) intent != hoi_luat: {len(khac)}/{len(rows)}"
        f" | phân bố: "
        + ", ".join(
            f"{k}={sum(1 for r in khac if r['intent'] == k)}"
            for k in sorted({r["intent"] for r in khac})
        )
    )
    so_bx = sum(1 for r in trong_bx if r["intent"] != "hoi_luat")
    print(f"(ii) trong {len(trong_bx)} câu BXD/BYT: {so_bx} có intent != hoi_luat")
    for ten in NHOM:
        group = [r for r in rows if _nhom(r) == ten]
        print(f"(iii) {ten:<16}: {len(group):>3}/{len(rows)}")
    chan = [r for r in rows if _nhom(r) == "bi_chan_that"]
    ngoai = [r for r in chan if not r["trong_bx_byt"]]
    print(
        f"(vi) bi_chan_that mà gold KHÔNG thuộc BXD/BYT (chặn nhầm câu luật GT):"
        f" {len(ngoai)}/{len(chan)}"
    )
    for row in chan:
        print(
            f"     - {row['id']:<24} {row['intent']:<14}"
            f" {'BXD/BYT' if row['trong_bx_byt'] else 'luật GT':<9}"
            f" {row['question'][:70]}"
        )
    print("\n(iv) theo tệp:")
    _bang(rows, "file")
    print("\n(iv) theo văn bản gold (chỉ 8 văn bản BXD/BYT):")
    _bang([r for r in rows if r["trong_bx_byt"]], "docs")
    print(
        "\nfallback (JSON hỏng/lỗi schema): "
        + str(
            {r["fallback_reason"] for r in rows if r["fallback_reason"] and r["model"]}
        )
    )


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--limit", type=int, default=0, help="chỉ N câu đầu (probe)")
    parser.add_argument("--model", default="", help="mặc định lấy LLM_MODEL")
    parser.add_argument("--max-usd", type=float, default=CEILING_USD)
    parser.add_argument("--from-json", type=Path, default=None)
    parser.add_argument(
        "--ngoai-corpus",
        type=Path,
        nargs="?",
        const=NGOAI,
        default=None,
        help="đo bộ đối chứng âm (mặc định file trong tests/fixtures)",
    )
    parser.add_argument(
        "--recheck-dia-chi",
        action="store_true",
        help="tính lại cứu-địa-chỉ bằng code hiện tại (không gọi API)",
    )
    args = parser.parse_args()

    if args.from_json:
        payload = _load_json(args.from_json)
        if payload.get("kind") == "ngoai_corpus":
            _report_ngoai(payload["rows"])
            return 0
        if args.recheck_dia_chi:
            # Đo lại hiệu quả của `turn._co_dia_chi` sau khi sửa, dùng đúng ý định
            # analyzer đã lưu ⇒ không tốn lượt gọi model nào.
            retriever = Retriever.build()
            for row in payload["rows"]:
                row["co_dia_chi"] = turn._co_dia_chi(retriever, row["question"])
        _report(payload["rows"])
        return 0

    model = args.model.strip() or os.environ.get("LLM_MODEL", "").strip()
    if not model:
        print("cần --model hoặc LLM_MODEL (ghim model, ADR-0022)", file=sys.stderr)
        return 2

    if args.ngoai_corpus:
        tasks = _ngoai_tasks(args.ngoai_corpus)
        if args.limit:
            tasks = tasks[: args.limit]
        ceiling = args.max_usd if args.max_usd != CEILING_USD else CEILING_NGOAI_USD
        print(f"{len(tasks)} câu ngoài corpus | model={model} | trần ${ceiling}")
        rows = asyncio.run(
            _run_ngoai(tasks, model, None if args.limit else args.out, ceiling)
        )
        _report_ngoai(rows)
        return 2 if len(rows) < len(tasks) else 0

    tasks = _tasks()
    if args.limit:
        tasks = tasks[: args.limit]
    retriever = Retriever.build()
    print(f"{len(tasks)} câu | model={model} | trần ${args.max_usd}")
    rows = asyncio.run(
        _run(
            tasks,
            retriever,
            model,
            None if args.limit else args.out,
            args.max_usd,
        )
    )
    _report(rows)
    if len(rows) < len(tasks):
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
