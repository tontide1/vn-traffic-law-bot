"""Đóng gói corpus pháp luật thành bundle độc lập `corpus_v2/` (không phụ thuộc repo
này).

Vì sao có script: bundle phải tái tạo được và phải kiểm chứng được, không phải copy
tay 165 MB rồi sửa path bằng sed. Script làm 5 việc, tất định:

1. copy `docs/corpus/sources/`, `docs/corpus/extracted/` sang bundle;
2. viết lại 4 tệp JSONL artifact: bỏ `corpus` (id nội bộ) và đổi
   `source`/`sources[]` thành đường dẫn tương đối trong bundle (`sources/<tên tệp>`);
3. xuất vector nhúng từ Qdrant (`chunks.npy` + `embeddings/chunks.jsonl`, join
   với `chunk_id`);
4. viết lại các tệp provenance (candidates/manifest/toml) — đường dẫn nội bộ của
   repo gốc bị thay bằng "[công cụ nội bộ của bộ dữ liệu gốc]";
5. ghi `dataset.json`, `MANIFEST.sha256`.

Chạy: `.venv/bin/python scripts/export_corpus_v2.py [--out corpus_v2] [--force]`
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import re
import shutil
import sys
import urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "docs" / "corpus"
ARTIFACTS = CORPUS / "artifacts"

QDRANT_URL = "http://127.0.0.1:6333"
COLLECTION = "traffic_law_chunks"
EMBED_MODEL = "AITeamVN/Vietnamese_Embedding"

# Trường bị bỏ khi đóng gói: `corpus` là id phiên bản nội bộ, lặp trên từng hàng.
DROP_FIELDS = ("corpus",)

# Ghi chú trong `status_note` nhắc tới tài liệu kế hoạch và công cụ của dự án nguồn;
# bundle phải tự đứng một mình nên viết lại thành câu tự chứa. Thứ tự quan trọng:
# cụ thể trước, chung sau.
NOTE_REWRITES: tuple[tuple[re.Pattern[str] | str, str], ...] = (
    (re.compile(r"\s*\(manifest hàng \d+(?: \+ lưu ý \d+)?\)"), ""),
    ("không lấy được file VBHN (manifest lưu ý 3); ", "không lấy được tệp hợp nhất; "),
    ("QA vision omp 08/10/2026", "đối chiếu ảnh trang 08/10/2026"),
    (re.compile(r"\s*\([^)]*ticket[^)]*\)"), ""),
    (re.compile(r"\s*(?:ở|theo|từ)\s+ticket\s+[A-Za-z0-9.\-]+"), ""),
    ("; ADR-0002", ""),
    (" (ADR-0002)", ""),
    (", ADR-0002", ""),
)
# Front-matter và ghi chú của `extracted/*.md`: `source:` trỏ vào tệp trong bundle,
# bỏ dòng nói về output tạm.
EXTRACTED_REWRITES: tuple[tuple[re.Pattern[str] | str, str], ...] = (
    (re.compile(r"^source: docs/corpus/(.+)$", re.M), r"source: \1"),
    (re.compile(r"docs/corpus/sources/"), "sources/"),
    (re.compile(r"^- Output thô của model:.*\n", re.M), ""),
    # Tên model là thông tin tái lập được; tên công cụ/harness thì không cần cho bundle.
    (
        re.compile(r"^extracted_by:.*$", re.M),
        "extracted_by: muse-spark-1.3-contributor (vision, xhigh)",
    ),
)
# Header comment thay cho các comment kế hoạch của dự án nguồn trong 3 tệp TOML.
TOML_HEADERS = {
    "units.toml": (
        "# Ánh xạ dùng để dựng bộ dữ liệu: đơn vị nội dung → văn bản nguồn,\n"
        "# và bộ lọc theo Điều với văn bản sửa đổi nhiều văn bản.\n"
        "# Mỗi `[[document]]` là một văn bản: `doc_id` định danh (văn bản hợp nhất\n"
        "# kèm ngày; PDF nhiều part thêm hậu tố `#pN`), `units` là các đơn vị mà\n"
        "# văn bản thuộc về, `status_note` là ghi chú người đọc được, `filter` là\n"
        "# bộ lọc Điều (`chapters` hoặc `targets_in_corpus`). Mỗi `[[relation]]` là\n"
        "# quan hệ cấp văn bản do người khai: `kind` (consolidate | amend |\n"
        "# repeal | guide), `source`, `target`, `note`. Mã đơn vị trong\n"
        "# `data/documents.jsonl` tham chiếu danh sách ở tệp này.\n\n"
    ),
    "effectivity_future.toml": (
        "# Các mốc hiệu lực **trong tương lai**: đã ban hành nhưng chưa có hiệu\n"
        "# lực tại thời điểm đóng gói. Cần thiết vì `provisions.status` chỉ nói\n"
        "# trạng thái hiện tại, không mang ngày hiệu lực nêu trong chữ của\n"
        "# provision. Mỗi dòng:\n"
        "#   provision_id   — provision mang mốc hiệu lực (phải có trong\n"
        "#                    `data/provisions.jsonl` và không bị bãi bỏ)\n"
        "#   effective_from — ngày hiệu lực `YYYY-MM-DD` (ngày đầu tiên trong chữ)\n"
        "#   source_doc     — văn bản chứa câu nêu ngày\n"
        "#   source_quote   — câu nêu ngày, nguyên văn trong chữ của `provision_id`\n"
        "#   note           — bối cảnh\n\n"
    ),
    "query_normalization.toml": (
        "# Bảng chuẩn hoá truy vấn tiếng Việt: cách người dùng hay gõ (`surface`)\n"
        "# → cụm thuật ngữ pháp lý nguyên văn trong văn bản (`legal`), kèm\n"
        "# `group` và các provision nguồn. Đây là dữ liệu **đề xuất** để tăng\n"
        "# khớp từ vựng khi tìm kiếm; `ambiguous = true` là dòng có nhiều cách\n"
        "# hiểu, phương án ghi ở `note`.\n\n"
    ),
}


def rel_source(path: str) -> str:
    """`docs/corpus/sources/x.pdf` → `sources/x.pdf` (đường dẫn trong bundle)."""
    marker = "docs/corpus/"
    if not path.startswith(marker):
        raise SystemExit(f"đường dẫn nguồn không như mong đợi: {path!r}")
    return path[len(marker) :]


def read_jsonl(path: Path) -> list[dict]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line
    ]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def rewrite_rows(rows: list[dict], *, is_documents: bool) -> list[dict]:
    out = []
    for row in rows:
        clean = {k: v for k, v in row.items() if k not in DROP_FIELDS}
        if is_documents:
            if clean.get("source"):
                clean["source"] = rel_source(clean["source"])
            clean["sources"] = [rel_source(p) for p in clean.get("sources") or []]
            for key, value in clean.items():
                if isinstance(value, str):
                    clean[key] = apply_rewrites(value, NOTE_REWRITES)
        out.append(clean)
    return out


def apply_rewrites(
    text: str, rewrites: tuple[tuple[re.Pattern[str] | str, str], ...]
) -> str:
    for old, new in rewrites:
        text = (
            old.sub(new, text)
            if isinstance(old, re.Pattern)
            else text.replace(old, new)
        )
    return text


# Thư mục template (README/SCHEMA/.gitignore/ghi chép của bundle) — nằm trong repo
# để review được.
TEMPLATES = CORPUS / "bundle"


def strip_header_comments(text: str) -> str:
    """Bỏ khối comment kế hoạch ở đầu tệp TOML, giữ nguyên phần dữ liệu."""
    lines = text.splitlines(keepends=True)
    start = 0
    for i, line in enumerate(lines):
        if line.strip() and not line.lstrip().startswith("#"):
            start = i
            break
    return "".join(lines[start:])


def render_sources_notes(documents: list[dict]) -> str:
    """`provenance/sources.md`: ghi chép tự viết + bảng sinh từ `documents.jsonl`."""
    rows = [
        "| Số hiệu | Nhãn | Loại | Ban hành | Hiệu lực | Trạng thái | Tệp nguồn |",
        "|---|---|---|---|---|---|---|",
    ]
    for doc in sorted(documents, key=lambda d: d["doc_id"]):
        files = []
        if doc.get("source"):
            files.append(doc["source"])
        files.extend(doc.get("sources") or [])
        rows.append(
            "| "
            + " | ".join(
                (
                    doc["doc_id"],
                    doc["label"],
                    doc["kind"],
                    doc.get("issued") or "—",
                    doc.get("effective") or "—",
                    doc["status"],
                    ", ".join(f"`{f}`" for f in files) if files else "—",
                )
            )
            + " |"
        )
    template = (TEMPLATES / "provenance-sources.md").read_text(encoding="utf-8")
    return template.replace("{{TABLE_VAN_BAN}}", "\n".join(rows))


def qdrant_scroll(limit: int = 512) -> list[dict]:
    points: list[dict] = []
    offset = None
    while True:
        body = {"limit": limit, "with_payload": True, "with_vector": True}
        if offset is not None:
            body["offset"] = offset
        req = urllib.request.Request(
            f"{QDRANT_URL}/collections/{COLLECTION}/points/scroll",
            data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            result = json.load(resp)["result"]
        points.extend(result["points"])
        offset = result.get("next_page_offset")
        if not offset:
            return points


def export_embeddings(out: Path, chunks: list[dict]) -> dict:
    """Xuất vector theo **đúng thứ tự** `data/chunks.jsonl` để hàng i khớp dòng i."""
    import numpy as np

    points = qdrant_scroll()
    by_text: dict[str, str] = {}
    row_of: dict[str, int] = {}
    for i, chunk in enumerate(chunks):
        by_text.setdefault(chunk["text"], chunk["chunk_id"])
        row_of[chunk["chunk_id"]] = i

    paired = []
    missing = 0
    for point in points:
        payload = point["payload"]
        chunk_id = by_text.get(payload["text"])
        if chunk_id is None or chunk_id not in row_of:
            missing += 1
            continue
        paired.append((row_of[chunk_id], point, chunk_id))
    paired.sort(key=lambda item: item[0])

    vectors = np.asarray([point["vector"] for _, point, _ in paired], dtype=np.float32)
    rows = []
    for row, (_, point, chunk_id) in enumerate(paired):
        payload = point["payload"]
        rows.append(
            {
                "vector_row": row,
                "chunk_id": chunk_id,
                "doc_id": payload.get("doc_id"),
                "provision_id": payload.get("provision_id"),
                "clause_id": payload.get("clause_id"),
                "kind": payload.get("kind"),
                "part": payload.get("part"),
                "status": payload.get("status"),
            }
        )

    emb = out / "embeddings"
    emb.mkdir(parents=True, exist_ok=True)
    np.save(emb / "chunks.npy", vectors)
    write_jsonl(emb / "chunks.jsonl", rows)
    norms = np.linalg.norm(vectors, axis=1)
    return {
        "rows": int(vectors.shape[0]),
        "dim": int(vectors.shape[1]),
        "dtype": str(vectors.dtype),
        "norm_min": float(norms.min()),
        "norm_max": float(norms.max()),
        "chunk_id_matched": len(rows),
        "chunk_id_unmatched": missing,
    }


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def count_lines(path: Path) -> int:
    with path.open("rb") as fh:
        return sum(1 for _ in fh)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", default="corpus_v2", help="thư mục đích (mặc định corpus_v2/)"
    )
    parser.add_argument(
        "--force", action="store_true", help="xoá thư mục đích nếu đã có"
    )
    parser.add_argument(
        "--skip-embeddings", action="store_true", help="bỏ bước xuất vector từ Qdrant"
    )
    args = parser.parse_args()

    out = (ROOT / args.out).resolve()
    if out.exists():
        if not args.force:
            print(f"đã tồn tại: {out} — dùng --force để ghi đè", file=sys.stderr)
            return 1
        shutil.rmtree(out)
    out.mkdir(parents=True)

    # 1. File nguồn + phần trích bảng (README của thư mục do template viết lại).
    shutil.copytree(CORPUS / "sources", out / "sources")
    (out / "extracted").mkdir()
    for src in sorted((CORPUS / "extracted").glob("*.md")):
        if src.name == "README.md":
            continue
        text = apply_rewrites(src.read_text(encoding="utf-8"), EXTRACTED_REWRITES)
        (out / "extracted" / src.name).write_text(text, encoding="utf-8")
    (out / "extracted" / "README.md").write_text(
        (TEMPLATES / "extracted-README.md").read_text(encoding="utf-8"),
        encoding="utf-8",
    )

    # 2. Bốn tệp JSONL.
    data = out / "data"
    data.mkdir()
    rows_by_file: dict[str, list[dict]] = {}
    for name in ("documents", "provisions", "chunks", "relations"):
        rows = rewrite_rows(
            read_jsonl(ARTIFACTS / f"{name}.jsonl"), is_documents=name == "documents"
        )
        rows_by_file[name] = rows
        write_jsonl(data / f"{name}.jsonl", rows)

    # 3. Vector nhúng.
    emb_stats = (
        None if args.skip_embeddings else export_embeddings(out, rows_by_file["chunks"])
    )

    # 4. Ghi chép của bundle: bảng văn bản sinh từ dữ liệu + 3 tệp cấu hình
    # (comment kế hoạch thay bằng mô tả tự chứa).
    prov = out / "provenance"
    prov.mkdir()
    (prov / "sources.md").write_text(
        render_sources_notes(rows_by_file["documents"]), encoding="utf-8"
    )
    for name, header in TOML_HEADERS.items():
        body = strip_header_comments((CORPUS / name).read_text(encoding="utf-8"))
        body = apply_rewrites(body, NOTE_REWRITES)
        (prov / name).write_text(header + body, encoding="utf-8")

    # 5. Tài liệu của bundle (template trong repo) rồi mô tả bộ dữ liệu + checksum.
    (out / "README.md").write_text(
        (TEMPLATES / "README.md").read_text(encoding="utf-8"), encoding="utf-8"
    )
    (out / "SCHEMA.md").write_text(
        (TEMPLATES / "SCHEMA.md").read_text(encoding="utf-8"), encoding="utf-8"
    )
    (out / ".gitignore").write_text(
        (TEMPLATES / "gitignore").read_text(encoding="utf-8"), encoding="utf-8"
    )

    documents = rows_by_file["documents"]
    dataset = {
        "name": "vn-road-traffic-law-corpus",
        "version": "2.0",
        "built_at": datetime.date.today().isoformat(),
        "downloaded_at": "2026-10-06",
        "scope": (
            "Pháp luật Việt Nam về trật tự, an toàn giao thông đường bộ và hoạt động "
            "đường bộ"
        ),
        "counts": {
            "documents": len(documents),
            "documents_loaded": sum(1 for d in documents if d["loaded"]),
            "documents_indexed": sum(1 for d in documents if d["index"]),
            "provisions": len(rows_by_file["provisions"]),
            "chunks": len(rows_by_file["chunks"]),
            "relations": len(rows_by_file["relations"]),
            "source_files": sum(1 for p in (out / "sources").rglob("*") if p.is_file()),
        },
        "document_status": dict(Counter(d["status"] for d in documents)),
        "document_type": dict(Counter(d["type"] for d in documents)),
        "provision_status": dict(
            Counter(p["status"] for p in rows_by_file["provisions"])
        ),
        "embedding": None
        if emb_stats is None
        else {
            "model": EMBED_MODEL,
            "dim": emb_stats["dim"],
            "metric": "cosine",
            "normalized": True,
            "max_seq_length": 2048,
            **emb_stats,
        },
    }
    (out / "dataset.json").write_text(
        json.dumps(dataset, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    manifest = []
    for path in sorted(p for p in out.rglob("*") if p.is_file()):
        if path.name == "MANIFEST.sha256":
            continue
        manifest.append(f"{sha256_file(path)}  {path.relative_to(out)}")
    (out / "MANIFEST.sha256").write_text("\n".join(manifest) + "\n", encoding="utf-8")

    print(json.dumps(dataset["counts"], ensure_ascii=False))
    if emb_stats:
        print(json.dumps(emb_stats, ensure_ascii=False))
    print(f"bundle: {out}  ({len(manifest)} tệp trong manifest)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
