"""Ghép Tra theo địa chỉ (S1) với retriever nội dung — **chỉ còn để giữ bộ test
chính sách `s1-mode`** (ticket P3-01, box 9 ticket P3-13: bộ test tra theo địa chỉ
không được sửa).

Từ ticket P3-13, S1 là **bước** của bộ truy hồi (`retrieval.retriever`,
`STEPS["s1"]`) và `s1`/`b2s1`/`r1`/`r2` chạy qua đó — không còn đường ghép thứ hai.
`combine_s1_auto`/`combine_s1_first` giữ nguyên vì `tests/test_address_lookup.py`
ghim chúng; `s1_rankings`/`reranked_rankings` (đường cũ chấm text dòng provision)
đã xoá.
"""

from traffic_law_chatbot.retrieval import eval as E

__all__ = [
    "S1_MODES",
    "combine_s1",
    "combine_s1_auto",
    "combine_s1_first",
    "doc_of",
]

S1_MODES = ("auto", "auto-boost", "first", "fuse")


def doc_of(provision_id: str) -> str:
    """Văn bản của một provision (bỏ hậu tố part `#pN`)."""
    return provision_id.split(":", 1)[0].split("#", 1)[0]


def combine_s1_auto(
    s1: dict[str, list[str]],
    other: dict[str, list[str]],
    docs: dict[str, list[str]],
    *,
    depth: int,
    boost: bool,
) -> dict[str, list[str]]:
    """`s1-mode auto`: prepend **chỉ khi** địa chỉ tới provision cụ thể.

    `boost=False` (auto): câu chỉ nêu văn bản ⇒ **lùi về base** (S1 không có kết
    quả). `boost=True` (auto-boost): vẫn ưu tiên chunk thuộc văn bản được nêu
    nhưng **giữ nguyên thứ tự của retriever nội dung** (phân hoạch ổn định) —
    không nhồi danh sách Điều như `first` cũ.
    """
    out: dict[str, list[str]] = {}
    for qid in set(s1) | set(other):
        base = list(other.get(qid, ()))
        specific = list(s1.get(qid, ()))
        if specific:
            merged: list[str] = []
            for pid in specific + base:
                if pid not in merged:
                    merged.append(pid)
            out[qid] = merged[:depth]
            continue
        if boost and docs.get(qid):
            wanted = set(docs[qid])
            preferred = [pid for pid in base if doc_of(pid) in wanted]
            rest = [pid for pid in base if doc_of(pid) not in wanted]
            out[qid] = (preferred + rest)[:depth]
            continue
        out[qid] = base[:depth]
    return out


def combine_s1_first(
    s1: dict[str, list[str]], other: dict[str, list[str]], *, depth: int
) -> dict[str, list[str]]:
    """`s1-mode first`: ứng viên S1 trước, rồi phần còn lại của retriever nội dung."""
    out: dict[str, list[str]] = {}
    for qid in set(s1) | set(other):
        merged: list[str] = []
        for pid in list(s1.get(qid, ())) + list(other.get(qid, ())):
            if pid not in merged:
                merged.append(pid)
        out[qid] = merged[:depth]
    return out


def combine_s1(
    mode: str,
    s1: dict[str, list[str]],
    base: dict[str, list[str]],
    docs: dict[str, list[str]],
    *,
    rrf_k: int,
    depth: int,
) -> dict[str, list[str]]:
    """Ghép S1 với retriever nội dung (`base`, thường là b2) theo `--s1-mode`."""
    if mode == "first":
        return combine_s1_first(s1, base, depth=depth)
    if mode == "fuse":
        return E.rrf_fuse({"s1": s1, "b2": base}, k=rrf_k, top=depth)
    if mode in ("auto", "auto-boost"):
        return combine_s1_auto(s1, base, docs, depth=depth, boost=mode == "auto-boost")
    raise ValueError(f"s1-mode lạ: {mode!r} (chỉ {', '.join(S1_MODES)})")
