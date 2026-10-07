"""Bộ phân tích địa chỉ pháp lý trong văn bản (ticket 14).

Seam công khai: `parse_legal_references(text, current, known_docs)` nhận một
đoạn text của provision kèm vị trí hiện tại (văn bản, Điều, Khoản, Điểm) và
trả về danh sách đích nguyên tử. Tất định (stdlib + regex), không dùng LLM
(ADR-0004). Dùng chung cho ticket 15 (tham chiếu chéo) và 16 (sửa đổi/bãi bỏ);
không đọc `relations.jsonl` hay chunk.

Quy ước phân giải (`resolution`):
- `tuong_doi`: không nêu văn bản đích (kể cả chỉ nêu Điều như "khoản 2
  Điều 19") → văn bản hiện tại; không nêu Điều ("khoản 1", "điểm b")
  → theo vị trí hiện tại.
- `cung_van_ban`: phạm vi có chữ "này" ("Điều này", "khoản này",
  "Nghị định này", "Thông tư này") → văn bản hiện tại.
- `tuong_minh`: số hiệu tường minh ("Điều 5 Nghị định số 168/2024/NĐ-CP")
  → tra thẳng trong corpus (`known_docs`).
- `ten_thuong_goi`: văn bản đích qua bảng viết tay `common_names`
  (tên → số hiệu gốc; ánh xạ gốc → văn bản đang index do tầng trên qua registry).
- `khong_phan_giai`: có con số nhưng thiếu mảnh cấu trúc (ví dụ "điểm b"
  mà không rõ khoản) hoặc văn bản đích nêu tên mà bảng không có.

Đích ngoài corpus hoặc không phân giải được vẫn được trả về với
`target_id = None` kèm đoạn gốc, không loại bỏ (để đo bỏ sót).

Danh sách và khoảng ("điểm a, điểm b khoản 1", "từ điểm a đến điểm e",
"khoản 1 và khoản 2") tách thành từng đích nguyên tử. Phạm vi đứng cuối
("… khoản 5 Điều này", "… Điều 12.", "… của Nghị định này") áp cho mọi nhóm
trước nó trong cùng câu. Đầu mục ghi địa chỉ của chính provision
("Điều 25. …" ở text của Điều 25) được bỏ qua, không tính là tham chiếu.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from traffic_law_chatbot.corpus.common_names import COMMON_NAMES, normalize_name
from traffic_law_chatbot.corpus.provision_parser import _ITEM_ORDER

__all__ = [
    "AtomicTarget",
    "CurrentPosition",
    "RESOLUTIONS",
    "address_tail",
    "find_doc_mentions",
    "parse_legal_references",
    "tail_index",
]

RESOLUTIONS = (
    "tuong_doi",
    "cung_van_ban",
    "tuong_minh",
    "ten_thuong_goi",
    "khong_phan_giai",
)


@dataclass(frozen=True)
class CurrentPosition:
    """Vị trí hiện tại của provision chứa đoạn text: văn bản + Điều/Khoản/Điểm."""

    doc_id: str
    article: str | None = None  # số Điều, ví dụ "6"
    clause: str | None = None  # số Khoản, ví dụ "16"
    item: str | None = None  # ký hiệu Điểm, ví dụ "a"

    @classmethod
    def from_provision_id(cls, pid: str) -> CurrentPosition:
        """Dựng vị trí từ ID provision theo ADR-0012
        ("168/2024/NĐ-CP:Điều6.Khoản16.Điểma"). Hậu tố part PDF (`#pN`) bỏ khỏi
        văn bản (vị trí dùng để phân giải địa chỉ, theo văn bản gốc)."""
        doc, _, addr = pid.partition(":")
        if not doc or not addr:
            raise ValueError(f"ID provision không hợp lệ: {pid!r}")
        doc = doc.split("#", 1)[0]
        article = clause = item = None
        for part in addr.split("."):
            base = part.split("#", 1)[0]  # bỏ hậu tố trùng số ("Khoản5#2")
            if base.startswith("Điều"):
                article = base[len("Điều") :]
            elif base.startswith("Khoản"):
                clause = base[len("Khoản") :]
            elif base.startswith("Điểm"):
                item = base[len("Điểm") :]
        return cls(doc_id=doc, article=article, clause=clause, item=item or None)


@dataclass(frozen=True)
class AtomicTarget:
    (
        """Một đích nguyên tử: đúng một provision đích (hoặc null)."""
        """Một đích nguyên tử: đúng một provision đích (hoặc null)."""
    )

    span: str  # đoạn text gốc
    start: int  # vị trí đoạn trong text nguồn
    end: int
    target_doc: str  # văn bản đích (ID corpus, số hiệu, hoặc tên thô)
    article: str | None  # số Điều đích
    clause: str | None  # số Khoản đích
    item: str | None  # ký hiệu Điểm đích
    target_id: str | None  # ID ADR-0012, None khi ngoài corpus/không phân giải
    resolution: str  # một trong RESOLUTIONS


def address_tail(provision_id: str) -> str:
    """Đuôi địa chỉ sau tiền tố văn bản ("58/VBHN-BXD@2026-07-02#p1:Điều23.Khoản5"
    → "Điều23.Khoản5"). Dùng để phân giải đích khi ID mang hậu tố part PDF."""
    return provision_id.split(":", 1)[1]


def tail_index(ids) -> dict[str, str]:
    """{đuôi địa chỉ → ID thật} của một văn bản đích.

    ID thật giữ nguyên tiền tố part (`#pN`) để join được vào chunk index.
    Đuôi trùng (hai part cùng địa chỉ) lấy ID đầu tiên theo thứ tự sắp xếp —
    tất định; corpus hiện tại không có đuôi trùng giữa các part.
    """
    index: dict[str, str] = {}
    for pid in sorted(ids):
        index.setdefault(address_tail(pid), pid)
    return index


_DOC_TYPE = r"(nghị định|thông tư|quyết định|luật|bộ luật|pháp lệnh)"
# Số hiệu gãy ở gạch nối ("TT- BGTVT", 72/2025): gạch nối chỉ nhận khi theo
# sau là chữ hoa, nên "TT-BGTVT" và "TT- BGTVT" đều khớp trọn còn "TT- như đã
# nêu" dừng ở "TT" mà không nuốt từ tiếp theo. `(?-i:…)` giữ nhóm chữ hoa nhạy
# hoa-thường vì mẫu này còn nhúng vào pattern IGNORECASE (`_EXPLICIT_RE`).
_DOCNUM = r"\d+\s*/\s*(?:\d{4}\s*/\s*)?[A-ZĐ][\w/]*(?:-\s*(?-i:[A-ZĐ])[\w/]*)*"

# "Điều"/"khoản"/"điểm" đều không phân biệt hoa thường: quét corpus cho thấy
# "điều" viết thường luôn là tham chiếu thật (vd "các điều 8, 9… Thông tư này").
_ARTICLE_RE = re.compile(r"điều\s+(\d+[a-z]?|này)\b", re.IGNORECASE)
_CLAUSE_RE = re.compile(r"khoản\s+(\d+[a-z]?|này)\b", re.IGNORECASE)
_ITEM_RE = re.compile(r"điểm\s+([a-zđ]|này)\b", re.IGNORECASE)
_EXPLICIT_RE = re.compile(
    _DOC_TYPE + r"\s+(?:số\s*:?\s*)?(" + _DOCNUM + r")", re.IGNORECASE
)
_NAY_RE = re.compile(
    _DOC_TYPE + r"(?:\s+số\s+" + _DOCNUM + r")?\s+này\b", re.IGNORECASE
)
# Tên văn bản nêu sau "của/tại/trong" mà bảng không có và không kèm số hiệu
# → neo "không phân giải được" (thay vì gán nhầm sang văn bản hiện tại).
_GENERIC_LAW_RE = re.compile(
    r"(?:của|tại|trong)\s+(" + _DOC_TYPE + r"\b[^,;.]{0,80})", re.IGNORECASE
)
_RANGE_RE = re.compile(
    r"từ\s+(điểm|khoản|điều)\s+(\d+[a-z]?|[a-zđ])\s+đến\s+"
    r"(?:(điểm|khoản|điều)\s+)?(\d+[a-z]?|[a-zđ])",
    re.IGNORECASE,
)
_BARE_LETTER_RE = re.compile(
    r",\s*([a-zđ])(?![\w\-])|\bvà\s+([a-zđ])(?![\w\-])", re.IGNORECASE
)
_BARE_NUMBER_RE = re.compile(
    r",\s*(\d+[a-z]?)(?![\w/.\-])|\bvà\s+(\d+[a-z]?)(?![\w/.\-])", re.IGNORECASE
)
_SENTENCE_END_RE = re.compile(r"(?<!\d)[.!?](?!\d)")
_YEAR_RE = re.compile(r"^(?:19|20)\d{2}$")


def _common_name_pattern() -> re.Pattern:
    names = sorted(COMMON_NAMES, key=len, reverse=True)
    alt = "|".join(re.sub(r"\\ ", r"\\s+", re.escape(n)) for n in names)
    return re.compile(r"(?<![\w])(" + alt + r")(?![\w])", re.IGNORECASE)


_COMMON_RE = _common_name_pattern()


def _normalize_docnum(raw: str) -> str:
    return re.sub(r"\s+", "", raw)


def _target_id(
    doc_id: str, article: str | None, clause: str | None, item: str | None
) -> str:
    pid = f"{doc_id}:Điều{article}"
    if clause is not None:
        pid += f".Khoản{clause}"
    if item is not None:
        pid += f".Điểm{item}"
    return pid


def _expand_range(kind: str, first: str, last: str) -> list[str]:
    """Khai triển khoảng thành từng giá trị (điểm theo thứ tự _ITEM_ORDER)."""
    kind = kind.lower()
    if kind == "điểm":
        order = _ITEM_ORDER
        try:
            i, j = order.index(first.lower()), order.index(last.lower())
        except ValueError:
            return [first, last] if first != last else [first]
        if i > j:
            return [first, last]
        return [order[k] for k in range(i, j + 1)]
    m1 = re.fullmatch(r"(\d+)([a-z]?)", first, re.IGNORECASE)
    m2 = re.fullmatch(r"(\d+)([a-z]?)", last, re.IGNORECASE)
    if not m1 or not m2 or m1.group(2).lower() != m2.group(2).lower():
        return [first, last] if first != last else [first]
    i, j = int(m1.group(1)), int(m2.group(1))
    if i > j or j - i > 500:
        return [first, last]
    suffix = m1.group(2)
    return [f"{n}{suffix}" for n in range(i, j + 1)]


@dataclass
class _Head:
    kind: str  # "dieu" | "khoan" | "diem"
    value: str  # số hoặc "này" (giữ nguyên chữ như trong text cho điểm)
    start: int
    end: int


@dataclass
class _Anchor:
    kind: str  # "explicit" | "name" | "nay" | "unknown"
    doc: str  # số hiệu chuẩn hoá / tên chuẩn hoá / tên thô
    start: int
    end: int


def _collect_ranges(text: str) -> list[tuple[int, int, str, str, str]]:
    found = []
    for m in _RANGE_RE.finditer(text):
        kind = m.group(1).lower()
        end_kind = (m.group(3) or m.group(1)).lower()
        if end_kind != kind:
            continue
        found.append((m.start(), m.end(), kind, m.group(2), m.group(4)))
    return found


def _collect_heads(text: str, ranges: list) -> list[_Head]:
    heads = []
    for pattern, kind in (
        (_ARTICLE_RE, "dieu"),
        (_CLAUSE_RE, "khoan"),
        (_ITEM_RE, "diem"),
    ):
        for m in pattern.finditer(text):
            if any(r[0] <= m.start() < r[1] for r in ranges):
                continue
            heads.append(_Head(kind, m.group(1), m.start(), m.end()))
    heads.sort(key=lambda h: h.start)
    return heads


def _collect_anchors(text: str) -> list[_Anchor]:
    anchors: list[_Anchor] = []
    for m in _EXPLICIT_RE.finditer(text):
        anchors.append(
            _Anchor("explicit", _normalize_docnum(m.group(2)), m.start(), m.end())
        )
    for m in _NAY_RE.finditer(text):
        anchors.append(_Anchor("nay", "này", m.start(), m.end()))
    for m in _COMMON_RE.finditer(text):
        anchors.append(_Anchor("name", normalize_name(m.group(1)), m.start(), m.end()))
    # Trùng lắp tại cùng vị trí (tên ngắn nằm trong số hiệu tường minh):
    # chỉ giữ neo dài nhất.
    anchors.sort(key=lambda a: (a.start, -(a.end - a.start)))
    kept: list[_Anchor] = []
    for a in anchors:
        if any(k.start <= a.start and a.end <= k.end for k in kept):
            continue
        kept.append(a)
    for m in _GENERIC_LAW_RE.finditer(text):
        phrase = m.group(1)
        if re.search(r"\bnày\b", phrase, re.IGNORECASE):
            continue
        if re.search(_DOCNUM, phrase):
            continue
        if normalize_name(phrase) in COMMON_NAMES:
            continue
        # Neo "unknown" chồng lên neo đã rõ (ví dụ "của Luật…" dừng ở dấu phẩy
        # trong khi tên đầy đủ đã khớp) thì bỏ, giữ neo rõ.
        if any(k.start < m.end() and m.start() < k.end for k in kept):
            continue
        kept.append(_Anchor("unknown", phrase.strip(), m.start(), m.end()))
    kept.sort(key=lambda a: a.start)
    return kept


def find_doc_mentions(text: str) -> list[tuple[str, str]]:
    """Mọi văn bản được nêu trong text: [(doc, kind)] với kind là "explicit"
    (số hiệu tường minh) hay "name" (tên thường gọi → số hiệu gốc).

    Không cần đầu Điều/Khoản/Điểm nên dùng được cho lời dẫn/tiêu đề ("…Luật
    Trật tự… bao gồm:", "…THÔNG TƯ SỐ 82/2024…"). "…này" và tên lạ bỏ qua.
    """
    out: list[tuple[str, str]] = []
    for anchor in _collect_anchors(text):
        if anchor.kind == "explicit":
            if anchor.doc not in [d for d, _ in out]:
                out.append((anchor.doc, "explicit"))
        elif anchor.kind == "name":
            for original in COMMON_NAMES.get(anchor.doc, []):
                if original not in [d for d, _ in out]:
                    out.append((original, "name"))
    return out


def _sentences(text: str) -> list[tuple[int, int]]:
    bounds = [0]
    for m in _SENTENCE_END_RE.finditer(text):
        bounds.append(m.end())
    bounds.append(len(text))
    return [
        (bounds[i], bounds[i + 1])
        for i in range(len(bounds) - 1)
        if bounds[i] < bounds[i + 1]
    ]


def parse_legal_references(
    text: str,
    current: CurrentPosition,
    known_docs: set[str] | frozenset | None = None,
) -> list[AtomicTarget]:
    """Phân tích đoạn text thành danh sách đích nguyên tử (xem docstring mô-đun)."""
    if not current.doc_id:
        raise ValueError("current.doc_id bắt buộc")
    known = set(known_docs or ()) | {current.doc_id}
    out: list[AtomicTarget] = []
    ranges = _collect_ranges(text)
    heads = _collect_heads(text, ranges)
    anchors = _collect_anchors(text)

    for s_start, s_end in _sentences(text):
        out.extend(
            _parse_sentence(
                text, s_start, s_end, heads, anchors, ranges, current, known
            )
        )
    out.sort(key=lambda t: (t.start, t.end))
    return out


def _anchors_in(s_start: int, s_end: int, anchors: list[_Anchor]) -> list[_Anchor]:
    return [a for a in anchors if s_start <= a.start < s_end]


def _paren_spans(text: str, s_start: int, s_end: int) -> list[tuple[int, int]]:
    """Các cặp ngoặc đơn trong câu (nhóm chi tiết "Điều 13 (điểm a khoản 4; …)")."""
    spans = []
    stack = []
    for i in range(s_start, s_end):
        ch = text[i]
        if ch == "(":
            stack.append(i)
        elif ch == ")" and stack:
            spans.append((stack.pop(), i + 1))
    for open_at in stack:  # ngoặc không đóng: kéo tới hết câu
        spans.append((open_at, s_end))
    return spans


def _parse_sentence(
    text: str,
    s_start: int,
    s_end: int,
    heads: list[_Head],
    anchors: list[_Anchor],
    ranges: list,
    current: CurrentPosition,
    known: set[str],
) -> list[AtomicTarget]:
    sh = [h for h in heads if s_start <= h.start < s_end]
    sa = _anchors_in(s_start, s_end, anchors)
    sr = [r for r in ranges if s_start <= r[0] < s_end]
    # Đầu mục ghi địa chỉ của chính provision ("Điều 25. …" ở text của Điều 25)
    # không phải tham chiếu: bỏ qua, không sinh đích.
    if sh and sh[0].kind == "dieu" and sh[0].start - s_start < 12:
        if sh[0].value.lower() == (current.article or "").lower():
            sh = sh[1:]
    if not sh and not sr:
        return []

    # Liên kết khoản → điều: đầu khoản lấy đầu điều gần nhất đứng sau nó,
    # nếu không có thì lấy Điều hiện tại. Nhóm trong ngoặc đơn là chi tiết của
    # Điều đứng ngay trước "(" ("Điều 13 (điểm a khoản 4; …)"): đầu khoản trong
    # ngoặc lấy Điều mở ngoặc, trừ khi trong ngoặc có Điều tường minh đứng sau.
    dieu_heads = [h for h in sh if h.kind == "dieu"]
    parens = _paren_spans(text, s_start, s_end)

    def enclosing_paren(pos: int) -> tuple[int, int] | None:
        cands = [(o, c) for o, c in parens if o < pos < c]
        if not cands:
            return None
        return min(cands, key=lambda pc: pc[1] - pc[0])

    def governing_dieu(pos: int) -> _Head | None:
        par = enclosing_paren(pos)
        if par is not None:
            inner = next((d for d in dieu_heads if pos < d.start < par[1]), None)
            if inner is not None:
                return inner
            return next((d for d in reversed(dieu_heads) if d.end <= par[0]), None)
        return next((d for d in dieu_heads if d.start > pos), None)

    clause_article: dict[int, _Head | None] = {}
    for h in sh:
        if h.kind != "khoan":
            continue
        clause_article[id(h)] = governing_dieu(h.start)

    # Liên kết điểm → khoản: đầu điểm lấy đầu khoản gần nhất đứng sau nó mà
    # còn trước đầu điều kế tiếp; nếu không có thì lấy Khoản hiện tại.
    khoan_heads = [h for h in sh if h.kind == "khoan"]
    item_clause: dict[int, _Head | None] = {}
    for h in sh:
        if h.kind != "diem":
            continue
        nxt_dieu = next((d.start for d in dieu_heads if d.start > h.start), s_end)
        nxt = next((k for k in khoan_heads if h.start < k.start < nxt_dieu), None)
        item_clause[id(h)] = nxt

    governed_khoan = {id(k) for k in item_clause.values() if k is not None}
    governed_dieu = {id(d) for d in clause_article.values() if d is not None}

    def range_scope(kind: str, r_start: int, r_end: int):
        """Đầu khoản/điều mà khoảng dùng làm phạm vi (để triệt tiêu đích riêng)."""
        if kind == "điểm":
            k = next((x for x in khoan_heads if x.start > r_end), None)
            if k is None:
                k = next((x for x in reversed(khoan_heads) if x.end <= r_start), None)
            d = None
            if k is not None:
                d = clause_article.get(id(k))
                if d is None:
                    d = governing_dieu(k.start)
            if d is None:
                d = governing_dieu(r_end)
            return k, d
        if kind == "khoản":
            return None, governing_dieu(r_end)
        return None, None

    for r_start, r_end, kind, _first, _last in sr:
        k_used, d_used = range_scope(kind, r_start, r_end)
        if k_used is not None:
            governed_khoan.add(id(k_used))
        if kind == "khoản" and d_used is not None:
            governed_dieu.add(id(d_used))

    def doc_at(pos: int) -> _Anchor | None:
        nxt = next((a for a in sa if a.start > pos), None)
        if nxt is not None and not _stolen_by_later_head(pos, nxt):
            return nxt
        prev = next((a for a in reversed(sa) if a.end <= pos), None)
        return prev

    def _stolen_by_later_head(pos: int, anchor: _Anchor) -> bool:
        """Neo ngoại ("Điều 6 …, Điều 6 TT 13/2025") thuộc về đầu Điều đứng ngay
        trước nó; đầu Điều trần trùng số đứng trước nữa giữ văn bản mặc định
        (người soạn lặp số để phân biệt, không để chia sẻ phạm vi). Neo "này"
        (= văn bản hiện tại) lan tự do như mặc định."""
        if anchor.kind == "nay":
            return False
        own = next((d for d in reversed(dieu_heads) if d.end <= anchor.start), None)
        if own is None or own.value.lower() == "này":
            return False
        return any(
            d.start > pos
            and d.end <= own.start
            and d.value.lower() == own.value.lower()
            for d in dieu_heads
        )

    def resolve_doc(anchor: _Anchor | None) -> tuple[str, str, list[str]]:
        """→ (target_doc, resolution, danh sách văn bản ứng viên)."""
        if anchor is None:
            return current.doc_id, "tuong_doi", [current.doc_id]
        if anchor.kind == "nay":
            return current.doc_id, "cung_van_ban", [current.doc_id]
        if anchor.kind == "explicit":
            return anchor.doc, "tuong_minh", [anchor.doc]
        if anchor.kind == "name":
            mapped = COMMON_NAMES.get(anchor.doc, [])
            in_corpus = [d for d in mapped if d in known]
            if in_corpus:
                return in_corpus[0], "ten_thuong_goi", in_corpus
            primary = mapped[0] if mapped else anchor.doc
            return primary, "ten_thuong_goi", [primary]
        if anchor.kind == "unknown":
            # Tên văn bản không có trong bảng: vẫn trả đích null kèm đoạn gốc.
            return anchor.doc, "khong_phan_giai", [anchor.doc]
        return anchor.doc, "khong_phan_giai", []

    def emit(
        span: str,
        start: int,
        end: int,
        article: str | None,
        clause: str | None,
        item: str | None,
        anchor: _Anchor | None,
        nay_in_ref: bool,
    ) -> list[AtomicTarget]:
        # "này" trong phạm vi của chính đích ("khoản 6 Điều này") ràng buộc
        # văn bản hiện tại, thắng neo văn bản đứng sau trong cùng câu.
        if nay_in_ref:
            anchor = None
            doc, resolution, candidates = (
                current.doc_id,
                "cung_van_ban",
                [current.doc_id],
            )
        else:
            doc, resolution, candidates = resolve_doc(anchor)
        targets = []
        for cand in candidates:
            tid = None
            if (
                cand in known
                and article is not None
                and (clause is not None or item is None)
            ):
                if item is not None and clause is None:
                    tid = None
                else:
                    tid = _target_id(cand, article, clause, item)
            if item is not None and clause is None:
                resolution = "khong_phan_giai"
                tid = None
            if article is None:
                resolution = "khong_phan_giai"
                tid = None
            if anchor is not None and anchor.kind == "unknown":
                tid = None
            targets.append(
                AtomicTarget(
                    span, start, end, cand, article, clause, item, tid, resolution
                )
            )
        return targets

    out: list[AtomicTarget] = []
    next_event_starts = sorted(
        [h.start for h in sh] + [a.start for a in sa] + [r[1] for r in sr] + [s_end]
    )

    def gap_end(pos: int) -> int:
        return next((s for s in next_event_starts if s > pos), s_end)

    # 1) Đầu điểm/khoản/điều tường minh.
    for h in sh:
        anchor = doc_at(h.start)
        if h.kind == "diem":
            if h.value.lower() == "này":
                article, clause, item = current.article, current.clause, current.item
                nay = True
            else:
                k = item_clause[id(h)]
                clause = (
                    current.clause
                    if k is None
                    else (current.clause if k.value.lower() == "này" else k.value)
                )
                # "khoản này" là khoản bao: không giằng Điều đứng sau (vd "…
                # khoản này … Điều 20 …" — Điều 20 thuộc tham chiếu khác).
                if k is not None and k.value.lower() == "này":
                    d = None
                else:
                    d = clause_article.get(id(k)) if k is not None else None
                    if d is None and k is not None:
                        d = next((x for x in dieu_heads if x.start > k.start), None)
                if d is None:
                    article = current.article
                    nay = k is not None and k.value.lower() == "này"
                else:
                    article = current.article if d.value.lower() == "này" else d.value
                    nay = d.value.lower() == "này" or (
                        k is not None and k.value.lower() == "này"
                    )
                item = h.value
            out.extend(
                emit(
                    text[h.start : h.end],
                    h.start,
                    h.end,
                    article,
                    clause,
                    item,
                    anchor,
                    nay,
                )
            )
        elif h.kind == "khoan":
            if id(h) in governed_khoan:
                continue  # chỉ là phạm vi của các điểm, không tính đích riêng
            clause = current.clause if h.value.lower() == "này" else h.value
            # Như trên: "khoản này" là khoản bao, không giằng Điều đứng sau.
            d = None if h.value.lower() == "này" else clause_article[id(h)]
            if d is None:
                article, nay = current.article, h.value.lower() == "này"
            else:
                article = current.article if d.value.lower() == "này" else d.value
                nay = d.value.lower() == "này" or h.value.lower() == "này"
            out.extend(
                emit(
                    text[h.start : h.end],
                    h.start,
                    h.end,
                    article,
                    clause,
                    None,
                    anchor,
                    nay,
                )
            )
        else:  # dieu
            if id(h) in governed_dieu:
                continue  # chỉ là phạm vi của các khoản, không tính đích riêng
            article = current.article if h.value.lower() == "này" else h.value
            out.extend(
                emit(
                    text[h.start : h.end],
                    h.start,
                    h.end,
                    article,
                    None,
                    None,
                    anchor,
                    h.value.lower() == "này",
                )
            )

    # 2) Dạng rút gọn sau dấu phẩy ("điểm b, c", "khoản 1, 2", "Điều 15, 16").
    for h in sh:
        g = text[h.end : gap_end(h.end)]
        if h.kind == "diem" and h.value.lower() != "này":
            k = item_clause[id(h)]
            anchor = doc_at(h.start)
            for m in _BARE_LETTER_RE.finditer(g):
                gi = 1 if m.group(1) is not None else 2
                letter = m.group(gi)
                s, e = h.end + m.start(gi), h.end + m.end(gi)
                clause = (
                    current.clause
                    if k is None
                    else (current.clause if k.value.lower() == "này" else k.value)
                )
                # Như đầu điểm tường minh: "khoản này" là khoản bao, không
                # giằng Điều đứng sau.
                d = None
                if k is not None and k.value.lower() != "này":
                    d = clause_article.get(id(k))
                    if d is None:
                        d = next((x for x in dieu_heads if x.start > k.start), None)
                if d is None:
                    article = current.article
                    nay = k is not None and k.value.lower() == "này"
                else:
                    article = current.article if d.value.lower() == "này" else d.value
                    nay = d.value.lower() == "này" or (
                        k is not None and k.value.lower() == "này"
                    )
                # "và điểm X" đã được đầu riêng bao; chỉ nhận chữ trần sau
                # dấu phẩy hoặc "và" không kèm từ "điểm".
                before = text[h.end : s]
                if re.search(r"điểm\s*$", before, re.IGNORECASE):
                    continue
                out.extend(emit(letter, s, e, article, clause, letter, anchor, nay))
        elif (
            h.kind == "khoan"
            and h.value.lower() != "này"
            and id(h) not in governed_khoan
        ):
            d = clause_article[id(h)]
            anchor = doc_at(h.start)
            for m in _BARE_NUMBER_RE.finditer(g):
                gi = 1 if m.group(1) is not None else 2
                num = m.group(gi)
                if _YEAR_RE.match(num):
                    continue
                s, e = h.end + m.start(gi), h.end + m.end(gi)
                before = text[h.end : s]
                if re.search(r"khoản\s*$", before, re.IGNORECASE):
                    continue
                article = (
                    current.article
                    if d is None
                    else (current.article if d.value.lower() == "này" else d.value)
                )
                nay = d is not None and d.value.lower() == "này"
                out.extend(emit(num, s, e, article, num, None, anchor, nay))
        elif (
            h.kind == "dieu" and h.value.lower() != "này" and id(h) not in governed_dieu
        ):
            anchor = doc_at(h.start)
            for m in _BARE_NUMBER_RE.finditer(g):
                gi = 1 if m.group(1) is not None else 2
                num = m.group(gi)
                if _YEAR_RE.match(num):
                    continue
                s, e = h.end + m.start(gi), h.end + m.end(gi)
                before = text[h.end : s]
                if re.search(r"điều\s*$", before, re.IGNORECASE):
                    continue
                out.extend(emit(num, s, e, num, None, None, anchor, False))

    # 3) Khoảng "từ … đến …" (không có mẫu thật trong 168/151/336; giữ để đủ dạng).
    for r_start, r_end, kind, first, last in sr:
        anchor = doc_at(r_start)
        k_used, d_used = range_scope(kind, r_start, r_end)
        for val in _expand_range(kind, first, last):
            if kind == "điểm":
                k = k_used
                clause = None
                nay_k = False
                if k is not None:
                    clause = current.clause if k.value.lower() == "này" else k.value
                    nay_k = k.value.lower() == "này"
                d = d_used
                article = current.article
                nay = nay_k
                if d is not None:
                    article = current.article if d.value.lower() == "này" else d.value
                    nay = nay or d.value.lower() == "này"
                out.extend(
                    emit(
                        text[r_start:r_end],
                        r_start,
                        r_end,
                        article,
                        clause,
                        val,
                        anchor,
                        nay,
                    )
                )
            elif kind == "khoản":
                d = d_used
                article = current.article
                nay = False
                if d is not None:
                    article = current.article if d.value.lower() == "này" else d.value
                    nay = d.value.lower() == "này"
                out.extend(
                    emit(
                        text[r_start:r_end],
                        r_start,
                        r_end,
                        article,
                        val,
                        None,
                        anchor,
                        nay,
                    )
                )
            else:
                out.extend(
                    emit(
                        text[r_start:r_end],
                        r_start,
                        r_end,
                        val,
                        None,
                        None,
                        anchor,
                        False,
                    )
                )
    return out
