"""Địa chỉ pháp lý hiển thị theo **thứ tự tự nhiên** (ticket P4-05).

`retrieval/retriever.py:85` (`display_address`) là ID máy — nằm trong Evidence/trace và
test P3 nên **không đổi**. Hàm ở đây chỉ để hiển thị cho người đọc (prompt generator,
API trả UI): `168/2024/NĐ-CP:Điều6.Khoản5.Điểmb` →
`Điểm b khoản 5 Điều 6 Nghị định 168/2024/NĐ-CP`.

Tên văn bản lấy từ trường `label` của `documents.jsonl` (không ghép từ `kind`/`number`):
với VBHN, `label` đã là văn bản gốc kèm ghi chú VBHN (ADR-0002) —
`58/VBHN-BXD@2026-07-02` → `Nghị định 158/2024/NĐ-CP (VBHN 58/VBHN-BXD, 02/07/2026)`.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

from traffic_law_chatbot.corpus import build

__all__ = ["natural_address"]

_KINDS = ("Điều", "Khoản", "Điểm")
# Thứ tự tự nhiên đi từ cấp nhỏ tới cấp lớn; viết hoa chữ đầu cả chuỗi.
_LABELS = {"Điều": "Điều", "Khoản": "khoản", "Điểm": "điểm"}

_DOC_LABELS: dict[str, str] | None = None


def doc_labels(directory: Path | None = None) -> dict[str, str]:
    """`doc_id` → nhãn văn bản, đọc lười từ `documents.jsonl` của artifact."""
    global _DOC_LABELS
    if directory is not None:
        rows = build.read_jsonl(Path(directory) / "documents.jsonl")
        return {row["doc_id"]: row.get("label") or row["doc_id"] for row in rows}
    if _DOC_LABELS is None:
        _DOC_LABELS = doc_labels(build.COMMITTED)
    return _DOC_LABELS


def natural_address(provision_id: str, docs: Mapping[str, str] | None = None) -> str:
    """Địa chỉ hiển thị thứ tự tự nhiên; `docs` để test cắm bản đồ nhãn của fixture."""
    doc, _, tail = provision_id.partition(":")
    doc_id = doc.split("#", 1)[0]  # `#pN` là chi tiết ID máy của VBHN
    parts: list[str] = []
    for piece in tail.split(".") if tail else ():
        for kind in _KINDS:
            if piece.startswith(kind):
                parts.append(f"{_LABELS[kind]} {piece[len(kind) :]}")
                break
        else:
            parts.append(piece)
    label = (doc_labels() if docs is None else docs).get(doc_id, doc_id)
    text = " ".join([*reversed(parts), label])
    return text[:1].upper() + text[1:]
