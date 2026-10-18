"""Câu trả lời dựng sẵn (ADR-0024): định dạng lưu, tự vô hiệu theo Bản corpus, top-k.

Mỗi dòng JSONL là một `Prebuilt`: câu hỏi, văn bản, `chunks` (payload sự kiện
`evidence` để UI vẽ chip trích dẫn), `vehicle` (`"tat_ca"` hoặc một loại xe), mã Bản
corpus + model + mã băm prompt sinh ra nó, và `approved` (chủ dự án duyệt từng câu;
chưa duyệt thì không nạp). Câu chỉ dùng được khi `corpus` trùng Bản corpus đang chạy
(kiểm ở `jev.decide`), nên mint Bản corpus mới là mọi câu cũ tự vô hiệu.

`top_k` tìm trên **chính các câu hỏi của bộ** bằng BM25 sẵn có (+ tín hiệu dense tuỳ
chọn, bơm qua `dense`; không tự nạp embedding). Điểm khớp 0–1 = min(BM25 chuẩn hoá
theo điểm tự khớp của câu bộ, tỷ lệ token câu hỏi có trong câu bộ[, cosine dense]);
hai chiều để câu có thêm chi tiết ("chở người") không khớp trọn với câu ngắn hơn.

Env: `PREBUILT_ANSWERS_PATH` (mặc định `data/prebuilt/answers.jsonl`; thiếu tệp thì
bộ rỗng).
"""

from __future__ import annotations

import json
import os
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from traffic_law_chatbot.retrieval.bm25 import BM25
from traffic_law_chatbot.retrieval.tokenizer import tokenize

__all__ = ["Candidate", "Prebuilt", "PrebuiltBank", "record_from_turn"]

PATH_ENV = "PREBUILT_ANSWERS_PATH"
DEFAULT_PATH = Path("data/prebuilt/answers.jsonl")
Dense = Callable[[str, Sequence[str]], Sequence[float]]


@dataclass(frozen=True)
class Prebuilt:
    id: str
    question: str
    text: str
    chunks: tuple[dict, ...]
    vehicle: str
    corpus: str
    model: str
    prompt_sha256: str
    approved: bool = False


@dataclass(frozen=True)
class Candidate:
    record: Prebuilt
    score: float


class PrebuiltBank:
    def __init__(self, records: Sequence[Prebuilt]) -> None:
        self.records = tuple(r for r in records if r.approved)
        self._by_id = {r.id: r for r in self.records}
        self._tokens = [tokenize(r.question) for r in self.records]
        self._bm25 = BM25(self._tokens)
        # Điểm câu bộ tự khớp chính nó: mẫu số chuẩn hoá về 0–1.
        self._self = [self._score_of(i, t) for i, t in enumerate(self._tokens)]

    def _score_of(self, index: int, query: list[str]) -> float:
        hits = dict(self._bm25.search(query, k=len(self.records)))
        return hits.get(index, 0.0)

    @classmethod
    def from_file(cls, path: Path) -> PrebuiltBank:
        rows = [
            json.loads(line)
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        return cls([Prebuilt(**{**r, "chunks": tuple(r["chunks"])}) for r in rows])

    @classmethod
    def from_env(cls) -> PrebuiltBank:
        path = Path(os.environ.get(PATH_ENV) or DEFAULT_PATH)
        return cls.from_file(path) if path.is_file() else cls([])

    def get(self, record_id: str) -> Prebuilt | None:
        return self._by_id.get(record_id)

    def top_k(
        self, question: str, k: int = 5, dense: Dense | None = None
    ) -> list[Candidate]:
        """Top-k câu của bộ khớp `question`, điểm giảm dần (loại điểm 0)."""
        if not self.records:
            return []
        query = tokenize(question)
        bm = dict(self._bm25.search(query, k=len(self.records)))
        cos = dense(question, [r.question for r in self.records]) if dense else None
        qset = set(query)
        out = []
        for i, record in enumerate(self.records):
            if i not in bm:
                continue
            score = min(
                bm[i] / self._self[i] if self._self[i] else 0.0,
                len(qset & set(self._tokens[i])) / len(qset) if qset else 0.0,
                1.0,
            )
            if cos is not None:
                score = min(score, cos[i])
            if score > 0:
                out.append(Candidate(record, score))
        return sorted(out, key=lambda c: -c.score)[:k]


def record_from_turn(
    record_id: str,
    question: str,
    vehicle: str,
    result,
    events: Sequence[tuple[str, dict]],
) -> Prebuilt:
    """Dựng bản ghi (`approved=False`) từ một lượt pipeline mặc định.

    Chỉ nhận lượt `answer` (Kiểm tra trích dẫn không cảnh báo); `chunks` lấy từ sự kiện
    `evidence`; model + mã băm prompt là của lần sinh thật trong trace.
    """
    if result.status != "answer":
        raise ValueError(f"lượt không sạch (status={result.status!r}), không dựng sẵn")
    chunks = next(p["chunks"] for name, p in events if name == "evidence")
    return Prebuilt(
        id=record_id,
        question=question,
        text=result.text,
        chunks=tuple(chunks),
        vehicle=vehicle,
        corpus=result.trace["corpus"],
        model=result.trace["model"]["generator"],
        prompt_sha256=result.trace["prompt_sha256"]["generator"],
    )
