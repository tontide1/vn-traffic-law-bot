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

import statistics
import time
from dataclasses import dataclass

R1_MODEL = "AITeamVN/Vietnamese_Reranker"
R1_REVISION = "f536976248403314225d7fdfdbc87f0e9516a54e"
RERANK_MAX_LENGTH = 2304  # P0-08: reranker dùng MAX_LENGTH này
RERANK_BATCH_SIZE = 8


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
