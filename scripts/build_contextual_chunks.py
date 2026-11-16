"""Arm A9 contextual retrieval — LLM viết bồi cảnh cho từng chunk A0 (P10-05).

Đặc tả đăng ký trước: ADR-0033 §1 (A9) + addendum B7; ticket
`.scratch/p10-evaluation/issues/05-a9-contextual-arm.md`.

    export OPENROUTER_API_KEY=$(docker exec vn-traffic-law-bot-api-1 \\
        printenv OPENROUTER_API_KEY)

    # 1) probe 100 chunk — đo `usage.cost` thật, ngoại suy, in bảng, ghi probe.json
    uv run python scripts/build_contextual_chunks.py probe --out <ART> --limit 100

    # 2) phần còn lại của 3.190 chunk + dựng `chunks.jsonl` của arm
    uv run python scripts/build_contextual_chunks.py all --out <ART>

    # 3) dựng lại **từ cache**, không gọi API — phải ra byte-identical
    uv run python scripts/build_contextual_chunks.py materialize --out <ART>

Bốn quyết định không mở lại:

- Model **ghim** hằng `MODEL`, không đọc `LLM_MODEL` sống (env `LLM_MODEL` của app là
  model sản phẩm, đổi được từ `.env`; lượt đo phải tái lập được con số đã công bố),
  effort `EFFORT`, trần `MAX_TOKENS`, một lần thử lại. Lỗi/timeout/rỗng ⇒ text trần,
  đếm `ctx_failed`.
  Trần là **2048**, không phải 96 như bản đăng ký đầu: OpenRouter tính token thinking
  **vào** `max_tokens`, nên `low` + 96 trả `content` rỗng ở 100 % lượt (ADR-0033
  addendum B13, chủ dự án duyệt 16/11/2026). `effort` giữ nguyên `low`.
- Prompt đóng băng ở `docs/prompts/a9-contextual.md`; sha256 của tệp đi vào **từng**
  dòng cache và vào khoá cache `(chunk_id, prompt_hash)` ⇒ đổi prompt là cache miss
  toàn bộ, không có dòng cũ nào bị trộn vào kết quả mới.
- Cache `context.jsonl` là **artifact**: một dòng một lần gọi, có `model` thật của
  nhà cung cấp, `cost`, `prompt_hash`, ngày. Chạy lại chỉ gọi chunk chưa có dòng `ok`.
- `text` của chunk A9 = `bồi cảnh + "\\n\\n" + text A0`, nên **BM25 và dense cùng đọc
  bồi cảnh** (cả hai token hoá `chunk["text"]`). `header`/`body` giữ nguyên A0 để
  `chunk_index.apply_status` lúc đọc lại dựng `text` y hệt khi phải cắt dòng bãi bỏ
  (A0 đã áp trạng thái nên lần đọc sau không cắt dòng nào — đo `trimmed = 0`).

A9 **không tái lập từng bit ở bước LLM** (model có thể trả câu khác cho cùng prompt);
cái tái lập được là artifact **từ cache** qua lệnh `materialize`.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import shutil
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from typing import Callable, Sequence

from traffic_law_chatbot.answer import llm
from traffic_law_chatbot.corpus import build
from traffic_law_chatbot.corpus.embed_tokenizer import count_tokens
from traffic_law_chatbot.retrieval.chunk_file import CHUNKS_FILENAME, read_chunks
from traffic_law_chatbot.retrieval.eval import percentile

__all__ = [
    "COST_CAP_USD",
    "CACHE_NAME",
    "MAX_TOKENS",
    "MODEL",
    "PROMPT_PATH",
    "StopRun",
    "build_rows",
    "cache_key",
    "contextual_text",
    "load_cache",
    "main",
    "materialize",
    "payload_for",
    "prompt_hash",
    "run",
    "user_content",
]

REPO_ROOT = Path(__file__).resolve().parents[1]
A0_DIR = build.COMMITTED
PROMPT_PATH = REPO_ROOT / "docs" / "prompts" / "a9-contextual.md"

# Model **ghim**: ADR-0033 §1. Không đọc `LLM_MODEL` — đó là model sản phẩm, đổi được.
MODEL = "deepseek/deepseek-v4.1-flash-1017"
# `reasoning.effort` thấp nhất còn thinking của OpenRouter (enum, không phải số); đo
# 31/10/2026: `low` ≈ 600–800 token thinking, `none` = 0 token. Trần `MAX_TOKENS` tính
# **cả** token thinking (đo 16/11/2026), nên trần phải rộng hơn phần thinking: bản đăng
# ký đầu ghi 96 và mọi lượt trả `content` rỗng ⇒ ADR-0033 addendum B13 nâng lên 2048,
# effort giữ `low` (đó là tham số định nghĩa arm, trần chỉ là van chi phí).
EFFORT = "low"
MAX_TOKENS = 2048
# Một lần thử lại (ticket 05): 2 lần gọi tối đa cho một chunk.
RETRIES = 1

CACHE_NAME = "context.jsonl"
PROBE_NAME = "probe.json"
REPORT_NAME = "report.json"
PROMPT_COPY_NAME = "prompt.md"

# 3.190 chunk A0 (ADR-0033 §1). Ngoại suy của probe nhân với số này.
EXPECTED_CHUNKS = 3190
# Trần chi phí đăng ký trước cho cả arm (ADR-0033 addendum B7): ước tính $0,638 cho
# 3.190 chunk + 20 % dự phòng. Vượt trần ⇒ dừng, báo chủ dự án, không tự chạy tiếp.
COST_CAP_USD = 0.64

# Arm chỉ được khác `chunks.jsonl` so với A0 (ADR-0033 §5): copy byte-identical.
SHARED_FILES = (
    "cleaning_log.jsonl",
    "documents.jsonl",
    "provisions.jsonl",
    "relations.jsonl",
    "sources.sha256",
)


class StopRun(RuntimeError):
    """Lý do phải dừng lượt chạy: hết credit/khoá (401/402) hoặc chạm trần chi phí."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def prompt_hash(text: str) -> str:
    """sha256 của đúng văn bản prompt đã gửi — vào khoá cache từng dòng."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def cache_key(chunk_id: str, digest: str) -> str:
    """Khoá cache = `(chunk_id, prompt_hash)`; `\\x1f` không xuất hiện trong ID."""
    return f"{chunk_id}\x1f{digest}"


def _position(chunk: dict) -> str:
    """Vị trí pháp lý của chunk cho phần "Vị trí" của prompt."""
    parts: list[str] = []
    header_lines = [line for line in chunk["header"].splitlines() if line.strip()]
    if len(header_lines) > 1:
        parts.append(header_lines[1])
    elif header_lines:
        parts.append(header_lines[0])
    for field, title in (("chapter", "chapter_title"), ("section", "section_title")):
        if chunk.get(field):
            raw = f"{chunk[field]} — {chunk.get(title) or ''}"
            parts.append(raw.strip(" —"))
    return "\n".join(parts)


def user_content(chunk: dict, doc_label: str) -> str:
    """Phần người dùng của prompt: nhãn văn bản + vị trí + text chunk."""
    return (
        f"Văn bản: {doc_label} ({chunk['doc_id']})\n"
        f"Vị trí: {_position(chunk)}\n"
        f"Đoạn trích:\n{chunk['text']}"
    )


def payload_for(chunk: dict, doc_label: str, prompt: str) -> dict:
    """Payload `/chat/completions`: model/effort/trần là hằng, không đọc env."""
    return {
        "model": MODEL,
        "max_tokens": MAX_TOKENS,
        "reasoning": {"effort": EFFORT},
        "messages": [
            {"role": "system", "content": prompt},
            {"role": "user", "content": user_content(chunk, doc_label)},
        ],
    }


def http_call(payload: dict) -> dict:
    """Gọi OpenRouter thật; trả `{text, model, cost, usage}` (như `llm.Completion`)."""
    resp = asyncio.run(llm.chat_completion(**payload))
    usage = resp.get("usage") or {}
    return {
        "text": (resp["choices"][0]["message"].get("content") or "").strip(),
        "model": resp.get("model"),
        "cost": usage.get("cost"),
        "usage": {
            "prompt_tokens": usage.get("prompt_tokens"),
            "completion_tokens": usage.get("completion_tokens"),
            "reasoning_tokens": (usage.get("completion_tokens_details") or {}).get(
                "reasoning_tokens"
            ),
            "finish_reason": resp["choices"][0].get("finish_reason"),
        },
    }


def _call_with_retry(payload: dict, call: Callable[[dict], dict]) -> dict:
    """Một lần thử lại cho lỗi phía nguồn; 401/402 dừng ngay, không thử lại."""
    attempt = 0
    while True:
        try:
            return call(payload)
        except llm.LLMHTTPError as exc:
            if exc.status_code in (401, 402):
                raise StopRun(
                    f"HTTP {exc.status_code}: hết credit hoặc khoá sai — dừng ngay"
                ) from exc
            if attempt >= RETRIES or not llm.is_fallback_error(exc):
                raise
        except Exception as exc:
            if attempt >= RETRIES or not llm.is_fallback_error(exc):
                raise
        attempt += 1


def load_cache(path: Path) -> dict[str, dict]:
    """Cache `{cache_key: dòng}`; một `chunk_id` có nhiều dòng theo prompt_hash."""
    if not path.exists():
        return {}
    cache: dict[str, dict] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        cache[row["key"]] = row
    return cache


def _append(path: Path, row: dict) -> None:
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def _pending(chunks: Sequence[dict], cache: dict[str, dict], digest: str) -> list[dict]:
    """Chunk chưa có dòng `ok` cho đúng prompt_hash hiện tại."""
    return [
        chunk
        for chunk in chunks
        if not (cache.get(cache_key(chunk["chunk_id"], digest)) or {}).get("ok")
    ]


def _attempt(
    chunk: dict,
    labels: dict[str, str],
    prompt: str,
    digest: str,
    day: str,
    call: Callable[[dict], dict],
) -> dict:
    """Một chunk: gọi (một lần thử lại) rồi trả **dòng cache**; `StopRun` ném ra."""
    label = labels.get(chunk["doc_id"], chunk["doc_id"])
    row: dict = {
        "key": cache_key(chunk["chunk_id"], digest),
        "chunk_id": chunk["chunk_id"],
        "prompt_hash": digest,
        "date": day,
        "requested_model": MODEL,
        "effort": EFFORT,
        "max_tokens": MAX_TOKENS,
    }
    try:
        result = _call_with_retry(payload_for(chunk, label, prompt), call)
    except StopRun:
        raise
    except Exception as exc:  # lỗi/timeout/rỗng ⇒ text trần, đếm ctx_failed
        error = f"{type(exc).__name__}: {exc}"[:300]
        return {**row, "ok": False, "context": "", "error": error}
    context = result["text"]
    return {
        **row,
        "ok": bool(context),
        "context": context,
        "model": result.get("model"),
        "cost": result.get("cost"),
        "usage": result.get("usage"),
    }


def _tally(
    stats: dict, row: dict, cache: dict[str, dict], cache_path: Path
) -> None:
    """Ghi một dòng cache ngay (resume được) và cộng số đo."""
    _append(cache_path, row)
    cache[row["key"]] = row
    stats["called"] += 1
    stats["failed" if not row["ok"] else "ok"] += 1
    stats["spent_usd"] += row.get("cost") or 0.0


def _new_stats(cache: dict[str, dict]) -> dict:
    spent = sum(row.get("cost") or 0.0 for row in cache.values())
    return {
        "called": 0,
        "ok": 0,
        "failed": 0,
        "spent_usd": spent,
        "stopped": None,
    }


def _over_cap(stats: dict) -> str | None:
    if stats["spent_usd"] > COST_CAP_USD:
        return (
            f"tổng chi phí ${stats['spent_usd']:.4f} vượt trần "
            f"${COST_CAP_USD:.2f} — dừng"
        )
    return None


def run(
    chunks: Sequence[dict],
    labels: dict[str, str],
    *,
    prompt: str,
    cache: dict[str, dict],
    cache_path: Path,
    call: Callable[[dict], dict],
    limit: int | None = None,
    today: str | None = None,
) -> dict:
    """Gọi tuần tự những chunk còn thiếu, ghi cache từng dòng; trả số đo lượt chạy.

    `cache` được cập nhật tại chỗ. `limit` cắt số chunk **cần gọi** (probe 100 chunk
    đầu). Dừng ngay khi `StopRun` (401/402) hoặc khi tổng chi phí vượt `COST_CAP_USD`.
    """
    digest = prompt_hash(prompt)
    todo = _pending(chunks, cache, digest)
    if limit is not None:
        todo = todo[:limit]
    day = today or date.today().isoformat()
    stats = _new_stats(cache)
    for chunk in todo:
        try:
            row = _attempt(chunk, labels, prompt, digest, day, call)
        except StopRun as exc:
            stats["stopped"] = exc.reason
            break
        _tally(stats, row, cache, cache_path)
        stopped = _over_cap(stats)
        if stopped:
            stats["stopped"] = stopped
            break
    stats["remaining"] = len(todo) - stats["called"]
    return stats


def run_parallel(
    chunks: Sequence[dict],
    labels: dict[str, str],
    *,
    prompt: str,
    cache: dict[str, dict],
    cache_path: Path,
    call: Callable[[dict], dict],
    workers: int = 4,
    today: str | None = None,
) -> dict:
    """Như `run` nhưng gọi song song `workers` chunk — cùng luật cache và cổng dừng.

    Song song bằng **thread** vì `llm.chat_completion` là async tự mở client riêng: mỗi
    lượt là một `asyncio.run` độc lập. 3.190 chunk tuần tự mất ~3,4 giờ, bốn luồng còn
    ~1 giờ; thứ tự hoàn thành khác `run` nhưng nội dung cache thì không.
    """
    digest = prompt_hash(prompt)
    todo = _pending(chunks, cache, digest)
    day = today or date.today().isoformat()
    stats = _new_stats(cache)
    stop = threading.Event()

    def work(chunk: dict) -> dict | None:
        if stop.is_set():
            return None
        try:
            return _attempt(chunk, labels, prompt, digest, day, call)
        except StopRun as exc:
            stop.set()
            return {"key": "", "ok": False, "stopped": exc.reason}

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        for row in pool.map(work, todo):
            if row is None:
                continue
            if "stopped" in row:
                stats["stopped"] = row["stopped"]
                continue
            _tally(stats, row, cache, cache_path)
            stopped = _over_cap(stats)
            if stopped:
                stop.set()
                stats["stopped"] = stopped
    stats["remaining"] = len(todo) - stats["called"]
    return stats


def contextual_text(context: str, text: str) -> str:
    """Text dùng cho **cả BM25 và dense**: bồi cảnh + text chunk A0."""
    context = context.strip()
    return f"{context}\n\n{text}" if context else text


def build_rows(
    chunks: Sequence[dict], cache: dict[str, dict], digest: str
) -> tuple[list[dict], int]:
    """Chunk A9 từ cache; trả `(dòng, số dòng dùng text trần)`.

    Chunk không có dòng cache, dòng lỗi, hoặc bồi cảnh rỗng ⇒ **text trần** của A0 và
    được đếm vào `ctx_failed` (ticket 05).
    """
    rows: list[dict] = []
    failed = 0
    for chunk in chunks:
        row = cache.get(cache_key(chunk["chunk_id"], digest)) or {}
        context = row.get("context") or "" if row.get("ok") else ""
        if not context.strip():
            failed += 1
        text = contextual_text(context, chunk["text"])
        rows.append(
            {**chunk, "text": text, "n_tokens": count_tokens(text), "context": context}
        )
    return rows, failed


def materialize(
    *,
    a0_dir: Path,
    out_dir: Path,
    cache: dict[str, dict],
    prompt: str,
    cache_path: Path,
) -> dict:
    """Dựng artifact A9 **từ cache**: `chunks.jsonl` + shared file + `report.json`.

    Không gọi API và không đọc đồng hồ ⇒ chạy hai lần ra byte-identical.
    """
    digest = prompt_hash(prompt)
    chunks, corpus_code = read_chunks(a0_dir / CHUNKS_FILENAME)
    rows, ctx_failed = build_rows(chunks, cache, digest)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / CHUNKS_FILENAME).write_text(
        "".join(
            json.dumps({"corpus": corpus_code, **row}, ensure_ascii=False) + "\n"
            for row in rows
        ),
        encoding="utf-8",
    )
    for name in SHARED_FILES:
        shutil.copyfile(a0_dir / name, out_dir / name)
    (out_dir / PROMPT_COPY_NAME).write_text(prompt, encoding="utf-8")

    good = [row for row in cache.values() if row.get("ok")]
    # Mọi dòng cache của **đúng prompt này**, kể cả `ctx_failed`: dòng bị cắt trần vẫn
    # bị tính tiền và vẫn tốn token, nên `cost_usd`/`usage` phải cộng cả chúng — nếu chỉ
    # cộng dòng `ok` thì chia tiền cho token ra đơn giá lệch ~2–5 % (p10-fix F5/N4).
    spent = [
        row for row in cache.values() if row.get("prompt_hash") == digest
    ]
    tokens = [row["n_tokens"] for row in rows]
    contexts = [row["context"] for row in rows if row["context"]]
    report = {
        "arm": "A9",
        "corpus": corpus_code,
        "chunks": len(rows),
        "ctx_failed": ctx_failed,
        "ctx_failed_ratio": round(ctx_failed / len(rows), 6),
        "context_chars": {
            "min": min((len(c) for c in contexts), default=0),
            "p50": round(percentile([len(c) for c in contexts], 0.5), 1)
            if contexts
            else 0,
            "max": max((len(c) for c in contexts), default=0),
        },
        "tokens": {
            "median": round(percentile(tokens, 0.5), 1),
            "p90": round(percentile(tokens, 0.9), 1),
            "p99": round(percentile(tokens, 0.99), 1),
            "max": max(tokens),
            "sum": sum(tokens),
        },
        "model": MODEL,
        "context_models": sorted(
            {row.get("model") for row in good if row.get("model")}
        ),
        "effort": EFFORT,
        "max_tokens": MAX_TOKENS,
        "prompt_file": str(PROMPT_PATH.relative_to(REPO_ROOT)),
        "prompt_sha256": digest,
        "cache": str(cache_path),
        "cache_rows_ok": len(good),
        "cache_dates": sorted({row.get("date") for row in good if row.get("date")}),
        # Hai field cùng tên cũ nhưng khác nghĩa là chỗ đọc nhầm 4,8 % chi phí arm A9
        # (p10-fix F5): `cost_usd` = tổng thật, `cost_usd_ok` = chỉ dòng dùng được.
        "cost_usd": round(sum(row.get("cost") or 0.0 for row in spent), 6),
        "cost_usd_ok": round(sum(row.get("cost") or 0.0 for row in good), 6),
        "usage": {
            key: sum((row.get("usage") or {}).get(key) or 0 for row in spent)
            for key in ("prompt_tokens", "completion_tokens", "reasoning_tokens")
        },
        "usage_ok": {
            key: sum((row.get("usage") or {}).get(key) or 0 for row in good)
            for key in ("prompt_tokens", "completion_tokens", "reasoning_tokens")
        },
    }
    (out_dir / REPORT_NAME).write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return report


# Cổng của probe (ticket 05 + ADR-0033 addendum B13): ngoại suy tiền và **tỷ lệ cắt
# cụt** (`finish_reason = length`). Cắt cụt nghĩa là thinking ăn hết trần ⇒ chunk đó
# dùng text trần; vượt 5 % thì dừng, báo chủ dự án cân nhắc nâng trần.
TRUNCATION_CAP = 0.05


def _dist(values: Sequence[int]) -> dict:
    """Phân bố min/p50/p95/max của một dãy số (rỗng ⇒ 0 hết)."""
    if not values:
        return {"min": 0, "p50": 0.0, "p95": 0.0, "max": 0}
    return {
        "min": min(values),
        "p50": round(percentile(list(values), 0.5), 1),
        "p95": round(percentile(list(values), 0.95), 1),
        "max": max(values),
    }


def _probe_summary(stats: dict, rows: Sequence[dict], n: int) -> dict:
    """Bảng probe: chi phí từng chunk, ngoại suy 3.190 chunk, tỷ lệ cắt cụt."""
    spent = sum(row.get("cost") or 0.0 for row in rows)
    mean = spent / n if n else 0.0
    projected = mean * EXPECTED_CHUNKS
    truncated = sum(
        1 for row in rows if (row.get("usage") or {}).get("finish_reason") == "length"
    )
    truncation = truncated / n if n else 0.0
    reasoning = [
        (row.get("usage") or {}).get("reasoning_tokens") or 0 for row in rows
    ]
    if projected > COST_CAP_USD:
        verdict = "over-cap"
    elif truncation > TRUNCATION_CAP:
        verdict = "truncated"
    else:
        verdict = "ok"
    return {
        "chunks": n,
        "date": date.today().isoformat(),
        "ok": sum(1 for row in rows if row.get("ok")),
        "failed": sum(1 for row in rows if not row.get("ok")),
        "cost_usd": round(spent, 6),
        "cost_mean_usd": round(mean, 8),
        "projected_usd": round(projected, 4),
        "cap_usd": COST_CAP_USD,
        "finish_length": truncated,
        "finish_length_ratio": round(truncation, 4),
        "truncation_cap": TRUNCATION_CAP,
        "verdict": verdict,
        "stopped": stats.get("stopped"),
        "models": sorted({row.get("model") for row in rows if row.get("model")}),
        "prompt_tokens": sum(
            (r.get("usage") or {}).get("prompt_tokens") or 0 for r in rows
        ),
        "completion_tokens": sum(
            (r.get("usage") or {}).get("completion_tokens") or 0 for r in rows
        ),
        "reasoning_tokens_sum": sum(reasoning),
        "reasoning_tokens": _dist(reasoning),
    }


def _labels(a0_dir: Path) -> dict[str, str]:
    documents = build.read_jsonl(a0_dir / "documents.jsonl")
    return {row["doc_id"]: row.get("label") or row["doc_id"] for row in documents}


def _chunks(a0_dir: Path) -> list[dict]:
    chunks, _ = read_chunks(a0_dir / CHUNKS_FILENAME)
    return chunks


def _cmd_run(args, *, probe: bool) -> int:
    out: Path = args.out
    out.mkdir(parents=True, exist_ok=True)
    prompt = PROMPT_PATH.read_text(encoding="utf-8")
    cache_path = out / CACHE_NAME
    cache = load_cache(cache_path)
    chunks = _chunks(args.a0 or A0_DIR)
    labels = _labels(args.a0 or A0_DIR)
    limit = args.limit if probe else None
    kwargs = {
        "prompt": prompt,
        "cache": cache,
        "cache_path": cache_path,
        "call": http_call,
    }
    if probe:
        stats = run(chunks, labels, limit=limit, **kwargs)
    else:
        stats = run_parallel(chunks, labels, workers=args.workers, **kwargs)
    print(
        f"đã gọi {stats['called']} chunk: ok {stats['ok']}, lỗi {stats['failed']}, "
        f"chi phí lượt này ${stats['spent_usd']:.6f}"
    )
    if probe:
        digest = prompt_hash(prompt)
        probed = chunks[:limit]
        rows = [
            cache.get(cache_key(chunk["chunk_id"], digest)) or {}
            for chunk in probed
        ]
        rows = [row for row in rows if row.get("cost") is not None]
        summary = _probe_summary(stats, rows, len(rows))
        (out / PROBE_NAME).write_text(
            json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        print(
            f"probe {summary['chunks']} chunk: ${summary['cost_usd']:.6f} "
            f"(ok {summary['ok']}, lỗi {summary['failed']}) | "
            f"prompt {summary['prompt_tokens']} tok, completion "
            f"{summary['completion_tokens']} tok"
        )
        print(
            f"ngoại suy {EXPECTED_CHUNKS} chunk = ${summary['projected_usd']:.4f} "
            f"| trần ${COST_CAP_USD:.2f}"
        )
        print(
            f"cắt cụt (finish_reason=length): {summary['finish_length']}"
            f"/{summary['chunks']} = {summary['finish_length_ratio']:.2%} "
            f"| trần {TRUNCATION_CAP:.0%}"
        )
        print(
            f"reasoning_tokens: {summary['reasoning_tokens']} "
            f"| model {', '.join(summary['models']) or '—'}"
        )
        print(f"cổng: {summary['verdict']}")
        if summary["verdict"] != "ok":
            print("DỪNG: probe không qua cổng — báo chủ dự án, không chạy tiếp")
            return 3
    if stats["stopped"]:
        print(f"DỪNG: {stats['stopped']}")
        return 4
    if not probe:
        report = materialize(
            a0_dir=args.a0 or A0_DIR,
            out_dir=out,
            cache=cache,
            prompt=prompt,
            cache_path=cache_path,
        )
        print(
            f"đã ghi {out / CHUNKS_FILENAME}: {report['chunks']} chunk, "
            f"ctx_failed {report['ctx_failed']} ({report['ctx_failed_ratio']:.2%})"
        )
    return 0


def _cmd_materialize(args) -> int:
    out: Path = args.out
    prompt = PROMPT_PATH.read_text(encoding="utf-8")
    cache_path = out / CACHE_NAME
    cache = load_cache(cache_path)
    report = materialize(
        a0_dir=args.a0 or A0_DIR,
        out_dir=out,
        cache=cache,
        prompt=prompt,
        cache_path=cache_path,
    )
    print(
        f"đã dựng lại từ cache: {report['chunks']} chunk, ctx_failed "
        f"{report['ctx_failed']} ({report['ctx_failed_ratio']:.2%}), "
        f"${report['cost_usd']:.6f}"
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Arm A9 contextual (P10-05)")
    parser.add_argument("command", choices=("probe", "all", "materialize"))
    parser.add_argument("--out", type=Path, required=True, help="thư mục artifact A9")
    parser.add_argument(
        "--a0",
        type=Path,
        default=None,
        help="artifact A0 (mặc định docs/corpus/artifacts)",
    )
    parser.add_argument(
        "--limit", type=int, default=100, help="số chunk của probe (mặc định 100)"
    )
    parser.add_argument(
        "--workers", type=int, default=4, help="số lượt gọi song song khi chạy toàn bộ"
    )
    args = parser.parse_args(argv)
    if args.command == "materialize":
        return _cmd_materialize(args)
    return _cmd_run(args, probe=args.command == "probe")


if __name__ == "__main__":
    sys.exit(main())
