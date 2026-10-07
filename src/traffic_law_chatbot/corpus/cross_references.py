"""Quan hệ tham chiếu chéo ở mức provision (ticket 15, phần trích xuất).

Seam công khai (thuần, tất định, không LLM — ADR-0004):
- `build_index_map`: số hiệu gốc → ID văn bản đang index, từ registry
  (`load_documents` + quan hệ `consolidate`, ADR-0002). Không cứng ID trong code.
- `extract_cross_references`: provision (văn bản đang index) → quan hệ
  `tham_chieu` nguyên tử. Tái dùng bộ phân tích địa chỉ ticket 14 và quan hệ
  ticket 16 (`amendments.py`) cho nội dung trích dẫn của văn bản sửa đổi.

Quy ước phân giải văn bản đích: tường minh trong đoạn tham chiếu → lời dẫn
liệt kê của provision bao (vd 151-Điều1 "…Luật Trật tự… bao gồm:") → tiêu đề
Điều/Chương → mặc định. Tên thường gọi và số
hiệu gốc (vd "Luật số 36/2024/QH15") ánh xạ sang văn bản đang index qua
`index_map`; trích dẫn hiển thị số hiệu gốc (`target_doc`), `target_id` theo ID
đang index. `target_id` chỉ đặt khi ID có trong tập ID của ĐÚNG văn bản đích;
ngoài corpus thì null, note "đích ngoài corpus (<số hiệu>)".

Chưa làm (chờ tích hợp): ghi `relations.jsonl`, chiều ngược (dựng khi nạp).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from traffic_law_chatbot.corpus.legal_address import (
    CurrentPosition,
    find_doc_mentions,
    parse_legal_references,
    tail_index,
)

__all__ = [
    "CrossReference",
    "build_index_map",
    "extract_cross_references",
]

#: Lời dẫn liệt kê (content/tail kết thúc "bao gồm:"/"như sau:"/…) nêu văn bản.
_LEAD_OPENER_RE = re.compile(r"(bao gồm:|như sau:|sau đây:|về:)\s*$")
#: Provision con mở đầu bằng chính địa chỉ ("Điều N …", "Khoản N …").
_ADDR_HEAD_RE = re.compile(r"^(Điều|Khoản|Điểm)\s+\S", re.IGNORECASE)


def _lead_in_docs(
    provisions: list[dict], doc_id: str
) -> tuple[dict[str, str], set[str]]:
    """parent_id → văn bản nêu trong lời dẫn liệt kê + tập parent mơ hồ.

    Chỉ nhận lời dẫn nêu ĐÚNG MỘT văn bản khác (vd 151-Điều1 "…Luật Trật tự…
    bao gồm:"); nêu nhiều văn bản thì mơ hồ (về null kèm note, không đoán).
    Quét toàn bộ 25 HTML: chỉ 151-Điều1 đủ chắc chắn.
    """
    found: dict[str, str] = {}
    ambiguous: set[str] = set()
    for node in provisions:
        parent = node.get("parent")
        if not parent or node["kind"] != "content":
            continue
        if not _LEAD_OPENER_RE.search(node["text"]):
            continue
        if parent in found or parent in ambiguous:
            continue
        docs: list[str] = []
        for doc_mentioned, _kind in find_doc_mentions(node["text"]):
            if doc_mentioned != doc_id and doc_mentioned not in docs:
                docs.append(doc_mentioned)
        if len(docs) == 1:
            found[parent] = docs[0]
        elif len(docs) > 1:
            ambiguous.add(parent)
    return found, ambiguous


#: Động từ chỉ thị sửa đổi (khảo sát toàn bộ 25 HTML): provision mở đầu bằng
#: các động từ này là chỉ thị sửa đổi (thuộc ticket 16), không phải tham chiếu.
#: Riêng "ban hành" chỉ là chỉ thị khi ban hành phụ lục/biểu mẫu/mẫu kèm theo
#: ("Ban hành Phụ lục thay thế…", 184); "Ban hành quyết định…" (158) là quy
#: định nội dung, vẫn trích tham chiếu trong nó.
_DIRECTIVE_VERB_RE = re.compile(
    r"^(sửa đổi|bổ sung|thay thế|bãi bỏ|bỏ)\b", re.IGNORECASE
)
_BAN_HANH_ANNEX_RE = re.compile(
    r"^ban hành\b.*\b(phụ lục|biểu mẫu|mẫu số|mẫu|kèm theo)\b",
    re.IGNORECASE | re.DOTALL,
)
_NUMBERING_RE = re.compile(r"^(Điều\s+\d+[a-z]?\.\s*|\d+[a-z]?\.\s*|[a-zđ]\)\s*)")


@dataclass(frozen=True)
class CrossReference:
    """Một quan hệ tham chiếu chéo nguyên tử (kiểu `tham_chieu`)."""

    kind: str  # luôn "tham_chieu" ở phần trích xuất này
    source_id: str  # provision nguồn (node content dùng ID provision cha)
    span: str  # đoạn địa chỉ gốc
    start: int  # vị trí đoạn trong text của node nguồn
    end: int
    target_id: str | None  # ID ADR-0012 theo văn bản đang index; None ngoài corpus
    target_doc: str  # văn bản đích để hiển thị (số hiệu gốc nếu có)
    resolution: str  # cách phân giải của ticket 14
    context: str  # "binh_thuong" | "noi_dung_sua_doi"
    note: str = ""


def build_index_map(documents, relations=()) -> dict[str, str]:
    """Số hiệu gốc → ID văn bản đang index (ADR-0002).

    `documents`: item có `.number`/`.doc_id`/`.index` (registry.Document);
    `relations`: item có `.kind`/`.source`/`.target` (registry.Relation,
    `consolidate`: VBHN đang index → văn bản gốc).
    """
    by_id = {d.doc_id: d for d in documents}
    mapping = {d.number: d.doc_id for d in documents if d.number and d.index}
    for relation in relations or ():
        if relation.kind == "consolidate" and relation.target not in mapping:
            source = by_id.get(relation.source)
            if source is not None and source.index:
                mapping[relation.target] = source.doc_id
    return mapping


def _strip_numbering(text: str) -> str:
    return _NUMBERING_RE.sub("", text).strip()


def _is_directive(text: str) -> bool:
    stripped = _strip_numbering(text)
    if _DIRECTIVE_VERB_RE.match(stripped) is not None:
        return True
    return _BAN_HANH_ANNEX_RE.match(stripped) is not None


def extract_cross_references(
    provisions: list[dict],
    *,
    doc_id: str,
    target_index: dict[str, set[str]],
    index_map: dict[str, str] | None = None,
    amend_relations: list | None = None,
    known_docs: set[str] | frozenset | None = None,
) -> list[CrossReference]:
    """Trích tham chiếu chéo từ provision (xem docstring mô-đun).

    `target_index`: ID văn bản đang index → tập ID provision (chỉ tập này mới
    cho `target_id` hợp lệ). `index_map`: số hiệu gốc → ID đang index.
    `amend_relations`: quan hệ ticket 16 (`source_id`/`target_id`/`target_doc`)
    để phân giải nội dung trích dẫn theo provision bị sửa.

    Tập giá trị thật (đo trên bộ dựng 25 HTML 2026-10-07: 2628 quan hệ):
    `context` (span nằm ở đâu; ghi vào `origin` ở `relations.jsonl`):
    - `binh_thuong` (2347): provision thường của văn bản.
    - `noi_dung_sua_doi` (281): nội dung trích dẫn của văn bản sửa đổi
      (phân giải theo văn bản bị sửa, không theo văn bản hiện tại).
    `detail` luôn null (tham chiếu không phân mức độ tác động).
    `resolution` (ticket 14): `cung_van_ban` (1687), `tuong_doi` (790),
    `ten_thuong_goi` (79), `tuong_minh` (41), `khong_phan_giai` (31).
    """
    index_map = dict(index_map or {})
    known = set(known_docs or ()) | {doc_id} | set(target_index)
    by_id = {p.get("id"): p for p in provisions}
    # Bảng đuôi địa chỉ theo văn bản đích (dựng một lần: ID part `#pN` nhiều,
    # tra từng quan hệ sẽ đắt): `_remap_target` tra theo đuôi, trả ID thật.
    tail_tables = {d: tail_index(s) for d, s in target_index.items()}
    lead_docs, lead_ambiguous = _lead_in_docs(provisions, doc_id)
    out: list[CrossReference] = []
    chapter_title: str | None = None
    article_title: str | None = None
    for node in provisions:
        if node["kind"] == "chapter":
            chapter_title = node.get("title") or node["text"]
        if node["kind"] == "article" and node.get("id"):
            article_title = node["text"]
        if node.get("id") is None and node["kind"] != "content":
            continue
        if _is_directive(node["text"]):
            # Chỉ thị sửa đổi (kể cả nội dung mang động từ như 37-Điều5):
            # thuộc ticket 16, không phải tham chiếu.
            continue
        out.extend(
            _extract_node(
                node,
                doc_id,
                article_title,
                chapter_title,
                target_index,
                index_map,
                amend_relations or [],
                known,
                by_id,
                lead_docs,
                lead_ambiguous,
                tail_tables,
            )
        )
    out.sort(key=lambda r: (r.source_id, r.start, r.end))
    return out


def _is_amendment_context(node: dict, article_title: str | None, by_id: dict) -> bool:
    """Node nội dung có nằm trong vùng sửa đổi (tiêu đề Điều hoặc provision
    cha mang động từ chỉ thị) — tham chiếu trong đó phân giải theo văn bản bị
    sửa, không theo văn bản hiện tại."""
    if article_title and _is_directive(article_title):
        return True
    seen: set[str] = set()
    pid = node.get("parent")
    while pid and pid not in seen:
        seen.add(pid)
        parent = by_id.get(pid)
        if parent is None:
            break
        if _is_directive(parent["text"]):
            return True
        pid = parent.get("parent")
    return False


def _amended_position(node: dict, by_id: dict, amend_relations: list) -> tuple | None:
    """(doc, article, clause) bị sửa cho node nội dung trích dẫn: quan hệ
    ticket 16 của chỉ thị chứa nó gần nhất (None khi không có)."""
    seen: set[str] = set()
    pid = node.get("parent")
    while pid and pid not in seen:
        seen.add(pid)
        hits = [r for r in amend_relations if r.source_id == pid]
        if hits:
            target = hits[0].target_id
            if target:
                doc, _, addr = target.partition(":")
                # Phạm vi là văn bản (trần), không phải part `#pN` của ID.
                doc = doc.split("#", 1)[0]
                article = clause = None
                for part in addr.split("."):
                    base = part.split("#", 1)[0]
                    if base.startswith("Điều"):
                        article = base[len("Điều") :]
                    elif base.startswith("Khoản"):
                        clause = base[len("Khoản") :]
                return (doc, article, clause)
            return (hits[0].target_doc, None, None)
        parent = by_id.get(pid)
        pid = parent.get("parent") if parent else None
    return None


def _extract_node(
    node: dict,
    doc_id: str,
    article_title: str | None,
    chapter_title: str | None,
    target_index: dict[str, set[str]],
    index_map: dict[str, str],
    amend_relations: list,
    known: set[str],
    by_id: dict,
    lead_docs: dict[str, str],
    lead_ambiguous: set[str],
    tail_tables: dict[str, dict[str, str]],
) -> list[CrossReference]:
    if node["kind"] == "content":
        return _extract_quoted(
            node,
            doc_id,
            article_title,
            chapter_title,
            target_index,
            index_map,
            amend_relations,
            known,
            by_id,
            tail_tables,
        )
    position = CurrentPosition.from_provision_id(node["id"])
    parsed = parse_legal_references(node["text"], position, known)
    parent = node.get("parent")
    lead_doc = None
    ambiguous = bool(parent and parent in lead_ambiguous)
    if (
        not ambiguous
        and parent in lead_docs
        and _ADDR_HEAD_RE.match(_strip_numbering(node["text"]))
    ):
        lead_doc = lead_docs[parent]
    return [
        _remap_target(
            target,
            node,
            node["text"],
            doc_id,
            lead_doc,
            ambiguous,
            article_title,
            chapter_title,
            target_index,
            index_map,
            "binh_thuong",
            tail_tables,
        )
        for target in parsed
    ]


def _extract_quoted(
    node: dict,
    doc_id: str,
    article_title: str | None,
    chapter_title: str | None,
    target_index: dict[str, set[str]],
    index_map: dict[str, str],
    amend_relations: list,
    known: set[str],
    by_id: dict,
    tail_tables: dict[str, dict[str, str]],
) -> list[CrossReference]:
    parent = node.get("parent")
    if _is_amendment_context(node, article_title, by_id):
        # Nội dung trích dẫn của văn bản sửa đổi: phân giải theo văn bản bị sửa
        # (quan hệ ticket 16, không có thì tiêu đề/chương, không nữa thì hiện tại).
        amended = _amended_position(node, by_id, amend_relations)
        if amended is not None:
            scope_doc, article, clause = amended
        else:
            scope_doc = (
                _explicit_doc_in(article_title, doc_id)
                or _explicit_doc_in(chapter_title, doc_id)
                or doc_id
            )
            article = clause = None
        position = CurrentPosition(doc_id=scope_doc, article=article, clause=clause)
        context = "noi_dung_sua_doi"
    else:
        # Đuôi đoạn thường (vd "bao gồm:"): vị trí hiện tại là provision cha.
        if parent is None:
            return []
        position = CurrentPosition.from_provision_id(parent)
        scope_doc = doc_id
        context = "binh_thuong"
    parsed = parse_legal_references(node["text"], position, known | {position.doc_id})
    return [
        _remap_target(
            target,
            node,
            node["text"],
            scope_doc,
            None,
            False,
            article_title,
            chapter_title,
            target_index,
            index_map,
            context,
            tail_tables,
            parent_id=parent,
        )
        for target in parsed
    ]


# Số hiệu gãy ở gạch nối ("TT- BGTVT", 72/2025): gạch nối chỉ nhận khi theo
# sau là chữ hoa, nên "TT-BGTVT" và "TT- BGTVT" đều khớp trọn còn "TT- như đã
# nêu" dừng ở "TT" mà không nuốt từ tiếp theo.
_DOCNUM_SCAN = re.compile(
    r"\d+\s*/\s*(?:\d{4}\s*/\s*)?[A-ZĐ][\w/]*(?:-\s*[A-ZĐ][\w/]*)*"
)


def _normalize_docnum(raw: str) -> str:
    return re.sub(r"\s+", "", raw)


def _explicit_doc_in(text: str | None, amending_doc: str) -> str | None:
    """Số hiệu tường minh trong tiêu đề (Điều/Chương), khác văn bản hiện tại."""
    if not text:
        return None
    current = CurrentPosition(doc_id=amending_doc)
    for target in parse_legal_references(text, current, {amending_doc}):
        if target.resolution in ("tuong_minh", "ten_thuong_goi") and (
            target.target_doc != amending_doc
        ):
            return target.target_doc
    # Tiêu đề Chương không có đầu Điều/Khoản/Điểm nên parse không ra đích:
    # quét số hiệu thô (cùng luật với amendments._explicit_doc).
    norm_self = _normalize_docnum(amending_doc)
    for match in _DOCNUM_SCAN.finditer(text):
        doc = _normalize_docnum(match.group(0))
        if doc != norm_self:
            return doc
    return None


def _remap_target(
    target,
    node: dict,
    source_text: str,
    default_doc: str,
    lead_doc: str | None,
    lead_ambiguous: bool,
    article_title: str | None,
    chapter_title: str | None,
    target_index: dict[str, set[str]],
    index_map: dict[str, str],
    context: str,
    tail_tables: dict[str, dict[str, str]],
    parent_id: str | None = None,
) -> CrossReference:
    source_id = node.get("id") or parent_id or ""
    # Bốn tầng: tường minh trong đoạn → lời dẫn liệt kê → tiêu đề Điều/Chương
    # → mặc định. Lời dẫn mơ hồ (nhiều văn bản) thì null kèm note, không đoán.
    doc = target.target_doc
    if target.resolution in ("tuong_doi",):
        if lead_ambiguous:
            return CrossReference(
                kind="tham_chieu",
                source_id=source_id,
                span=target.span,
                start=target.start,
                end=target.end,
                target_id=None,
                target_doc=default_doc,
                resolution=target.resolution,
                context=context,
                note="lời dẫn nêu nhiều văn bản",
            )
        doc = (
            lead_doc
            or _explicit_doc_in(article_title, default_doc)
            or _explicit_doc_in(chapter_title, default_doc)
            or default_doc
        )
    indexed = index_map.get(doc, doc)
    tid: str | None = None
    note = ""
    if indexed in target_index and target.article is not None:
        # Phân giải theo đuôi địa chỉ (như amendments._remap): ID part `#pN`
        # trả về ID thật để join được vào chunk index.
        table = tail_tables.get(indexed) or tail_tables.get(doc) or {}
        want = f"Điều{target.article}"
        if target.clause is not None:
            want += f".Khoản{target.clause}"
        if target.item is not None:
            want += f".Điểm{target.item}"
        tid = table.get(want)
        if tid is None:
            note = f"địa chỉ không có trong {indexed}"
    elif indexed in target_index:
        note = ""
    else:
        note = f"đích ngoài corpus ({doc})"
    display = doc
    return CrossReference(
        kind="tham_chieu",
        source_id=source_id,
        span=target.span,
        start=target.start,
        end=target.end,
        target_id=tid,
        target_doc=display,
        resolution=target.resolution,
        context=context,
        note=note,
    )
