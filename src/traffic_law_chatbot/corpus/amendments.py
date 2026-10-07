"""Quan hệ sửa đổi/bổ sung/thay thế/bãi bỏ ở mức provision (ticket 16, phần trích xuất).

Seam công khai (thuần, tất định, không LLM):
- `extract_amendment_relations`: provision do parser HTML sinh (văn bản sửa đổi)
  → danh sách quan hệ mức provision. Địa chỉ đích ghép từ tiêu đề Điều của văn
  bản sửa đổi (mục tiêu chung) + chỉ thị (phần còn lại), qua bộ phân tích địa
  chỉ ticket 14. `target_id` chỉ đặt khi ID có trong tập provision đích;
  ngoài corpus hoặc không xác minh được thì null kèm đoạn gốc.
- `infer_provision_status`: quan hệ + tập ID đích → trạng thái mỗi provision
  (`con_hieu_luc` / `bi_bai_bo` / `bi_sua_doi` kèm `via` là các provision sửa đổi).

Chưa làm (chờ ticket 11): sinh `relations.jsonl`, ghi trạng thái vào
`provisions.jsonl` trong bộ dựng.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from traffic_law_chatbot.corpus.legal_address import (
    CurrentPosition,
    parse_legal_references,
    tail_index,
)

__all__ = [
    "AmendmentRelation",
    "KIND_ORDER",
    "RELATION_KINDS",
    "STATUSES",
    "extract_amendment_relations",
    "infer_provision_status",
    "resolve_target_ids",
]

RELATION_KINDS = ("sua_doi", "bo_sung", "thay_the", "bai_bo")
STATUSES = ("con_hieu_luc", "bi_bai_bo", "bi_sua_doi")
KIND_ORDER = {kind: i for i, kind in enumerate(RELATION_KINDS)}


@dataclass(frozen=True)
class AmendmentRelation:
    """Một quan hệ sửa đổi/bổ sung/thay thế/bãi bỏ ở mức provision."""

    kind: str  # một trong RELATION_KINDS
    source_id: str  # provision chỉ thị của văn bản sửa đổi
    target_id: str | None  # ID ADR-0012; None khi ngoài corpus/không xác minh
    target_doc: str  # văn bản đích (số hiệu; "" khi không xác định được)
    span: str  # đoạn địa chỉ gốc
    start: int  # vị trí đoạn trong text trích (xem `origin`)
    end: int
    detail: str  # toan_van | cum_tu[_vao_*] | ten | doan | moi_vao_* | phu_luc
    resolution: str  # cách phân giải của ticket 14
    origin: str  # tieu_de | chi_thi | noi_dung: text chứa span
    note: str = ""  # giải thích ngoại lệ (đích mới chưa tồn tại, ngoài corpus…)


_VERB_RE = re.compile(
    r"^(sửa đổi|bổ sung|thay thế|bãi bỏ|bỏ|ban hành)\b", re.IGNORECASE
)
_BOSUNG_NEW_RE = re.compile(
    r"^bổ sung\b(.+?)\s+(?:vào\s+)?(sau|trước)\s+(.+?)(?:\s*như sau\s*:?\s*)?$",
    re.IGNORECASE | re.DOTALL,
)
_QUOTED_RE = re.compile(r"“.+?”|\".+?\"", re.DOTALL)
_TEN_RE = re.compile(r"\btên\s+(điều|khoản|điểm)\b", re.IGNORECASE)
_DOAN_RE = re.compile(r"\bđoạn\s+thứ\s+\w+", re.IGNORECASE)
_ANNEX_WORD_RE = re.compile(r"\b(phụ lục|biểu mẫu|mẫu số|mẫu)\b", re.IGNORECASE)
_NUMBERING_RE = re.compile(r"^(Điều\s+\d+[a-z]?\.\s*|\d+[a-z]?\.\s*|[a-zđ]\)\s*)")


def _strip_numbering(text: str) -> str:
    return _NUMBERING_RE.sub("", text).strip()


def _verb_kind(text: str) -> str | None:
    """Loại quan hệ từ động từ đầu chỉ thị (None nếu không phải chỉ thị)."""
    stripped = _strip_numbering(text)
    match = _VERB_RE.match(stripped)
    if match is None:
        return None
    verb = match.group(1).lower()
    if verb == "sửa đổi":
        return "sua_doi"
    if verb == "bổ sung":
        return "bo_sung"
    if verb == "thay thế":
        return "thay_the"
    if verb == "bãi bỏ":
        # "Bãi bỏ cụm từ" chỉ bỏ một cụm từ trong provision (provision còn) →
        # thay thế ở mức provision; "Bãi bỏ điểm/khoản/điều" mới xóa provision.
        return "thay_the" if "cụm từ" in stripped.lower() else "bai_bo"
    if verb == "bỏ":
        # Trong 5 văn bản khảo sát "Bỏ" chỉ đi với "cụm từ" (238 Điều 19).
        return "thay_the" if "cụm từ" in stripped.lower() else "bai_bo"
    # "Ban hành": chỉ tính khi đi với "thay thế" ("Ban hành Phụ lục thay thế
    # Phụ lục …", 184) — đích là phụ lục (annex), không phải provision.
    if verb == "ban hành":
        return "thay_the" if "thay thế" in stripped.lower() else None
    return None  # pragma: no cover - phòng thủ


def _parse_addresses(
    text: str,
    current: CurrentPosition,
    known_docs: set[str],
) -> list:
    """Địa chỉ nguyên tử trong text qua ticket 14 (giữ span/offset)."""
    return parse_legal_references(text, current, known_docs)


def extract_amendment_relations(
    provisions: list[dict],
    *,
    amending_doc: str,
    target_doc: str,
    target_ids: set[str] | frozenset,
    known_docs: set[str] | frozenset | None = None,
    targets_by_doc: dict[str, set[str] | frozenset] | None = None,
    index_map: dict[str, str] | None = None,
) -> list[AmendmentRelation]:
    """Trích quan hệ từ provision của văn bản sửa đổi (xem docstring mô-đun).

    Một văn bản sửa đổi có nhiều đích (13/2025 sửa 65, 72, 73): truyền thêm
    `targets_by_doc` (số hiệu → tập ID); thiếu thì dùng `target_doc` duy nhất.
    `index_map` (số hiệu gốc → văn bản đang index, vd 79/2024 → VBHN-41) để
    đích trỏ vào text được index; ngoài map thì giữ nguyên số hiệu.

    Tập giá trị thật (đo trên bộ dựng 25 HTML 2026-10-07: 724 quan hệ):
    `origin` (span nằm ở đâu trong văn bản sửa đổi):
    - `chi_thi` (683): chỉ thị ở Khoản/Điểm ("Sửa đổi điểm…", "Bãi bỏ…").
    - `tieu_de` (36): tiêu đề Điều chỉ-thị-tiêu-đề ("Điều 13. Sửa đổi… Điều 42").
    - `noi_dung` (5): nội dung mang động từ của Điều chỉ-thị-tiêu-đề.
    `detail` (mức độ tác động): `toan_van` (286: cả provision), `cum_tu`
    (325: một cụm từ), `ten` (2: tên Điều/Khoản/Điểm), `doan` (1: đoạn),
    `phu_luc` (64: phụ lục/biểu mẫu, không phải provision),
    `moi_vao_sau` (25)/`moi_vao_truoc` (1) và `cum_tu_vao_sau`
    (17)/`cum_tu_vao_truoc` (3) (kèm ":<cụm từ>" chèn mới).
    `resolution` (ticket 14): `cung_van_ban`/`tuong_doi`/`tuong_minh`/
    `ten_thuong_goi`/`khong_phan_giai`.
    """
    known = set(known_docs or ()) | {amending_doc, target_doc}
    # Tập rỗng không được lấn tập có ID (caller gieo sẵn khóa rỗng cho đích
    # chưa nạp/VBHN chưa parse; `resolve_target_ids` cũng bỏ qua tập rỗng).
    id_sets: dict[str, set[str]] = {}
    for doc, ids in [(target_doc, target_ids)] + list((targets_by_doc or {}).items()):
        if doc not in id_sets or not id_sets[doc]:
            id_sets[doc] = set(ids)
    index_map = dict(index_map or {})
    out: list[AmendmentRelation] = []
    chapter_title: str | None = None
    for node in provisions:
        if node["kind"] == "chapter":
            chapter_title = node.get("title") or node["text"]
        # Hàng artifact có khóa "id" với giá trị null (khác parser thiếu khóa):
        # chuẩn hoá ở đây để không sập ở dưới.
        if node["kind"] == "article" and node.get("id"):
            out.extend(
                _extract_article(
                    provisions,
                    node,
                    chapter_title,
                    amending_doc,
                    target_doc,
                    id_sets,
                    known,
                    index_map,
                )
            )
    out.sort(key=lambda r: (r.source_id, KIND_ORDER.get(r.kind, 9), r.start))
    deduped: list[AmendmentRelation] = []
    seen: set[tuple] = set()
    for relation in out:
        key = (
            relation.kind,
            relation.source_id,
            relation.target_id,
            relation.target_doc,
            relation.span,
            relation.start,
            relation.detail,
        )
        if key not in seen:
            seen.add(key)
            deduped.append(relation)
    return deduped


def _article_children(
    provisions: list[dict], article: dict
) -> tuple[list[dict], list[dict]]:
    """Chỉ thị có ID (khoản/điểm) và node nội dung thuộc một Điều sửa đổi."""
    children: list[dict] = []
    contents: list[dict] = []
    started = False
    for node in provisions:
        if node is article:
            started = True
            continue
        if not started:
            continue
        if node["kind"] == "article":
            break
        if node.get("id") and node["kind"] in ("clause", "item"):
            children.append(node)
        elif node["kind"] == "content" and node.get("parent"):
            contents.append(node)
    return children, contents


def _explicit_doc(text: str, amending_doc: str) -> str | None:
    """Số hiệu văn bản nêu tường minh trong text (khác văn bản sửa đổi)."""
    current = CurrentPosition(doc_id=amending_doc)
    for target in parse_legal_references(text, current, {amending_doc}):
        if target.resolution in ("tuong_minh", "ten_thuong_goi") and (
            target.target_doc != amending_doc
        ):
            return target.target_doc
    # Tiêu đề Chương không có đầu Điều/Khoản/Điểm nên parse ticket 14 không ra
    # đích: quét số hiệu thô (vd "THÔNG TƯ SỐ 82/2024/TT-BCA" toàn chữ hoa).
    norm_self = _normalize_docnum(amending_doc)
    for match in _DOCNUM_SCAN.finditer(text):
        doc = _normalize_docnum(match.group(0))
        if doc != norm_self:
            return doc
    return None


def _extract_article(
    provisions: list[dict],
    article: dict,
    chapter_title: str | None,
    amending_doc: str,
    target_doc: str,
    id_sets: dict[str, set[str]],
    known: set[str],
    index_map: dict[str, str] | None = None,
) -> list[AmendmentRelation]:
    title = article["text"]
    title_kind = _verb_kind(title)
    children, contents = _article_children(provisions, article)
    directives = [c for c in children if _verb_kind(c["text"]) is not None]
    out: list[AmendmentRelation] = []
    if directives:
        # Tiêu đề + chuỗi cha góp phạm vi chung; mỗi chỉ thị cho quan hệ riêng.
        for node in directives:
            scope = _scope_for(node, title, provisions, amending_doc, known)
            out.extend(
                _extract_directive(
                    node,
                    title,
                    chapter_title,
                    scope,
                    amending_doc,
                    target_doc,
                    id_sets,
                    known,
                    index_map,
                )
            )
        return out
    if title_kind is None:
        return out  # Điều hiệu lực/chuyển tiếp/phạm vi: không phải chỉ thị.
    # Điều chỉ-thị-tiêu-đề (105/37/236-Điều1…): quan hệ từ tiêu đề (+ nội dung).
    return _extract_title_only(
        provisions,
        article,
        title,
        title_kind,
        contents,
        chapter_title,
        amending_doc,
        target_doc,
        id_sets,
        known,
        index_map,
    )


def _title_body(title: str) -> str:
    """Bỏ đánh số đầu tiêu đề ('Điều 1. …'): đó là địa chỉ của chính Điều sửa
    đổi, không phải phạm vi đích."""
    return _NUMBERING_RE.sub("", title).strip()


def _scope_for(
    node: dict,
    article_title: str,
    provisions: list[dict],
    amending_doc: str,
    known: set[str],
) -> CurrentPosition:
    """Vị trí mặc định cho chỉ thị: chuỗi chỉ thị cha gần nhất trước, tiêu đề
    Điều sau cùng (vd "điểm đ" dưới Khoản1 "…khoản 5…" + tiêu đề "…Điều 20")."""
    scope_texts: list[str] = []
    by_id = {p.get("id"): p for p in provisions}
    pid = node.get("parent")
    while pid:
        parent = by_id.get(pid)
        if parent is None or parent["kind"] not in ("clause", "item"):
            break
        scope_texts.append(_strip_numbering(parent["text"]))
        pid = parent.get("parent")
    scope_texts.append(_title_body(article_title))
    blank = CurrentPosition(doc_id=amending_doc)
    article, clause = None, None
    for scope_text in scope_texts:
        for target in parse_legal_references(scope_text, blank, known):
            if article is None and target.article is not None:
                article = target.article
            if clause is None and target.clause is not None:
                clause = target.clause
    return CurrentPosition(doc_id=amending_doc, article=article, clause=clause)


def _resolve_target_doc(
    parsed: list,
    title: str,
    chapter_title: str | None,
    amending_doc: str,
    target_doc: str,
) -> str:
    """Văn bản đích: tường minh trong chỉ thị → trong tiêu đề Điều → trong tiêu
    đề Chương gần nhất (vd Chương II 37/2026 sửa 82/2024) → mặc định của cặp."""
    for target in parsed:
        if target.resolution in ("tuong_minh", "ten_thuong_goi") and (
            target.target_doc != amending_doc
        ):
            return target.target_doc
    explicit = _explicit_doc(title, amending_doc)
    if explicit is not None:
        return explicit
    if chapter_title:
        explicit = _explicit_doc(chapter_title, amending_doc)
        if explicit is not None:
            return explicit
    return target_doc


def resolve_target_ids(
    doc: str,
    id_sets: dict[str, set[str]],
    index_map: dict[str, str] | None = None,
) -> tuple[str, set[str] | None]:
    """(Tiền tố ID, tập kiểm chứng) của văn bản đích.

    Qua `index_map` tới văn bản đang index (vd 79/2024/TT-BCA → VBHN
    41/VBHN-BCA@2025-09-11); văn bản đang index chưa parse (VBHN PDF, tập rỗng
    hoặc vắng mặt) thì giữ số hiệu gốc để quan hệ vẫn kiểm chứng được trên
    text hiện có. Tập rỗng coi như vắng (caller gieo sẵn khóa rỗng cho đích
    chưa nạp).
    """
    indexed = (index_map or {}).get(doc, doc)
    if id_sets.get(indexed):
        return indexed, id_sets[indexed]
    if id_sets.get(doc):
        return doc, id_sets[doc]
    return indexed, None


def _remap(
    parsed: list,
    amended_doc: str,
    amending_doc: str,
    id_sets: dict[str, set[str]],
    index_map: dict[str, str] | None = None,
) -> list[tuple]:
    """Đổi đích 'văn bản hiện tại' (văn bản sửa đổi) sang văn bản bị sửa;
    chỉ giữ target_id khi ID thuộc tập kiểm chứng của ĐÚNG văn bản đích
    (qua `index_map` tới văn bản đang index khi có). Phân giải theo đuôi địa
    chỉ: ID văn bản PDF nhiều part mang tiền tố `#pN` nên ghép chuỗi bằng
    doc_id trần không bao giờ khớp; trả về ID thật để join được vào index."""
    remapped = []
    table: dict[str, str] = {}
    table_source: set[str] | frozenset | None = None
    for target in parsed:
        doc = amended_doc if target.target_doc == amending_doc else target.target_doc
        tid = None
        _, ids = resolve_target_ids(doc, id_sets, index_map)
        if ids and target.article is not None:
            if ids is not table_source:
                table, table_source = tail_index(ids), ids
            want = f"Điều{target.article}"
            if target.clause is not None:
                want += f".Khoản{target.clause}"
            if target.item is not None:
                want += f".Điểm{target.item}"
            tid = table.get(want)
        remapped.append((target, doc, tid))
    return remapped


def _detail(text: str, kind: str) -> str:
    lowered = text.lower()
    if "cụm từ" in lowered:
        return "cum_tu"
    if _TEN_RE.search(text):
        return "ten"
    if _DOAN_RE.search(text):
        return "doan"
    if _ANNEX_WORD_RE.search(text):
        return "phu_luc"
    return "toan_van"


def _strip_quotes(text: str) -> str:
    return _QUOTED_RE.sub(" ", text)


def _drop_quoted(parsed: list, text: str) -> list:
    """Bỏ đích nằm trong đoạn trích dẫn “…” (nội dung mới, không phải địa chỉ
    chỉ thị); offset giữ nguyên trên text gốc."""
    spans = [m.span() for m in _QUOTED_RE.finditer(text)]
    return [t for t in parsed if not any(s <= t.start < e for s, e in spans)]


def _extract_directive(
    node: dict,
    title: str,
    chapter_title: str | None,
    scope: CurrentPosition,
    amending_doc: str,
    target_doc: str,
    id_sets: dict[str, set[str]],
    known: set[str],
    index_map: dict[str, str] | None = None,
) -> list[AmendmentRelation]:
    text = node["text"]
    kind = _verb_kind(text) or "sua_doi"
    current = CurrentPosition(
        doc_id=amending_doc, article=scope.article, clause=scope.clause
    )
    stripped = _strip_numbering(text)
    if _BOSUNG_NEW_RE.match(stripped) and kind == "bo_sung":
        return _extract_bosung_new(
            node,
            stripped,
            current,
            title,
            chapter_title,
            amending_doc,
            target_doc,
            id_sets,
            known,
            index_map,
        )
    body = text
    parsed = _drop_quoted(_parse_addresses(body, current, known), text)
    if not parsed and _ANNEX_WORD_RE.search(text):
        return [
            AmendmentRelation(
                kind=kind,
                source_id=node["id"],
                target_id=None,
                target_doc=_resolve_target_doc(
                    [], title, chapter_title, amending_doc, target_doc
                ),
                span=text,
                start=0,
                end=len(text),
                detail="phu_luc",
                resolution="khong_phan_giai",
                origin="chi_thi",
                note="đích là phụ lục/biểu mẫu (annex), không phải provision",
            )
        ]
    amended = _resolve_target_doc(
        parsed, title, chapter_title, amending_doc, target_doc
    )
    return [
        _relation_from_target(
            node["id"],
            kind,
            target,
            doc,
            tid,
            text,
            "chi_thi",
            amending_doc,
            id_sets,
        )
        for target, doc, tid in _remap(
            parsed, amended, amending_doc, id_sets, index_map
        )
    ]


_VAO_RE = re.compile(r"vào\s+(sau|trước)\b", re.IGNORECASE)
# Số hiệu gãy ở gạch nối ("TT- BGTVT", 72/2025): gạch nối chỉ nhận khi theo
# sau là chữ hoa, nên "TT-BGTVT" và "TT- BGTVT" đều khớp trọn còn "TT- như đã
# nêu" dừng ở "TT" mà không nuốt từ tiếp theo.
_DOCNUM_SCAN = re.compile(
    r"\d+\s*/\s*(?:\d{4}\s*/\s*)?[A-ZĐ][\w/]*(?:-\s*[A-ZĐ][\w/]*)*"
)


def _normalize_docnum(raw: str) -> str:
    return re.sub(r"\s+", "", raw)


_CUTU_KW_RE = re.compile(r"cụm từ\s*", re.IGNORECASE)


def _split_insertions(stripped: str) -> list[tuple[str, str, str, int]]:
    """Tách chỉ thị bổ sung thành từng phép chèn (vùng mới, xuôi, vùng neo,
    offset từ 'vào'). Vùng neo cắt ở từ khóa 'cụm từ' của phép chèn kế tiếp
    (nếu còn phép sau); phép cuối neo tới hết text."""
    matches = list(_VAO_RE.finditer(stripped))
    clauses = []
    prev_k = 0
    for i, match in enumerate(matches):
        side = "sau" if match.group(1).lower() == "sau" else "truoc"
        new_region = stripped[prev_k : match.start()]
        if i + 1 < len(matches):
            tail_end = matches[i + 1].start()
            keywords = [
                k.start() for k in _CUTU_KW_RE.finditer(stripped, match.end(), tail_end)
            ]
            cut = keywords[-1] if keywords else tail_end
        else:
            cut = len(stripped)
        anchor_region = stripped[match.end() : cut]
        clauses.append((new_region, side, anchor_region, match.start()))
        prev_k = cut
    return clauses


def _new_labels(new_region: str) -> list[str]:
    quotes = [q.strip(' \t"“”,;') for q in _QUOTED_RE.findall(new_region)]
    if quotes:
        return quotes
    cleaned = re.sub(r"(?i)^\s*bổ sung\b", "", new_region).strip(" ,;:")
    return [cleaned] if cleaned else []


def _extract_bosung_new(
    node: dict,
    stripped: str,
    current: CurrentPosition,
    title: str,
    chapter_title: str | None,
    amending_doc: str,
    target_doc: str,
    id_sets: dict[str, set[str]],
    known: set[str],
    index_map: dict[str, str] | None = None,
) -> list[AmendmentRelation]:
    """'Bổ sung X vào sau/trước Y': mỗi neo một quan hệ tới provision đang tồn
    tại; nhiều phép chèn trong một chỉ thị tách thành nhiều quan hệ."""
    clauses = _split_insertions(stripped)
    if not clauses:
        # Biến thể thiếu "vào" ("…sau khoản 5 Điều 5", 184-Điều8.Khoản4):
        # một neo duy nhất, tách bằng BOSUNG_NEW_RE (vào tùy chọn).
        fallback_match = _BOSUNG_NEW_RE.match(stripped)
        if fallback_match is None:
            return []
        side_word = fallback_match.group(2)
        clauses = [
            (
                fallback_match.group(1),
                "sau" if side_word.lower() == "sau" else "truoc",
                fallback_match.group(3),
                fallback_match.start(3),
            )
        ]
    clause_parsed: list[list] = []
    for _new_region, _side, anchor_region, _at in clauses:
        anchor_text = _strip_quotes(anchor_region)
        parsed = _parse_addresses(anchor_text, current, known)
        clause_parsed.append(parsed)
    amended = _resolve_target_doc(
        [t for parsed in clause_parsed for t in parsed],
        title,
        chapter_title,
        amending_doc,
        target_doc,
    )
    fallback = clause_parsed[-1]
    out: list[AmendmentRelation] = []
    for (new_region, side, _anchor_region, at), parsed in zip(clauses, clause_parsed):
        labels = _new_labels(new_region)
        prefix = "cum_tu_vao" if "cụm từ" in new_region.lower() else "moi_vao"
        detail = f"{prefix}_{side}" + (":" + ",".join(labels) if labels else "")
        chosen = parsed or fallback
        if not chosen:
            out.append(
                AmendmentRelation(
                    kind="bo_sung",
                    source_id=node["id"],
                    target_id=None,
                    target_doc=amended,
                    span=node["text"],
                    start=0,
                    end=len(node["text"]),
                    detail=detail,
                    resolution="khong_phan_giai",
                    origin="chi_thi",
                    note=(
                        "không tách được provision neo"
                        if id_sets.get(amended)
                        else f"đích ngoài corpus ({amended})"
                    ),
                )
            )
            continue
        for target, doc, tid in _remap(
            chosen, amended, amending_doc, id_sets, index_map
        ):
            start = node["text"].find(target.span, at)
            if start < 0:  # phòng thủ: đoạn neo không tìm lại được nguyên văn
                span, start, end = target.span, 0, len(target.span)
            else:
                span, start, end = target.span, start, start + len(target.span)
            note = ""
            if tid is None:
                # VIỆC A vòng 3: chỉ khẳng định "không tồn tại" với văn bản có
                # tập ID (rỗng coi như vắng); văn bản khác (vd 82/2024) thì
                # ngoài corpus, không đoán.
                note = (
                    f"provision neo không có trong {doc}"
                    if id_sets.get(doc)
                    else f"đích ngoài corpus ({doc})"
                )
            out.append(
                AmendmentRelation(
                    kind="bo_sung",
                    source_id=node["id"],
                    target_id=tid,
                    target_doc=doc,
                    span=span,
                    start=start,
                    end=end,
                    detail=detail,
                    resolution=target.resolution,
                    origin="chi_thi",
                    note=note,
                )
            )
    return out


def _extract_title_only(
    provisions: list[dict],
    article: dict,
    title: str,
    title_kind: str,
    contents: list[dict],
    chapter_title: str | None,
    amending_doc: str,
    target_doc: str,
    id_sets: dict[str, set[str]],
    known: set[str],
    index_map: dict[str, str] | None = None,
) -> list[AmendmentRelation]:
    """Điều chỉ-thị-tiêu-đề: địa chỉ từ tiêu đề (+ nội dung mang động từ)."""
    stripped = _strip_numbering(title)
    bosung = _BOSUNG_NEW_RE.match(stripped)
    scope = _scope_for(article, title, provisions, amending_doc, known)
    current = CurrentPosition(
        doc_id=amending_doc, article=scope.article, clause=scope.clause
    )
    if bosung and title_kind == "bo_sung":
        return _extract_bosung_new(
            article,
            stripped,
            current,
            title,
            chapter_title,
            amending_doc,
            target_doc,
            id_sets,
            known,
            index_map,
        )
    body_texts = [c["text"] for c in contents if _verb_kind(c["text"]) is not None]
    title_parsed = _parse_addresses(
        _title_body(title), CurrentPosition(doc_id=amending_doc), known
    )
    amended = _resolve_target_doc(
        title_parsed, title, chapter_title, amending_doc, target_doc
    )
    body_articles: set[str] = set()
    body_targets: list[tuple] = []
    for body in body_texts:
        parsed = _drop_quoted(_parse_addresses(body, current, known), body)
        for target, doc, tid in _remap(
            parsed, amended, amending_doc, id_sets, index_map
        ):
            if target.article is not None and (
                target.clause is not None or target.item is not None
            ):
                body_articles.add(target.article)
            body_targets.append((target, doc, tid, body))
    out: list[AmendmentRelation] = []
    for target, doc, tid in _remap(
        title_parsed, amended, amending_doc, id_sets, index_map
    ):
        if (
            target.clause is None
            and target.item is None
            and target.article in body_articles
        ):
            continue  # nội dung có địa chỉ chi tiết hơn cho cùng Điều
        out.append(
            _relation_from_target(
                article["id"],
                title_kind,
                target,
                doc,
                tid,
                title,
                "tieu_de",
                amending_doc,
                id_sets,
            )
        )
    for target, doc, tid, body in body_targets:
        out.append(
            _relation_from_target(
                article["id"],
                title_kind,
                target,
                doc,
                tid,
                body,
                "noi_dung",
                amending_doc,
                id_sets,
            )
        )
    return out


def _relation_from_target(
    source_id: str,
    kind: str,
    target,
    doc: str,
    tid: str | None,
    text: str,
    origin: str,
    amending_doc: str,
    id_sets: dict[str, set[str]],
) -> AmendmentRelation:
    detail = _detail(text, kind)
    note = ""
    if tid is None and target.article is not None:
        # Tập rỗng coi như vắng (đích chưa nạp/VBHN chưa parse): note trung thực
        # là ngoài corpus, không phải "không có trong".
        if not id_sets.get(doc):
            note = f"đích ngoài corpus ({doc})"
        else:
            note = (
                f"địa chỉ {target.article}"
                + (f"/{target.clause}" if target.clause else "")
                + (f"/{target.item}" if target.item else "")
                + f" không có trong {doc}"
            )
    return AmendmentRelation(
        kind=kind,
        source_id=source_id,
        target_id=tid,
        target_doc=doc,
        span=target.span,
        start=target.start,
        end=target.end,
        detail=detail,
        resolution=target.resolution,
        origin=origin,
        note=note,
    )


def _contribution(relation: AmendmentRelation) -> str | None:
    """Trạng thái một quan hệ áp lên đích trực tiếp (None = không đổi)."""
    if relation.kind == "bai_bo":
        return "bi_bai_bo"
    if relation.kind in ("sua_doi", "thay_the"):
        return "bi_sua_doi"
    if relation.kind == "bo_sung" and relation.detail.startswith("cum_tu"):
        # Chèn cụm từ đổi text đích ("cum_tu", "cum_tu_vao_sau/truoc"); bổ sung
        # provision mới ("moi_vao_*") giữ neo nguyên.
        return "bi_sua_doi"
    return None


def _propagates(relation: AmendmentRelation) -> bool:
    """Chỉ lan toàn văn (sửa/thay/bãi bỏ cả provision); không lan cụm từ, đoạn
    hay tên (một phần text), không lan bổ sung provision mới."""
    return (
        relation.kind in ("sua_doi", "thay_the", "bai_bo")
        and relation.detail == "toan_van"
    )


def infer_provision_status(
    target_doc: str,
    target_ids: set[str] | frozenset | list[str],
    relations: list[AmendmentRelation],
) -> dict[str, dict]:
    """Suy trạng thái mỗi provision đích từ quan hệ (xem docstring mô-đun).

    Mỗi mục: {"status", "via", "inherited_from"}. Trạng thái của quan hệ toàn
    văn (`toan_van`) lan xuống mọi provision con cháu; `inherited_from` là ID
    đích trực tiếp gần nhất (None với đích trực tiếp). Bãi bỏ thắng sửa đổi;
    `via` hợp nhất nguồn trực tiếp và kế thừa.
    """
    ids = list(target_ids)
    direct: dict[str, list[AmendmentRelation]] = {i: [] for i in ids}
    for relation in relations:
        if relation.target_doc == target_doc and relation.target_id in direct:
            direct[relation.target_id].append(relation)
    status: dict[str, dict] = {}
    for pid in ids:
        contributed: list[tuple[str, str, str | None]] = []
        for relation in direct[pid]:
            state = _contribution(relation)
            if state is not None:
                contributed.append((state, relation.source_id, None))
        for relation in _propagating_ancestors(pid, direct):
            state = _contribution(relation[1])
            if state is not None:
                contributed.append((state, relation[1].source_id, relation[0]))
        if not contributed:
            status[pid] = {
                "status": "con_hieu_luc",
                "via": [],
                "inherited_from": None,
            }
            continue
        bai = [(s, v, a) for s, v, a in contributed if s == "bi_bai_bo"]
        pool = bai if bai else contributed
        nearest = max(
            (a for _, _, a in pool if a is not None),
            default=None,
            key=lambda a: len(a or ""),
        )
        has_direct = any(a is None for _, _, a in pool)
        status[pid] = {
            "status": "bi_bai_bo" if bai else "bi_sua_doi",
            "via": sorted({v for _, v, _ in pool}),
            "inherited_from": None if has_direct else nearest,
        }
    return status


def _propagating_ancestors(
    pid: str, direct: dict[str, list[AmendmentRelation]]
) -> list[tuple[str, AmendmentRelation]]:
    """Các (ID đích trực tiếp, quan hệ lan được) là tiền tố của pid."""
    found = []
    for ancestor, rels in direct.items():
        if ancestor != pid and pid.startswith(ancestor + "."):
            for relation in rels:
                if relation.target_id == ancestor and _propagates(relation):
                    found.append((ancestor, relation))
    return found
