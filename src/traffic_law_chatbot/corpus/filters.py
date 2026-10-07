"""Bộ lọc theo Điều cho văn bản sửa đổi nhiều văn bản (ticket 11).

Văn bản như 184/2025/NĐ-CP hay 13/2025/TT-BCA sửa hàng chục văn bản, trong đó chỉ
một vài văn bản nằm trong corpus. Phần còn lại không phục vụ câu hỏi nào mà vẫn
chiếm chỗ trong chunk/index, nên registry khai một bộ lọc **theo cấu trúc cây
provision** (không quét text phẳng, ADR-0017):

- `chapters`: chỉ giữ các Chương được liệt kê — 24/2026/TT-BXD chỉ còn Chương III
  (sửa 47/2024/TT-BGTVT; các chương khác đã nằm trong VBHN 29/VBHN-BXD và không đủ
  cho đơn vị index nào khác).
- `targets_in_corpus`: chỉ giữ Điều (hoặc cả Chương) nêu **số hiệu đầy đủ** của một
  văn bản thuộc **chính các đơn vị của văn bản sửa đổi** (xem
  `build.article_scope_numbers`) — 184/2025 → Điều 27 (151/2024/NĐ-CP),
  13/2025 → Điều 6, 10, 11, 37/2026 → Chương I (79/2024/TT-BCA). 13/2025 Điều 12
  sửa 79/2024/TT-BCA bị bỏ: 79/2024 thuộc đơn vị 15 và nội dung đã nằm trong
  41/VBHN-BCA được index (ADR-0002).

Khớp số hiệu đầy đủ, không khớp phần số trần: "36/2024" xuất hiện ở cả
Luật 36/2024/QH15 lẫn Thông tư 36/2024/TT-BGTVT.

Mọi node bị bỏ ghi một dòng nhật ký `action="filter"` (pattern, địa chỉ, text) để
cổng "không mất chữ" giải thích được từng đoạn biến mất. Chương/Mục không có ID
(ADR-0012) nên chúng được đánh dấu bỏ theo chính node, không theo ID.
"""

from dataclasses import dataclass

from traffic_law_chatbot.corpus.document_meta import chapter_number

__all__ = ["ArticleFilter", "apply_filter"]


@dataclass(frozen=True)
class ArticleFilter:
    """Bộ lọc của một văn bản nguồn; rỗng nghĩa là giữ nguyên cả văn bản."""

    chapters: tuple[str, ...] = ()
    targets_in_corpus: bool = False

    @property
    def active(self) -> bool:
        return bool(self.chapters) or self.targets_in_corpus

    @property
    def pattern(self) -> str:
        parts = []
        if self.chapters:
            parts.append("filter:chapters:" + ",".join(self.chapters))
        if self.targets_in_corpus:
            parts.append("filter:targets-in-corpus")
        return "|".join(parts)


def _mentions(node: dict, numbers: tuple[str, ...]) -> bool:
    text = f"{node.get('text') or ''} {node.get('title') or ''}".casefold()
    return any(number.casefold() in text for number in numbers)


def _chapter_kept(
    chapter: dict | None, rule: ArticleFilter, numbers: tuple[str, ...]
) -> bool:
    if chapter is None:
        return not rule.active
    if rule.chapters:
        return chapter_number(chapter.get("text") or "") in rule.chapters
    if rule.targets_in_corpus:
        return _mentions(chapter, numbers)
    return True


def _article_kept(
    article: dict, chapter: dict | None, rule: ArticleFilter, numbers: tuple[str, ...]
) -> bool:
    if rule.chapters:
        if chapter is None:
            return False
        return chapter_number(chapter.get("text") or "") in rule.chapters
    if rule.targets_in_corpus:
        return _mentions(article, numbers) or _mentions(chapter or {}, numbers)
    return True


def apply_filter(
    nodes: list[dict],
    rule: ArticleFilter,
    corpus_numbers: tuple[str, ...] = (),
) -> tuple[list[dict], list[dict]]:
    """Trả `(node giữ lại, dòng nhật ký)` theo thứ tự văn bản.

    Node bị bỏ khi chính nó bị lọc (Điều, Chương) hoặc một node cha bị bỏ — nhờ vậy
    con của Điều bị lọc cũng biến mất và đoạn văn không bị gán sang provision khác.
    """
    if not rule.active:
        return list(nodes), []

    by_id = {node["id"]: node for node in nodes if node.get("id")}
    dropped_ids: set[str] = set()
    dropped_nodes: set[int] = set()
    dropped_chapters: set[int] = set()
    chapter_at: list[dict | None] = []
    current_chapter: dict | None = None

    for node in nodes:
        chapter_at.append(current_chapter)
        if node["kind"] == "chapter":
            current_chapter = node
            chapter_at[-1] = node
            if not _chapter_kept(node, rule, corpus_numbers):
                dropped_nodes.add(id(node))
                dropped_chapters.add(id(node))
        elif node["kind"] == "article":
            if not _article_kept(node, current_chapter, rule, corpus_numbers):
                if node.get("id"):
                    dropped_ids.add(node["id"])
                dropped_nodes.add(id(node))

    def ancestor_dropped(node: dict) -> bool:
        seen = 0
        current = node
        while current is not None and seen < 40:
            parent_id = current.get("parent")
            if parent_id is None:
                return False
            if parent_id in dropped_ids:
                return True
            current = by_id.get(parent_id)
            seen += 1
        return False

    kept: list[dict] = []
    log: list[dict] = []
    for index, node in enumerate(nodes):
        # Node không thuộc Điều nào (Chương, Mục, preamble, bảng, mẫu biểu) theo
        # Chương đang mở tại vị trí của nó: mẫu biểu nằm sau Chương bị lọc cũng
        # phải biến mất, nếu không bộ lọc "chỉ còn Chương III" còn chừa lại phụ lục.
        chapter = chapter_at[index]
        if (
            id(node) not in dropped_nodes
            and not ancestor_dropped(node)
            and (chapter is None or id(chapter) not in dropped_chapters)
        ):
            kept.append(node)
            continue
        log.append(
            {
                "pattern": rule.pattern,
                "text": node["text"],
                # Chương/Mục có tiêu đề đã được tách khỏi dòng Chương (ticket 09);
                # đoạn tiêu đề là một block nguồn riêng nên phải vào nhật ký cùng.
                "title": node.get("title"),
                "address": node.get("address"),
                "position": "document_scope",
                "action": "filter",
            }
        )
    return kept, log
