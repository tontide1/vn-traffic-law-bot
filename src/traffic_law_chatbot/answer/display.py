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

from typing import Any

from traffic_law_chatbot.corpus import build

__all__ = ["doc_labels", "doc_metadata", "natural_address", "split_provision"]

_KINDS = ("Điều", "Khoản", "Điểm")
# Thứ tự tự nhiên đi từ cấp nhỏ tới cấp lớn; viết hoa chữ đầu cả chuỗi.
_LABELS = {"Điều": "Điều", "Khoản": "khoản", "Điểm": "điểm"}

_DOC_METADATA: dict[str, dict[str, Any]] | None = None


def doc_metadata() -> dict[str, dict[str, Any]]:
    """`doc_id` → metadata văn bản, đọc lười từ `documents.jsonl` của artifact."""
    global _DOC_METADATA
    if _DOC_METADATA is None:
        rows = build.read_jsonl(build.COMMITTED / "documents.jsonl")
        _DOC_METADATA = {
            row["doc_id"]: {
                "number": row.get("number"),
                "kind": row.get("kind"),
                "label": row.get("label") or row["doc_id"],
                "effective": row.get("effective"),
            }
            for row in rows
        }
    return _DOC_METADATA


def doc_labels() -> dict[str, str]:
    """`doc_id` → nhãn văn bản, đọc lười từ `documents.jsonl` của artifact."""
    return {doc_id: info["label"] for doc_id, info in doc_metadata().items()}


def _parse_provision(
    provision_id: str,
) -> tuple[str, dict[str, str | None], list[str]]:
    """Tách provision_id thành (doc_id, named_parts, natural_parts)."""
    doc, _, tail = provision_id.partition(":")
    doc_id = doc.split("#", 1)[0]  # `#pN` là chi tiết ID máy của VBHN
    named: dict[str, str | None] = {"dieu": None, "khoan": None, "diem": None}
    natural_parts: list[str] = []
    for piece in tail.split(".") if tail else ():
        for kind, key in (("Điều", "dieu"), ("Khoản", "khoan"), ("Điểm", "diem")):
            if piece.startswith(kind):
                val = piece[len(kind) :]
                named[key] = f"{kind} {val}"
                natural_parts.append(f"{_LABELS[kind]} {val}")
                break
        else:
            natural_parts.append(piece)
    return doc_id, named, natural_parts


def split_provision(provision_id: str) -> dict[str, str | None]:
    """Tách địa chỉ provision thành các trường Điều, Khoản, Điểm."""
    _, named, _ = _parse_provision(provision_id)
    return named


def natural_address(provision_id: str) -> str:
    """Địa chỉ hiển thị thứ tự tự nhiên của một provision."""
    doc_id, _, natural_parts = _parse_provision(provision_id)
    label = doc_labels().get(doc_id, doc_id)
    text = " ".join([*reversed(natural_parts), label])
    return text[:1].upper() + text[1:]
