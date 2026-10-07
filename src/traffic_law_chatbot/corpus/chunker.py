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
- **Trần**: `max_tokens` 512 (đếm cả header) cho chunk tách được; lá không tách
  được (Điểm, hoặc Khoản không có Điểm) được vượt tới `leaf_max_tokens` 768.
  `max_len` 1024 là trần cứng của embed/rerank — chunker raise nếu vượt, không
  bao giờ cắt cụt thầm lặng.
- Lá vượt cả `leaf_max_tokens` (chỉ thị sửa đổi trích nguyên một Điều) chưa xử
  lý ở ticket 10: raise `OversizedLeafError` để lộ ra thay vì sinh chunk quá cỡ
  (ticket 12 tách `provision~n`).

Token đếm bằng tokenizer thật của model nhúng (`embed_tokenizer.count_tokens`).
Cấu hình (trần, header, Chương/Mục) là tham số, không hard-code — trục ablation
P2/P3. Riêng `carry_lead_in=False` là biến thể **đã bị ADR-0016 loại** (chunk
Điểm mất mức phạt ở Lời dẫn của Khoản): giữ lại để đo ở ablation, không dùng làm
mặc định; cổng "không mất chữ" chỉ chạy với cấu hình mặc định.
"""

from collections import defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass

from traffic_law_chatbot.corpus.embed_tokenizer import count_tokens

__all__ = ["ChunkConfig", "OversizedLeafError", "chunk_document"]

# Node tham gia cây chunk (Chương/Mục là metadata; annex/footnote/preamble không index).
_NODE_KINDS = ("article", "clause", "item", "content", "table")
_CONTAINERS = ("article", "clause", "item")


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
    """Lá không tách được mà vượt cả `leaf_max_tokens` (ticket 12 tách `~n`)."""


def chunk_document(
    rows: Iterable[dict],
    label: str,
    *,
    config: ChunkConfig | None = None,
    counter: Callable[[str], int] = count_tokens,
) -> list[dict]:
    """Sinh chunk từ các dòng `provisions.jsonl` của **một** văn bản.

    rows: dòng provision (`id`, `doc_id`, `kind`, `address`, `parent`, `order`,
    `text`, `chapter`, `section`, …) — đúng dạng `corpus.build.build_rows`.
    label: nhãn ngắn của văn bản (đầu header), ví dụ "Nghị định 168/2024/NĐ-CP".
    """
    cfg = config or ChunkConfig()
    nodes = [row for row in rows if row["kind"] in _NODE_KINDS]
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

    def subtree(node: dict) -> str:
        """Text của cả cây con (thứ tự tài liệu), không gồm text của chính node."""
        parts = [
            f"{c['text']}\n{subtree(c)}".rstrip()
            if c["kind"] in _CONTAINERS
            else c["text"]
            for c in kids(node)
        ]
        return "\n".join(parts).strip("\n")

    def header(node: dict, path: list[dict], *, is_tail: bool = False) -> str:
        """Nhãn + tiêu đề Điều + Lời dẫn các cha (ADR-0016)."""
        parts = []
        if cfg.include_doc_label:
            parts.append(label)
        if cfg.include_chapter_in_text:
            parts += [node["chapter_title"], node["section_title"]]
        if cfg.include_article_title:
            parts.append(path[0]["text"])
        if cfg.carry_lead_in:
            # Đoạn không đánh số của Điều trước con cấu trúc đầu (dòng đầu là tiêu đề
            # đã thêm ở trên).
            parts += lead_in(path[0], include_pre_item=True).splitlines()[1:]
            for ancestor in path[1:]:
                if ancestor["kind"] == "item":
                    continue  # Điểm: text là phần thân, không vào header
                own = ancestor is path[-1] and not is_tail
                if own and not cfg.carry_lead_in:
                    continue
                text = lead_in(ancestor, include_pre_item=not own)
                if text:
                    parts.append(text)
        return "\n".join(p for p in parts if p)

    def full_text(header_text: str, text_body: str) -> str:
        return "\n".join(p for p in (header_text, text_body) if p)

    def is_leaf_clause(node: dict) -> bool:
        """Khoản không có Khoản/Điểm con: text của nó là payload, không phải Lời dẫn."""
        return node["kind"] == "clause" and not structural(node)

    def body_text(node: dict) -> str:
        """Phần thân của chunk gốc `node`.

        Text của gốc chỉ vào thân khi nó là payload: Điểm, hoặc Khoản không có
        con (không có gì để dẫn). Điều/Khoản có con thì text là tiêu đề/Lời dẫn ở
        header (không lặp lại ở thân).
        """
        parts = []
        if node["kind"] == "item" or is_leaf_clause(node) or not cfg.carry_lead_in:
            parts.append(node["text"])
        subtree_text = subtree(node)
        if subtree_text:
            parts.append(subtree_text)
        return "\n".join(p for p in parts if p)

    chunks: list[dict] = []

    def add(
        node: dict,
        path: list[dict],
        text_body: str,
        *,
        is_tail: bool = False,
    ) -> None:
        header_text = header(node, path, is_tail=is_tail)
        full = full_text(header_text, text_body)
        tokens = counter(full)
        if tokens > cfg.max_len:
            raise ValueError(
                f"chunk {node['id']}: {tokens} token > max_len {cfg.max_len}"
            )
        clause_id = next(
            (a["id"] for a in path if a["kind"] == "clause"),
            node["id"] if node["kind"] == "clause" else None,
        )
        chunks.append(
            {
                "chunk_id": f"{node['id']}#tail" if is_tail else node["id"],
                "provision_id": node["id"],
                "doc_id": node["doc_id"],
                "kind": node["kind"],
                "part": "tail" if is_tail else None,
                "clause_id": clause_id,
                "chapter": node["chapter"],
                "chapter_title": node["chapter_title"],
                "section": node["section"],
                "section_title": node["section_title"],
                "header": header_text,
                "body": text_body,
                "text": full,
                "n_tokens": tokens,
            }
        )

    def split(node: dict, path: list[dict]) -> None:
        """Tách node: mỗi con cấu trúc thành chunk (đệ quy); đoạn kết → `#tail`."""
        group = kids(node)
        last_structural = max(
            (c["order"] for c in group if c["kind"] in ("clause", "item")),
            default=None,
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
        raise OversizedLeafError(
            f"{node['id']}: {counter(full)} token > leaf_max_tokens "
            f"{cfg.leaf_max_tokens} — cần tách `~n` (ticket 12)"
        )

    for article in [n for n in nodes if n["kind"] == "article" and not n["parent"]]:
        walk(article, [article])
    return chunks
