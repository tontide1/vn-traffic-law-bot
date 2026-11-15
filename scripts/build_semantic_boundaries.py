"""Ngưỡng cắt của arm A7 — nhúng **từng câu** rồi ghi `sentences.jsonl` (P10-04).

Đặc tả đăng ký trước: ADR-0033 §1 (A7) + addendum B9. Script này chỉ làm **một**
việc: biến text nối của mỗi văn bản thành ranh giới câu + khoảng cách `1 − cos` của
cặp câu **liền kề trong cùng `doc_id`**, để bước dựng chunk
(`scripts/build_window_artifacts.py --arm A7`) vẫn thuần CPU và tất định.

    uv run --extra embed python scripts/build_semantic_boundaries.py \\
        --out artifacts/p10-strategy/A7

Ghi `sentences.jsonl` (mỗi dòng một văn bản):

- `doc_id`, `spans` (offset ký tự của từng câu trong text nối của văn bản),
- `distances` (`len(spans) - 1` giá trị, `distances[i]` = `1 − cos(câu i, câu i+1)`),
- `n_tokens` (token của từng câu, để đọc lại số câu bị model cắt cụt).

Ba quyết định không mở lại:

- Nhúng **chữ thô của câu**, cùng model corpus (`AITeamVN/Vietnamese_Embedding`),
  **không prefix/instruction**, không header, pooling CLS + L2 như `embed_index`
  ⇒ `cos` = tích vô hướng. Đây là "đổi cắt + đổi cách tạo vector câu" của A7.
- Ranh giới câu dùng **đúng** `_semantic_sentences` của script dựng chunk (cùng luật
  `chunker.sentence_pieces`, ADR-0033 addendum B4) — nạp lại module đó thay vì chép
  regex, để ranh giới ở bước nhúng và bước cắt không bao giờ lệch.
- Không cặp nào vắt qua `doc_id`: mỗi văn bản nhúng riêng, `distances` tính trong
  nội bộ văn bản đó.

Chạy lại cho **cùng** `sentences.jsonl`: `model.encode` tất định trên cùng máy/model
(fp16, batch cố định), nên ngưỡng Q90 và mọi điểm cắt tái lập được từng bit.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

from traffic_law_chatbot.corpus import build
from traffic_law_chatbot.corpus.embed_tokenizer import count_tokens
from traffic_law_chatbot.retrieval.embed_index import (
    MAX_SEQ_LENGTH,
    embed_texts,
    load_model,
)

__all__ = [
    "SENTENCES_FILENAME",
    "doc_boundaries",
    "main",
]

REPO_ROOT = Path(__file__).resolve().parents[1]
SENTENCES_FILENAME = "sentences.jsonl"
# `count_tokens` tính cả `<s>`/`</s>`; model chỉ nhận `MAX_SEQ_LENGTH` token.
SENTENCE_MAX_TOKENS = MAX_SEQ_LENGTH - 2


def _load_window_builder():
    """Nạp `scripts/build_window_artifacts.py` (cùng cách `build_a1_artifact.py`)."""
    path = Path(__file__).with_name("build_window_artifacts.py")
    spec = importlib.util.spec_from_file_location("build_window_artifacts", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


_WINDOWS = _load_window_builder()


def doc_boundaries(
    model, text: str, spans: list[tuple[int, int]], batch_size: int
) -> dict:
    """Ranh giới câu của **một** văn bản + khoảng cách `1 − cos` của cặp liền kề.

    Vector đã Normalize L2 (pooling CLS + Normalize của model) nên `cos` = tích vô
    hướng; `distances[i] = 1 − dot(v[i], v[i+1])`, tính **trong** văn bản này.
    """
    sentences = [text[start:end] for start, end in spans]
    n_tokens = [count_tokens(sentence) for sentence in sentences]
    if len(sentences) < 2:
        return {"spans": spans, "distances": [], "n_tokens": n_tokens}
    vectors = embed_texts(model, sentences, batch_size=batch_size)
    matrix = np.asarray(vectors, dtype="float32")
    dots = np.einsum("ij,ij->i", matrix[:-1], matrix[1:])
    distances = (1.0 - dots).astype("float64").tolist()
    return {"spans": spans, "distances": distances, "n_tokens": n_tokens}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--artifacts", type=Path, default=build.COMMITTED)
    parser.add_argument("--out", type=Path, default=Path("artifacts/p10-strategy/A7"))
    # 8 chứ không 32/64: câu dài nhất 2.133 token, `encode` gom câu cùng độ dài vào
    # một batch nên batch lớn đệm tới 2.048 token/câu và nổ VRAM trên GPU 6 GB.
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--device", default="cuda")
    args = parser.parse_args(argv)

    try:
        digest = _WINDOWS.verify_provisions(args.artifacts / "provisions.jsonl")
    except _WINDOWS.WindowBuildError as exc:
        raise SystemExit(str(exc)) from exc

    rows = build.read_jsonl(args.artifacts / "provisions.jsonl")
    documents = {
        row["doc_id"]: row
        for row in build.read_jsonl(args.artifacts / "documents.jsonl")
    }
    prepared = _WINDOWS.build_corpus(rows, documents)
    model = load_model(args.device)

    records: list[dict] = []
    truncated = 0
    for doc_id in sorted(prepared.streams):
        stream = prepared.streams[doc_id]
        spans = _WINDOWS._semantic_sentences(stream.text)
        record = doc_boundaries(model, stream.text, spans, args.batch_size)
        truncated += sum(1 for n in record["n_tokens"] if n > SENTENCE_MAX_TOKENS)
        records.append({"doc_id": doc_id, **record})
        print(
            f"{doc_id}: {len(record['spans'])} câu, "
            f"{len(record['distances'])} khoảng cách",
            flush=True,
        )

    args.out.mkdir(parents=True, exist_ok=True)
    path = args.out / SENTENCES_FILENAME
    path.write_text(
        "".join(
            json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n"
            for record in records
        ),
        encoding="utf-8",
    )

    distances = [value for record in records for value in record["distances"]]
    threshold = _WINDOWS.percentile(distances, _WINDOWS.SEMANTIC_Q)
    sentences = sum(len(record["spans"]) for record in records)
    cuts = sum(1 for value in distances if value >= threshold)
    print(
        f"corpus {_WINDOWS.CORPUS_CODE} sha256={digest[:12]}… | "
        f"{len(records)} văn bản, {sentences} câu, {len(distances)} khoảng cách"
    )
    print(
        f"Q{_WINDOWS.SEMANTIC_Q:.2f} = {threshold:.6f} | cắt {cuts} "
        f"({cuts / len(distances):.4f} số cặp) ⇒ tối đa {cuts + len(records)} đoạn"
    )
    print(f"câu vượt {SENTENCE_MAX_TOKENS} token (model cắt cụt): {truncated}")
    print(f"sentences -> {path}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
