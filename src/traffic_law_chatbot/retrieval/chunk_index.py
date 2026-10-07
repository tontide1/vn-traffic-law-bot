"""Index BM25 trên chunk (ADR-0014): tokenizer pháp lý + BM25 tự viết.

Chỉ là lớp ghép mỏng: chunk → `tokenize` → `BM25`; tìm kiếm trả về chunk kèm
điểm. Trạng thái hiệu lực (bãi bỏ/bị sửa) áp ở ticket 18, không ở đây.
"""

from dataclasses import dataclass

from traffic_law_chatbot.retrieval.bm25 import BM25
from traffic_law_chatbot.retrieval.tokenizer import tokenize

__all__ = ["ChunkIndex"]


@dataclass
class ChunkIndex:
    """Index BM25 trên một danh sách chunk; `search` trả `[(chunk, score)]`."""

    chunks: list[dict]
    bm25: BM25

    @classmethod
    def build(
        cls, chunks: list[dict], *, k1: float = 1.5, b: float = 0.75
    ) -> "ChunkIndex":
        docs = [tokenize(chunk["text"]) for chunk in chunks]
        return cls(chunks=list(chunks), bm25=BM25(docs, k1=k1, b=b))

    def search(self, query: str, k: int = 5) -> list[tuple[dict, float]]:
        return [
            (self.chunks[index], score)
            for index, score in self.bm25.search(tokenize(query), k=k)
        ]
