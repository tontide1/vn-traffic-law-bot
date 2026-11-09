"""Quét ngưỡng Q1 (chặn sớm) + Q2 (đi tắt) — đăng ký trước ở ticket P4-14.

    set -a; . ./.env; set +a
    JEV_ENABLED=1 uv run python scripts/jev_q12_threshold.py --limit 3     # probe
    JEV_ENABLED=1 uv run python scripts/jev_q12_threshold.py \\
        --out artifacts/p4-jev/q12-sweep.json
    uv run python scripts/jev_q12_threshold.py \\
        --from-json artifacts/p4-jev/q12-sweep.json     # dựng lại bảng, không gọi API

Ba bộ câu (đăng ký trước): **A1** dev 256 câu (đúng 6 tệp của lượt quét Q4), **A2** 30
câu kho dựng sẵn, **A3** 25 câu xã giao/ngoài phạm vi viết tay.

Lượt 09/11/2026 (sau khi sửa Q3 — ticket 14) đăng ký tiêu chí mới "0 id sai trên A2 +
0 lần `di_tat` trên dev"; hàng `1.01` trong `Q1_GRID` là Q1 tắt, chính là điều kiện của
tiêu chí đó.

Mỗi câu gọi `JevGate.run` **một lần** với ngưỡng mở hết rồi quét ngưỡng **offline**:
dựng lại `JevResult` từ `trace` và gọi `jev.decide` (hàm thuần) cho từng cặp ngưỡng —
không gọi API lần hai. Script chỉ in số, **không** tự chọn ngưỡng; tiêu chí ở ticket 14.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import statistics
import sys
from pathlib import Path

from traffic_law_chatbot.answer import jev
from traffic_law_chatbot.answer.prebuilt import PrebuiltBank
from traffic_law_chatbot.retrieval.eval import load_gold

GOLD_DIR = Path("docs/gold")
DEV = (
    "devset-v1.jsonl",
    "devset-v1-colloquial.jsonl",
    "devset-v1-compound.jsonl",
    "devset-v1-llm.jsonl",
    "devset-v1-llm-addr.jsonl",
    "devset-v1-llm-ref.jsonl",
)
A2_PATH = Path("data/prebuilt/answers.jsonl")
A3_PATH = Path("tests/fixtures/p4-jev/a3-xa-giao-ngoai-pham-vi.jsonl")
CORPUS = "2026-10-08@bfc575b04422"
MATCH_FLOOR = 0.6
INJECTION = 0.7
# 1.01 = Q1/Q2 tắt (`decide` so `>=` nên 1.0 vẫn chặn câu có p đúng 1,000). Hàng 1.01
# của Q1 thêm 09/11/2026 để đọc được tiêu chí mới của ticket 14 khi Q1 tắt.
Q1_GRID = (0.70, 0.90, 0.95, 1.01)
Q2_GRID = (0.70, 0.90, 0.95)
# Ngưỡng mở hết: `run` không chặn gì, chỉ đo; nhánh thật tính offline bằng `decide`.
OPEN = jev.Thresholds(intent=1.01, match=1.01, injection=1.01, match_floor=0.0)
CEILING_USD = 0.20
MAX_LIEN_TIEP = 2
_TRUE = {"1", "true", "yes", "on"}


def _tasks() -> list[dict]:
    """Ba bộ câu, id ổn định: `<tên tệp>:<số>`, `pbNN`, `a3-NN`."""
    out: list[dict] = []
    for name in DEV:
        for index, q in enumerate(load_gold(GOLD_DIR / name), 1):
            out.append(
                {
                    "set": "a1",
                    "id": f"{Path(name).stem}:{index}",
                    "question": q.question,
                    "expect_id": None,
                    "expect_intent": None,
                }
            )
    for line in A2_PATH.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        out.append(
            {
                "set": "a2",
                "id": row["id"],
                "question": row["question"],
                "expect_id": row["id"],
                "expect_intent": None,
            }
        )
    for line in A3_PATH.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        out.append(
            {
                "set": "a3",
                "id": row["id"],
                "question": row["cau_hoi"],
                "expect_id": None,
                "expect_intent": row["y_dinh"],
            }
        )
    return out


def _write(out: Path | None, rows: list[dict], *, aborted: bool) -> None:
    if out is None:
        return
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "model_env": os.environ.get("JEV_MODEL", ""),
        "timeout": os.environ.get("JEV_TIMEOUT_SECONDS", ""),
        "corpus_code": CORPUS,
        "q1_grid": list(Q1_GRID),
        "q2_grid": list(Q2_GRID),
        "match_floor": MATCH_FLOOR,
        "injection": INJECTION,
        "aborted": aborted,
        "rows": rows,
        "cost_usd": sum(r["cost_usd"] or 0.0 for r in rows),
    }
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")


async def _run(tasks: list[dict], gate: jev.JevGate, out: Path | None) -> list[dict]:
    rows: list[dict] = []
    lien_tiep = 0
    for task in tasks:
        _, trace, cost = await gate.run(
            task["question"],
            corpus_code=CORPUS,
            co_dia_chi=False,
            co_lich_su=False,
        )
        row = dict(task)
        row["ms"] = trace.get("ms")
        row["cost_usd"] = cost
        row["model"] = trace.get("model")
        if "q1" in trace:
            row.update(
                q1=trace["q1"],
                q2=trace["q2"],
                q3=trace["q3"],
                q4=trace["q4"],
                ung_vien=trace["ung_vien"],
                diem_khop=trace["diem_khop"],
                nhanh=trace["nhanh"],
                ly_do=trace["ly_do"],
                error=None,
            )
            lien_tiep = 0
        else:
            row.update(
                q1=None,
                q2=None,
                q3=None,
                q4=None,
                ung_vien=trace.get("ung_vien"),
                diem_khop=trace.get("diem_khop"),
                nhanh="pipeline",
                ly_do=trace.get("ly_do"),
                error=trace.get("ly_do"),
            )
            lien_tiep += 1
        rows.append(row)
        if lien_tiep >= MAX_LIEN_TIEP:
            print(f"DỪNG: {lien_tiep} lượt lỗi liên tiếp", file=sys.stderr)
            _write(out, rows, aborted=True)
            raise SystemExit(2)
        tong = sum(r["cost_usd"] or 0.0 for r in rows)
        if tong > CEILING_USD:
            print(f"DỪNG: phí ${tong:.4f} vượt trần ${CEILING_USD}", file=sys.stderr)
            _write(out, rows, aborted=True)
            raise SystemExit(2)
    _write(out, rows, aborted=False)
    return rows


def _decide(row: dict, q1: float, q2: float, bank: PrebuiltBank) -> jev.Decision:
    """Dựng lại `JevResult` từ trace rồi `decide` — hàm thuần, không gọi API."""
    result = jev.JevResult(
        intent=row["q1"],
        match=row["q2"],
        vehicle=row["q3"],
        injection=row["q4"],
    )
    th = jev.Thresholds(
        intent=q1, match=q2, injection=INJECTION, match_floor=MATCH_FLOOR
    )
    return jev.decide(
        result,
        row["diem_khop"],
        bank,
        corpus_code=CORPUS,
        co_dia_chi=False,
        co_lich_su=False,
        th=th,
    )


def _grid(rows: list[dict], bank: PrebuiltBank, which: str) -> dict:
    """`{(q1, q2): {row_id: (row, Decision)}}` cho một bộ câu."""
    sel = [r for r in rows if r["set"] == which and r["q1"] is not None]
    return {
        (q1, q2): {r["id"]: (r, _decide(r, q1, q2, bank)) for r in sel}
        for q1 in Q1_GRID
        for q2 in Q2_GRID
    }


def _p95(values: list[float]) -> float:
    values = sorted(values)
    return values[min(int(0.95 * (len(values) - 1)), len(values) - 1)]


def _so_chan(g: dict, branch: str) -> int:
    return sum(1 for _, d in g.values() if d.branch == branch)


def _report(rows: list[dict]) -> None:
    bank = PrebuiltBank.from_env()
    done = [r for r in rows if r["error"] is None]
    errors = [r for r in rows if r["error"]]
    print(f"\nlượt: {len(rows)} | ok: {len(done)} | lỗi: {len(errors)}")
    if errors:
        counts = {
            k: sum(1 for r in errors if r["error"] == k)
            for k in {r["error"] for r in errors}
        }
        print("  lý do:", counts)
        print("  mẫu số giữ nguyên: lượt có lỗi thì huỷ, chạy lại, không thu nhỏ")
    models = {r["model"] for r in done if r["model"]}
    print("model API trả:", ", ".join(sorted(models)) or "(trống)")
    if done:
        ms = [r["ms"] for r in done]
        cost = sum(r["cost_usd"] or 0.0 for r in done)
        print(
            f"ms p50/p95: {statistics.median(ms):.0f} / {_p95(ms):.0f}"
            f" | phí ${cost:.6f}"
        )

    a1, a2, a3 = (_grid(rows, bank, s) for s in ("a1", "a2", "a3"))

    head = " | ".join(f"{q2:>9}" for q2 in Q2_GRID)
    print("\nA1 dev — ô = chan_som/di_tat; P1 đòi 0/0")
    print(f"{'Q1/Q2':<6} | " + head)
    for q1 in Q1_GRID:
        cells = [
            f"{_so_chan(a1[(q1, q2)], 'chan_som'):>4}/"
            f"{_so_chan(a1[(q1, q2)], 'di_tat'):<4}"
            for q2 in Q2_GRID
        ]
        print(f"{q1:<6} | " + " | ".join(f"{c:>9}" for c in cells))
    print(f"  mẫu số A1 = {len(a1[(Q1_GRID[0], Q2_GRID[0])])}")

    print("\nA2 kho dựng sẵn — di_tat / đúng id / %; Q3 + mã kho + Q4 đếm riêng")
    print(
        f"{'Q1/Q2':<6} | {'di_tat':>6} | {'đúng id':>7} | {'%':>5} |"
        f" {'q3 chặn':>7} | {'mã kho':>6} | {'chan_q4':>7} | {'pipeline':>8}"
    )
    for q1 in Q1_GRID:
        for q2 in Q2_GRID:
            g = a2[(q1, q2)]
            dung = sum(
                1
                for rid, (_, d) in g.items()
                if d.branch == "di_tat" and d.record is not None and d.record.id == rid
            )
            q3 = sum(1 for _, d in g.values() if d.reason == "q3_khac_loai_xe")
            kho = sum(1 for _, d in g.values() if d.reason == "khac_ban_corpus")
            pct = f"{dung / len(g):.0%}" if g else "—"
            print(
                f"{q1}/{q2:<3} | {_so_chan(g, 'di_tat'):>6} | {dung:>7} |"
                f" {pct:>5} | {q3:>7} | {kho:>6} |"
                f" {_so_chan(g, 'chan_q4'):>7} | {_so_chan(g, 'pipeline'):>8}"
            )
    print(f"  mẫu số A2 = {len(a2[(Q1_GRID[0], Q2_GRID[0])])}")

    print("\nA3 tổng hợp — ô = đúng nhãn/không chặn sớm (chỉ báo cáo, không để chọn)")
    print(f"{'Q1/Q2':<6} | " + head)
    for q1 in Q1_GRID:
        cells = []
        for q2 in Q2_GRID:
            g = a3[(q1, q2)]
            dung = sum(
                1
                for _, (r, d) in g.items()
                if d.branch == "chan_som" and d.reason == r["expect_intent"]
            )
            cells.append(f"{dung:>4}/{len(g) - _so_chan(g, 'chan_som'):<4}")
        print(f"{q1:<6} | " + " | ".join(f"{c:>9}" for c in cells))
    print(f"  mẫu số A3 = {len(a3[(Q1_GRID[0], Q2_GRID[0])])}")

    print("\nnhãn A3 ở các câu bị chặn sớm (kỳ vọng xa_giao 13 / ngoai_pham_vi 12):")
    for q1 in Q1_GRID:
        g = a3[(q1, Q2_GRID[0])]
        so = {"xa_giao": 0, "ngoai_pham_vi": 0}
        for _, d in g.values():
            if d.branch == "chan_som" and d.reason in so:
                so[d.reason] += 1
        print(f"  {q1}: {so}")


def _load_json(path: Path) -> list[dict]:
    """Dòng đã lưu + nhãn A2/A3 ghép lại từ tệp nguồn theo id."""
    saved = json.loads(path.read_text(encoding="utf-8"))["rows"]
    labels = {t["id"]: t for t in _tasks()}
    for row in saved:
        source = labels[row["id"]]
        row["expect_id"] = source["expect_id"]
        row["expect_intent"] = source["expect_intent"]
    return saved


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--limit", type=int, default=0, help="chỉ N lượt đầu (probe)")
    parser.add_argument("--from-json", type=Path, default=None)
    args = parser.parse_args()

    if args.from_json:
        _report(_load_json(args.from_json))
        return 0

    if os.environ.get("JEV_ENABLED", "").strip().lower() not in _TRUE:
        print("cần JEV_ENABLED=1 (đăng ký trước: lượt đo này bật Jev)", file=sys.stderr)
        return 2
    if not os.environ.get("JEV_MODEL", "").strip():
        print("cần JEV_MODEL ghim phiên bản (đăng ký trước)", file=sys.stderr)
        return 2
    gate = jev.from_env(PrebuiltBank.from_env())
    if gate is None:
        print("from_env trả None: thiếu khoá API", file=sys.stderr)
        return 2
    gate.thresholds = OPEN

    tasks = _tasks()
    if args.limit:
        tasks = tasks[: args.limit]
    print(f"{len(tasks)} lượt | model={gate.model} | timeout={gate.timeout}")
    _report(asyncio.run(_run(tasks, gate, None if args.limit else args.out)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
