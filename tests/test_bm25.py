"""Test BM25 tự viết: đúng 3 cổng mà BM25X đã trượt (ADR-0014)."""

import re
from pathlib import Path

from traffic_law_chatbot.retrieval import BM25, tokenize

FIXTURE = Path(__file__).parent / "fixtures" / "nd168_dieu5_dieu6.txt"


def test_respects_pre_tokenized_so_hieu():
    """Cổng 1: số hiệu là một term duy nhất, văn bản rời rạc không khớp."""
    docs = [
        tokenize("Năm 168 có 2024 trường hợp bị xử phạt theo NĐ và CP quy định."),
        tokenize("Căn cứ Nghị định 168/2024/NĐ-CP của Chính phủ về giao thông."),
    ]
    top = BM25(docs).search(tokenize("168/2024/NĐ-CP"), k=2)
    assert [i for i, _ in top] == [1]


def test_bigram_ranks_adjacent_above_scattered():
    """Cổng 2: bigram đẩy văn bản có cụm từ liền nhau lên trên."""
    docs = [
        tokenize("Quyền của người bị tước khi sử dụng xe được bảo đảm."),
        tokenize("Điều 5. Tước quyền sử dụng giấy phép, chứng chỉ hành nghề."),
    ]
    top = BM25(docs).search(tokenize("tước quyền"), k=2)
    assert [i for i, _ in top] == [1, 0]


def test_fixture_dieu5_ranked_first():
    """Đầu-cuối trên fixture NĐ 168: hỏi về tước quyền -> Điều 5 lên đầu."""
    parts = re.split(r"(?=Điều \d)", FIXTURE.read_text(encoding="utf-8"))
    parts = [p for p in parts if p.strip()]
    docs = [tokenize(p) for p in parts]
    top = BM25(docs).search(tokenize("tước quyền sử dụng giấy phép"), k=2)
    assert top and parts[top[0][0]].startswith("Điều 5.")


def test_empty_query_returns_nothing():
    assert BM25([tokenize("Điều 5. Tước quyền sử dụng.")]).search([], k=5) == []
