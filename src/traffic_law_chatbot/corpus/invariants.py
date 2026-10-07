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
9. **Không lặp thân vào header**: đoạn thân ≥ 40 ký tự (đã bỏ số thứ tự đầu) không
   được nằm nguyên văn trong header của chính chunk đó — Khoản lá có text ở thân thì
   header chỉ còn nhãn + tiêu đề Điều + Lời dẫn các tổ tiên.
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
# Số thứ tự đầu đoạn ("1. ", "a) ", "đ) ", "(b) ") — bỏ trước khi so lặp với header.
_NUMBERING_RE = re.compile(r"^\s*(?:\d+[.)]|[a-zA-ZđĐ][.)]|\([a-zA-ZđĐ]\))\s*")
# Ngưỡng độ dài phần thân đủ dài để phép so lặp có nghĩa (bất biến (g)).
_DUPLICATE_MIN_CHARS = 40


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
    """Text của cây con (thứ tự tài liệu), không gồm text của chính node.

    Chỉ node thuộc cây chunk (`_NODE_KINDS`): footnote VBHN và mẫu biểu `annex` là
    metadata, không nằm trong thân chunk (ADR-0016)."""
    for child in children.get(node["id"] or "", []):
        if child["kind"] not in _NODE_KINDS:
            continue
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

    article_scope: dict[str, list[dict]] = defaultdict(list)
    for chunk in chunks:
        if chunk["kind"] == "annex_extracted":
            continue
        root = nodes.get(chunk["provision_id"])
        for node in _chain(root, nodes) if root else []:
            if node["kind"] == "article":
                article_scope[node["id"]].append(chunk)

    counts = Counter(chunk["chunk_id"] for chunk in chunks)
    problems += [f"chunk_id trùng: {cid}" for cid, n in counts.items() if n > 1]

    roots = {
        chunk["provision_id"]
        for chunk in chunks
        if chunk["kind"] != "annex_extracted"
    }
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

    def expected_payload(root: dict, *, include_root: bool) -> list[str]:
        """Text của payload trong cây con `root`, theo thứ tự tài liệu.

        Payload = node không phải gốc chunk nào ở dưới (định danh, không so chuỗi).
        """
        payload: list[str] = [root["text"]] if include_root else []

        def collect(node: dict) -> None:
            for child in children.get(node["id"] or "", []):
                if child["kind"] not in _NODE_KINDS:
                    continue
                if root_bearing(child):
                    collect(child)
                else:
                    payload.append(child["text"])
                    payload.extend(_subtree_texts(child, children))

        collect(root)
        return payload

    def expected_body(root: dict, *, include_root: bool) -> Counter:
        return Counter(expected_payload(root, include_root=include_root))

    def norm(text: str) -> str:
        return re.sub(r"\s+", " ", text).strip()

    # Chunk của lá quá cỡ bị tách: cả nhóm `~n` phải đúng bằng payload (nối lại,
    # chuẩn hoá khoảng trắng vì mối nối câu thay khoảng trắng bằng xuống dòng).
    split_groups: dict[str, list[dict]] = defaultdict(list)
    for chunk in chunks:
        if chunk["part"] == "split":
            split_groups[chunk["provision_id"]].append(chunk)
    split_text: dict[str, str] = {}
    for provision_id, group in split_groups.items():
        root = nodes.get(provision_id)
        if root is None:
            problems.append(f"nhóm ~n của provision lạ: {provision_id}")
            continue
        ordered = sorted(group, key=lambda c: int(c["chunk_id"].rsplit("~", 1)[-1]))
        joined = norm("\n".join(chunk["body"] for chunk in ordered))
        expected = norm(
            "\n".join(
                expected_payload(root, include_root=own_text_in_body(root))
            )
        )
        split_text[provision_id] = joined
        if len(ordered) < 2:
            problems.append(f"{provision_id}: nhóm ~n chỉ có {len(ordered)} phần")
        if joined != expected:
            problems.append(f"{provision_id}: nhóm ~n không khớp payload cây con")
        problems += [
            f"{chunk['chunk_id']}: thân rỗng"
            for chunk in ordered
            if not chunk["body"].strip()
        ]

    # Chunk `annex_extracted` (ADR-0015): thân phải đúng text của node đã trích.
    for chunk in chunks:
        if chunk["kind"] != "annex_extracted":
            continue
        row = next((r for r in rows if r.get("id") == chunk["chunk_id"]), None)
        if row is None:
            problems.append(f"{chunk['chunk_id']}: chunk trích không có node nguồn")
        elif chunk["body"] != row["text"] and norm(chunk["body"]) != norm(row["text"]):
            problems.append(f"{chunk['chunk_id']}: thân khác bản trích")
        if chunk.get("auto_check") != "pass":
            problems.append(f"{chunk['chunk_id']}: auto_check khác pass")

    for chunk in chunks:
        if chunk["n_tokens"] > cfg.max_len:
            problems.append(f"{chunk['chunk_id']}: {chunk['n_tokens']} > max_len")
        elif chunk["n_tokens"] > cfg.leaf_max_tokens:
            problems.append(
                f"{chunk['chunk_id']}: {chunk['n_tokens']} > leaf_max_tokens"
            )
        root = nodes.get(chunk["provision_id"])
        if root is None or chunk["kind"] == "annex_extracted":
            continue
        if chunk["part"] == "split":
            # Thân của từng phần đã được kiểm ở mức nhóm `~n` phía trên.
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
        # (g) Không lặp nguyên văn giữa thân và header của chính chunk đó (Khoản lá
        # từng lặp ở cả hai; ADR-0016: thân là payload, header là nhãn + Lời dẫn).
        body_head = _NUMBERING_RE.sub("", chunk["body"]).strip()
        if len(body_head) >= _DUPLICATE_MIN_CHARS and body_head in chunk["header"]:
            problems.append(f"{chunk['chunk_id']}: thân lặp nguyên văn trong header")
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
        # Đoạn nằm trong lá bị tách `~n` được kiểm ở mức nhóm (nối lại rồi chuẩn
        # hoá), vì một câu có thể bị cắt sang phần khác.
        split_ancestor = next(
            (a["id"] for a in chain if a["id"] in split_text), None
        )
        if split_ancestor is not None:
            covered = norm(row["text"]) in split_text[split_ancestor] or any(
                norm(row["text"]) in norm(c["text"])
                for c in chunks_of.get(split_ancestor, [])
            )
            in_text = [split_ancestor] if covered else []
        else:
            in_text = [
                c["chunk_id"] for c in related_chunks if row["text"] in c["text"]
            ]
        in_header = [
            c["chunk_id"] for c in related_chunks if row["text"] in c["header"]
        ]
        if node_id is None and not in_text:
            # Đoạn không đánh số gắn thẳng vào Điều (Lời dẫn hoặc đoạn kết, không
            # có ID): phải nằm ở một chunk nào của chính Điều đó — Điều có thể đã
            # bị tách thành chunk Khoản/Điểm nên không có chunk gốc mang ID Điều.
            scope = article_scope[chain[0]["id"]]
            if any(
                row["text"] in c["text"] or norm(row["text"]) in norm(c["text"])
                for c in scope
            ):
                in_text = ["<đoạn không ID trong Điều>"]
        if not in_text:
            where = node_id or f"order {row['order']} ({row['kind']})"
            problems.append(f"{where}: mất chữ {row['text'][:40]!r}")
            continue
        is_item_root = node_id in roots and own_text_in_body(row)
        if root_bearing(row) and not is_item_root and not in_header:
            problems.append(f"{node_id}: text gốc/Lời dẫn không ở header chunk nào")
        # Con số của đoạn không ID (Lời dẫn/đoạn kết gắn thẳng vào Điều) được kiểm
        # trong phạm vi Điều đó; đoạn có ID thì kiểm trong chunk của chính nó và
        # cha/con (ADR-0016, ADR-0017).
        number_scope = (
            article_scope[chain[0]["id"]] if node_id is None else related_chunks
        )
        for number in _NUMBER_RE.findall(row["text"]):
            if not any(number in c["text"] for c in number_scope):
                where = node_id or f"order {row['order']} ({row['kind']})"
                problems.append(f"{where}: số {number} thiếu trong chunk liên quan")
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
