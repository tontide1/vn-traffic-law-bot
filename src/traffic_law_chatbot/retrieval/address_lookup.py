"""
S1 — tra theo **địa chỉ pháp lý** trong câu hỏi (hàm thuần, tất định).

Dùng lại `corpus.legal_address` (ticket 14) để phân tích địa chỉ, **không viết lại
parser**; mô-đun này chỉ lo phần câu hỏi còn thiếu so với provision:

- câu hỏi không có "vị trí hiện tại" ⇒ địa chỉ tương đối (`tuong_doi`) không phân
  giải được;
- người dùng viết tắt (`VBHN 65/2026`, `Thông tư 47/2024`, `VBHN 41`,
  `VBHN 29/2026`) mà `legal_address` không coi là neo văn bản ⇒ thêm bộ dò lỏng,
  khớp theo tiền tố số hiệu + năm trong `doc_id` của registry;
- ánh xạ số hiệu → **văn bản đang index** qua `build_index_map` (VBHN thay mặt văn
  bản gốc, ADR-0002);
- trả **ứng viên có thứ tự + lý do** (đúng Điểm > đúng Khoản > đúng Điều > đúng
  văn bản) và `resolution`. Câu **không có** địa chỉ ⇒ rỗng (không bịa).

`resolution` (mức câu):
- `khong_co_dia_chi` — không tìm thấy địa chỉ nào;
- `phan_giai_duoc` — có ít nhất một ứng viên là provision thật trong corpus;
- `ngoai_corpus` — có địa chỉ nhưng văn bản/provision không có trong corpus;
- `van_ban` — chỉ nêu văn bản: **không sinh ứng viên** (nhồi cả danh sách Điều đã
  đo được là có hại), nhưng `mentions` giữ `doc_id` để tầng trên boost;
- `provision_khong_co` — văn bản có trong corpus nhưng provision được hỏi không
  (ví dụ bị bộ lọc theo Điều loại);
- `khong_phan_giai` — có số nhưng thiếu mảnh (ví dụ "khoản 2" mà không rõ văn bản).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from traffic_law_chatbot.corpus import legal_address as LA
from traffic_law_chatbot.corpus import registry
from traffic_law_chatbot.corpus.cross_references import build_index_map

__all__ = [
    "AddressIndex",
    "AddressMention",
    "Candidate",
    "LookupResult",
    "REASONS",
    "RESOLUTIONS",
    "missed_address_strings",
]

# Thứ tự cụ thể giảm dần — dùng cả cho `rank` và cho báo cáo.
REASONS = ("diem", "khoan", "dieu")
RESOLUTIONS = (
    "phan_giai_duoc",
    "khong_co_dia_chi",
    "ngoai_corpus",
    "provision_khong_co",
    "khong_phan_giai",
)

# Văn bản "hiện tại" giả cho câu hỏi (không phải doc_id thật): địa chỉ tương đối
# dựa vào nó sẽ bị coi là không phân giải được, không bao giờ trả ứng viên.
SENTINEL_DOC = "?"

# Dạng viết tắt trong câu hỏi mà `legal_address` không nhận ("VBHN 65/2026",
# "Thông tư 47/2024", "VBHN 41"). Khớp theo tiền tố số hiệu trong registry.
_LOOSE_DOC_RE = re.compile(
    r"(?<!\w)(?P<kind>vbhn|văn bản hợp nhất|nghị định|thông tư|quyết định|luật"
    r"|bộ luật|pháp lệnh|nđ|tt)"
    r"\s*(?:số\s*)?(?P<num>\d+(?:\s*/\s*\d{4})?)",
    re.IGNORECASE,
)
_KIND_TYPE = {
    "vbhn": "vbhn",
    "văn bản hợp nhất": "vbhn",
    "nghị định": "nghi-dinh",
    "thông tư": "thong-tu",
    "quyết định": "quyet-dinh",
    "luật": "luat",
    "bộ luật": "luat",
    "pháp lệnh": "phap-lenh",
    "nđ": "nghi-dinh",
    "tt": "thong-tu",
}

# Người dùng hay viết "Điều 7 khoản 7 điểm c" (lớn → nhỏ); `legal_address` chỉ ghép
# chuỗi theo thứ tự văn bản luật ("điểm c khoản 7 Điều 7") nên tách ra 3 mẩu rời và
# S1 rơi về cả Điều (ticket 17). Đảo về thứ tự luật trước khi phân tích.
_BIG_FIRST_RE = re.compile(
    r"\bđiều\s+(\d+[a-z]?)\s*,?\s*khoản\s+(\d+[a-z]?)"
    r"(?:\s*,?\s*điểm\s+([a-zđ]))?(?!\w)",
    re.IGNORECASE,
)


def _small_first(text: str) -> str:
    return _BIG_FIRST_RE.sub(
        lambda m: (f"điểm {m[3]} " if m[3] else "") + f"khoản {m[2]} Điều {m[1]}",
        text,
    )


def _compact(text: str) -> str:
    return re.sub(r"\s+", "", text)


def _read_jsonl(path: Path) -> list[dict]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def _read_jsonl_optional(path: Path) -> list[dict]:
    return _read_jsonl(path) if path.exists() else []


@dataclass(frozen=True)
class _DocView:
    """Văn bản tối thiểu mà `AddressIndex` cần, dựng từ `documents.jsonl`."""

    doc_id: str
    number: str = ""
    type: str = ""
    index: bool = True


@dataclass(frozen=True)
class _RelView:
    """Quan hệ cấp văn bản tối thiểu cho `build_index_map` (ADR-0002)."""

    kind: str = ""
    source: str = ""
    target: str = ""


# Chuỗi **giống địa chỉ** để đo nhu cầu thật (spec P3, mục *Vết*): chỉ ghi vết
# những chuỗi parser không bắt, KHÔNG sinh ứng viên từ chúng. Phần mức văn bản
# không nằm ở đây: `legal_address` phân giải số hiệu ở đường riêng
# (`find_doc_mentions`) và không lộ span, nên chỉ đo được mức Điều/Khoản/Điểm —
# đúng các ca trong ticket (ví dụ danh sách điểm "điểm b c" chỉ lấy Điểm b).
_MISSED_PATTERNS = (
    ("article", re.compile(r"điều\s+(\d+[a-z]?)", re.IGNORECASE)),
    ("clause", re.compile(r"khoản\s+(\d+[a-z]?)", re.IGNORECASE)),
    ("item", re.compile(r"điểm\s+([a-zđ])(?![a-zà-ỹ])", re.IGNORECASE)),
)

# Danh sách điểm ("điểm b c"): parser chỉ lấy Điểm đầu (HANDOFF §6.8) — ghi vết cả
# cụm khi còn mục không được bắt, để đếm số câu bị ảnh hưởng.
_ITEM_LIST_RE = re.compile(r"điểm\s+([a-zđ](?:\s+[a-zđ])+)(?![a-zà-ỹ])", re.IGNORECASE)


def missed_address_strings(question: str, result: LookupResult) -> list[str]:
    """Chuỗi giống địa chỉ mức Điều/Khoản/Điểm mà parser **không** bắt.

    Một lần khớp được coi là "bắt được" khi giá trị của nó có trong `mentions` cùng
    mức (ví dụ "điểm c" bị bỏ khi mention chỉ có Điểm b — HANDOFF §6.8). Ghi vào vết
    để đếm nhu cầu thật (ADR-0004, addendum); không dùng để sinh ứng viên.
    """
    mentions = result.mentions
    known = {
        "article": {m.article for m in mentions if m.article},
        "clause": {m.clause for m in mentions if m.clause},
        "item": {m.item.lower() for m in mentions if m.item},
    }
    out: list[str] = []
    for level, pattern in _MISSED_PATTERNS:
        for match in pattern.finditer(question or ""):
            value = match.group(1)
            if (value.lower() if level == "item" else value) in known[level]:
                continue
            text = match.group(0)
            if text not in out:
                out.append(text)
    for match in _ITEM_LIST_RE.finditer(question or ""):
        letters = [part.lower() for part in match.group(1).split()]
        if any(letter not in known["item"] for letter in letters):
            text = match.group(0)
            if text not in out:
                out.append(text)
    return out


@dataclass(frozen=True)
class Candidate:
    """Một ứng viên: provision thật + lý do (`diem`|`khoan`|`dieu`) + hạng."""

    provision_id: str
    reason: str
    rank: int


@dataclass(frozen=True)
class AddressMention:
    """Một địa chỉ tìm được trong câu hỏi (đoạn gốc + mảnh + cách phân giải)."""

    span: str
    doc_id: str | None
    article: str | None
    clause: str | None
    item: str | None
    resolution: str


@dataclass(frozen=True)
class LookupResult:
    resolution: str
    candidates: tuple[Candidate, ...] = ()
    mentions: tuple[AddressMention, ...] = field(default_factory=tuple)

    @property
    def provision_ids(self) -> tuple[str, ...]:
        return tuple(c.provision_id for c in self.candidates)


class AddressIndex:
    """Tra địa chỉ pháp lý → ID provision thật của **một** Bản corpus."""

    def __init__(
        self,
        *,
        ids: set[str],
        parents: dict[str, str | None],
        articles_by_doc: dict[str, list[str]],
        documents: tuple,
        index_map: dict[str, str],
    ) -> None:
        self.ids = ids
        self.parents = parents
        self.articles_by_doc = articles_by_doc
        self.index_map = index_map
        # Hậu tố `#pN` nằm giữa `doc_id` và địa chỉ (P3-07: VBHN 58 có 943 ID,
        # 51/2024/TT-BGTVT có 4 ID dạng `{doc}#p1:Điều…`). Dựng một lần để
        # `emit` thử cả base trần lẫn base mang hậu tố mà không quét `ids`.
        tmp: dict[str, set[str]] = {}
        for pid in ids:
            head, sep, _ = pid.partition(":")
            if sep and "#" in head:
                doc, _, suffix = head.partition("#")
                tmp.setdefault(doc, set()).add("#" + suffix)
        self._suffixes = {doc: tuple(sorted(s)) for doc, s in tmp.items()}
        self._by_number = {}
        self._by_prefix: dict[str, list] = {}
        for document in documents:
            if not document.number:
                continue
            self._by_number.setdefault(document.number, document)
            self._by_prefix.setdefault(
                _compact(document.number).split("/")[0] + "/", []
            ).append(document)
            self._by_prefix.setdefault(
                "/".join(_compact(document.number).split("/")[:2]) + "/", []
            ).append(document)

    @classmethod
    def from_corpus(
        cls,
        rows: list[dict],
        *,
        documents: tuple | None = None,
        relations: tuple | None = None,
    ) -> AddressIndex:
        """Dựng từ dòng `provisions.jsonl` + registry (mặc định lấy registry hiện tại).

        `relations` cần cho `build_index_map`: quan hệ `consolidate` mới cho biết
        VBHN nào thay mặt văn bản gốc (ADR-0002) — thiếu nó thì "Điều 15 Luật Đường
        bộ" trỏ vào 35/2024/QH15 (không có trong corpus) và bị coi là ngoài corpus.
        """
        documents = documents if documents is not None else registry.load_documents()
        relations = relations if relations is not None else registry.load_relations()
        ids = {row["id"] for row in rows if row.get("id")}
        parents = {row["id"]: row.get("parent") for row in rows if row.get("id")}
        articles_by_doc: dict[str, list[str]] = {}
        for row in rows:
            if row.get("kind") == "article" and row.get("id"):
                articles_by_doc.setdefault(row["doc_id"], []).append(row["id"])
        index_map = build_index_map(documents, relations)
        return cls(
            ids=ids,
            parents=parents,
            articles_by_doc=articles_by_doc,
            documents=documents,
            index_map=index_map,
        )

    @classmethod
    def from_artifact(cls, directory: Path) -> AddressIndex | None:
        """Dựng chỉ mục địa chỉ từ thư mục artifact của Bản corpus (ticket P3-13).

        Đọc `provisions.jsonl` (bắt buộc), `documents.jsonl` và `relations.jsonl`
        (nếu có) — cùng bộ tệp mà bộ dựng đã ghi, nên chỉ mục khớp artifact đang
        phục vụ thay vì registry hiện hành. Trả `None` khi thiếu `provisions.jsonl`
        (artifact kiểu fixture cũ); caller tự quyết định bỏ S1 hay báo lỗi.
        """
        provisions = directory / "provisions.jsonl"
        if not provisions.exists():
            return None
        rows = _read_jsonl(provisions)
        documents = tuple(
            _DocView(
                doc_id=row["doc_id"],
                number=row.get("number") or "",
                type=row.get("type") or "",
                index=bool(row.get("index", True)),
            )
            for row in _read_jsonl_optional(directory / "documents.jsonl")
            if row.get("doc_id")
        )
        relations = tuple(
            _RelView(
                kind=row.get("kind") or "",
                source=row.get("source_doc") or "",
                target=row.get("target_doc") or "",
            )
            for row in _read_jsonl_optional(directory / "relations.jsonl")
        )
        return cls.from_corpus(rows, documents=documents, relations=relations)

    # --- phân giải văn bản ---------------------------------------------------

    def indexed_doc_id(self, number: str) -> str | None:
        """Số hiệu (hoặc số hiệu gốc của VBHN) → doc_id **đang index** (ADR-0002)."""
        compact = _compact(number)
        if compact in self.index_map:
            return self.index_map[compact]
        document = self._by_number.get(number)
        if document is None:
            for candidate in self._by_number.values():
                if _compact(candidate.number) == compact:
                    document = candidate
                    break
        return document.doc_id if document is not None else None

    def _loose_documents(self, text: str) -> list:
        """Văn bản khớp **lỏng** theo tiền tố số hiệu (dạng viết tắt trong câu hỏi)."""
        out = []
        for match in _LOOSE_DOC_RE.finditer(text):
            kind = _KIND_TYPE.get(match.group("kind").lower())
            compact = _compact(match.group("num"))
            prefix = compact if compact.endswith("/") else compact + "/"
            found = []
            for document in self._by_prefix.get(prefix, []):
                if kind and document.type and document.type != kind:
                    continue
                found.append(document)
            if not found and not compact.endswith("/"):
                # "VBHN 41" (không có năm): khớp tiền tố số đầu.
                head = compact + "/"
                found = [
                    document
                    for document in self._by_prefix.get(head, [])
                    if not kind or not document.type or document.type == kind
                ]
            if not found and "/" in compact:
                number, _, year = compact.partition("/")
                for document in self._by_prefix.get(number + "/", []):
                    if kind and document.type and document.type != kind:
                        continue
                    in_number = f"/{year}/" in _compact(document.number)
                    in_doc_id = f"@{year}-" in document.doc_id
                    if in_number or in_doc_id:
                        found.append(document)
            if found:
                found.sort(key=lambda d: (not d.index, d.doc_id))
                out.append(found[0])
        return out

    def resolve_document(self, text: str) -> tuple[str | None, str | None]:
        """Văn bản đích của câu hỏi: `(doc_id đang index, số hiệu nguồn)`."""
        for number, kind in LA.find_doc_mentions(text):
            if kind == "explicit":
                resolved = self.indexed_doc_id(number) or number
                if resolved in {d.doc_id for d in self._by_number.values()}:
                    return resolved, number
                if self.indexed_doc_id(number):
                    return self.indexed_doc_id(number), number
            else:  # ten_thuong_goi → số hiệu gốc
                mapped = self.indexed_doc_id(number)
                if mapped:
                    return mapped, number
        for document in self._loose_documents(text):
            mapped = self.indexed_doc_id(document.number) or document.doc_id
            return mapped, document.number
        return None, None

    # --- tra ----------------------------------------------------------------

    def lookup(self, question: str) -> LookupResult:
        """Địa chỉ trong câu hỏi → ứng viên provision (rỗng nếu không có địa chỉ)."""
        question = _small_first(question or "")
        current = LA.CurrentPosition(doc_id=SENTINEL_DOC)
        known = {d.doc_id for d in self._by_number.values()} | set(self._by_number)
        refs = LA.parse_legal_references(question, current, known)
        doc_id, _source = self.resolve_document(question)

        candidates: list[Candidate] = []
        mentions: list[AddressMention] = []
        seen: set[str] = set()

        def add(provision_id: str, reason: str) -> None:
            if provision_id in seen or provision_id not in self.ids:
                return
            seen.add(provision_id)
            candidates.append(
                Candidate(
                    provision_id=provision_id,
                    reason=reason,
                    rank=REASONS.index(reason),
                )
            )

        def emit(doc: str, article, clause, item) -> bool:
            """Thêm ứng viên theo mức cụ thể giảm dần; trả về True nếu trúng đâu đó."""
            hit = False
            if article is None:
                # Chỉ nêu VĂN BẢN (không Điều): KHÔNG sinh ứng viên nào. Nhồi cả
                # danh sách Điều (đo được: 7–39 ứng viên) đẩy kết quả đúng của
                # retriever nội dung ra khỏi top-k (kết quả âm trên
                # `devset-v1-llm-addr`, 7 câu chỉ nêu số hiệu). Ngữ cảnh "văn bản
                # này có liên quan" vẫn được ghi ở `mentions` để tầng trên boost
                # theo `doc_id` mà không chiếm chỗ trong xếp hạng.
                return False
            base0 = f"{doc}:Điều{article}"
            # Base trần và mọi base mang hậu tố `#pN` của văn bản này (P3-07:
            # ID thật là `{doc}#p1:Điều…`, còn địa chỉ trong câu hỏi không nêu
            # `#p1`). Địa chỉ phân giải về đúng một ID nên không trùng giữa
            # các phần; thứ tự cụ thể giảm dần giữ nguyên qua `add`.
            bases = (base0,) + tuple(
                f"{doc}{s}:Điều{article}" for s in self._suffixes.get(doc, ())
            )
            for base in bases:
                if item is not None:
                    pid = (
                        f"{base}.Khoản{clause}.Điểm{item}"
                        if clause
                        else f"{base}.Điểm{item}"
                    )
                    if pid in self.ids:
                        add(pid, "diem")
                        hit = True
                if clause is not None:
                    pid = f"{base}.Khoản{clause}"
                    if pid in self.ids:
                        add(pid, "khoan")
                        hit = True
                if base in self.ids:
                    add(base, "dieu")
                    hit = True
            return hit

        resolved_any = False
        for ref in refs:
            doc = ref.target_doc
            if doc == SENTINEL_DOC or not doc:
                # Địa chỉ tương đối ("khoản 2" không kèm văn bản): thử văn bản dò lỏng.
                doc = doc_id
            if doc is None:
                mentions.append(
                    AddressMention(
                        span=ref.span,
                        doc_id=None,
                        article=ref.article,
                        clause=ref.clause,
                        item=ref.item,
                        resolution="khong_phan_giai",
                    )
                )
                continue
            mapped = self.indexed_doc_id(doc) or doc
            if mapped not in self.articles_by_doc:
                mentions.append(
                    AddressMention(
                        span=ref.span,
                        doc_id=mapped,
                        article=ref.article,
                        clause=ref.clause,
                        item=ref.item,
                        resolution="ngoai_corpus",
                    )
                )
                continue
            if emit(mapped, ref.article, ref.clause, ref.item):
                resolved_any = True
            mentions.append(
                AddressMention(
                    span=ref.span,
                    doc_id=mapped,
                    article=ref.article,
                    clause=ref.clause,
                    item=ref.item,
                    resolution=ref.resolution,
                )
            )

        if not refs and doc_id is not None:
            # Chỉ nêu văn bản ("Nghị định 168 quy định gì về mũ bảo hiểm?")
            resolved_any = emit(doc_id, None, None, None) or resolved_any
            mentions.append(
                AddressMention(
                    span=question,
                    doc_id=doc_id,
                    article=None,
                    clause=None,
                    item=None,
                    resolution="van_ban",
                )
            )

        if not refs and doc_id is None:
            resolution = "khong_co_dia_chi"
        elif resolved_any:
            resolution = "phan_giai_duoc"
        elif any(m.resolution == "ngoai_corpus" for m in mentions):
            resolution = "ngoai_corpus"
        elif any(m.resolution == "van_ban" for m in mentions):
            # Chỉ nêu văn bản: văn bản có trong corpus nhưng không có địa chỉ cấu
            # trúc để trả ứng viên (null trung thực, không bịa).
            resolution = "van_ban"
        elif any(m.article or m.clause or m.item for m in mentions):
            # Văn bản có trong corpus nhưng provision được hỏi KHÔNG có trong
            # corpus (ví dụ bị bộ lọc theo Điều loại: 13/2025 Điều 24).
            resolution = "provision_khong_co"
        elif mentions:
            resolution = "khong_phan_giai"
        else:
            resolution = "khong_co_dia_chi"

        return LookupResult(
            resolution=resolution,
            candidates=tuple(candidates),
            mentions=tuple(mentions),
        )
