"""Dựng artifact corpus từ registry: `documents`/`provisions`/`relations` + nhật ký.

Đường ống (spec P1): file nguồn → parser (làm sạch ở biên, ADR-0017) → bộ lọc theo
Điều (văn bản sửa đổi nhiều văn bản) → `provisions.jsonl` (mã Bản corpus = ngày
build + commit, ADR-0009) → chunker.

Artifact commit nằm ở `docs/corpus/artifacts/`:
`documents.jsonl`, `provisions.jsonl`, `relations.jsonl`, `cleaning_log.jsonl`,
`sources.sha256`. Bản markdown xem và bản sao để soi nằm ở `artifacts/corpus/`
(đã bị `.gitignore`, ADR-0017: markdown không phải bản chuẩn).

JSONL là sản phẩm tất định: cùng file nguồn + cùng mã Bản corpus thì byte-identical.
"""

import hashlib
import json
import subprocess
from datetime import date
from pathlib import Path

from traffic_law_chatbot.corpus import registry
from traffic_law_chatbot.corpus.filters import apply_filter
from traffic_law_chatbot.corpus.registry import Document, Relation
from traffic_law_chatbot.corpus.vbpl_html_parser import parse_vbpl_html

__all__ = [
    "ARTIFACTS",
    "COMMITTED",
    "article_scope_numbers",
    "build_corpus",
    "build_document",
    "build_rows",
    "corpus_code",
    "current_commit",
    "nd168_document",
    "read_jsonl",
    "render_markdown",
    "source_hashes",
]

_REPO_ROOT = Path(__file__).resolve().parents[3]
ARTIFACTS = _REPO_ROOT / "artifacts" / "corpus"
COMMITTED = _REPO_ROOT / "docs" / "corpus" / "artifacts"

# Thứ tự khoá cố định → JSONL tất định, diff đọc được.
_FIELDS = (
    "id",
    "doc_id",
    "kind",
    "address",
    "parent",
    "order",
    "text",
    "title",
    "chapter",
    "chapter_title",
    "section",
    "section_title",
    "annex_note",
    "index",
    "status",
    "status_via",
    "status_inherited_from",
    "corpus",
)
_DOC_FIELDS = (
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
    "index",
    "loaded",
    "source",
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
_REL_FIELDS = (
    "level",
    "kind",
    "source_doc",
    "target_doc",
    "source_id",
    "target_id",
    "span",
    "start",
    "end",
    "resolution",
    "detail",
    "origin",
    "note",
    "corpus",
)
# Nhật ký làm sạch (ADR-0017) giữ trường của parser, thêm `address` cho dòng bị
# bộ lọc theo Điều bỏ, và mã Bản corpus.
_LOG_FIELDS = (
    "doc_id",
    "pattern",
    "text",
    "title",
    "address",
    "block_index",
    "position",
    "action",
    "corpus",
)


def corpus_code(built_at: date, commit: str) -> str:
    """Mã Bản corpus: ngày build + commit (ADR-0009)."""
    return f"{built_at.isoformat()}@{commit[:12]}"


def current_commit() -> str:
    """Commit hiện tại (12 ký tự đầu); "unknown" khi không có git."""
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--short=12", "HEAD"],
            cwd=_REPO_ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return "unknown"
    return out.stdout.strip()


def nd168_document() -> Document:
    """Văn bản 168 trong registry (dùng cho test tracer của ticket 10)."""
    return document_by_id("168/2024/NĐ-CP")


def document_by_id(doc_id: str) -> Document:
    for document in registry.load_documents():
        if document.doc_id == doc_id:
            return document
    raise LookupError(f"registry không có {doc_id!r}")


def _parse(document: Document, log: list[dict] | None) -> list[dict]:
    """Parse văn bản nguồn theo `parser` khai trong registry."""
    if document.parser != "vbpl_html":
        raise NotImplementedError(
            f"ticket 11 chỉ dựng HTML vbpl, registry khai báo {document.parser!r}"
        )
    html = document.source.read_text(encoding="utf-8")
    return parse_vbpl_html(html, document.doc_id, log)


def article_scope_numbers(document: Document) -> tuple[str, ...]:
    """Số hiệu các văn bản thuộc **chính các đơn vị** của `document`.

    Mốc cho bộ lọc `targets_in_corpus`: chỉ giữ Điều của văn bản sửa đổi khi đích
    nằm trong phạm vi index của chính nó. Ví dụ 13/2025/TT-BCA thuộc đơn vị 13, 16,
    17 (65/2024, 73/2024, 72/2024) nên Điều 12 sửa 79/2024 bị bỏ — 79/2024 thuộc
    đơn vị 15 và nội dung của nó đã nằm trong 41/VBHN-BCA được index (ADR-0002).
    """
    units = set(document.units)
    return tuple(
        other.number
        for other in registry.load_documents()
        if other.number and units & set(other.units)
    )


def _annotate(
    document: Document, nodes: list[dict], built_at: date, commit: str
) -> list[dict]:
    """Gắn metadata Chương/Mục đang mở, cờ index của văn bản và mã Bản corpus."""
    code = corpus_code(built_at, commit)
    rows: list[dict] = []
    chapter = chapter_title = section = section_title = None
    for order, node in enumerate(nodes):
        # Địa chỉ sạch của Chương/Mục ("Chương III", "Mục 1") làm metadata, không
        # dùng `text` vì dòng nguồn có thể dán liền tiêu đề (336/2025, 158/2024).
        if node["kind"] == "chapter":
            chapter, chapter_title = node.get("address"), node.get("title")
            section = section_title = None
        elif node["kind"] == "section":
            section, section_title = node.get("address"), node.get("title")
        rows.append(
            {
                "id": node.get("id"),
                "doc_id": document.doc_id,
                "kind": node["kind"],
                "address": node.get("address"),
                "parent": node.get("parent"),
                "order": order,
                "text": node["text"],
                "title": node.get("title"),
                "chapter": chapter,
                "chapter_title": chapter_title,
                "section": section,
                "section_title": section_title,
                "annex_note": node.get("note"),
                "index": document.index,
                "corpus": code,
            }
        )
    return rows


def build_rows(
    document: Document,
    *,
    built_at: date,
    commit: str,
    log: list[dict] | None = None,
    stats: dict | None = None,
) -> list[dict]:
    """Dòng `provisions.jsonl` của một văn bản: parse → lọc theo Điều → gắn metadata.

    `log` nhận nhật ký làm sạch của parser và các node bị bộ lọc bỏ; `stats` nhận
    số Điều/node trước và sau khi lọc (để ghi vào `documents.jsonl`).
    """
    parser_log: list[dict] = []
    nodes = _parse(document, parser_log)
    kept, filter_log = apply_filter(
        nodes, document.filter, article_scope_numbers(document)
    )
    if log is not None:
        log.extend(parser_log)
        log.extend({**entry, "doc_id": document.doc_id} for entry in filter_log)
    if stats is not None:
        stats.update(
            {
                "articles_total": sum(1 for n in nodes if n["kind"] == "article"),
                "articles_kept": sum(1 for n in kept if n["kind"] == "article"),
                "nodes_total": len(nodes),
                "nodes_kept": len(kept),
            }
        )
    return _annotate(document, kept, built_at, commit)


def _dumps(rows: list[dict], fields: tuple[str, ...]) -> str:
    return "".join(
        json.dumps({key: row.get(key) for key in fields}, ensure_ascii=False) + "\n"
        for row in rows
    )


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


_INDENT = "  "


def render_markdown(rows: list[dict], label: str) -> str:
    """Bản xem: mỗi provision một mục có ID, thụt theo độ sâu trong cây."""
    lines = [f"# {label}", "", f"`corpus: {rows[0]['corpus'] if rows else '—'}`", ""]
    depth = {
        "preamble": 0,
        "chapter": 0,
        "section": 0,
        "article": 1,
        "clause": 2,
        "item": 3,
    }
    for row in rows:
        indent = _INDENT * min(depth.get(row["kind"], 3), 3)
        head = row["address"] or row["kind"]
        if row["kind"] == "footnote":
            # Footnote VBHN chỉ là metadata (ADR-0016): ghi rõ để người đọc không
            # tưởng đây là một provision của văn bản.
            head = f"chú thích → {head}" if row["address"] else "chú thích"
        ident = f" `{row['id']}`" if row["id"] else ""
        if row["kind"] in ("chapter", "section"):
            level = "##" if row["kind"] == "chapter" else "###"
            suffix = row[f"{row['kind']}_title"] or ""
            tail = f" — {suffix}" if suffix else ""
            lines += ["", f"{level} {row['text']}{tail}", ""]
            continue
        lines.append(f"{indent}- **{head}**{ident} — {row['text']}")
    lines.append("")
    return "\n".join(lines)


def build_document(
    document: Document,
    *,
    out_dir: Path | None = None,
    built_at: date | None = None,
    commit: str | None = None,
) -> dict[str, Path]:
    """Ghi `provisions.jsonl`, bản markdown và nhật ký làm sạch của một văn bản."""
    target = out_dir or ARTIFACTS
    target.mkdir(parents=True, exist_ok=True)
    log: list[dict] = []
    rows = build_rows(
        document,
        built_at=built_at or date.today(),
        commit=commit or current_commit(),
        log=log,
    )
    stem = document.doc_id.replace("/", "-")
    files = {
        "provisions": target / "provisions.jsonl",
        "markdown": target / f"{stem}.md",
        "log": target / "cleaning_log.jsonl",
    }
    files["provisions"].write_text(_dumps(rows, _FIELDS), encoding="utf-8")
    files["markdown"].write_text(
        render_markdown(rows, document.label), encoding="utf-8"
    )
    code = rows[0]["corpus"] if rows else corpus_code(
        built_at or date.today(), commit or current_commit()
    )
    files["log"].write_text(
        _dumps([{**entry, "corpus": code} for entry in log], _LOG_FIELDS),
        encoding="utf-8",
    )
    return files


def source_hashes(directory: Path | None = None) -> list[tuple[str, str]]:
    """SHA256 của **mọi** file nguồn, sắp theo đường dẫn (định dạng `sha256sum`)."""
    root = _REPO_ROOT
    source_dir = directory or registry.sources_dir()
    rows = []
    for path in sorted(p for p in source_dir.rglob("*") if p.is_file()):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        rows.append((digest, str(path.relative_to(root))))
    return rows


def _document_row(
    document: Document,
    *,
    stats: dict | None,
    part_of: str | None,
    part_of_loaded: bool,
    consolidates: list[str],
    code: str,
) -> dict:
    return {
        "doc_id": document.doc_id,
        "number": document.number,
        "type": document.type,
        "kind": document.kind,
        "label": document.label,
        "title": document.title,
        "issued": document.issued.isoformat() if document.issued else None,
        "effective": document.effective.isoformat() if document.effective else None,
        "status": document.status,
        "status_note": document.status_note,
        "index": document.index,
        "loaded": document.loaded,
        "source": (
            str(document.source.relative_to(_REPO_ROOT)) if document.source else None
        ),
        "parser": document.parser,
        "units": list(document.units),
        "part_of": part_of,
        "part_of_loaded": part_of_loaded,
        "consolidates": consolidates,
        "filter": _filter_row(document),
        "articles_total": (stats or {}).get("articles_total"),
        "articles_kept": (stats or {}).get("articles_kept"),
        "nodes_total": (stats or {}).get("nodes_total"),
        "nodes_kept": (stats or {}).get("nodes_kept"),
        "corpus": code,
    }


def _filter_row(document: Document) -> dict | None:
    rule = document.filter
    if not rule.active:
        return None
    row: dict = {}
    if rule.chapters:
        row["chapters"] = list(rule.chapters)
    if rule.targets_in_corpus:
        row["targets_in_corpus"] = True
    return row


def build_corpus(
    *,
    out_dir: Path | None = None,
    local_dir: Path | None = None,
    built_at: date | None = None,
    commit: str | None = None,
) -> dict[str, object]:
    """Dựng toàn bộ artifact của các văn bản đã nạp trong registry.

    Trả đường dẫn các file đã ghi kèm vài con số tổng để in ra khi chạy tay.
    """
    built_at = built_at or date.today()
    commit = commit or current_commit()
    code = corpus_code(built_at, commit)
    target = out_dir or COMMITTED
    local = local_dir or ARTIFACTS
    target.mkdir(parents=True, exist_ok=True)
    local.mkdir(parents=True, exist_ok=True)

    documents = registry.load_documents()
    relations = registry.load_relations()
    consolidates: dict[str, list[str]] = {}
    part_of: dict[str, str] = {}
    for relation in relations:
        if relation.kind != "consolidate":
            continue
        consolidates.setdefault(relation.source, []).append(relation.target)
        part_of[relation.target] = relation.source
    loaded_ids = {document.doc_id for document in documents if document.loaded}

    provisions: list[dict] = []
    log: list[dict] = []
    doc_rows: list[dict] = []
    for document in documents:
        stats = None
        if document.loaded:
            stats = {}
            rows = build_rows(
                document, built_at=built_at, commit=commit, log=log, stats=stats
            )
            provisions.extend(rows)
            (local / f"{document.doc_id.replace('/', '-')}.md").write_text(
                render_markdown(rows, document.label), encoding="utf-8"
            )
        vbhn = part_of.get(document.doc_id)
        doc_rows.append(
            _document_row(
                document,
                stats=stats,
                part_of=vbhn,
                part_of_loaded=bool(vbhn and vbhn in loaded_ids),
                consolidates=consolidates.get(document.doc_id, []),
                code=code,
            )
        )

    files: dict[str, object] = {
        "documents": target / "documents.jsonl",
        "provisions": target / "provisions.jsonl",
        "relations": target / "relations.jsonl",
        "log": target / "cleaning_log.jsonl",
        "sources": target / "sources.sha256",
    }
    (files["documents"]).write_text(_dumps(doc_rows, _DOC_FIELDS), encoding="utf-8")
    (files["provisions"]).write_text(_dumps(provisions, _FIELDS), encoding="utf-8")
    (files["relations"]).write_text(
        _dumps(_relation_rows(relations, code), _REL_FIELDS), encoding="utf-8"
    )
    (files["log"]).write_text(
        _dumps([{**entry, "corpus": code} for entry in log], _LOG_FIELDS),
        encoding="utf-8",
    )
    (files["sources"]).write_text(_hash_lines(source_hashes()), encoding="utf-8")

    files.update(
        {
            "documents_count": len(doc_rows),
            "provisions_count": len(provisions),
            "relations_count": len(relations),
            "log_count": len(log),
            "corpus_code": code,
        }
    )
    return files


def _relation_rows(relations: tuple[Relation, ...], code: str) -> list[dict]:
    return [
        {
            "kind": relation.kind,
            "source_doc": relation.source,
            "target_doc": relation.target,
            "note": relation.note,
            "corpus": code,
        }
        for relation in relations
    ]


def _hash_lines(rows: list[tuple[str, str]]) -> str:
    return "".join(f"{digest}  {path}\n" for digest, path in rows)


def main() -> None:  # pragma: no cover - dựng artifact bằng tay
    files = build_corpus()
    print(
        f"{files['corpus_code']}: {files['provisions_count']} provision, "
        f"{files['documents_count']} văn bản, {files['relations_count']} quan hệ, "
        f"{files['log_count']} dòng nhật ký"
    )
    for name in ("documents", "provisions", "relations", "log", "sources"):
        print(f"  {name}: {files[name]}")


if __name__ == "__main__":  # pragma: no cover
    main()
