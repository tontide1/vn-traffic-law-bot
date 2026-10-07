"""Đọc registry đơn vị index (`docs/corpus/units.toml`, dữ liệu người duy trì).

Registry là nguồn sự thật cho: văn bản nguồn → `doc_id` → nhãn → loại → ngày ban
hành → hiệu lực → trạng thái → cờ index → bộ lọc theo Điều (ADR-0002, ADR-0012,
ticket 11), quan hệ cấp văn bản (`relations.jsonl`) và danh sách 19 đơn vị index.

Ba hàm đọc dùng chung một lần parse file: `load_registry()` (đơn vị),
`load_documents()` (mọi văn bản khai báo, kể cả chưa nạp file) và
`load_relations()`.
"""

import tomllib
from dataclasses import dataclass, field
from datetime import date
from functools import lru_cache
from pathlib import Path

from traffic_law_chatbot.corpus.filters import ArticleFilter

__all__ = [
    "STATUSES",
    "TYPE_LABELS",
    "Document",
    "Relation",
    "Unit",
    "load_documents",
    "load_registry",
    "load_registry_cached",
    "load_relations",
    "registry_path",
    "sources_dir",
]

_REPO_ROOT = Path(__file__).resolve().parents[3]
_CORPUS_DIR = _REPO_ROOT / "docs" / "corpus"
_REGISTRY = _CORPUS_DIR / "units.toml"

# Trạng thái máy đọc được; câu chữ của vbpl chỉ nằm trong `status_note`.
STATUSES = ("in-force", "in-force-amended", "repealed", "superseded")
TYPE_LABELS = {
    "luat": "Luật",
    "nghi-dinh": "Nghị định",
    "thong-tu": "Thông tư",
    "vbhn": "Văn bản hợp nhất",
}
RELATION_KINDS = ("consolidate", "amend", "repeal", "guide")


@dataclass(frozen=True)
class Document:
    """Một văn bản khai trong registry.

    `loaded = False` nghĩa là **chưa dựng provision**: hoặc chưa có file nguồn, hoặc
    có file nhưng chưa parse được trên máy hiện tại (nhóm PDF chờ máy Arch, ticket
    17) — cờ này khai tường minh bằng `loaded` trong TOML, không khai thì suy ra từ
    `source`/`parser`. `sources` là danh sách file theo thứ tự part (PDF Công báo
    nhiều part: `doc_id` của từng part thêm hậu tố `#pN`); `source` là file chính
    khi văn bản chỉ có một nguồn (hoặc nguồn dùng để parse). `filter` là bộ lọc theo
    Điều của văn bản sửa đổi nhiều văn bản.
    """

    doc_id: str
    label: str
    number: str = ""
    type: str = ""
    title: str = ""
    issued: date | None = None
    effective: date | None = None
    status: str = ""
    status_note: str = ""
    source: Path | None = None
    sources: tuple[Path, ...] = ()
    parser: str | None = None
    index: bool = True
    filter: ArticleFilter = field(default_factory=ArticleFilter)
    units: tuple[str, ...] = ()
    # `loaded` là cờ khai tường minh: văn bản PDF đã có file nguồn nhưng chưa parse
    # được trên máy Ubuntu vẫn là `loaded = false` (ticket 17 bật sau khi chạy Arch);
    # không khai thì suy ra từ `source`/`parser` (corpus HTML hiện tại).
    loaded: bool = False

    @property
    def kind(self) -> str:
        """Loại văn bản người đọc được ("Nghị định", "Thông tư", …)."""
        return TYPE_LABELS.get(self.type, self.type)


@dataclass(frozen=True)
class Unit:
    """Một đơn vị index (một mục trong "Đơn vị index v1" của `candidates.md`)."""

    id: str
    documents: tuple[Document, ...]

    @property
    def loaded_documents(self) -> tuple[Document, ...]:
        return tuple(document for document in self.documents if document.loaded)


@dataclass(frozen=True)
class Relation:
    """Quan hệ cấp văn bản: `source` làm gì với `target` (xem `RELATION_KINDS`)."""

    kind: str
    source: str
    target: str
    note: str = ""


def registry_path() -> Path:
    return _REGISTRY


def sources_dir() -> Path:
    return _CORPUS_DIR / "sources"


def _as_date(value) -> date | None:
    if value is None or isinstance(value, date):
        return value
    return date.fromisoformat(str(value))


def _document(raw: dict, units: tuple[str, ...]) -> Document:
    raw_filter = raw.get("filter") or {}
    source = raw.get("source")
    sources = tuple(_CORPUS_DIR / path for path in raw.get("sources", ()))
    return Document(
        doc_id=raw["doc_id"],
        label=raw["label"],
        number=raw.get("number", raw["doc_id"]),
        type=raw.get("type", ""),
        title=raw.get("title", ""),
        issued=_as_date(raw.get("issued")),
        effective=_as_date(raw.get("effective")),
        status=raw.get("status", ""),
        status_note=raw.get("status_note", ""),
        source=(_CORPUS_DIR / source) if source else None,
        sources=sources,
        parser=raw.get("parser"),
        index=bool(raw.get("index", True)),
        loaded=bool(
            raw["loaded"]
            if "loaded" in raw
            else (source is not None and raw.get("parser") is not None)
        ),
        filter=ArticleFilter(
            chapters=tuple(raw_filter.get("chapters", ())),
            targets_in_corpus=bool(raw_filter.get("targets_in_corpus", False)),
        ),
        units=units,
    )


@lru_cache(maxsize=4)
def _load(
    path: Path,
) -> tuple[tuple[Document, ...], tuple[Unit, ...], tuple[Relation, ...]]:
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    raw_units = data.get("unit", [])
    units_of: dict[str, list[str]] = {}
    for raw_unit in raw_units:
        for doc_id in raw_unit.get("documents", []):
            units_of.setdefault(doc_id, []).append(raw_unit["id"])

    documents = tuple(
        _document(raw, tuple(units_of.get(raw["doc_id"], ())))
        for raw in data.get("document", [])
    )
    by_id = {doc.doc_id: doc for doc in documents}
    if len(by_id) != len(documents):
        raise ValueError("registry có doc_id trùng")

    units = []
    for raw_unit in raw_units:
        missing = [d for d in raw_unit.get("documents", []) if d not in by_id]
        if missing:
            raise ValueError(f"đơn vị {raw_unit['id']} trỏ văn bản lạ: {missing}")
        units.append(
            Unit(
                id=raw_unit["id"],
                documents=tuple(by_id[d] for d in raw_unit["documents"]),
            )
        )

    relations = []
    for raw in data.get("relation", []):
        unknown = [e for e in (raw["source"], raw["target"]) if e not in by_id]
        if unknown:
            raise ValueError(f"quan hệ trỏ văn bản lạ: {unknown}")
        relations.append(
            Relation(
                kind=raw["kind"],
                source=raw["source"],
                target=raw["target"],
                note=raw.get("note", ""),
            )
        )
    return documents, tuple(units), tuple(relations)


def load_documents(path: Path | None = None) -> tuple[Document, ...]:
    """Mọi văn bản khai trong registry, theo thứ tự khai (kể cả chưa nạp file)."""
    return _load(path or _REGISTRY)[0]


def load_registry(path: Path | None = None) -> tuple[Unit, ...]:
    """Danh sách đơn vị index trong registry."""
    return _load(path or _REGISTRY)[1]


def load_relations(path: Path | None = None) -> tuple[Relation, ...]:
    """Quan hệ cấp văn bản khai trong registry."""
    return _load(path or _REGISTRY)[2]


@lru_cache(maxsize=1)
def _cached_registry() -> tuple[Unit, ...]:
    return load_registry()


def load_registry_cached() -> tuple[Unit, ...]:
    """Như `load_registry` nhưng cache (dùng trong đường dựng corpus)."""
    return _cached_registry()
