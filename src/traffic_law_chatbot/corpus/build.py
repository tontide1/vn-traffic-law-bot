"""Dựng artifact corpus từ registry: `provisions.jsonl` + bản markdown xem.

Đường ống (spec P1): file nguồn → parser (làm sạch ở biên, ADR-0017) →
`provisions.jsonl` (mã Bản corpus = ngày build + commit, ADR-0009) → markdown chỉ
để đọc bằng mắt (không phải bản chuẩn). JSONL là sản phẩm tất định: cùng file
nguồn + cùng mã Bản corpus thì byte-identical.

Ở ticket 10 artifact ghi vào `artifacts/corpus/` (đã bị `.gitignore`); ticket 11
mới commit artifact cho 16 văn bản HTML.
"""

import json
import subprocess
from datetime import date
from pathlib import Path

from traffic_law_chatbot.corpus.registry import Document, load_registry
from traffic_law_chatbot.corpus.vbpl_html_parser import parse_vbpl_html

__all__ = [
    "build_document",
    "build_rows",
    "corpus_code",
    "current_commit",
    "nd168_document",
    "read_jsonl",
    "render_markdown",
]

_REPO_ROOT = Path(__file__).resolve().parents[3]
ARTIFACTS = _REPO_ROOT / "artifacts" / "corpus"
# Thứ tự khoá cố định → JSONL tất định, diff đọc được.
_FIELDS = (
    "id",
    "doc_id",
    "kind",
    "address",
    "parent",
    "order",
    "text",
    "chapter",
    "chapter_title",
    "section",
    "section_title",
    "annex_note",
    "corpus",
)
# Nhật ký làm sạch (ADR-0017) giữ nguyên trường của parser, thêm mã Bản corpus.
_LOG_FIELDS = (
    "doc_id",
    "pattern",
    "text",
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
    """Văn bản 168 trong registry (đơn vị duy nhất của ticket 10)."""
    for unit in load_registry():
        for document in unit.documents:
            if document.doc_id == "168/2024/NĐ-CP":
                return document
    raise LookupError("registry không có 168/2024/NĐ-CP")


def _parse(document: Document, log: list[dict] | None) -> list[dict]:
    """Parse văn bản nguồn theo `parser` khai báo trong registry."""
    if document.parser != "vbpl_html":
        raise NotImplementedError(
            f"ticket 10 chỉ dựng HTML vbpl, registry khai báo {document.parser!r}"
        )
    html = document.source.read_text(encoding="utf-8")
    return parse_vbpl_html(html, document.doc_id, log)


def _annotate(
    document: Document, nodes: list[dict], built_at: date, commit: str
) -> list[dict]:
    """Gắn metadata Chương/Mục đang mở + mã Bản corpus vào từng node."""
    code = corpus_code(built_at, commit)
    rows: list[dict] = []
    chapter = chapter_title = section = section_title = None
    for order, node in enumerate(nodes):
        if node["kind"] == "chapter":
            chapter, chapter_title = node["text"], node.get("title")
            section = section_title = None
        elif node["kind"] == "section":
            section, section_title = node["text"], node.get("title")
        rows.append(
            {
                "id": node.get("id"),
                "doc_id": document.doc_id,
                "kind": node["kind"],
                "address": node.get("address"),
                "parent": node.get("parent"),
                "order": order,
                "text": node["text"],
                "chapter": chapter,
                "chapter_title": chapter_title,
                "section": section,
                "section_title": section_title,
                "annex_note": node.get("note"),
                "corpus": code,
            }
        )
    return rows


def build_rows(
    document: Document, *, built_at: date, commit: str, log: list[dict] | None = None
) -> list[dict]:
    """Dòng `provisions.jsonl` của một văn bản (đúng thứ tự node trong nguồn)."""
    return _annotate(document, _parse(document, log), built_at, commit)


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


def main() -> None:  # pragma: no cover - dựng artifact bằng tay
    document = nd168_document()
    files = build_document(document)
    print(f"{document.label}: {len(read_jsonl(files['provisions']))} dòng")
    for name, path in files.items():
        print(f"  {name}: {path}")


if __name__ == "__main__":  # pragma: no cover
    main()
