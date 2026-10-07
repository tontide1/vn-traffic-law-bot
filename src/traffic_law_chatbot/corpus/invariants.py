"""Bộ bất biến chống chunk sai (ADR-0016, ADR-0017) — ticket 10 dựng trên 168.

`violations(rows, chunks)` trả về danh sách lỗi (rỗng = đạt). Các cổng:

1. **Thân chunk đúng bằng payload**: thân của chunk gốc `P` phải là **đa tập** text
   của các provision trong cây con `P` mà không có chunk gốc nào bên dưới (payload).
   So theo định danh provision, không so chuỗi: NĐ 168 có những Điểm khác nhau
   nhưng text giống hệt (Điều 6 và Điều 8), so chuỗi sẽ báo lỗi giả.
2. **Không mất chữ**: mọi provision trong phạm vi (dưới một Điều) phải xuất hiện
   trong chữ của ít nhất một chunk; provision là gốc chunk/tiêu đề/Lời dẫn thì
   nằm ở header của một chunk trong cây con của nó.
3. **Lời dẫn được mang**: mỗi chunk chứa text của mọi provision cha (Điều, Khoản)
   — cổng giữ con số pháp lý ở Lời dẫn của Khoản khi Điểm bị tách chunk.
4. **Con số pháp lý**: mọi dãy số trong text của một provision xuất hiện trong ít
   nhất một chunk liên quan (chính nó, cha, hoặc con).
5. **Trần**: không chunk nào vượt `max_len`; mặc định cũng không vượt
   `leaf_max_tokens` (trần cho lá không tách được).
6. **Nhiễu**: không chunk nào chứa dòng footer vbpl (khớp nguyên dòng, ADR-0017).
7. **ID**: `chunk_id` duy nhất; `provision_id` có trong `provisions.jsonl`.
8. **Không bịa chữ**: mọi dòng header phải là nhãn văn bản hoặc text của một
   provision trong `provisions.jsonl` (thân đã bị cổng 1 khống chế).
"""

import re
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator

from traffic_law_chatbot.corpus.chunker import _NODE_KINDS, ChunkConfig

__all__ = ["FOOTER_LINES", "check_chunks", "violations"]

# Ba dòng footer portal vbpl (ADR-0017) — khớp nguyên dòng, không khớp chuỗi con.
FOOTER_LINES = frozenset(
    {
        "CƠ SỞ DỮ LIỆU QUỐC GIA VỀ PHÁP LUẬT",
        "Đơn vị chủ quản:",
        "Bộ Tư pháp",
    }
)
_NUMBER_RE = re.compile(r"\d[\d.,]*")


def _tree(rows: list[dict]) -> tuple[dict[str, dict], dict[str, list[dict]]]:
    nodes = {row["id"]: row for row in rows if row["id"]}
    children: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        if row["parent"]:
            children[row["parent"]].append(row)
    for group in children.values():
        group.sort(key=lambda row: row["order"])
    return nodes, children


def _chain(node: dict, nodes: dict[str, dict]) -> list[dict]:
    """Đường từ Điều xuống provision (Điều › Khoản › Điểm)."""
    path = []
    current: dict | None = node
    while current is not None:
        path.append(current)
        current = nodes.get(current["parent"])
    return list(reversed(path))


def _descendants(node: dict, children: dict[str, list[dict]]) -> set[str]:
    found: set[str] = set()
    stack = [node["id"]]
    while stack:
        for child in children.get(stack.pop(), []):
            found.add(child["id"])
            stack.append(child["id"])
    return found


def _subtree_texts(node: dict, children: dict[str, list[dict]]) -> Iterator[str]:
    """Text của cả cây con (thứ tự tài liệu), không gồm text của chính node."""
    for child in children.get(node["id"] or "", []):
        yield child["text"]
        yield from _subtree_texts(child, children)


def violations(
    rows: Iterable[dict],
    chunks: list[dict],
    *,
    config: ChunkConfig | None = None,
    label: str | None = None,
) -> list[str]:
    """Danh sách vi phạm bất biến (rỗng = đạt)."""
    cfg = config or ChunkConfig()
    rows = list(rows)
    nodes, children = _tree(rows)
    texts = {row["id"]: row["text"] for row in rows if row["id"]}
    line_pool = {row["text"] for row in rows}
    if label:
        line_pool.add(label)
    problems: list[str] = []

    counts = Counter(chunk["chunk_id"] for chunk in chunks)
    problems += [f"chunk_id trùng: {cid}" for cid, n in counts.items() if n > 1]

    roots = {chunk["provision_id"] for chunk in chunks}
    chunks_of: dict[str, list[dict]] = defaultdict(list)
    for chunk in chunks:
        chunks_of[chunk["provision_id"]].append(chunk)
        if chunk["provision_id"] not in texts:
            problems.append(f"provision_id lạ: {chunk['chunk_id']}")

    root_bearing_cache: dict[str, bool] = {}

    def root_bearing(node: dict) -> bool:
        """Node là gốc chunk, hoặc có chunk gốc nằm trong cây con của nó."""
        node_id = node["id"]
        if node_id in root_bearing_cache:
            return root_bearing_cache[node_id]
        found = node_id in roots or bool(_descendants(node, children) & roots)
        root_bearing_cache[node_id] = found
        return found

    def tail_nodes(root: dict) -> list[dict]:
        """Đoạn không đánh số/bảng sau con cấu trúc cuối của provision (đoạn kết)."""
        group = [
            child
            for child in children.get(root["id"] or "", [])
            if child["kind"] in _NODE_KINDS
        ]
        last = max(
            (c["order"] for c in group if c["kind"] in ("clause", "item")),
            default=None,
        )
        if last is None:
            return []
        return [
            c
            for c in group
            if c["kind"] in ("content", "table") and c["order"] > last
        ]

    def own_text_in_body(root: dict) -> bool:
        if root["kind"] == "item":
            return True
        if root["kind"] == "clause":
            return not [
                c
                for c in children.get(root["id"] or "", [])
                if c["kind"] in ("clause", "item")
            ]
        return False

    def expected_body(root: dict, *, include_root: bool) -> Counter:
        """Đa tập text của payload trong cây con `root` (định danh, không so chuỗi)."""
        expected: Counter = Counter()
        if include_root:
            expected[root["text"]] += 1

        def collect(node: dict) -> None:
            for child in children.get(node["id"] or "", []):
                if child["kind"] not in _NODE_KINDS:
                    continue
                if root_bearing(child):
                    collect(child)
                else:
                    expected[child["text"]] += 1
                    for text in _subtree_texts(child, children):
                        expected[text] += 1

        collect(root)
        return expected

    for chunk in chunks:
        if chunk["n_tokens"] > cfg.max_len:
            problems.append(f"{chunk['chunk_id']}: {chunk['n_tokens']} > max_len")
        elif chunk["n_tokens"] > cfg.leaf_max_tokens:
            problems.append(
                f"{chunk['chunk_id']}: {chunk['n_tokens']} > leaf_max_tokens"
            )
        root = nodes.get(chunk["provision_id"])
        if root is None:
            continue
        actual = Counter(chunk["body"].splitlines())
        if chunk["part"] == "tail":
            expected = Counter(c["text"] for c in tail_nodes(root))
        else:
            # Text của gốc là payload khi gốc là Điểm hoặc Khoản không có con.
            expected = expected_body(root, include_root=own_text_in_body(root))
        if actual != expected:
            for text, count in (expected - actual).items():
                problems.append(
                    f"{chunk['chunk_id']}: thân thiếu {count}× {text[:40]!r}"
                )
            for text, count in (actual - expected).items():
                problems.append(f"{chunk['chunk_id']}: thân lạ {count}× {text[:40]!r}")
        for line in chunk["text"].splitlines():
            if line in FOOTER_LINES:
                problems.append(f"{chunk['chunk_id']}: chứa dòng footer")
        for line in chunk["header"].splitlines():
            if line not in line_pool:
                problems.append(f"{chunk['chunk_id']}: header lạ {line[:40]!r}")
        for ancestor in _chain(root, nodes):
            if ancestor["kind"] == "item":
                continue
            if ancestor["id"] != root["id"] and not cfg.carry_lead_in:
                continue
            if ancestor["kind"] == "article" and not cfg.include_article_title:
                continue
            if ancestor["text"] not in chunk["text"]:
                problems.append(
                    f"{chunk['chunk_id']}: thiếu Lời dẫn của {ancestor['id']}"
                )

    for row in sorted(rows, key=lambda r: r["order"]):
        if row["kind"] not in _NODE_KINDS:
            continue
        chain = _chain(row, nodes) if row["parent"] else [row]
        if chain[0]["kind"] != "article":
            continue  # ngoài Điều (preamble): không thuộc phạm vi chunk
        node_id = row["id"]
        related = {i for i in (node_id, *_descendants(row, children)) if i}
        related |= {a["id"] for a in chain}
        related_chunks = [c for i in related for c in chunks_of.get(i, [])]
        in_text = [c["chunk_id"] for c in related_chunks if row["text"] in c["text"]]
        in_header = [
            c["chunk_id"] for c in related_chunks if row["text"] in c["header"]
        ]
        if not in_text:
            where = node_id or f"order {row['order']} ({row['kind']})"
            problems.append(f"{where}: mất chữ {row['text'][:40]!r}")
            continue
        is_item_root = node_id in roots and own_text_in_body(row)
        if root_bearing(row) and not is_item_root and not in_header:
            problems.append(f"{node_id}: text gốc/Lời dẫn không ở header chunk nào")
        for number in _NUMBER_RE.findall(row["text"]):
            if not any(number in c["text"] for c in related_chunks):
                problems.append(f"{node_id}: số {number} thiếu trong chunk liên quan")
    return problems


def check_chunks(
    rows: Iterable[dict],
    chunks: list[dict],
    *,
    config: ChunkConfig | None = None,
    label: str | None = None,
) -> None:
    """Raise `ValueError` với danh sách vi phạm nếu bất biến không đạt."""
    problems = violations(rows, chunks, config=config, label=label)
    if problems:
        raise ValueError("Bất biến chunk không đạt:\n" + "\n".join(problems[:20]))
