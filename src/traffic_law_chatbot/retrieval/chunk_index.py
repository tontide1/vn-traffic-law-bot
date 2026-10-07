"""Index BM25 trên chunk (ADR-0014): tokenizer pháp lý + BM25 tự viết.

Lớp ghép mỏng: chunk → `tokenize` → `BM25`; tìm kiếm trả về chunk kèm điểm.

**Trạng thái hiệu lực áp ở đây, không ở chunker** (ADR-0016, ADR-0002 addendum):
chunker chỉ cắt chữ; bước dựng index mới bỏ chunk của provision bị bãi bỏ và gắn
liên kết tới provision sửa đổi. Giao diện trạng thái (ticket 16) nằm trên dòng
provision của `provisions.jsonl`:

- `status` ∈ `con_hieu_luc` | `bi_bai_bo` | `bi_sua_doi`; **thiếu `status` nghĩa là
  `con_hieu_luc`** (corpus chưa có trạng thái vẫn index được);
- `status_via`: danh sách ID provision sửa đổi (liên kết "provision mới");
- `status_inherited_from`: provision mà trạng thái được kế thừa từ đó.

Quy tắc lọc (chốt với chủ dự án ở ticket 18):

1. chunk của văn bản `index = false` không vào index;
2. provision (hoặc **tổ tiên** của nó) `bi_bai_bo` ⇒ bỏ mọi chunk của provision đó
   (kể cả `~n`, `#tail` — chúng cùng `provision_id`);
3. nếu **mọi** provision đóng góp phần thân của chunk đều `bi_bai_bo` (ví dụ Khoản
   mà tất cả Điểm con bị bãi bỏ, hoặc Điều sửa đổi mà mọi đoạn trích bị bãi bỏ) ⇒ bỏ
   chunk: phần còn lại chỉ là Lời dẫn rỗng nghĩa (text của Điều/Khoản có con là
   Lời dẫn ở header, không tính là nội dung còn sống);
4. chunk giữ lại mà phần thân có provision `bi_bai_bo` thì **cắt đúng các dòng của
   provision đó** khỏi `body`/`text` trước khi token hoá (ADR-0002 addendum: không
   đưa nguyên văn điều đã bị bãi bỏ vào BM25/embedding/ngữ cảnh trả lời). Khớp
   nguyên dòng theo `rows`, không so chuỗi mờ; dòng cần cắt không tìm thấy ⇒ raise;
   `repealed_payload` giữ danh sách ID đã cắt làm metadata; cắt xong mà thân rỗng thì
   bỏ chunk (quy tắc 3);
5. còn lại thì index; nếu provision đó, một tổ tiên, hoặc một provision đóng góp
   thân là `bi_sua_doi` thì chunk mang `status="bi_sua_doi"` + `via` (hợp của
   `status_via`) để bước truy hồi ưu tiên provision mới và UI ghi chú.
"""

from collections import defaultdict
from dataclasses import dataclass, field

from traffic_law_chatbot.corpus.embed_tokenizer import count_tokens
from traffic_law_chatbot.retrieval.bm25 import BM25
from traffic_law_chatbot.retrieval.tokenizer import tokenize

__all__ = [
    "STATUS_AMENDED",
    "STATUS_LIVE",
    "STATUS_REPEALED",
    "ChunkIndex",
    "apply_status",
    "provision_status",
]

STATUS_LIVE = "con_hieu_luc"
STATUS_REPEALED = "bi_bai_bo"
STATUS_AMENDED = "bi_sua_doi"


def provision_status(row: dict) -> str:
    """Trạng thái hiệu lực của một dòng provision; thiếu `status` ⇒ còn hiệu lực."""
    return row.get("status") or STATUS_LIVE


def _ancestors(row: dict, by_id: dict[str, dict]) -> list[dict]:
    chain: list[dict] = []
    seen = 0
    current = by_id.get(row.get("parent"))
    while current is not None and seen < 50:
        chain.append(current)
        current = by_id.get(current.get("parent"))
        seen += 1
    return chain


def _lines_to_cut(chunk: dict, node: dict) -> list[str]:
    """Các dòng của provision bị bãi bỏ cần cắt khỏi thân chunk (khớp nguyên dòng).

    Chỉ cắt khi provision đó thật sự có mặt trong thân chunk này (chunk `~n`/`#tail`
    của cùng gốc có thể không chứa nó). Có dòng nào không tìm thấy ⇒ raise (không
    đoán: thà lộ ra còn hơn để nguyên văn điều đã bãi bỏ trong index).
    """
    body_lines = chunk["body"].splitlines()
    wanted = [line for line in node["text"].splitlines() if line.strip()]
    if not any(line in body_lines for line in wanted):
        return []
    missing = [line for line in wanted if line not in body_lines]
    if missing:
        raise ValueError(
            f"{chunk['chunk_id']}: thiếu dòng của provision bị bãi bỏ "
            f"{node.get('id')}: {missing[0][:60]!r}"
        )
    return wanted


def _cut_lines(chunk: dict, lines: list[str]) -> str:
    """Bỏ đúng một lần mỗi dòng trong `lines` khỏi thân (khớp nguyên dòng)."""
    remaining = list(chunk["body"].splitlines())
    for line in lines:
        remaining.remove(line)
    while remaining and not remaining[0].strip():
        remaining.pop(0)
    while remaining and not remaining[-1].strip():
        remaining.pop()
    return "\n".join(remaining)


def _payload_ids(
    root: dict,
    children: dict[str, list[dict]],
    roots: set[str],
) -> list[dict]:
    """Provision đóng góp phần thân của chunk gốc `root` (định danh, không so chuỗi).

    Lấy đúng cách chunker chia: node nào là gốc chunk thì phần thân của nó nằm ở
    chunk khác, không nằm trong chunk này.
    """
    payload = [root]

    def collect(node: dict) -> None:
        for child in children.get(node["id"] or "", []):
            if child["id"] in roots:
                continue
            payload.append(child)
            collect(child)

    collect(root)
    return payload


@dataclass
class ChunkIndex:
    """Index BM25 trên một danh sách chunk; `search` trả `[(chunk, score)]`."""

    chunks: list[dict]
    bm25: BM25
    stats: dict = field(default_factory=dict)

    @classmethod
    def build(
        cls,
        chunks: list[dict],
        *,
        rows: list[dict] | None = None,
        k1: float = 1.5,
        b: float = 0.75,
    ) -> "ChunkIndex":
        """Dựng index; truyền `rows` (mọi provision của corpus) để áp trạng thái."""
        stats: dict = {}
        indexed = list(chunks)
        if rows is not None:
            indexed, stats = apply_status(chunks, rows)
        docs = [tokenize(chunk["text"]) for chunk in indexed]
        return cls(chunks=indexed, bm25=BM25(docs, k1=k1, b=b), stats=stats)

    def search(self, query: str, k: int = 5) -> list[tuple[dict, float]]:
        return [
            (self.chunks[index], score)
            for index, score in self.bm25.search(tokenize(query), k=k)
        ]


def apply_status(
    chunks: list[dict], rows: list[dict]
) -> tuple[list[dict], dict]:
    """Lọc chunk theo trạng thái hiệu lực và gắn metadata trạng thái.

    `rows`: mọi dòng provision của corpus (cần `id`, `parent`, `status`,
    `status_via`, `index`). Trả `(chunk giữ lại, thống kê)`.
    """
    by_id = {row["id"]: row for row in rows if row.get("id")}
    # Cờ `index` là của cả văn bản: mọi dòng của cùng `doc_id` phải cùng giá trị.
    # Dữ liệu hỗn hợp là lỗi người khai (registry/tầng dựng), không phải ca dùng —
    # `or`-ghép sẽ âm thầm biến "nửa văn bản được index" thành được index.
    doc_indexed: dict[str, bool] = {}
    for row in rows:
        doc_id = row.get("doc_id")
        if not doc_id:
            continue
        flag = bool(row.get("index", True))
        if doc_id in doc_indexed and doc_indexed[doc_id] != flag:
            raise ValueError(
                f"{doc_id}: cờ `index` không nhất quán trong cùng văn bản "
                f"({doc_indexed[doc_id]} vs {flag}) — sửa registry, không đoán"
            )
        doc_indexed[doc_id] = flag
    children: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        if row.get("parent"):
            children[row["parent"]].append(row)
    roots = {chunk["provision_id"] for chunk in chunks}

    decisions: dict[str, dict] = {}
    stats = {
        "chunks_in": len(chunks),
        "dropped_not_indexed_document": 0,
        "dropped_repealed": 0,
        "dropped_repealed_payload": 0,
        "trimmed": 0,
        "trimmed_lines": 0,
        "dropped_empty_after_trim": 0,
        "amended": 0,
        "live": 0,
    }

    def decide(provision_id: str) -> dict:
        if provision_id in decisions:
            return decisions[provision_id]
        row = by_id.get(provision_id)
        decision = {"drop": False, "status": STATUS_LIVE, "via": [], "repealed": []}
        if row is None:
            decisions[provision_id] = decision
            return decision
        chain = [row, *_ancestors(row, by_id)]
        via: list[str] = []
        statuses = []
        for node in chain:
            status = provision_status(node)
            statuses.append(status)
            for link in node.get("status_via") or []:
                if link not in via:
                    via.append(link)
        if STATUS_REPEALED in statuses:
            decision.update({"drop": True, "status": STATUS_REPEALED, "via": via})
            decisions[provision_id] = decision
            return decision
        payload = _payload_ids(row, children, roots)
        # Text của gốc chỉ là "nội dung còn sống" khi nó là payload (Điểm, hoặc
        # Khoản/Điều không còn con cấu trúc); Điều/Khoản có con thì text của nó là
        # Lời dẫn ở header, không cứu được chunk khi mọi con bị bãi bỏ.
        structural = [
            child
            for child in children.get(row["id"] or "", [])
            if child["kind"] in ("clause", "item")
        ]
        root_is_payload = row["kind"] == "item" or (
            row["kind"] == "clause" and not structural
        )
        judged = payload if root_is_payload else payload[1:]
        payload_statuses = [provision_status(node) for node in judged]
        repealed_payload = [
            node["id"]
            for node in payload
            if provision_status(node) == STATUS_REPEALED and node.get("id")
        ]
        if judged and all(status == STATUS_REPEALED for status in payload_statuses):
            decision.update(
                {
                    "drop": True,
                    "status": STATUS_REPEALED,
                    "via": via,
                    "repealed": repealed_payload,
                }
            )
            decisions[provision_id] = decision
            return decision
        # `bi_sua_doi` chỉ theo bản thân/tổ tiên/provision **còn sống** trong thân:
        # provision bị bãi bỏ được cắt khỏi thân (quy tắc 4) nên không làm chunk
        # thành "bị sửa đổi"; việc cắt đó ghi ở `repealed_payload`.
        live_payload = [
            node for node in judged if provision_status(node) != STATUS_REPEALED
        ]
        live_payload_statuses = [provision_status(node) for node in live_payload]
        for node in live_payload:
            for link in node.get("status_via") or []:
                if link not in via:
                    via.append(link)
        if STATUS_AMENDED in (statuses + live_payload_statuses):
            decision["status"] = STATUS_AMENDED
        decision["via"] = via
        decision["repealed"] = repealed_payload
        decisions[provision_id] = decision
        return decision

    kept: list[dict] = []
    for chunk in chunks:
        if not doc_indexed.get(chunk["doc_id"], True):
            stats["dropped_not_indexed_document"] += 1
            continue
        decision = decide(chunk["provision_id"])
        if decision["drop"]:
            stats["dropped_repealed"] += 1
            if decision["repealed"]:
                stats["dropped_repealed_payload"] += 1
            continue
        cut_lines: list[str] = []
        cut_ids: list[str] = []
        for provision_id in decision["repealed"]:
            node = by_id.get(provision_id)
            if node is None:
                continue
            lines = _lines_to_cut(chunk, node)
            if lines:
                cut_lines += lines
                cut_ids.append(provision_id)
        body = chunk["body"]
        text = chunk["text"]
        if cut_lines:
            body = _cut_lines(chunk, cut_lines)
            text = "\n".join(part for part in (chunk["header"], body) if part)
            stats["trimmed"] += 1
            stats["trimmed_lines"] += len(cut_lines)
            if not body.strip():
                stats["dropped_empty_after_trim"] += 1
                continue
        stats["amended" if decision["status"] == STATUS_AMENDED else "live"] += 1
        kept.append(
            {
                **chunk,
                "status": decision["status"],
                "via": list(decision["via"]),
                "repealed_payload": cut_ids,
                "body": body,
                "text": text,
                "n_tokens": count_tokens(text),
            }
        )
    stats["chunks_out"] = len(kept)
    return kept, stats
