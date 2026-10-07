"""Đọc registry đơn vị index (`docs/corpus/units.toml`, dữ liệu người duy trì).

Registry là nguồn sự thật cho: văn bản nguồn → `doc_id` → nhãn → loại → ngày →
hiệu lực → cờ index (ADR-0002, ADR-0012). Ticket 10 chỉ dùng đơn vị 168; ticket
11 mở rộng ra 16 văn bản HTML kèm bộ lọc theo Điều.
"""

import tomllib
from dataclasses import dataclass
from datetime import date
from functools import lru_cache
from pathlib import Path

__all__ = ["Document", "Unit", "load_registry", "registry_path", "sources_dir"]

_REPO_ROOT = Path(__file__).resolve().parents[3]
_CORPUS_DIR = _REPO_ROOT / "docs" / "corpus"
_REGISTRY = _CORPUS_DIR / "units.toml"


@dataclass(frozen=True)
class Document:
    """Một văn bản nguồn trong registry."""

    doc_id: str
    label: str
    source: Path
    parser: str
    kind: str
    issued: date
    effective: date | None
    status: str
    index: bool


@dataclass(frozen=True)
class Unit:
    """Một đơn vị index (một mục trong "Đơn vị index v1")."""

    id: str
    documents: tuple[Document, ...]


def registry_path() -> Path:
    return _REGISTRY


def sources_dir() -> Path:
    return _CORPUS_DIR / "sources"


def load_registry(path: Path | None = None) -> tuple[Unit, ...]:
    """Danh sách đơn vị trong registry (rỗng nếu file chưa có)."""
    file = path or _REGISTRY
    data = tomllib.loads(file.read_text(encoding="utf-8"))
    units = []
    for raw_unit in data.get("unit", []):
        documents = []
        for raw in raw_unit.get("document", []):
            source = _CORPUS_DIR / raw["source"]
            documents.append(
                Document(
                    doc_id=raw["doc_id"],
                    label=raw["label"],
                    source=source,
                    parser=raw["parser"],
                    kind=raw["kind"],
                    issued=raw["issued"],
                    effective=raw.get("effective"),
                    status=raw.get("status", ""),
                    index=bool(raw.get("index", True)),
                )
            )
        units.append(Unit(id=raw_unit["id"], documents=tuple(documents)))
    return tuple(units)


@lru_cache(maxsize=1)
def _cached_registry() -> tuple[Unit, ...]:
    return load_registry()


def load_registry_cached() -> tuple[Unit, ...]:
    """Như `load_registry` nhưng cache (dùng trong đường dựng corpus)."""
    return _cached_registry()
