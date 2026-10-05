"""BM25 tự viết (thuần stdlib): nhận token đã tách sẵn, hỗ trợ bigram.

Thay BM25X sau spike P0-02 trượt cả 3 cổng (xem ADR-0014). Nhận đúng
output của tokenizer pháp lý nên số hiệu và địa chỉ pháp lý không bao
giờ bị tách lại. Bigram (nối bằng khoảng trắng) do engine tự sinh để
xấp xỉ từ ghép tiếng Việt.
"""

import math
from collections import Counter


def _ngrams(tokens: list[str], n: int) -> list[str]:
    return [" ".join(tokens[i : i + n]) for i in range(len(tokens) - n + 1)]


class BM25:
    """BM25 Lucene trên token tách sẵn: ``BM25(docs).search(query, k)``."""

    def __init__(
        self,
        docs: list[list[str]],
        k1: float = 1.5,
        b: float = 0.75,
        ngram_range: tuple[int, int] = (1, 2),
    ):
        self.k1 = k1
        self.b = b
        self._ngram_range = ngram_range
        self._tfs: list[Counter] = []
        df: Counter = Counter()
        total_len = 0
        for tokens in docs:
            tf = Counter(self._terms(tokens))
            self._tfs.append(tf)
            total_len += sum(tf.values())
            df.update(tf.keys())
        self._df = df
        self._n = len(docs)
        self._avgdl = total_len / len(docs) if docs else 0.0

    def _terms(self, tokens: list[str]) -> list[str]:
        lo, hi = self._ngram_range
        return [t for n in range(lo, hi + 1) for t in _ngrams(tokens, n)]

    def _idf(self, term: str) -> float:
        df = self._df.get(term, 0)
        return math.log(1 + (self._n - df + 0.5) / (df + 0.5))

    def search(self, query: list[str], k: int = 10) -> list[tuple[int, float]]:
        """Trả về ``[(doc_index, score)]`` giảm dần, loại score 0."""
        scores = []
        for i, tf in enumerate(self._tfs):
            dl = sum(tf.values())
            s = 0.0
            for term in set(self._terms(query)):
                f = tf.get(term)
                if not f:
                    continue
                s += (
                    self._idf(term)
                    * f
                    * (self.k1 + 1)
                    / (f + self.k1 * (1 - self.b + self.b * dl / self._avgdl))
                )
            scores.append((i, s))
        scores.sort(key=lambda x: x[1], reverse=True)
        return [(i, s) for i, s in scores[:k] if s > 0]
