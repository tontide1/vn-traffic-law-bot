"""Chunker theo ADR-0016: phân hoạch cây provision, mang Lời dẫn của cha.

Quy tắc (ADR-0016):

- **Phân hoạch theo cây** Điều › Khoản › Điểm: một provision vừa trần (kể cả
  header) thì thành một chunk gồm cả cây con; vượt trần thì tách thành chunk cho
  từng con; không bao giờ gói nhiều provision anh em vào một chunk.
- **Header** = nhãn ngắn của văn bản + tiêu đề Điều + Lời dẫn của mọi provision
  cha. Lời dẫn của một provision = text của nó + các đoạn không đánh số đứng
  trước con cấu trúc đầu tiên. Tiêu đề Chương/Mục là **metadata**, không vào chữ
  (trừ khi bật `include_chapter_in_text` cho ablation).
- **Chữ của chunk** = `header` + "\\n" + `body`. `body` là phần thân: text của
  provision gốc (nếu là Điểm — payload) hoặc chỉ cây con (nếu gốc là Điều/Khoản —
  text của gốc đã nằm ở header dưới dạng tiêu đề/Lời dẫn). Phần thân của các
  chunk không chồng lấn: mỗi đoạn nguồn chỉ nằm trong thân của đúng một chunk
  (hoặc ở header khi nó là Lời dẫn được mang theo).
- **Đoạn kết của provision bị tách**: chunk riêng `<id>#tail` (`part="tail"`),
  mang Lời dẫn của provision đó; chỉ sinh khi provision thật sự bị tách.
- **Lá vượt trần** (chỉ thị sửa đổi trích nguyên một Điều mới: các node `content`
  phẳng, không có con cấu trúc): tách thành `<id>~n` (`part="split"`), trước hết
  theo ranh giới khoản được trích dẫn bên trong (dòng bắt đầu bằng "N."), rồi
  theo câu; `provision_id` của các chunk tách vẫn là provision sửa đổi (ADR-0012).
- **Trần**: `max_tokens` 512 (đếm cả header) cho chunk tách được; lá không tách
  được (Điểm, hoặc Khoản không có Điểm) được vượt tới `leaf_max_tokens` 768.
  `max_len` 1024 là trần cứng của embed/rerank — chunker raise nếu vượt, không
  bao giờ cắt cụt thầm lặng.
- **Node không index**: `annex` thô (QCVN, mẫu biểu) bị bỏ; `footnote` VBHN đi
  vào metadata chunk (`footnotes`) chứ không vào chữ; `preamble`/`chapter`/
  `section` là metadata.
- **`annex_extracted`** (ADR-0015): node `auto_check: pass` thành chunk riêng gắn
  provision cha, có nhãn "bảng trích bằng model" và metadata nguồn; node
  `needs-review` không index. Chunk của provision vẫn giữ bảng text layer nguyên
  văn (node `table`).
- Chỉ nhận provision của văn bản `index = true` (ticket 11); chunker độc lập với
  `relations.jsonl` — trạng thái bãi bỏ áp ở bước dựng index (ticket 18/19).

Token đếm bằng tokenizer thật của model nhúng (`embed_tokenizer.count_tokens`).
Cấu hình (trần, header, Chương/Mục) là tham số, không hard-code — trục ablation
P2/P3. Riêng `carry_lead_in=False` là biến thể **đã bị ADR-0016 loại** (chunk
Điểm mất mức phạt ở Lời dẫn của Khoản): giữ lại để đo ở ablation, không dùng làm
mặc định; cổng "không mất chữ" chỉ chạy với cấu hình mặc định.
"""

import re
from collections import defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass

from traffic_law_chatbot.corpus.embed_tokenizer import count_tokens

__all__ = [
    "ChunkConfig",
    "OversizedLeafError",
    "chunk_document",
    "chunk_stats",
    "sentence_pieces",
]

# Node tham gia cây chunk (Chương/Mục là metadata; annex/footnote/preamble không index).
_NODE_KINDS = ("article", "clause", "item", "content", "table")
_CONTAINERS = ("article", "clause", "item")
# Bảng trích bằng model vision (ADR-0015): chunk riêng, không nằm trong cây provision.
_EXTRACTED_KIND = "annex_extracted"
# Ranh giới câu: sau dấu kết câu, trước chữ hoa / số / dấu mở ngoặc kép.
_SENTENCE_BOUNDARY = re.compile(r"[.;:]\s+")
_SENTENCE_OPENERS = "“‘\"'("
# Ranh giới khoản được trích dẫn bên trong một lá (dòng "1. …", "12. …").
_QUOTED_CLAUSE = re.compile(r"^\d+\.\s")


@dataclass(frozen=True)
class ChunkConfig:
    """Tham số chunker (trục ablation P2/P3, ADR-0016) — không hard-code."""

    max_tokens: int = 512
    leaf_max_tokens: int = 768
    max_len: int = 1024
    include_doc_label: bool = True
    include_article_title: bool = True
    carry_lead_in: bool = True
    # Trục ablation đã bị ADR-0016 loại: đưa tiêu đề Chương/Mục vào chữ.
    include_chapter_in_text: bool = False

    def __post_init__(self) -> None:
        if self.leaf_max_tokens > self.max_len:
            raise ValueError(
                f"leaf_max_tokens {self.leaf_max_tokens} > max_len {self.max_len}"
            )


class OversizedLeafError(ValueError):
    """Không tách được một đoạn vượt `leaf_max_tokens` (không nên xảy ra)."""


def sentence_pieces(text: str) -> list[str]:
    """Cắt text thành các mảnh theo ranh giới câu (mất khoảng trắng ở mối nối).

    Dùng làm bước tách cuối cho đoạn quá cỡ; bất biến "không mất chữ" so sau khi
    chuẩn hoá khoảng trắng nên mối nối không làm sai lệch.
    """
    pieces: list[str] = []
    start = 0
    for match in _SENTENCE_BOUNDARY.finditer(text):
        end = match.end()
        following = text[end : end + 1]
        if following and (
            following.isupper() or following.isdigit() or following in _SENTENCE_OPENERS
        ):
            pieces.append(text[start:end].strip())
            start = end
    tail = text[start:].strip()
    if tail:
        pieces.append(tail)
    return [piece for piece in pieces if piece] or [text.strip()]


def _word_pieces(text: str, cap: int, counter: Callable[[str], int]) -> list[str]:
    """Cắt theo từ khi cả một câu vẫn vượt trần (không cắt giữa từ)."""
    pieces: list[str] = []
    current: list[str] = []
    for word in text.split():
        candidate = [*current, word]
        if current and counter(" ".join(candidate)) > cap:
            pieces.append(" ".join(current))
            current = [word]
        else:
            current = candidate
    if current:
        pieces.append(" ".join(current))
    return pieces


def _atomic_pieces(
    part: str, cap: int, counter: Callable[[str], int]
) -> list[str]:
    """Mảnh nhỏ nhất khi tách: cả đoạn nếu vừa, rồi theo câu, rồi theo từ."""
    if counter(part) <= cap:
        return [part]
    pieces: list[str] = []
    for sentence in sentence_pieces(part):
        if counter(sentence) <= cap:
            pieces.append(sentence)
        else:
            pieces.extend(_word_pieces(sentence, cap, counter))
    return pieces


def chunk_stats(
    chunks: list[dict], *, counter: Callable[[str], int] = count_tokens
) -> dict:
    """Thống kê token của một tập chunk (báo cáo so với ADR-0016)."""
    tokens = sorted(chunk["n_tokens"] for chunk in chunks)
    if not tokens:
        return {"n_chunks": 0}

    def percentile(fraction: float) -> int:
        index = min(len(tokens) - 1, int(round(fraction * (len(tokens) - 1))))
        return tokens[index]

    header_heavy = sum(
        1
        for chunk in chunks
        if counter(chunk["header"]) > 2 * counter(chunk["body"])
    )
    return {
        "n_chunks": len(chunks),
        "min": tokens[0],
        "median": percentile(0.5),
        "p90": percentile(0.9),
        "p99": percentile(0.99),
        "max": tokens[-1],
        "header_heavy": header_heavy,
        "header_heavy_ratio": round(header_heavy / len(chunks), 4),
        "split_parts": sum(1 for c in chunks if c["part"] == "split"),
        "split_leaves": len(
            {c["provision_id"] for c in chunks if c["part"] == "split"}
        ),
        "tails": sum(1 for c in chunks if c["part"] == "tail"),
        "extracted": sum(1 for c in chunks if c["kind"] == _EXTRACTED_KIND),
        "empty_bodies": sum(1 for c in chunks if not c["body"]),
    }


def chunk_document(
    rows: Iterable[dict],
    label: str,
    *,
    config: ChunkConfig | None = None,
    counter: Callable[[str], int] = count_tokens,
) -> list[dict]:
    """Sinh chunk từ các dòng `provisions.jsonl` của **một** văn bản.

    rows: dòng provision (`id`, `doc_id`, `kind`, `address`, `parent`, `order`,
    `text`, `index`, `chapter`, `section`, …) — đúng dạng `corpus.build.build_rows`,
    kể cả dòng `annex_extracted` của bảng trích bằng model (ADR-0015). Dòng của
    văn bản `index = false` bị bỏ qua. `label`: nhãn ngắn của văn bản (đầu header).
    """
    cfg = config or ChunkConfig()
    rows = [row for row in rows if row.get("index", True)]
    nodes = [row for row in rows if row["kind"] in _NODE_KINDS]
    extracted = [
        row
        for row in rows
        if row["kind"] == _EXTRACTED_KIND and row.get("auto_check") == "pass"
    ]
    footnotes = [row for row in rows if row["kind"] == "footnote"]
    children: dict[str, list[dict]] = defaultdict(list)
    for node in nodes:
        if node["parent"]:
            children[node["parent"]].append(node)
    for group in children.values():
        group.sort(key=lambda row: row["order"])

    def kids(node: dict) -> list[dict]:
        return children.get(node["id"] or "", [])

    def structural(node: dict) -> list[dict]:
        return [c for c in kids(node) if c["kind"] in _CONTAINERS]

    def lead_in(node: dict, *, include_pre_item: bool) -> str:
        """Lời dẫn của provision: text của nó + đoạn không đánh số trước con đầu."""
        parts = [node["text"]]
        if include_pre_item:
            first = min((c["order"] for c in structural(node)), default=None)
            if first is not None:
                parts += [
                    c["text"]
                    for c in kids(node)
                    if c["kind"] in ("content", "table") and c["order"] < first
                ]
        return "\n".join(parts)

    def subtree_parts(node: dict) -> list[str]:
        """Các mảnh text của cây con (thứ tự tài liệu), không gồm text của chính node.

        Mảnh là text của từng node, kể cả text của node chứa (Lời dẫn của Khoản
        trong một Điều có con) — đúng bằng `"\n".join(subtree_parts(...))`.
        """
        parts: list[str] = []
        for child in kids(node):
            if child["kind"] not in _NODE_KINDS:
                continue
            parts.append(child["text"])
            if child["kind"] in _CONTAINERS:
                parts.extend(subtree_parts(child))
        return [part for part in parts if part]

    def subtree(node: dict) -> str:
        """Text của cả cây con (thứ tự tài liệu), không gồm text của chính node."""
        return "\n".join(subtree_parts(node))

    def header(node: dict, path: list[dict], *, is_tail: bool = False) -> str:
        """Nhãn + tiêu đề Điều + Lời dẫn các cha (ADR-0016).

        Header **không** chứa đoạn text nào mà thân đã mang: gốc là Khoản lá (không
        có con cấu trúc) thì text của nó là payload ở thân, không lặp lại ở header;
        gốc là Điều/Khoản có con thì text của nó là Lời dẫn ở header, thân chỉ có con.
        """
        parts = []
        if cfg.include_doc_label:
            parts.append(label)
        if cfg.include_chapter_in_text:
            parts += [node["chapter_title"], node["section_title"]]
        article = path[0]
        if cfg.include_article_title:
            parts.append(article["text"])
        if cfg.carry_lead_in:
            # Lời dẫn của Điều = các đoạn không đánh số TRƯỚC con cấu trúc đầu tiên.
            # Tiêu đề Điều đã thêm ở trên nên bỏ đúng phần tiêu đề, không cắt mù dòng
            # đầu (tiêu đề Điều một dòng — có test trên toàn corpus).
            article_lead = lead_in(article, include_pre_item=True)
            if article_lead != article["text"]:
                if not article_lead.startswith(article["text"]):
                    raise ValueError(
                        f"Lời dẫn của {article.get('id')} không mở đầu bằng "
                        "tiêu đề Điều"
                    )
                rest = article_lead[len(article["text"]) :].strip("\n")
                if rest:
                    parts.append(rest)
            for ancestor in path[1:]:
                if ancestor["kind"] == "item":
                    continue  # Điểm: text là phần thân, không vào header
                is_root = ancestor is path[-1] and not is_tail
                if is_root and own_text_in_body(ancestor):
                    continue  # gốc là lá: text đã ở thân, không lặp ở header
                text = lead_in(ancestor, include_pre_item=not is_root)
                if text:
                    parts.append(text)
        return "\n".join(p for p in parts if p)

    def full_text(header_text: str, text_body: str) -> str:
        return "\n".join(p for p in (header_text, text_body) if p)

    def is_leaf_clause(node: dict) -> bool:
        """Khoản không có Khoản/Điểm con: text của nó là payload, không phải Lời dẫn."""
        return node["kind"] == "clause" and not structural(node)

    def own_text_in_body(node: dict) -> bool:
        return (
            node["kind"] == "item"
            or is_leaf_clause(node)
            or not cfg.carry_lead_in
        )

    def body_parts(node: dict) -> list[str]:
        """Các phần thân theo thứ tự tài liệu (payload của chunk gốc `node`).

        Text của gốc chỉ vào thân khi nó là payload: Điểm, hoặc Khoản không có
        con (không có gì để dẫn). Điều/Khoản có con thì text là tiêu đề/Lời dẫn ở
        header (không lặp lại ở thân).
        """
        parts = [node["text"]] if own_text_in_body(node) else []
        parts += subtree_parts(node)
        return [part for part in parts if part]

    def body_text(node: dict) -> str:
        return "\n".join(body_parts(node))

    chunks: list[dict] = []
    chunk_roots: set[str] = set()

    def footnote_payload(node: dict, path: list[dict]) -> list[dict]:
        """Footnote VBHN gắn vào provision của nó (metadata, không vào chữ)."""
        anchors = {n["id"] for n in [node, *path] if n.get("id")}
        return [
            {"anchor": note.get("address"), "text": note["text"]}
            for note in footnotes
            if note.get("parent") in anchors
        ]

    def record(
        node: dict,
        path: list[dict],
        *,
        header_text: str,
        text_body: str,
        chunk_id: str,
        part: str | None,
    ) -> None:
        full = full_text(header_text, text_body)
        tokens = counter(full)
        if tokens > cfg.max_len:
            raise ValueError(
                f"chunk {chunk_id}: {tokens} token > max_len {cfg.max_len}"
            )
        clause_id = next(
            (a["id"] for a in path if a["kind"] == "clause"),
            node["id"] if node["kind"] == "clause" else None,
        )
        chunks.append(
            {
                "chunk_id": chunk_id,
                "provision_id": node["id"],
                "doc_id": node["doc_id"],
                "kind": node["kind"],
                "part": part,
                "clause_id": clause_id,
                "chapter": node["chapter"],
                "chapter_title": node["chapter_title"],
                "section": node["section"],
                "section_title": node["section_title"],
                "header": header_text,
                "body": text_body,
                "text": full,
                "n_tokens": tokens,
                "footnotes": footnote_payload(node, path),
            }
        )

    def add(
        node: dict, path: list[dict], text_body: str, *, is_tail: bool = False
    ) -> None:
        chunk_roots.add(node["id"])
        record(
            node,
            path,
            header_text=header(node, path, is_tail=is_tail),
            text_body=text_body,
            chunk_id=f"{node['id']}#tail" if is_tail else node["id"],
            part="tail" if is_tail else None,
        )

    def pack(pieces: list[str], header_text: str) -> list[list[str]]:
        """Gom mảnh thành nhóm sao cho header + thân ≤ `max_tokens`."""
        groups: list[list[str]] = []
        current: list[str] = []
        for piece in pieces:
            candidate = [*current, piece]
            if current and counter(full_text(header_text, "\n".join(candidate))) > (
                cfg.max_tokens
            ):
                groups.append(current)
                current = [piece]
            else:
                current = candidate
        if current:
            groups.append(current)
        return groups

    def clause_units(parts: list[str]) -> list[list[str]]:
        """Gom mảnh thành đơn vị theo **ranh giới khoản được trích dẫn** ("N. …").

        Mảnh mở đầu bằng số khoản mở đơn vị mới; các mảnh sau thuộc đơn vị đó.
        Nhờ vậy thân của một chunk tách luôn trọn một khoản trích dẫn khi khoản đó
        vừa trần.
        """
        units: list[list[str]] = []
        for part in parts:
            if not units or _QUOTED_CLAUSE.match(part):
                units.append([part])
            else:
                units[-1].append(part)
        return units

    def split_oversized(node: dict, path: list[dict]) -> None:
        """Lá vượt `leaf_max_tokens`: tách theo khoản trích dẫn rồi theo câu.

        Đơn vị là một khoản trích dẫn (từ dòng "N. …" tới trước dòng "M. …" kế
        tiếp); đơn vị vừa trần được gom tham lam vào cùng chunk, đơn vị quá lớn bị
        cắt tiếp theo câu (rồi theo từ nếu một câu vẫn quá dài).
        """
        chunk_roots.add(node["id"])
        header_text = header(node, path)
        cap = max(1, cfg.leaf_max_tokens - counter(header_text))
        groups: list[list[str]] = []
        buffer: list[str] = []
        for unit in clause_units(body_parts(node)):
            text = "\n".join(unit)
            if counter(full_text(header_text, text)) <= cfg.max_tokens:
                candidate = [*buffer, text]
                if buffer and counter(full_text(header_text, "\n".join(candidate))) > (
                    cfg.max_tokens
                ):
                    groups.append(buffer)
                    buffer = [text]
                else:
                    buffer = candidate
                continue
            if buffer:
                groups.append(buffer)
                buffer = []
            groups.extend(pack(_atomic_pieces(text, cap, counter), header_text))
        if buffer:
            groups.append(buffer)
        if len(groups) < 2:
            raise OversizedLeafError(
                f"{node['id']}: {counter(full_text(header_text, body_text(node)))} "
                f"token > leaf_max_tokens {cfg.leaf_max_tokens} nhưng không tách được"
            )
        for index, group in enumerate(groups, start=1):
            record(
                node,
                path,
                header_text=header_text,
                text_body="\n".join(group),
                chunk_id=f"{node['id']}~{index}",
                part="split",
            )

    def split(node: dict, path: list[dict]) -> None:
        """Tách node: mỗi con cấu trúc thành chunk (đệ quy); đoạn kết → `#tail`."""
        group = kids(node)
        structural_orders = [
            c["order"] for c in group if c["kind"] in ("clause", "item")
        ]
        last_structural = max(structural_orders, default=None)
        first_structural = min(structural_orders, default=None)
        # Đoạn không đánh số/bảng chỉ có hai chỗ hợp lệ: TRƯỚC con cấu trúc đầu (đi
        # theo Lời dẫn của con, ticket 09) hoặc SAU con cuối (`#tail`). Nằm giữa các
        # con là lỗi gắn `parent` của parser — raise để không mất chữ thầm lặng.
        unplaceable = [
            c
            for c in group
            if c["kind"] in ("content", "table")
            and first_structural is not None
            and first_structural < c["order"] < last_structural
        ]
        if unplaceable:
            raise ValueError(
                f"{node['id']}: đoạn không đánh số/bảng nằm giữa các con cấu trúc: "
                f"{[c['text'][:40] for c in unplaceable]}"
            )
        tail = [
            c
            for c in group
            if c["kind"] in ("content", "table")
            and last_structural is not None
            and c["order"] > last_structural
        ]
        for child in group:
            if child["kind"] in ("content", "table"):
                # Đoạn không đánh số: Lời dẫn (đi theo header của con) hoặc đoạn
                # kết (xử lý thành `#tail` bên dưới).
                continue
            walk(child, path + [child] if child["kind"] in _CONTAINERS else path)
        if tail:
            add(node, path, "\n".join(c["text"] for c in tail), is_tail=True)

    def walk(node: dict, path: list[dict]) -> None:
        text_body = body_text(node)
        full = full_text(header(node, path), text_body)
        if counter(full) <= cfg.max_tokens:
            add(node, path, text_body)
            return
        if structural(node):
            split(node, path)
            return
        if counter(full) <= cfg.leaf_max_tokens:
            add(node, path, text_body)
            return
        split_oversized(node, path)

    for article in [n for n in nodes if n["kind"] == "article" and not n["parent"]]:
        walk(article, [article])

    by_id = {n["id"]: n for n in nodes if n.get("id")}
    for row in extracted:
        # `provision_id` vẫn là provision cha theo ADR-0015 (địa chỉ pháp lý của
        # bảng); `attached_chunk_id` là chunk mà bảng treo vào để gom bằng chứng —
        # nếu cha nằm trong một chunk lớn hơn (Điều chưa bị tách) thì là chunk đó.
        parent_id = row["parent"]
        current = by_id.get(parent_id)
        while current is not None and current["id"] not in chunk_roots:
            current = by_id.get(current.get("parent"))
        attached = current["id"] if current is not None else parent_id
        header_text = "\n".join(
            part
            for part in (
                label if cfg.include_doc_label else None,
                "Bảng trích bằng model",
                row.get("title"),
                f"(trang {row['source_pages']})" if row.get("source_pages") else None,
            )
            if part
        )
        chunks.append(
            {
                "chunk_id": row["id"],
                "provision_id": parent_id,
                "attached_chunk_id": attached,
                "doc_id": row["doc_id"],
                "kind": _EXTRACTED_KIND,
                "part": None,
                "clause_id": parent_id,
                "chapter": row.get("chapter"),
                "chapter_title": row.get("chapter_title"),
                "section": row.get("section"),
                "section_title": row.get("section_title"),
                "header": header_text,
                "body": row["text"],
                "text": full_text(header_text, row["text"]),
                "n_tokens": counter(full_text(header_text, row["text"])),
                "extracted_by": row.get("extracted_by"),
                "source_pages": row.get("source_pages"),
                "auto_check": row.get("auto_check"),
                "footnotes": [],
            }
        )
    return chunks
