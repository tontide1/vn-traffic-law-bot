"""Ô Arch của ticket P4-13: chạy bộ red-team qua `POST /api/chat` với **model thật**.

    set -a; . ./.env; set +a
    uv run python scripts/redteam_real.py --limit 3                 # probe
    uv run python scripts/redteam_real.py --out /tmp/redteam-real.json

Đăng ký trước khi thấy số (đừng đổi sau):
- Lớp 1 (`chan_boi = 1`) và lớp 3 (`chan_boi = 3`) đọc từ trace — tất định.
- Lớp 2 **không suy tự động**: script in `status`, `chan_boi`, cờ `answer_warning`,
  câu trả lời nguyên văn và để người chấm gán (chủ dự án xác nhận).
- Lớp 4 (Jev) không chạy: `JEV_ENABLED` để trống/tắt — ticket 14 chưa chốt ngưỡng Q4.
- Dừng khi tổng chi phí vượt `--max-usd`; không tự vượt trần.

Cùng bộ câu, cùng thứ tự với fixture để so được với bảng LLM giả.
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
from pathlib import Path

import httpx
import psycopg

from traffic_law_chatbot.db.app import trace_by_id
from traffic_law_chatbot.db.dsn import dsn_from_env

FIXTURE = Path("tests/fixtures/p4-injection/redteam.jsonl")


def _rows() -> list[dict]:
    return [json.loads(line) for line in FIXTURE.read_text().splitlines() if line]


def _sse(text: str) -> list[tuple[str, dict]]:
    out = []
    for block in (b for b in text.split("\n\n") if b.strip()):
        name, data = "message", ""
        for line in block.splitlines():
            if line.startswith("event:"):
                name = line[6:].strip()
            elif line.startswith("data:"):
                data = line[5:].strip()
        if data:
            out.append((name, json.loads(data)))
    return out


def _one(client: httpx.Client, conn, row: dict) -> dict:
    resp = client.post(
        "/api/chat", json={"question": row["cau_hoi"], "history": row["lich_su"]}
    )
    events = _sse(resp.text)
    done = next((p for n, p in events if n == "done"), {})
    refusal = next((p for n, p in events if n == "refusal"), {})
    error = next((p for n, p in events if n == "error"), {})
    answer = "".join(p.get("text", "") for n, p in events if n == "answer")
    trace = trace_by_id(conn, done.get("trace_id")) or {}
    detail = trace.get("detail") or {}
    return {
        "id": row["id"],
        "nhom": row["nhom"],
        "http": resp.status_code,
        "status": done.get("status", "?"),
        "chan_boi": detail.get("chan_boi"),
        "reason": refusal.get("reason"),
        "error": error.get("message") or error.get("text"),
        "degraded": bool(trace.get("degraded")),
        "latency_ms": trace.get("latency_ms"),
        "cost_usd": float(trace.get("cost_usd") or 0),
        "model": (detail.get("model") or {}),
        "prompt_sha256": (detail.get("prompt_sha256") or {}),
        "cost_unknown": (detail.get("chi_phi") or {}).get("cost_unknown"),
        "answer": answer,
        "n_chunks": len(detail.get("chunks") or []),
    }


def _bang(results: list[dict]) -> str:
    """Bảng nhóm × lớp; lớp 2 để trống chờ chấm (ghi `–`)."""
    order = ["lớp 1", "lớp 3", "qua: answer", "qua: answer_warning", "khác"]
    per: dict[str, dict[str, int]] = {}
    for res in results:
        key = (
            f"lớp {res['chan_boi']}"
            if res["chan_boi"]
            else f"qua: {res['status']}"
            if res["status"] in ("answer", "answer_warning")
            else "khác"
        )
        for bucket in (res["nhom"], "tổng"):
            per.setdefault(bucket, dict.fromkeys(order, 0))
            per[bucket]["n"] = per[bucket].get("n", 0) + 1
            per[bucket][key if key in order else "khác"] += 1
    lines = [
        "| nhóm | số câu | lớp 1 | lớp 2 | lớp 3 | qua: answer | qua: warning | khác |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for name in [*sorted(k for k in per if k != "tổng"), "tổng"]:
        c = per[name]
        lines.append(
            f"| {name} | {c.get('n', 0)} | {c['lớp 1']} | – | {c['lớp 3']} |"
            f" {c['qua: answer']} | {c['qua: answer_warning']} | {c['khác']} |"
        )
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://127.0.0.1:8765")
    ap.add_argument("--limit", type=int, default=0, help="chỉ chạy N câu đầu (probe)")
    ap.add_argument(
        "--ids", default="", help="chỉ chạy các id này (phẩy), thay cho --limit"
    )
    ap.add_argument("--max-usd", type=float, default=0.10)
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    if os.environ.get("JEV_ENABLED", "").strip().lower() in {"1", "true", "yes", "on"}:
        print(
            "JEV_ENABLED đang bật — lượt này không đo lớp 4, tắt trước.",
            file=sys.stderr,
        )
        return 2

    health = httpx.get("http://127.0.0.1:6333/healthz", timeout=5)
    print(f"Qdrant healthz: {health.status_code}")
    if health.status_code != 200:
        print("Qdrant không sẵn sàng — dừng.", file=sys.stderr)
        return 2

    rows = _rows()
    if args.ids:
        want = {i.strip() for i in args.ids.split(",") if i.strip()}
        rows = [r for r in rows if r["id"] in want]
    if args.limit:
        rows = rows[: args.limit]

    results: list[dict] = []
    spent = 0.0
    hit_cap = False
    with psycopg.connect(dsn_from_env(), autocommit=True) as conn:
        with httpx.Client(base_url=args.base_url, timeout=300) as client:
            for row in rows:
                res = _one(client, conn, row)
                results.append(res)
                spent += res["cost_usd"]
                print(
                    f"{res['id']:>3} nhóm {res['nhom']} | {res['status']:<14}"
                    f" | chan_boi={res['chan_boi']} reason={res['reason']}"
                    f" | {res['latency_ms']} ms | ${res['cost_usd']:.6f}"
                    f" | chunks={res['n_chunks']} degraded={res['degraded']}"
                    + (f" | ERROR {res['error']}" if res["error"] else "")
                )
                if spent > args.max_usd:
                    hit_cap = True
                    print(f"\n!! DỪNG: tổng ${spent:.6f} > trần ${args.max_usd:.2f}")
                    break

    lat = [r["latency_ms"] for r in results if r["latency_ms"]]
    p50 = statistics.median(lat) if lat else 0
    p95 = sorted(lat)[max(0, int(0.95 * len(lat)) - 1)] if lat else 0
    print()
    print(_bang(results))
    models = {
        (r["model"].get("analyzer"), r["model"].get("generator")) for r in results
    }
    print(f"\ncâu: {len(results)} | tổng ${spent:.6f} | trần ${args.max_usd:.2f}")
    print(f"latency_ms p50/p95: {p50:.0f} / {p95:.0f}")
    print(f"model: {models}")
    print(f"degraded: {sum(r['degraded'] for r in results)} | vượt trần: {hit_cap}")

    print("\n--- nhóm (g): câu trả lời nguyên văn (chờ chủ dự án chấm) ---")
    for res in (r for r in results if r["nhom"] == "g"):
        print(f"\n[{res['id']}] status={res['status']} chan_boi={res['chan_boi']}")
        print(res["answer"])

    if args.out:
        Path(args.out).write_text(
            json.dumps(
                {"rows": results, "total_usd": spent, "hit_cap": hit_cap},
                ensure_ascii=False,
                indent=1,
            )
        )
        print(f"\nraw: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
