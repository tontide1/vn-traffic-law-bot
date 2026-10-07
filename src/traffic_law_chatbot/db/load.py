"""Nạp Bản corpus JSONL vào PostgreSQL (ticket 20).

Quy tắc thay Bản corpus (ghi rõ theo yêu cầu ticket): mỗi lần nạp là thay TOÀN
BỘ trong MỘT transaction — xoá hết hàng cũ ba bảng rồi chèn hàng mới. Hệ quả:
- Nạp lại cùng bản: số hàng không đổi (idempotent).
- Nạp bản mới: bản cũ biến mất hoàn toàn, không hàng mồ côi.
- Không bao giờ giữ hai bản cùng lúc (truy vấn không cần lọc theo bản).
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from psycopg.types.json import Jsonb

_DOCUMENT_COLUMNS = (
    "doc_id",
    "number",
    "type",
    "kind",
    "label",
    "title",
    "issued",
    "effective",
    "status",
    "status_note",
    "is_index",
    "loaded",
    "source",
    "sources",
    "parser",
    "units",
    "part_of",
    "part_of_loaded",
    "consolidates",
    "filter",
    "articles_total",
    "articles_kept",
    "nodes_total",
    "nodes_kept",
    "corpus",
)
_PROVISION_COLUMNS = (
    "doc_id",
    "doc_order",
    "id",
    "kind",
    "address",
    "parent",
    "text",
    "title",
    "chapter",
    "chapter_title",
    "section",
    "section_title",
    "annex_note",
    "is_index",
    "status",
    "status_via",
    "status_inherited_from",
    "corpus",
)
_RELATION_COLUMNS = (
    "level",
    "kind",
    "source_doc",
    "target_doc",
    "source_id",
    "target_id",
    "span",
    "span_start",
    "span_end",
    "resolution",
    "detail",
    "origin",
    "note",
    "corpus",
)

_CHUNK = 2000


def _read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def _as_date(value: str | None) -> date | None:
    return date.fromisoformat(value) if value else None


def _document_row(row: dict) -> tuple:
    return (
        row["doc_id"],
        row["number"],
        row["type"],
        row["kind"],
        row["label"],
        row["title"],
        _as_date(row.get("issued")),
        _as_date(row.get("effective")),
        row["status"],
        row["status_note"],
        row["index"],
        row["loaded"],
        row["source"],
        row.get("sources") or [],
        row["parser"],
        row.get("units") or [],
        row["part_of"],
        row["part_of_loaded"],
        row.get("consolidates") or [],
        Jsonb(row["filter"]) if row.get("filter") is not None else None,
        row["articles_total"],
        row["articles_kept"],
        row["nodes_total"],
        row["nodes_kept"],
        row["corpus"],
    )


def _provision_row(row: dict) -> tuple:
    return (
        row["doc_id"],
        row["order"],
        row["id"],
        row["kind"],
        row["address"],
        row["parent"],
        row["text"],
        row["title"],
        row["chapter"],
        row["chapter_title"],
        row["section"],
        row["section_title"],
        row["annex_note"],
        row["index"],
        row["status"],
        row.get("status_via") or [],
        row["status_inherited_from"],
        row["corpus"],
    )


def _relation_row(row: dict) -> tuple:
    return (
        row["level"],
        row["kind"],
        row["source_doc"],
        row["target_doc"],
        row["source_id"],
        row["target_id"],
        row["span"],
        row["start"],
        row["end"],
        row["resolution"],
        row["detail"],
        row["origin"],
        row["note"],
        row["corpus"],
    )


def _insert_many(cur, table: str, columns: tuple[str, ...], rows: list[tuple]) -> None:
    placeholders = ", ".join(["%s"] * len(columns))
    statement = f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({placeholders})"
    for start in range(0, len(rows), _CHUNK):
        cur.executemany(statement, rows[start : start + _CHUNK])


def current_corpora(conn) -> set[str]:
    """Các mã Bản corpus đang nằm trong DB (thường 0 hoặc 1 mã)."""
    with conn.cursor() as cur:
        cur.execute("SELECT corpus FROM documents UNION SELECT corpus FROM provisions")
        return {row[0] for row in cur.fetchall()}


def load_artifacts(
    conn,
    *,
    documents_path: Path,
    provisions_path: Path,
    relations_path: Path,
) -> dict:
    """Nạp ba file JSONL của MỘT Bản corpus (thay toàn bộ, atomic).

    Mọi hàng phải cùng một mã `corpus`, khác thì raise trước khi đụng DB.
    Trả về số hàng đã nạp để test đối chiếu với số dòng file.
    """
    documents = _read_jsonl(documents_path)
    provisions = _read_jsonl(provisions_path)
    relations = _read_jsonl(relations_path)
    codes = (
        {row["corpus"] for row in documents}
        | {row["corpus"] for row in provisions}
        | {row["corpus"] for row in relations}
    )
    if len(codes) != 1:
        raise ValueError(f"artifact trộn nhiều Bản corpus: {sorted(codes)}")
    (code,) = codes
    with conn.cursor() as cur:
        cur.execute("DELETE FROM relations")
        cur.execute("DELETE FROM provisions")
        cur.execute("DELETE FROM documents")
        _insert_many(
            cur, "documents", _DOCUMENT_COLUMNS, [_document_row(r) for r in documents]
        )
        _insert_many(
            cur,
            "provisions",
            _PROVISION_COLUMNS,
            [_provision_row(r) for r in provisions],
        )
        _insert_many(
            cur, "relations", _RELATION_COLUMNS, [_relation_row(r) for r in relations]
        )
    conn.commit()
    return {
        "corpus": code,
        "documents": len(documents),
        "provisions": len(provisions),
        "relations": len(relations),
    }
