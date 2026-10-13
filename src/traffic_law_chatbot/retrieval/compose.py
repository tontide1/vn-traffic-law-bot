"""Ghép Tra theo địa chỉ (S1) và rerank với retriever nội dung (ticket P3-01).

B0/B1/B2 đã chuyển vào bộ truy hồi dùng chung (`retrieval.retriever`, ticket
P3-09); mô-đun này chỉ giữ S1 (`s1_rankings`, `combine_s1*`) và rerank — cả hai
vẫn ở đơn vị cũ provision cho tới ticket 12/13.
"""

from traffic_law_chatbot.retrieval import eval as E
from traffic_law_chatbot.retrieval import rerank as R
from traffic_law_chatbot.retrieval.address_lookup import AddressIndex

__all__ = [
    "S1_MODES",
    "combine_s1",
    "combine_s1_auto",
    "combine_s1_first",
    "doc_of",
    "reranked_rankings",
    "s1_rankings",
]

S1_MODES = ("auto", "auto-boost", "first", "fuse")


def s1_rankings(
    questions: list[E.GoldQuestion], rows: list[dict]
) -> tuple[dict[str, list[str]], dict[str, str], dict[str, list[str]]]:
    """S1: tra theo **địa chỉ pháp lý** trong câu hỏi → ID provision thật.

    Trả `(rankings, resolutions, docs)`: danh sách provision (câu không có địa chỉ
    nhận danh sách rỗng), kết quả phân giải, và các văn bản được nêu trong câu.
    """
    index = AddressIndex.from_corpus(rows)
    rankings: dict[str, list[str]] = {}
    resolutions: dict[str, str] = {}
    docs: dict[str, list[str]] = {}
    for question in questions:
        result = index.lookup(question.question)
        rankings[question.qid] = list(result.provision_ids)
        resolutions[question.qid] = result.resolution
        docs[question.qid] = sorted(
            {m.doc_id for m in result.mentions if m.doc_id}
        )
    return rankings, resolutions, docs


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
        return combine_s1_auto(
            s1, base, docs, depth=depth, boost=mode == "auto-boost"
        )
    raise ValueError(f"s1-mode lạ: {mode!r} (chỉ {', '.join(S1_MODES)})")


def reranked_rankings(
    questions: list[E.GoldQuestion],
    base: dict[str, list[str]],
    rows: list[dict],
    *,
    model_key: str,
    candidates: int,
    r2_weights: str | None = None,
) -> dict[str, list[str]]:
    """Rerank top-N ứng viên (provision ID phân biệt) bằng text provision.

    `model_key`: "r1" (AITeamVN gốc) hoặc "r2" (checkpoint UIT-DSC — cần
    `r2_weights`, thiếu thì `ModelUnavailable` rõ ràng chứ không bịa điểm). Chấm ở mức
    provision (cùng không gian với gold); số độ trễ đo riêng trên chunk thật.
    """
    if model_key == "r1":
        bundle = R.load_reranker(R.R1_MODEL, revision=R.R1_REVISION)
    elif model_key == "r2":
        if not r2_weights:
            raise R.ModelUnavailable(
                "cần trọng số checkpoint-4500 (--r2-weights): chưa có trên máy "
                "này (thư mục UIT-DSC chỉ còn config/tokenizer, chưa publish Hub, "
                "không có Kaggle creds)"
            )
        bundle = R.load_reranker(r2_weights)
    else:
        raise ValueError(f"model rerank lạ: {model_key!r} (chỉ r1/r2)")
    texts = {row["id"]: row["text"] for row in rows if row.get("id")}
    out: dict[str, list[str]] = {}
    for question in questions:
        unique = list(dict.fromkeys(base.get(question.qid, ())))[:candidates]
        present = [pid for pid in unique if pid in texts]
        scores = (
            R.score_pairs(bundle, question.question, [texts[pid] for pid in present])
            if present
            else []
        )
        ordered = R.reranked_order(present, scores)
        ordered += [pid for pid in unique if pid not in texts]
        out[question.qid] = ordered
    return out
