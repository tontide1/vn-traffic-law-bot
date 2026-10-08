"""Dựng artifact corpus từ registry: `documents`/`provisions`/`relations` + nhật ký.

Đường ống (spec P1): file nguồn → parser (làm sạch ở biên, ADR-0017) → bộ lọc theo
Điều (văn bản sửa đổi nhiều văn bản) → `provisions.jsonl` (mã Bản corpus = ngày
build + commit, ADR-0009) → chunker.

Artifact commit nằm ở `docs/corpus/artifacts/`:
`documents.jsonl`, `provisions.jsonl`, `relations.jsonl`, `cleaning_log.jsonl`,
`sources.sha256`, và `chunks.jsonl` (chunk sẵn sàng index, dựng ở bước sau cùng bởi
`retrieval.chunk_file`; ADR-0008 addendum). Bản markdown xem và bản sao để soi nằm ở `artifacts/corpus/`
(đã bị `.gitignore`, ADR-0017: markdown không phải bản chuẩn).

JSONL là sản phẩm tất định: cùng file nguồn + cùng mã Bản corpus thì byte-identical.
"""

import hashlib
import json
import subprocess
from datetime import date
from pathlib import Path

from traffic_law_chatbot.corpus import registry
from traffic_law_chatbot.corpus.amendments import (
    extract_amendment_relations,
    infer_provision_status,
    resolve_target_ids,
)
from traffic_law_chatbot.corpus.cross_references import (
    build_index_map,
    extract_cross_references,
)
from traffic_law_chatbot.corpus.filters import apply_filter
from traffic_law_chatbot.corpus.registry import Document, Relation
from traffic_law_chatbot.corpus.vbpl_html_parser import parse_vbpl_html
from traffic_law_chatbot.corpus.vbpl_pdf_parser import parse_vbhn_pdf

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
    if document.parser == "vbpl_html":
        html = document.source.read_text(encoding="utf-8")
        return parse_vbpl_html(html, document.doc_id, log)
    if document.parser == "vbpl_pdf":
        # Nguồn = `sources` theo thứ tự part, hoặc `(source,)` khi một nguồn.
        # Nhiều part thì doc_id của part thêm hậu tố `#pN` (khớp khoá
        # `_PAGE_ERRATA`); một nguồn giữ doc_id trần. `doc_id` gốc (không hậu
        # tố) do `_annotate` gán sau, để join `documents.jsonl` đúng.
        parts = (
            tuple(document.sources)
            if document.sources
            else ((document.source,) if document.source else ())
        )
        if not parts:
            raise ValueError(
                f"{document.doc_id} khai vbpl_pdf nhưng không có file nguồn"
            )
        nodes: list[dict] = []
        for index, part in enumerate(parts, start=1):
            part_id = (
                f"{document.doc_id}#p{index}" if len(parts) > 1 else document.doc_id
            )
            nodes.extend(
                parse_vbhn_pdf(
                    part, part_id, expected_pages=_pdf_page_count(part), log=log
                )
            )
        return nodes
    raise NotImplementedError(f"parser lạ {document.parser!r} ở {document.doc_id!r}")


def _pdf_page_count(path: Path) -> int:
    """Số trang PDF đọc từ `pdfinfo` ngay lúc parse (không hardcode).

    Cổng sinh từ lỗi thật 55-VBHN mất trang: số trang pdfminer đọc được phải
    khớp số trang file thật.
    """
    out = subprocess.run(
        ["pdfinfo", str(path)], capture_output=True, text=True, check=True
    )
    for line in out.stdout.splitlines():
        if line.startswith("Pages:"):
            return int(line.split(":", 1)[1].strip())
    raise ValueError(f"pdfinfo không cho số trang của {path}")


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
    """Gắn metadata Chương/Mục đang mở, cờ index của văn bản và mã Bản corpus.

    Trạng thái hiệu lực mặc định `con_hieu_luc`; `build_corpus` vá lại từ quan
    hệ sửa đổi sau khi đã có đủ provision của mọi văn bản (`build_rows` lẻ cho
    một văn bản không thấy quan hệ nên giữ mặc định).
    """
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
                "status": "con_hieu_luc",
                "status_via": [],
                "status_inherited_from": None,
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
    code = (
        rows[0]["corpus"]
        if rows
        else corpus_code(built_at or date.today(), commit or current_commit())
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
        # Văn bản nhiều part khai `sources`: giữ đủ danh sách tệp theo thứ tự
        # part (rỗng khi một tệp); `source` giữ nguyên nghĩa cũ (một file duy
        # nhất). Ticket 20 nạp PostgreSQL cần trường này (quyết định 1e).
        "sources": (
            [str(p.relative_to(_REPO_ROOT)) for p in document.sources]
            if document.sources
            else []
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
    rows_by_doc: dict[str, list[dict]] = {}
    for document in documents:
        stats = None
        if document.loaded:
            stats = {}
            rows = build_rows(
                document, built_at=built_at, commit=commit, log=log, stats=stats
            )
            provisions.extend(rows)
            rows_by_doc[document.doc_id] = rows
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

    relation_rows = _relation_rows(relations, code)
    provision_rows, amend_rels = _provision_relations(
        documents, relations, rows_by_doc, code
    )
    relation_rows.extend(provision_rows)
    _apply_provision_status(documents, relations, rows_by_doc, amend_rels)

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
        _dumps(relation_rows, _REL_FIELDS), encoding="utf-8"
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
            "relations_count": len(relation_rows),
            "log_count": len(log),
            "corpus_code": code,
        }
    )
    return files


def _provision_relations(
    documents: tuple[Document, ...],
    relations: tuple[Relation, ...],
    rows_by_doc: dict[str, list[dict]],
    code: str,
) -> tuple[list[dict], list]:
    """Quan hệ mức provision cho `relations.jsonl` (+ quan hệ sửa đổi thô).

    Trích CHỈ trên provision ĐÃ GIỮ sau bộ lọc (hàng artifact) để `source_id`
    luôn có trong `provisions.jsonl`; đích ngoài corpus giữ `target_id = null`.
    Đích trỏ vào văn bản đang index qua `index_map` của registry (vd 79/2024 →
    VBHN-41). Sắp xếp tất định theo (`source_id`, loại, offset).

    Luật cho bước nạp index (ticket 18/19, quyết định 5 lượt 1b): quan hệ có
    đích là văn bản `index=false` nhưng đã nạp giữ `target_id` kiểm chứng
    được; bước nạp tự bỏ qua ID không có trong chunk index.
    """
    id_sets = {
        doc_id: {row["id"] for row in rows if row["id"]}
        for doc_id, rows in rows_by_doc.items()
    }
    index_map = build_index_map(documents, relations)
    known = {d.doc_id for d in documents} | {d.number for d in documents if d.number}
    indexed = {d.doc_id for d in documents if d.loaded and d.index}

    amend_targets: dict[str, list[str]] = {}
    for relation in relations:
        if relation.kind == "amend":
            amend_targets.setdefault(relation.source, []).append(relation.target)
    amend_rels = []
    for amending, targets in amend_targets.items():
        src_rows = rows_by_doc.get(amending)
        if not src_rows:
            continue  # văn bản sửa đổi chưa nạp (vd 118/2025/QH15)
        by_doc: dict[str, set[str]] = {}
        for target in targets:
            resolved = index_map.get(target, target)
            by_doc.setdefault(resolved, set(id_sets.get(resolved, ())))
            # Giữ cả tập của số hiệu gốc: VBHN đang index chưa parse (tập rỗng
            # hoặc vắng) thì `_remap` fallback về text hiện có thay vì null oan
            # (quyết định 5, lượt 1b).
            by_doc.setdefault(target, set(id_sets.get(target, ())))
        first = index_map.get(targets[0], targets[0])
        amend_rels.extend(
            extract_amendment_relations(
                src_rows,
                amending_doc=amending,
                target_doc=targets[0],
                target_ids=by_doc.get(first, set()),
                targets_by_doc=by_doc,
                index_map=index_map,
                known_docs=known,
            )
        )

    # Phạm vi đã kiểm của ticket 15: tham chiếu chéo chỉ trích trên văn bản
    # index=true (hiện 16 HTML) và chỉ trỏ vào tập ID của chính nhóm này;
    # VBHN/PDF vào (ticket 17) thì mở rộng mà không đổi code.
    target_index = {
        doc_id: set(ids) for doc_id, ids in id_sets.items() if doc_id in indexed
    }
    cross_rels = []
    for doc_id, src_rows in rows_by_doc.items():
        if doc_id not in indexed:
            continue
        # So theo văn bản gốc (bỏ hậu tố part `#pN` của ID nguồn).
        amend_for_doc = [
            r for r in amend_rels if r.source_id.split(":")[0].split("#")[0] == doc_id
        ]
        cross_rels.extend(
            extract_cross_references(
                src_rows,
                doc_id=doc_id,
                target_index=target_index,
                index_map=index_map,
                amend_relations=amend_for_doc,
                known_docs=known,
            )
        )

    rows = [
        {
            "level": "provision",
            "kind": relation.kind,
            "source_doc": relation.source_id.split(":")[0],
            "target_doc": relation.target_doc,
            "source_id": relation.source_id,
            "target_id": relation.target_id,
            "span": relation.span,
            "start": relation.start,
            "end": relation.end,
            "resolution": relation.resolution,
            "detail": relation.detail,
            "origin": relation.origin,
            "note": relation.note,
            "corpus": code,
        }
        for relation in amend_rels
    ]
    rows.extend(
        {
            "level": "provision",
            "kind": "tham_chieu",
            "source_doc": relation.source_id.split(":")[0],
            "target_doc": relation.target_doc,
            "source_id": relation.source_id,
            "target_id": relation.target_id,
            "span": relation.span,
            "start": relation.start,
            "end": relation.end,
            "resolution": relation.resolution,
            "detail": None,
            # `context` (binh_thuong/noi_dung_sua_doi) cho biết span nằm ở
            # provision thường hay nội dung trích của văn bản sửa đổi.
            "origin": relation.context,
            "note": relation.note,
            "corpus": code,
        }
        for relation in cross_rels
    )
    rows.sort(
        key=lambda row: (
            row["source_id"] or "",
            row["kind"],
            row["start"] or 0,
            row["end"] or 0,
            row["target_id"] or "",
        )
    )
    return rows, amend_rels


def _apply_provision_status(
    documents: tuple[Document, ...],
    relations: tuple[Relation, ...],
    rows_by_doc: dict[str, list[dict]],
    amend_rels: list,
) -> None:
    """Vá trạng thái hiệu lực từ quan hệ sửa đổi vào hàng provision (tại chỗ)."""
    id_sets = {
        doc_id: {row["id"] for row in rows if row["id"]}
        for doc_id, rows in rows_by_doc.items()
    }
    index_map = build_index_map(documents, relations)
    by_orig: dict[str, list] = {}
    for relation in amend_rels:
        if relation.target_id is not None:
            by_orig.setdefault(relation.target_doc, []).append(relation)
    by_id = {
        row["id"]: row for rows in rows_by_doc.values() for row in rows if row["id"]
    }
    for orig, rels in by_orig.items():
        ids = resolve_target_ids(orig, id_sets, index_map)[1] or set()
        kept = [r for r in rels if r.target_id in ids]
        for pid, state in infer_provision_status(orig, list(ids), kept).items():
            row = by_id.get(pid)
            if row is not None:
                row["status"] = state["status"]
                row["status_via"] = state["via"]
                row["status_inherited_from"] = state["inherited_from"]


def _relation_rows(relations: tuple[Relation, ...], code: str) -> list[dict]:
    return [
        {
            "level": "document",
            "kind": relation.kind,
            "source_doc": relation.source,
            "target_doc": relation.target,
            "source_id": None,
            "target_id": None,
            "span": None,
            "start": None,
            "end": None,
            "resolution": None,
            "detail": None,
            "origin": None,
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
    # Tệp chunk sẵn sàng index (ADR-0008 addendum): cùng bước dựng artifact.
    from traffic_law_chatbot.retrieval.chunk_file import build_chunk_file

    chunk_info = build_chunk_file()
    print(f"  chunks: {chunk_info['path']} ({chunk_info['chunks']} chunk)")


if __name__ == "__main__":  # pragma: no cover
    main()
