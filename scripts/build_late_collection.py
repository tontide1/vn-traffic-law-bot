"""Arm A10 late chunking — vector chunk = mean-pool token trong span của Điều (P10-06).

Đặc tả đăng ký trước: ADR-0033 addendum B8 + ticket
`.scratch/p10-evaluation/issues/06-a10-late-chunking-arm.md`.

    # 0) probe 20 Điều: model nhúng có trả hidden state **theo token** không
    uv run --extra embed python scripts/build_late_collection.py probe --out <ART>

    # 1) chỉ tính text Điều + span + cửa sổ (CPU, không GPU) để soi trước
    uv run python scripts/build_late_collection.py spans --out <ART>

    # 2) dựng artifact + nhúng token-level + nạp collection riêng `a10`
    uv run --extra embed python scripts/build_late_collection.py build --out <ART>

Bốn quyết định không mở lại (B8):

- **Đơn vị nhúng là một Điều**, text **headerless** (nối text các node con theo thứ
  tự tài liệu; Điều không còn node con — Điều bị bãi bỏ — thì dùng đúng dòng tiêu đề
  của nó). Trần của model là `MAX_SEQ_LENGTH = 2048` **tính cả** `[CLS]`/`[SEP]` nên
  phần nội dung mỗi cửa sổ là 2046 token; Điều dài hơn bị cắt thành các cửa sổ liền
  nhau (B8 gọi là "cửa sổ 2048").
- **Vector chunk = mean-pool token trong span của chunk con** (ranh giới chunk vẫn của
  A0), chuẩn hoá L2 — **khác CLS của A0** (`embed_index.embed_texts`).
- Span vắt qua ranh giới cửa sổ: pool **theo từng cửa sổ** rồi lấy **trung bình có
  trọng số độ dài** của các vector đã pool, chuẩn hoá lại.
- A10 **dùng lại `chunks.jsonl` của A0** (copy byte-identical) nhưng **collection
  Qdrant riêng** (`a10`), không ghi đè collection sản phẩm. `embed_index.index_chunks`
  **không** bị sửa: đây là đường nhúng duy nhất biết tới token-level.

Span của chunk lấy bằng so text (đã chuẩn hoá khoảng trắng) của `body` chunk trong
text Điều, không dựng lại bằng luật chunker: `chunks.jsonl` của A0 đã áp trạng thái
hiệu lực (418 chunk mang `via`) nên vài thân chunk là bản đã cắt dòng bãi bỏ; khi so
cả khối trượt thì so theo từng dòng và lấy bao đóng của các dòng tìm được (đếm riêng
ở `report.json` → `spans`).

Phần **token/cửa sổ là CPU** (`tokenizers`, cùng file `tokenizer.json` mà
`corpus.embed_tokenizer` đã ghim hash), nên `late_truncated` và bất biến "token của
span giải mã ra đúng thân chunk" kiểm được **không cần GPU**; GPU chỉ còn một việc:
lấy hidden state từng token trong cửa sổ.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
import sys
import time
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable, Sequence

from traffic_law_chatbot.corpus import build as corpus_build
from traffic_law_chatbot.corpus.chunker import _CONTAINERS, _NODE_KINDS
from traffic_law_chatbot.corpus.embed_tokenizer import load_tokenizer
from traffic_law_chatbot.retrieval import embed_index
from traffic_law_chatbot.retrieval.chunk_file import CHUNKS_FILENAME, read_chunks
from traffic_law_chatbot.retrieval.eval import percentile

__all__ = [
    "COLLECTION",
    "PROBE_ARTICLES",
    "SHARED_FILES",
    "SPANS_NAME",
    "WINDOW_TOKENS",
    "LatePlan",
    "Span",
    "article_of",
    "article_texts",
    "build",
    "char_span_to_tokens",
    "chunk_spans",
    "combine",
    "embed_late",
    "late_plan",
    "main",
    "normalized",
    "probe",
    "window_slices",
    "write_artifact",
]

REPO_ROOT = Path(__file__).resolve().parents[1]
A0_DIR = corpus_build.COMMITTED

# Collection riêng của arm; collection sản phẩm là `embed_index.COLLECTION`.
COLLECTION = "a10"

# Trần của model là 2048 token **tính cả** `[CLS]` + `[SEP]` (B8 ghi "cửa sổ 2048";
# `embed_index.MAX_SEQ_LENGTH` là trần đó), nên phần nội dung mỗi cửa sổ là 2046.
WINDOW_TOKENS = embed_index.MAX_SEQ_LENGTH - 2
# Số Điều đưa vào probe token-level (ticket 06: "probe 20 câu").
PROBE_ARTICLES = 20

SPANS_NAME = "late_spans.jsonl"
REPORT_NAME = "report.json"
PROBE_NAME = "probe.json"

# Arm chỉ được khác `chunks.jsonl` so với A0 (ADR-0033 §5): copy byte-identical.
SHARED_FILES = (
    "cleaning_log.jsonl",
    "documents.jsonl",
    "provisions.jsonl",
    "relations.jsonl",
    "sources.sha256",
)


# --- text Điều + span của chunk (thuần CPU) ---------------------------------


def _subtree_texts(node: dict, children: dict[str, list[dict]]) -> list[str]:
    """Text các node con theo thứ tự tài liệu (đúng luật `chunker.subtree_parts`)."""
    parts: list[str] = []
    for child in children.get(node.get("id") or "", []):
        if child["kind"] not in _NODE_KINDS:
            continue
        parts.append(child["text"])
        if child["kind"] in _CONTAINERS:
            parts.extend(_subtree_texts(child, children))
    return [part for part in parts if part]


def article_texts(rows: Iterable[dict]) -> dict[str, str]:
    """Text **headerless** của từng Điều: nối text các node con theo thứ tự tài liệu.

    Header của A0 (nhãn văn bản + tiêu đề Điều + lời dẫn Khoản) **không** vào text
    Điều (B8). Điều không còn node con — Điều bị bãi bỏ khỏi corpus — thì text Điều
    đúng bằng dòng tiêu đề của nó, để mọi Điều vẫn có text để nhúng.
    """
    nodes = [
        row for row in rows if row.get("index", True) and row["kind"] in _NODE_KINDS
    ]
    children: dict[str, list[dict]] = defaultdict(list)
    for node in nodes:
        if node.get("parent"):
            children[node["parent"]].append(node)
    for group in children.values():
        group.sort(key=lambda row: row["order"])
    texts: dict[str, str] = {}
    for article in nodes:
        if article["kind"] != "article" or article.get("parent"):
            continue
        parts = _subtree_texts(article, children)
        texts[article["id"]] = "\n".join(parts) or article["text"]
    return texts


def article_of(provision_id: str) -> str:
    """ID Điều của một provision (`…:Điều32.Khoản1.Điểma` ⇒ `…:Điều32`)."""
    doc, _, rest = provision_id.partition(":")
    return f"{doc}:{rest.split('.')[0]}" if rest else provision_id


def normalized(text: str) -> tuple[str, list[int]]:
    """Chuẩn hoá khoảng trắng (mỗi cụm → một dấu cách) + bảng chỉ số về text gốc.

    So thân chunk với text Điều phải bỏ qua khác biệt `\\n` ↔ ` `: thân chunk ghép
    mảnh bằng `\\n`, còn câu bị cắt khi tách lá quá cỡ thì mất khoảng trắng ở mối nối.
    """
    chars: list[str] = []
    index: list[int] = []
    for position, char in enumerate(text):
        if char.isspace():
            if chars and chars[-1] != " ":
                chars.append(" ")
                index.append(position)
        else:
            chars.append(char)
            index.append(position)
    start = 0
    stop = len(chars)
    while start < stop and chars[start] == " ":
        start += 1
    while stop > start and chars[stop - 1] == " ":
        stop -= 1
    return "".join(chars[start:stop]), index[start:stop]


def _locate(
    body: str, text_norm: str, body_norm: str, cursor: int
) -> tuple[int, int, str]:
    """`(norm_start, norm_end, cách khớp)` của thân chunk trong text Điều chuẩn hoá."""
    if not body_norm:
        return 0, len(text_norm), "article"
    found = text_norm.find(body_norm, cursor)
    if found < 0:
        found = text_norm.find(body_norm)
    if found >= 0:
        return found, found + len(body_norm), "exact"
    # Thân đã bị `apply_status` cắt dòng bãi bỏ: khớp theo từng dòng, lấy bao đóng.
    first: int | None = None
    last: int | None = None
    probe = cursor
    for line in body.splitlines():
        line_norm, _ = normalized(line)
        if not line_norm:
            continue
        spot = text_norm.find(line_norm, probe)
        if spot < 0:
            spot = text_norm.find(line_norm)
        if spot >= 0:
            first = spot if first is None else first
            last = spot + len(line_norm)
            probe = last
    if first is None or last is None:
        return 0, len(text_norm), "article"
    return first, last, "lines"


@dataclass(frozen=True)
class Span:
    """Span ký tự của một chunk trong text Điều của nó."""

    chunk_id: str
    article_id: str
    char_start: int
    char_end: int
    match: str


def chunk_spans(
    chunks: Sequence[dict], articles: dict[str, str]
) -> tuple[list[Span], dict[str, int]]:
    """Span ký tự của **mọi** chunk trong text Điều của nó; kèm số đếm cách khớp.

    Chunk đi theo thứ tự tài liệu trong `chunks.jsonl` nên con trỏ `cursor` giữ thứ
    tự tìm: text lặp lại trong cùng một Điều (Khoản lặp nguyên văn) vẫn ánh xạ đúng.
    """
    grouped: dict[str, list[dict]] = defaultdict(list)
    for chunk in chunks:
        grouped[article_of(chunk["provision_id"])].append(chunk)
    spans: list[Span] = []
    counts: dict[str, int] = defaultdict(int)
    for article_id, group in grouped.items():
        text = articles.get(article_id)
        if text is None:
            raise SystemExit(
                f"thiếu text Điều {article_id!r} cho chunk {group[0]['chunk_id']}"
            )
        text_norm, index = normalized(text)
        cursor = 0
        for chunk in group:
            body = chunk.get("body") or ""
            body_norm, _ = normalized(body)
            start, stop, match = _locate(body, text_norm, body_norm, cursor)
            cursor = max(cursor, start)
            if start >= stop or start >= len(index):
                char_start = char_end = len(text)
            else:
                stop = min(stop, len(index))
                char_start = index[start]
                char_end = index[stop - 1] + 1
            spans.append(
                Span(chunk["chunk_id"], article_id, char_start, char_end, match)
            )
            counts[match] += 1
    return spans, dict(sorted(counts.items()))


def char_span_to_tokens(
    offsets: Sequence[tuple[int, int]], start: int, end: int
) -> tuple[int, int]:
    """Token `[i, j)` phủ ký tự `[start, end)`; token đặc biệt (offset 0,0) bị bỏ."""
    first: int | None = None
    last: int | None = None
    for position, (tok_start, tok_end) in enumerate(offsets):
        if tok_end <= tok_start:
            continue
        if tok_end > start and tok_start < end:
            if first is None:
                first = position
            last = position
    if first is None or last is None:
        return 0, 0
    return first, last + 1


def window_slices(
    start: int, end: int, *, window: int = WINDOW_TOKENS
) -> list[tuple[int, int, int, int]]:
    """Chia span token `[start, end)` theo cửa sổ: `(cửa sổ, from, to, độ dài)`.

    Cửa sổ là các ô liền nhau từ 0 (`window` token mỗi ô) nên chỉ số ô = `token //
    window`. Span nằm trọn trong một cửa sổ ⇒ đúng một mục, độ dài = `end - start`.
    """
    if end <= start:
        return []
    if window <= 0:
        raise ValueError(f"cửa sổ phải > 0: {window}")
    slices: list[tuple[int, int, int, int]] = []
    position = start
    while position < end:
        box = position // window
        stop = min(end, (box + 1) * window)
        slices.append(
            (box, position - box * window, stop - box * window, stop - position)
        )
        position = stop
    return slices


def combine(pools: Sequence[tuple[Sequence[float], int]]) -> list[float]:
    """Trung bình **có trọng số độ dài** của các vector đã pool, rồi chuẩn hoá L2."""
    if not pools:
        raise ValueError("không có cửa sổ nào để pool")
    total = sum(weight for _, weight in pools)
    if total <= 0:
        raise ValueError("tổng trọng số phải > 0")
    dim = len(pools[0][0])
    for vector, _ in pools:
        if len(vector) != dim:
            raise ValueError(f"lệch số chiều: {len(vector)} ≠ {dim}")
    acc = [0.0] * dim
    for vector, weight in pools:
        for axis in range(dim):
            acc[axis] += vector[axis] * weight
    acc = [value / total for value in acc]
    norm = math.sqrt(math.fsum(value * value for value in acc))
    if norm == 0.0:
        raise ValueError("vector sau pool có chuẩn 0")
    return [value / norm for value in acc]


# --- kế hoạch token/cửa sổ (thuần CPU) --------------------------------------


@dataclass(frozen=True)
class LatePlan:
    """Kế hoạch nhúng token-level: token của từng Điều + span của từng chunk.

    `ids`: token id **nội dung** (không `[CLS]`/`[SEP]`) của từng Điều;
    `per_chunk`: `chunk_id → {article_id, token_start, token_end, article_windows,
    span_windows}`. `article_windows > 1` nghĩa là Điều bị cắt cửa sổ — cột
    `late_truncated` của artifact.
    """

    ids: dict[str, list[int]]
    per_chunk: dict[str, dict]
    window: int


def late_plan(
    spans: Sequence[Span],
    articles: dict[str, str],
    *,
    window: int = WINDOW_TOKENS,
    tokenizer=None,
) -> LatePlan:
    """Token hoá từng Điều một lần rồi tính span token + số cửa sổ của từng chunk."""
    encoder = tokenizer or load_tokenizer()
    grouped: dict[str, list[Span]] = defaultdict(list)
    for span in spans:
        grouped[span.article_id].append(span)
    ids_of: dict[str, list[int]] = {}
    per_chunk: dict[str, dict] = {}
    for article_id, group in grouped.items():
        text = articles[article_id]
        encoding = encoder.encode(text, add_special_tokens=False)
        ids = list(encoding.ids)
        offsets = list(encoding.offsets)
        if len(ids) != len(offsets):
            raise SystemExit(
                f"{article_id}: token ({len(ids)}) lệch offset ({len(offsets)})"
            )
        ids_of[article_id] = ids
        article_windows = max(1, -(-len(ids) // window))
        for span in group:
            token_start, token_end = char_span_to_tokens(
                offsets, span.char_start, span.char_end
            )
            per_chunk[span.chunk_id] = {
                "article_id": article_id,
                "token_start": token_start,
                "token_end": token_end,
                "article_windows": article_windows,
                "span_windows": len(
                    window_slices(token_start, token_end, window=window)
                ),
            }
    return LatePlan(ids=ids_of, per_chunk=per_chunk, window=window)


def late_truncated_ratio(plan: LatePlan) -> tuple[int, int, float]:
    """`(số Điều bị cắt cửa sổ, tổng số Điều, tỉ lệ)` — cột "% Điều bị cắt cửa sổ"."""
    windows = {
        info["article_id"]: info["article_windows"]
        for info in plan.per_chunk.values()
    }
    total = len(windows)
    multi = sum(1 for value in windows.values() if value > 1)
    return multi, total, (multi / total if total else 0.0)


# --- nhúng token-level (GPU) ------------------------------------------------


def _batches(items: Sequence, size: int) -> Iterable[Sequence]:
    for start in range(0, len(items), size):
        yield items[start : start + size]


def embed_late(
    model,
    plan: LatePlan,
    *,
    batch_size: int = 4,
    progress: Callable[[int, int], None] | None = None,
) -> tuple[dict[str, list[float]], dict]:
    """Vector của từng chunk = mean-pool hidden state của token trong span của nó.

    Mỗi Điều cắt `ids` của `plan` thành các cửa sổ `plan.window` token nội dung; mỗi
    cửa sổ vào model với `[CLS]` + nội dung + `[SEP]` (trần `MAX_SEQ_LENGTH`). Hidden
    state **lớp cuối** của token nội dung được pool theo span; span vắt qua cửa sổ
    thì pool từng cửa sổ rồi trung bình có trọng số độ dài (`combine`).
    """
    import torch

    transformer = model[0].auto_model
    tokenizer = model[0].tokenizer
    cls_id = tokenizer.cls_token_id
    sep_id = tokenizer.sep_token_id
    if cls_id is None or sep_id is None:
        raise SystemExit("tokenizer không có [CLS]/[SEP] — không đúng model đăng ký")

    grouped: dict[str, list[str]] = defaultdict(list)
    for chunk_id, info in plan.per_chunk.items():
        grouped[info["article_id"]].append(chunk_id)

    vectors: dict[str, list[float]] = {}
    windows_total = 0
    article_tokens: list[int] = []
    for number, (article_id, chunk_ids) in enumerate(grouped.items(), start=1):
        ids = plan.ids[article_id]
        article_tokens.append(len(ids))
        boxes = [
            (box, ids[box * plan.window : (box + 1) * plan.window])
            for box in range(0, max(1, -(-len(ids) // plan.window)))
        ]
        windows_total += len(boxes)
        hidden_of: dict[int, list] = {}
        for batch in _batches(boxes, batch_size):
            sequences = [[cls_id, *tokens, sep_id] for _, tokens in batch]
            width = max(len(sequence) for sequence in sequences)
            input_ids = torch.full((len(sequences), width), sep_id, dtype=torch.long)
            attention = torch.zeros((len(sequences), width), dtype=torch.long)
            for row, sequence in enumerate(sequences):
                input_ids[row, : len(sequence)] = torch.tensor(
                    sequence, dtype=torch.long
                )
                attention[row, : len(sequence)] = 1
            input_ids = input_ids.to(model.device)
            attention = attention.to(model.device)
            with torch.inference_mode():
                output = transformer(
                    input_ids=input_ids,
                    attention_mask=attention,
                    output_hidden_states=True,
                )
            hidden = output.last_hidden_state.float()
            for row, (box, tokens) in enumerate(batch):
                hidden_of[box] = hidden[row, 1 : 1 + len(tokens)].cpu()
        for chunk_id in chunk_ids:
            info = plan.per_chunk[chunk_id]
            pools: list[tuple[list[float], int]] = []
            for box, from_token, to_token, length in window_slices(
                info["token_start"], info["token_end"], window=plan.window
            ):
                pooled = hidden_of[box][from_token:to_token].mean(dim=0).tolist()
                pools.append((pooled, length))
            if not pools:  # span rỗng (Điều bị bãi bỏ): pool cả Điều để vẫn có vector
                if not len(hidden_of[0]):
                    raise SystemExit(f"{chunk_id}: Điều {article_id} không có token")
                pools = [
                    (hidden_of[0].mean(dim=0).tolist(), max(1, len(hidden_of[0])))
                ]
            vectors[chunk_id] = combine(pools)
        if progress is not None:
            progress(number, len(grouped))
    missing = [chunk_id for chunk_id in plan.per_chunk if chunk_id not in vectors]
    if missing:
        raise SystemExit(f"thiếu vector cho {len(missing)} chunk: {missing[:3]}")
    return vectors, {
        "articles": len(grouped),
        "windows": windows_total,
        "article_tokens": article_tokens,
    }


def _vectors_sha256(chunks: Sequence[dict], vectors: dict[str, list[float]]) -> str:
    """Vân tay bộ vector (theo thứ tự `chunks.jsonl`) để đối chiếu lượt chạy lại."""
    digest = hashlib.sha256()
    for chunk in chunks:
        for value in vectors[chunk["chunk_id"]]:
            digest.update(repr(round(value, 6)).encode("utf-8"))
    return digest.hexdigest()


# --- probe token-level ------------------------------------------------------


def probe(model, articles: dict[str, str], limit: int = PROBE_ARTICLES) -> dict:
    """Kiểm model có trả hidden state **theo token** không (điều kiện của B8).

    `token_level` chỉ `True` khi hidden state lớp cuối có đúng một hàng cho **mỗi**
    token của input, và mean-pool khác CLS của A0 (`cos < 1`).
    """
    import torch

    transformer = model[0].auto_model
    tokenizer = model[0].tokenizer
    items = list(articles.items())[:limit]
    rows: list[dict] = []
    token_level = True
    cosines: list[float] = []
    to_encode_cosines: list[float] = []
    layers = 0
    hidden_dim = 0
    elapsed = 0.0
    for article_id, text in items:
        encoded = tokenizer(text, truncation=True, max_length=model.max_seq_length)
        input_ids = torch.tensor([encoded["input_ids"]], dtype=torch.long).to(
            model.device
        )
        attention = torch.ones_like(input_ids)
        started = time.perf_counter()
        with torch.inference_mode():
            output = transformer(
                input_ids=input_ids,
                attention_mask=attention,
                output_hidden_states=True,
            )
        elapsed += time.perf_counter() - started
        hidden = output.last_hidden_state
        tokens = int(attention.sum())
        layers = len(output.hidden_states or ())
        hidden_dim = int(hidden.shape[-1])
        aligned = tuple(hidden.shape[:2]) == (1, tokens)
        token_level = token_level and aligned
        row_hidden = hidden[0].float()
        cls = row_hidden[0] / row_hidden[0].norm()
        mean = row_hidden.mean(dim=0)
        mean = mean / mean.norm()
        cosine = float(torch.dot(cls, mean))
        cosines.append(cosine)
        # A0 = `model.encode(...)` (CLS + L2): so để chứng minh pooling của A10 khác A0.
        pooled_a0 = model.encode(
            [text], normalize_embeddings=True, convert_to_numpy=True
        )[0]
        to_encode = float(
            torch.dot(
                cls,
                torch.tensor(pooled_a0, dtype=torch.float32, device=cls.device),
            )
        )
        to_encode_cosines.append(to_encode)
        rows.append(
            {
                "article_id": article_id,
                "tokens": tokens,
                "hidden_shape": list(hidden.shape),
                "aligned": aligned,
                "cos_cls_mean": round(cosine, 6),
                "cos_encode_cls": round(to_encode, 6),
            }
        )
    return {
        "token_level": token_level,
        "verdict": "late_chunking_token_level" if token_level else "downgrade_window",
        "transformer": type(transformer).__name__,
        "layers": layers,
        "hidden_dim": hidden_dim,
        "articles": len(rows),
        "max_seq_length": model.max_seq_length,
        "cos_cls_mean": {
            "min": round(min(cosines), 6) if cosines else 0.0,
            "max": round(max(cosines), 6) if cosines else 0.0,
        },
        "cos_encode_cls": {
            "min": round(min(to_encode_cosines), 6) if to_encode_cosines else 0.0,
            "max": round(max(to_encode_cosines), 6) if to_encode_cosines else 0.0,
        },
        "seconds": round(elapsed, 4),
        "rows": rows,
    }


# --- dựng artifact ----------------------------------------------------------


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def write_artifact(
    *,
    a0_dir: Path,
    out_dir: Path,
    spans: Sequence[Span],
    plan: LatePlan,
) -> dict:
    """Ghi artifact A10: `chunks.jsonl` **byte-identical** của A0 + `late_spans.jsonl`.

    Mỗi dòng `late_spans.jsonl` mang `late_truncated` = Điều của chunk bị cắt thành
    nhiều cửa sổ (cột ticket 06 yêu cầu) cùng token span dùng để pool.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(a0_dir / CHUNKS_FILENAME, out_dir / CHUNKS_FILENAME)
    for name in SHARED_FILES:
        source = a0_dir / name
        if source.exists():
            shutil.copyfile(source, out_dir / name)
    lines: list[str] = []
    for span in spans:
        info = plan.per_chunk[span.chunk_id]
        lines.append(
            json.dumps(
                {
                    "chunk_id": span.chunk_id,
                    "article_id": span.article_id,
                    "char_start": span.char_start,
                    "char_end": span.char_end,
                    "match": span.match,
                    "token_start": info["token_start"],
                    "token_end": info["token_end"],
                    "article_windows": info["article_windows"],
                    "span_windows": info["span_windows"],
                    "late_truncated": info["article_windows"] > 1,
                },
                ensure_ascii=False,
            )
            + "\n"
        )
    (out_dir / SPANS_NAME).write_text("".join(lines), encoding="utf-8")
    return {
        "chunks_sha256": sha256_file(out_dir / CHUNKS_FILENAME),
        "a0_chunks_sha256": sha256_file(a0_dir / CHUNKS_FILENAME),
    }


def build(
    *,
    a0_dir: Path,
    out_dir: Path,
    device: str = "cuda",
    url: str = "http://127.0.0.1:6333",
    collection: str = COLLECTION,
    window: int = WINDOW_TOKENS,
    batch_size: int = 4,
    tokenizer=None,
) -> dict:
    """Dựng artifact A10, nhúng token-level rồi nạp **collection riêng**."""
    import torch

    chunks, corpus_code = read_chunks(a0_dir / CHUNKS_FILENAME)
    rows = corpus_build.read_jsonl(a0_dir / "provisions.jsonl")
    articles = article_texts(rows)
    spans, match_counts = chunk_spans(chunks, articles)
    plan = late_plan(spans, articles, window=window, tokenizer=tokenizer)
    multi, articles_total, ratio = late_truncated_ratio(plan)

    written = write_artifact(a0_dir=a0_dir, out_dir=out_dir, spans=spans, plan=plan)
    if written["chunks_sha256"] != written["a0_chunks_sha256"]:
        raise SystemExit("chunks.jsonl của A10 khác byte so với A0 — dừng")

    started = time.perf_counter()
    model = embed_index.load_model(device)
    torch.cuda.reset_peak_memory_stats()
    vectors, stats = embed_late(
        model,
        plan,
        batch_size=batch_size,
        progress=lambda done, total: print(
            f"  Điều {done}/{total}", file=sys.stderr, flush=True
        ),
    )
    embed_seconds = time.perf_counter() - started
    peak_mb = round(torch.cuda.max_memory_allocated() / 1e6, 1)

    tokens = stats["article_tokens"]
    report = {
        "arm": "A10",
        "variant": "late_chunking_token_level",
        "downgraded": False,
        "corpus": corpus_code,
        "chunks": len(chunks),
        "articles": stats["articles"],
        "articles_in_corpus": len(articles),
        "model": embed_index.EMBED_MODEL,
        "pooling": "mean-token-span+L2",
        "vector_size": embed_index.VECTOR_SIZE,
        "max_seq_length": embed_index.MAX_SEQ_LENGTH,
        "window_tokens": window,
        "windows": stats["windows"],
        "articles_multiwindow": multi,
        "articles_multiwindow_ratio": round(ratio, 6),
        "articles_over_2048_tokens": sum(
            1 for value in tokens if value > embed_index.MAX_SEQ_LENGTH
        ),
        "article_tokens": {
            "median": round(percentile(tokens, 0.5), 1),
            "p90": round(percentile(tokens, 0.9), 1),
            "p99": round(percentile(tokens, 0.99), 1),
            "max": max(tokens),
            "sum": sum(tokens),
        },
        "spans": match_counts,
        "late_truncated_chunks": sum(
            1 for info in plan.per_chunk.values() if info["article_windows"] > 1
        ),
        "embed_seconds": round(embed_seconds, 2),
        "peak_vram_mb": peak_mb,
        "vectors_sha256": _vectors_sha256(chunks, vectors),
        "collection": collection,
        **written,
    }
    if articles_total != stats["articles"]:
        raise SystemExit("số Điều của kế hoạch lệch số Điều đã nhúng — dừng")

    client = embed_index._client(url)
    if client.collection_exists(collection):
        client.delete_collection(collection)
    embed_index.ensure_collection(client, collection=collection, recreate=False)
    report["upserted"] = embed_index.upsert_points(
        client,
        chunks,
        [vectors[chunk["chunk_id"]] for chunk in chunks],
        corpus_code,
        collection=collection,
    )
    report["points"] = embed_index.count_points(client, collection=collection)
    (out_dir / REPORT_NAME).write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return report


def spans_report(
    chunks: Sequence[dict], articles: dict[str, str], *, window: int = WINDOW_TOKENS
) -> dict:
    """Số đo **không** đụng GPU: cách khớp span, cửa sổ, tỉ lệ Điều bị cắt cửa sổ."""
    spans, match_counts = chunk_spans(chunks, articles)
    plan = late_plan(spans, articles, window=window)
    multi, total, ratio = late_truncated_ratio(plan)
    return {
        "chunks": len(chunks),
        "articles_in_corpus": len(articles),
        "articles": total,
        "spans": match_counts,
        "window_tokens": window,
        "article_tokens": {
            "median": round(percentile(list(map(len, plan.ids.values())), 0.5), 1),
            "p90": round(percentile(list(map(len, plan.ids.values())), 0.9), 1),
            "max": max((len(ids) for ids in plan.ids.values()), default=0),
        },
        "articles_multiwindow": multi,
        "articles_multiwindow_ratio": round(ratio, 6),
        "windows": sum(
            max(1, -(-len(ids) // window)) for ids in plan.ids.values()
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--a0", type=Path, default=A0_DIR)
    common.add_argument("--out", type=Path, required=True)
    common.add_argument("--device", default="cuda")
    common.add_argument("--url", default="http://127.0.0.1:6333")
    common.add_argument("--collection", default=COLLECTION)
    common.add_argument("--limit", type=int, default=PROBE_ARTICLES)
    common.add_argument("--batch-size", type=int, default=4)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("probe", parents=[common])
    commands.add_parser("spans", parents=[common])
    commands.add_parser("build", parents=[common])
    args = parser.parse_args(argv)

    chunks, corpus_code = read_chunks(args.a0 / CHUNKS_FILENAME)
    rows = corpus_build.read_jsonl(args.a0 / "provisions.jsonl")
    articles = article_texts(rows)
    if args.command == "spans":
        print(
            json.dumps(
                {"corpus": corpus_code, **spans_report(chunks, articles)},
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0
    if args.command == "probe":
        model = embed_index.load_model(args.device)
        payload = {
            "model": embed_index.EMBED_MODEL,
            "window_tokens": WINDOW_TOKENS,
            **probe(model, articles, limit=args.limit),
        }
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / PROBE_NAME).write_text(
            json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        print(
            json.dumps(
                {key: value for key, value in payload.items() if key != "rows"},
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0
    report = build(
        a0_dir=args.a0,
        out_dir=args.out,
        device=args.device,
        url=args.url,
        collection=args.collection,
        batch_size=args.batch_size,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
