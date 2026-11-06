"""Rerank ứng viên cho RQ2 (dòng R1/R2 của bảng ablation).

Nguồn model (đo trên máy Arch 08/10/2026):
- R1 = `AITeamVN/Vietnamese_Reranker` gốc (HF public, revision ghim dưới).
- R2 = checkpoint-4500 của UIT-DSC (`results/M5-13_reranker_finetune/` — thư mục
  hiện chỉ có config/tokenizer, KHÔNG có trọng số; chưa publish lên Hub, máy
  này không có Kaggle creds) ⇒ R2 CHƯA đo được. Harness báo rõ lỗi thiếu
  trọng số, không bịa số. Khi có trọng số: truyền đường dẫn qua `load_reranker`
  (cùng kiến trúc XLM-R ForSequenceClassification).
- R3 (fine-tune trên corpus giao thông) để Kaggle sau, không thuộc module này.

Tái dùng khuôn `embed_index`: fp16, `max_length` tường minh (2304, P0-08),
batch hoá, `torch.no_grad` + `eval`. KHÔNG chép luật trạng thái: ứng viên vào
đây đã qua `apply_status` ở bước chunk/index (ticket 18).
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import statistics
import time
from collections.abc import Coroutine
from dataclasses import dataclass
from typing import Any

R1_MODEL = "AITeamVN/Vietnamese_Reranker"
R1_REVISION = "f536976248403314225d7fdfdbc87f0e9516a54e"
RERANK_MAX_LENGTH = 2304  # P0-08: reranker dùng MAX_LENGTH này
RERANK_BATCH_SIZE = 8

# --- RJ: rerank bằng Jev qua API (ticket P4-15, ADR-0026) ---------------------
# Câu hỏi Noul **đóng băng**: chữ nằm ở đây, `noul_sha()` đi vào `config_hash` qua
# `VariantConfig.rerank` ⇒ sửa chữ mà không đổi `NOUL_VERSION` thì lượt đo **hạ cấp**
# (băm lệch) chứ không trộn số hai bản. Request shape theo cookbook *Re-ranking* của
# TypeSafe (đọc 06/11/2026): một câu Noul cho mỗi cặp câu hỏi–đoạn, xác suất giảm dần.
NOUL_VERSION = "rj-noul-v1"
NOUL_INSTRUCTIONS = "Đoạn {i} có chứa quy định trả lời trực tiếp câu hỏi không?"
NOUL_CRITERIA = {
    "true": "Đoạn nêu đúng quy định, hành vi hoặc mức phạt mà câu hỏi hỏi tới",
    "false": "Đoạn chỉ cùng chủ đề, hoặc nói về hành vi/trường hợp/loại xe khác",
}
RJ_STATE_TEMPLATE = "Câu hỏi: {question}\n\nCác đoạn:\n{chunks}"
RJ_CHUNK_TEMPLATE = "{i}. {text}"
RJ_MODES = ("batch", "per_chunk")
# `batch` = một request cho cả pool (mặc định, chốt 06/11/2026 sau probe 4 shape ở
# `artifacts/p6-rj-probe/`): $0,000430 so $0,000770/câu, 1,4 so 28 request/câu, jev p95
# 800 so 1 274 ms, 0 hạ cấp, và chạy được pool 35 nên trần 64k không phải vấn đề.
# `per_chunk` giữ lại cho tương lai (shape cookbook TypeSafe: mỗi đoạn một request) —
# **không** trộn số hai mode: top-10 overlap chỉ 0,72 ở pool 20 (probe 06/11/2026).
RJ_DEFAULT_MODE = "batch"
# Chống 429 (OpenRouter không bảo đảm rate limit): trần số request đồng thời mỗi câu +
# 2 lần thử lại cho 429/529 trước khi hạ cấp. `per_chunk` cần ~`rerank_pool` request/câu
# (20 mặc định) nên không giới hạn thì một lượt dev là hàng nghìn request dồn dập.
RJ_CONCURRENCY = 6
# Quy ước đếm: `retries` = số lần **thử lại**, KHÔNG tính lần gọi đầu ⇒ 429 cả 3 lần
# (1 gọi + 2 thử lại) cho `retries = 2`. Cùng quy ước ở `JevScores.retries`, ở
# `JevError.retries` khi cạn lượt, và ở trace `steps.rerank.retries`.
RJ_RETRY_DELAYS = (0.3, 0.9)


class ModelUnavailable(FileNotFoundError):
    """Trọng số reranker không có trên máy (R2) — harness phải skip/báo rõ."""


@dataclass
class RerankerBundle:
    tokenizer: object
    model: object
    device: str


def reranked_order(ids: list[str], scores: list[float]) -> list[str]:
    """Xếp ID ứng viên theo điểm giảm dần (ổn định theo thứ tự vào). Thuần."""
    ranked = sorted(range(len(ids)), key=lambda i: (-scores[i], i))
    return [ids[i] for i in ranked]


@dataclass(frozen=True)
class JevScores:
    """Điểm RJ cho một pool + dấu vết lượt gọi (model thật, phí, ms, số lần thử lại)."""

    scores: list[float]
    model: str | None = None
    provider: str | None = None
    cost_usd: float | None = None
    ms: float = 0.0
    mode: str = RJ_DEFAULT_MODE
    retries: int = 0


def noul_sha() -> str:
    """Mã băm nội dung Noul đã đóng băng (phiên bản, câu hỏi, tiêu chí, khung state)."""
    payload = {
        "version": NOUL_VERSION,
        "instructions": NOUL_INSTRUCTIONS,
        "criteria": NOUL_CRITERIA,
        "state": RJ_STATE_TEMPLATE,
        "chunk": RJ_CHUNK_TEMPLATE,
    }
    canon = json.dumps(
        payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")
    )
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()[:8]


def rj_key(mode: str = RJ_DEFAULT_MODE) -> str:
    """`VariantConfig.rerank` cho RJ: cách gửi + băm Noul đều vào `config_hash`."""
    if mode not in RJ_MODES:
        raise ValueError(f"cách gửi RJ lạ: {mode!r} (có: {RJ_MODES})")
    return f"rj:{mode}:{noul_sha()}"


def parse_rj_key(key: str) -> tuple[str, str]:
    """Tách `rj:<mode>:<noul_sha>`; sai dạng ⇒ `ValueError` (bước rerank hạ cấp)."""
    parts = key.split(":")
    if len(parts) != 3 or parts[0] != "rj":
        raise ValueError(f"khoá RJ sai dạng: {key!r} (cần rj:<mode>:<sha>)")
    return parts[1], parts[2]


def _run(coro: Coroutine[Any, Any, Any]) -> Any:
    """Chạy coroutine từ hàm đồng bộ. `search` là hàm đồng bộ (`answer/turn.py` gọi qua
    `asyncio.to_thread`) nên không có event loop đang chạy; có loop ⇒ báo lỗi rõ.
    """
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    coro.close()
    raise RuntimeError("RJ phải chạy ngoài event loop: `search` là hàm đồng bộ")


def _noul_questions(n: int) -> dict[str, dict]:
    return {
        f"doan_{i}": {
            "type": "noul",
            "instructions": NOUL_INSTRUCTIONS.format(i=i),
            "criteria": dict(NOUL_CRITERIA),
        }
        for i in range(1, n + 1)
    }


def rj_config() -> Any:
    """`jev.NoulConfig` từ env — gọi **ngoài** nhánh `try` của bước rerank.

    Lỗi cấu hình (thiếu khoá/`JEV_MODEL`) phải **ném xuyên qua**: nếu để nó rơi vào
    `except Exception` của bước, cả lượt đo sẽ hạ cấp thành thứ tự hybrid mà vẫn mang
    `config_hash` của RJ — số của `b2` đội lốt số của RJ (ticket P4-15 §5).
    """
    from traffic_law_chatbot.answer import jev as J

    return J.noul_config()


def score_chunks_jev(
    question: str, texts: list[str], *, key: str, cfg: Any = None
) -> JevScores:
    """Chấm `texts` bằng Jev (mỗi đoạn một câu Noul), trả điểm **theo thứ tự đầu vào**.

    `key` = `VariantConfig.rerank` dạng `rj:<mode>:<noul_sha>`. Băm lệch nghĩa là câu
    hỏi Noul đã sửa mà chưa đổi `NOUL_VERSION` ⇒ ném để rerank hạ cấp, không trộn số.
    `cfg` = `jev.NoulConfig` (bước rerank truyền vào để lỗi env ném ra ngoài `try`);
    để trống thì tự đọc env. Chạy **không** giữ `_GPU_LOCK` (chờ mạng, không dùng GPU).

    Chống 429: tối đa `RJ_CONCURRENCY` request đồng thời, một `httpx.AsyncClient` cho
    cả câu, và thử lại 429/529 theo `RJ_RETRY_DELAYS` trước khi hạ cấp.
    """
    import httpx

    from traffic_law_chatbot.answer import jev as J

    mode, sha = parse_rj_key(key)
    if sha != noul_sha():
        raise ValueError(
            f"băm Noul lệch ({sha} != {noul_sha()}): đổi NOUL_VERSION rồi đăng ký lại"
        )
    if mode not in RJ_MODES:
        raise ValueError(f"cách gửi RJ lạ: {mode!r} (có: {RJ_MODES})")
    if cfg is None:
        cfg = J.noul_config()
    questions = _noul_questions(len(texts))

    async def ask_with_retry(
        state: str, qmap: dict[str, dict], client: httpx.AsyncClient
    ) -> tuple[J.NoulResult, int]:
        """Thử lại 429/529 (`het_quota`) theo `RJ_RETRY_DELAYS`; lỗi khác ném ngay."""
        retries = 0
        for attempt in range(len(RJ_RETRY_DELAYS) + 1):
            if attempt:
                await asyncio.sleep(RJ_RETRY_DELAYS[attempt - 1])
                retries += 1
            try:
                got = await J.ask_jev_noul(state, qmap, cfg=cfg, client=client)
                return got, retries
            except J.JevError as exc:
                if exc.reason != "het_quota" or attempt == len(RJ_RETRY_DELAYS):
                    # Đính số lần đã thử của **chính request này**: nếu chỉ giữ ở
                    # `JevScores` thì phần hỏng mất số, lượt 429 dồn dập in "0 lần".
                    raise J.JevError(exc.reason, str(exc), retries=retries) from exc
        raise AssertionError("không tới được: vòng thử lại đã return hoặc raise")

    if mode == "batch":
        state = RJ_STATE_TEMPLATE.format(
            question=question,
            chunks="\n".join(
                RJ_CHUNK_TEMPLATE.format(i=i, text=t)
                for i, t in enumerate(texts, start=1)
            ),
        )

        async def batch() -> tuple[J.NoulResult, int]:
            async with httpx.AsyncClient(timeout=cfg.timeout) as client:
                return await ask_with_retry(state, questions, client)

        got, retries = _run(batch())
        return JevScores(
            scores=[got.probs[f"doan_{i}"] for i in range(1, len(texts) + 1)],
            model=got.model,
            provider=got.provider,
            cost_usd=got.cost_usd,
            ms=got.ms,
            mode=mode,
            retries=retries,
        )

    async def all_() -> tuple[list[tuple[J.NoulResult, int]], int]:
        sem = asyncio.Semaphore(RJ_CONCURRENCY)

        async def one(i: int, client: httpx.AsyncClient) -> tuple[J.NoulResult, int]:
            state = RJ_STATE_TEMPLATE.format(
                question=question,
                chunks=RJ_CHUNK_TEMPLATE.format(i=i, text=texts[i - 1]),
            )
            async with sem:
                return await ask_with_retry(
                    state, {f"doan_{i}": questions[f"doan_{i}"]}, client
                )

        async with httpx.AsyncClient(timeout=cfg.timeout) as client:
            pairs = await asyncio.gather(
                *(one(i, client) for i in range(1, len(texts) + 1))
            )
        return list(pairs), sum(retries for _got, retries in pairs)

    pairs, retries = _run(all_())
    results = [got for got, _ in pairs]
    costs = [r.cost_usd for r in results if r.cost_usd is not None]
    return JevScores(
        scores=[r.probs[f"doan_{i}"] for i, r in enumerate(results, start=1)],
        model=next((r.model for r in results if r.model), None),
        provider=next((r.provider for r in results if r.provider), None),
        cost_usd=sum(costs) if costs else None,
        ms=max((r.ms for r in results), default=0.0),
        mode=mode,
        retries=retries,
    )


def load_reranker(
    source: str,
    *,
    revision: str | None = None,
    device: str = "cuda",
    dtype: str = "float16",
    max_length: int = RERANK_MAX_LENGTH,
) -> RerankerBundle:
    """Nạp reranker (tokenizer + sequence-classification) lên thiết bị.

    `source`: HF id (R1) hoặc đường dẫn thư mục trọng số (R2). Thiếu torch /
    transformers / trọng số thì raise (harness/test skip sạch, không đoán).
    """
    try:
        import torch
        from transformers import (
            AutoModelForSequenceClassification,
            AutoTokenizer,
        )
    except ImportError as exc:
        raise ModelUnavailable(f"thiếu torch/transformers: {exc}") from exc
    try:
        tokenizer = AutoTokenizer.from_pretrained(source, revision=revision)
    except Exception as exc:
        raise ModelUnavailable(f"không đọc được tokenizer ở {source!r}: {exc}") from exc
    try:
        kwargs = {"revision": revision} if revision else {}
        model = AutoModelForSequenceClassification.from_pretrained(
            source, dtype=getattr(torch, dtype), **kwargs
        ).to(device)
    except Exception as exc:
        raise ModelUnavailable(f"không nạp được trọng số ở {source!r}: {exc}") from exc
    model.eval()
    bundle = RerankerBundle(tokenizer=tokenizer, model=model, device=device)
    bundle.max_length = max_length  # type: ignore[attr-defined]
    return bundle


def score_pairs(
    bundle: RerankerBundle,
    query: str,
    texts: list[str],
    *,
    batch_size: int = RERANK_BATCH_SIZE,
) -> list[float]:
    """Điểm rerank cho từng cặp (query, text). Batch hoá, không grad."""
    import torch

    tokenizer, model = bundle.tokenizer, bundle.model
    max_length = getattr(bundle, "max_length", RERANK_MAX_LENGTH)
    scores: list[float] = []
    model_device = next(model.parameters()).device
    with torch.no_grad():
        for start in range(0, len(texts), batch_size):
            batch = [[query, text] for text in texts[start : start + batch_size]]
            inputs = tokenizer(
                batch,
                padding=True,
                truncation=True,
                max_length=max_length,
                return_tensors="pt",
            ).to(model_device)
            logits = model(**inputs).logits
            scores.extend(logits[:, 0].detach().float().cpu().tolist())
    return scores


def benchmark(
    bundle: RerankerBundle,
    query: str,
    texts: list[str],
    *,
    repeat: int = 10,
    batch_size: int = RERANK_BATCH_SIZE,
) -> dict[str, float]:
    """Trung vị + p95 độ trễ một lượt rerank (giây) + peak VRAM (MB, nếu CUDA).

    Có 1 lượt warmup; mỗi lượt đo có `torch.cuda.synchronize` hai đầu nên là
    thời gian tính thật, không phải thời gian xếp kernel (P0-08).
    """
    import torch

    score_pairs(bundle, query, texts, batch_size=batch_size)
    samples: list[float] = []
    if torch.cuda.is_available():
        torch.cuda.reset_peak_memory_stats()
        torch.cuda.synchronize()
    for _ in range(repeat):
        if torch.cuda.is_available():
            torch.cuda.synchronize()
        started = time.perf_counter()
        score_pairs(bundle, query, texts, batch_size=batch_size)
        if torch.cuda.is_available():
            torch.cuda.synchronize()
        samples.append(time.perf_counter() - started)
    samples.sort()
    out = {
        "median_s": statistics.median(samples),
        "p95_s": samples[min(len(samples) - 1, int(len(samples) * 0.95))],
        "repeat": float(repeat),
    }
    if torch.cuda.is_available():
        out["peak_vram_mb"] = torch.cuda.max_memory_allocated() / 1024**2
    return out
