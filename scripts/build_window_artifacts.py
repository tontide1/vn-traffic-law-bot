"""Dựng artifact cửa sổ trượt A2/A3/A3b + chunk theo chiến lược A4/A5/A6/A8 từ
`provisions.jsonl` đã commit (P6-02).

Đặc tả đăng ký trước: ADR-0029 + addendum 01/11/2026 (tập dòng cắt) + addendum
03/11/2026 (khử trùng theo vệt phủ) + ADR-0033 (lưới chunking, addendum B2–B4/B9/B12).
Script **không parse lại nguồn HTML/PDF**: mọi chữ lấy từ
`docs/corpus/artifacts/provisions.jsonl` của Bản corpus đã commit, rồi ghi
`chunks.jsonl` vào thư mục artifact đã gitignore (`/artifacts/`).

    uv run python scripts/build_window_artifacts.py
    uv run python scripts/build_window_artifacts.py --out /tmp/p6-window
    uv run python scripts/build_window_artifacts.py --arm A3b --arm A8
    uv run python scripts/build_window_artifacts.py --arm A7 \
        --semantic artifacts/p10-strategy/A7/sentences.jsonl

Các arm:

- **A2** — cửa sổ 512 token, chồng 50, không header.
- **A3** — như A2, header = nhãn văn bản + tiêu đề Điều + lời dẫn Khoản, **ngoài**
  trần 512.
- **A3b** — như A3 nhưng header tính **trong** 512: thân bị cắt đuôi cho vừa
  ngân sách, bước nhảy co theo thân còn lại để không mất chữ.
- **A4** — cửa sổ 512 token, chồng **0**, không header.
- **A5** — tách đệ quy theo `SEPARATORS` rồi gom tới 512.
- **A6** — tách câu theo `chunker.sentence_pieces` rồi gom tới 512.
- **A8** — parent-child: mỗi **lá** provision (Điểm nếu có, không thì Khoản) là một
  con ≤ 768 token **tính cả header**, mang `parent_id` (Khoản) + `root_id` (Điều);
  con quá cỡ tách theo luật chunker, mọi mảnh giữ liên kết. Đoạn kết của cha thành
  con `part="tail"` để không mất chữ.
- **A7** — semantic: nhúng từng câu (model corpus, không prefix, xem
  `scripts/build_semantic_boundaries.py`), cắt khi `1 − cos(câu i, câu i+1) ≥ Q90`
  của phân bố khoảng cách cặp câu liền kề **trong cùng `doc_id`**, gom giữa hai điểm
  cắt tới 512, câu quá cỡ chia đôi, **không header** (ADR-0033 addendum B9). Ranh
  giới câu + khoảng cách đọc từ `--semantic <sentences.jsonl>` nên bước dựng chunk
  vẫn thuần CPU và tất định.

Quyết định đã chốt (không mở lại):

- Tập dòng cắt = dòng `index = true`, `kind ∈ chunker._NODE_KINDS`, text **sau**
  trạng thái hiệu lực, không vượt ranh giới `doc_id`.
- `chunks.jsonl` mang bản đồ phủ dựng **lúc cắt**: `provision_spans` =
  `[[provision_id, start, end]]` là span text của provision (dòng của nó +
  content/table con) mà cửa sổ chạm, offset theo text nối của văn bản; phủ =
  giao(span trong `chunk_id`, span này) / (end - start), không suy bằng so chuỗi.
  Chunk phủ 0 provision ⇒ **abort** kèm số đếm (mục hạng rỗng vẫn chiếm suất
  hạng, xem `retrieval/eval.dedupe_provisions`).
- Bất biến dữ liệu: sha256(`provisions.jsonl`) phải trùng bản
  `2026-10-08@bfc575b04422`; lệch ⇒ abort. Giữa các arm chỉ `chunks.jsonl` khác;
  mọi tệp artifact dùng chung được copy byte-identical.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from traffic_law_chatbot.answer.citation_check import LegalNumber, extract_legal_numbers
from traffic_law_chatbot.corpus import build
from traffic_law_chatbot.corpus.chunker import (
    _NODE_KINDS,
    _QUOTED_CLAUSE,
    _SENTENCE_BOUNDARY,
    _SENTENCE_OPENERS,
    chunk_stats,
)
from traffic_law_chatbot.corpus.embed_tokenizer import count_tokens, load_tokenizer
from traffic_law_chatbot.retrieval.chunk_file import (
    CHUNKS_FILENAME,
    read_chunks,
    write_chunks,
)
from traffic_law_chatbot.retrieval.chunk_index import (
    STATUS_AMENDED,
    STATUS_LIVE,
    STATUS_REPEALED,
    apply_status,
    provision_status,
)
from traffic_law_chatbot.retrieval.eval import percentile

__all__ = [
    "ARMS",
    "CORPUS_CODE",
    "PROVISIONS_SHA256",
    "SEMANTIC_Q",
    "WindowBuildError",
    "build_arm",
    "build_corpus",
    "main",
    "read_semantic",
    "verify_provisions",
]

# Bản corpus đăng ký trước; đổi bất kỳ giá trị nào cũng làm phép so A0↔A2 vô hiệu.
CORPUS_CODE = "2026-10-08@bfc575b04422"
PROVISIONS_SHA256 = "ce1e0f433f75c4700e9da480e786176f98dad7526f0c40fb3800756a7d31d494"

WINDOW_TOKENS = 512
# Trần của **con** ở arm parent-child A8, tính cả header (ADR-0033 addendum B3); bằng
# `chunker.ChunkConfig.leaf_max_tokens` nên cùng luật với lá của A0.
LEAF_TOKENS = 768
OVERLAP_TOKENS = 50
# Ngưỡng cắt đăng ký trước của arm semantic A7: `1 − cos ≥ Q90` của phân bố khoảng
# cách cặp câu liền kề trong cùng văn bản (ADR-0033 addendum B9). Đổi ngưỡng là arm
# khác, phải đăng ký mới — không có cờ CLI cho giá trị này.
SEMANTIC_Q = 0.90
# Trần cứng của embed/rerank (ADR-0016); A3 được vượt 512 nhưng không được vượt mức này.
MAX_LEN = 1024
# `count_tokens` tính cả `<s>`/`</s>`; thân 510 token + 2 token đặc biệt = 512.
BODY_TOKENS = WINDOW_TOKENS - 2

# Tệp dùng chung của artifact; arm chỉ được khác `chunks.jsonl`.
SHARED_FILES = (
    "cleaning_log.jsonl",
    "documents.jsonl",
    "provisions.jsonl",
    "relations.jsonl",
    "sources.sha256",
)
METADATA_NAME = "corpus.json"
REPORT_NAME = "report.json"


REPO_ROOT = Path(__file__).resolve().parents[1]


class WindowBuildError(ValueError):
    """Dữ liệu hoặc cấu hình không thoả hợp đồng dựng cửa sổ."""


@dataclass(frozen=True)
class Arm:
    """Một arm cắt chunk; `header_in_budget` là biến thể A3b.

    `strategy` chọn cách sinh ranh giới cắt (ADR-0033): `window` (A2/A3/A3b, cửa sổ
    trượt có chồng), `fixed` (A4, cửa sổ không chồng), `recursive` (A5, tách đệ quy
    theo dấu phân cách), `sentence` (A6, gom câu theo `chunker.sentence_pieces`),
    `leaf` (A8, một con cho mỗi lá provision, mang `parent_id`/`root_id`) và
    `semantic` (A7, cắt tại ngưỡng Q90 của khoảng cách câu). Năm chiến lược mới dùng
    chung `_chunk_record` nên vẫn mang bản đồ phủ và trạng thái hiệu lực như arm cửa sổ.
    """

    name: str
    header: bool
    header_in_budget: bool
    strategy: str = "window"


ARMS = {
    "A2": Arm("A2", header=False, header_in_budget=False),
    "A3": Arm("A3", header=True, header_in_budget=False),
    "A3b": Arm("A3b", header=True, header_in_budget=True),
    "A4": Arm("A4", header=False, header_in_budget=False, strategy="fixed"),
    "A5": Arm("A5", header=False, header_in_budget=False, strategy="recursive"),
    "A6": Arm("A6", header=False, header_in_budget=False, strategy="sentence"),
    "A7": Arm("A7", header=False, header_in_budget=False, strategy="semantic"),
    "A8": Arm("A8", header=True, header_in_budget=True, strategy="leaf"),
}

# Thứ tự thử tách của A5 (recursive character splitting), từ thô tới mịn.
SEPARATORS = ("\n\n", "\n", ". ", "; ", ", ", " ")


@dataclass(frozen=True)
class RowSpan:
    """Một dòng trong text nối của văn bản; `owner` là provision chứa nó."""

    row: dict
    start: int
    end: int
    owner: str | None


@dataclass
class DocStream:
    """Text nối của một văn bản + vị trí từng dòng sau trạng thái hiệu lực."""

    doc_id: str
    label: str
    text: str
    spans: list[RowSpan]
    # provision -> span text của nó (dòng + content/table con), offset trong `text`
    extents: dict[str, tuple[int, int]]
    tokens: object  # tokenizers.Encoding của text (offsets theo ký tự)


@dataclass
class PreparedCorpus:
    """Dữ liệu dùng chung cho cả ba arm (text, encoding, trạng thái, cây)."""

    streams: dict[str, DocStream]
    rows_by_id: dict[str, dict]
    children: dict[str, list[dict]]
    lead_ins: dict[str, str]
    status: dict[str, tuple[str, tuple[str, ...]]]
    repealed: set[str]
    all_rows: list[dict]
    a0_chunks: list[dict]
    # Ranh giới câu + khoảng cách cặp câu liền kề của A7, đọc từ `--semantic`.
    semantic: dict[str, dict] | None = None


def sha256_file(path: Path) -> str:
    """sha256 của tệp (đọc từng MB, không nạp cả 60 MB vào RAM)."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def verify_provisions(path: Path) -> str:
    """Guard bất biến dữ liệu: sha256 + mã Bản corpus của `provisions.jsonl`."""
    actual = sha256_file(path)
    if actual != PROVISIONS_SHA256:
        raise WindowBuildError(
            f"ABORT: sha256({path}) = {actual} != {PROVISIONS_SHA256} "
            "(bản 2026-10-08@bfc575b04422)"
        )
    codes = {row.get("corpus") for row in build.read_jsonl(path)}
    if codes != {CORPUS_CODE}:
        raise WindowBuildError(
            f"ABORT: {path} mang mã Bản corpus {sorted(map(str, codes))} "
            f"!= {CORPUS_CODE!r}"
        )
    return actual


def _chain(row: dict, by_id: dict[str, dict]) -> list[dict]:
    out: list[dict] = []
    current: dict | None = row
    seen = 0
    while current is not None and seen < 50:
        out.append(current)
        current = by_id.get(current.get("parent"))
        seen += 1
    return out


def _status_table(rows: list[dict]) -> dict[str, tuple[str, tuple[str, ...]]]:
    """Trạng thái hiệu lực của từng provision (bản thân + tổ tiên + `via`)."""
    by_id = {row["id"]: row for row in rows if row.get("id")}
    table: dict[str, tuple[str, tuple[str, ...]]] = {}
    for row in rows:
        if not row.get("id"):
            continue
        statuses: list[str] = []
        via: list[str] = []
        for node in _chain(row, by_id):
            statuses.append(provision_status(node))
            for link in node.get("status_via") or []:
                if link not in via:
                    via.append(link)
        if STATUS_REPEALED in statuses:
            status = STATUS_REPEALED
        elif STATUS_AMENDED in statuses:
            status = STATUS_AMENDED
        else:
            status = STATUS_LIVE
        table[row["id"]] = (status, tuple(via))
    return table


def _status_of_row(
    row: dict,
    by_id: dict[str, dict],
    table: dict[str, tuple[str, tuple[str, ...]]],
) -> tuple[str, tuple[str, ...]]:
    if row.get("id") and row["id"] in table:
        return table[row["id"]]
    statuses: list[str] = []
    via: list[str] = []
    for node in _chain(row, by_id):
        statuses.append(provision_status(node))
        for link in node.get("status_via") or []:
            if link not in via:
                via.append(link)
    if STATUS_REPEALED in statuses:
        status = STATUS_REPEALED
    elif STATUS_AMENDED in statuses:
        status = STATUS_AMENDED
    else:
        status = STATUS_LIVE
    return status, tuple(via)


def _children(rows: list[dict]) -> dict[str, list[dict]]:
    children: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        if row.get("parent") and row["kind"] in _NODE_KINDS:
            children[row["parent"]].append(row)
    for group in children.values():
        group.sort(key=lambda row: row["order"])
    return children


def _subtree_ids(root_id: str, children: dict[str, list[dict]]) -> list[str]:
    """ID của `root` và mọi hậu duệ (thứ tự tài liệu)."""
    out = [root_id]
    stack = [root_id]
    while stack:
        current = stack.pop()
        for child in children.get(current, []):
            if child.get("id"):
                out.append(child["id"])
                stack.append(child["id"])
    return out


def _ancestor(row: dict, kind: str, by_id: dict[str, dict]) -> dict | None:
    for node in _chain(row, by_id):
        if node["kind"] == kind:
            return node
    return None


def _stream(
    doc_id: str,
    label: str,
    doc_rows: list[dict],
    by_id: dict[str, dict],
    table: dict[str, tuple[str, tuple[str, ...]]],
    tokenizer,
) -> DocStream:
    """Nối text của các dòng còn hiệu lực, ghi offset của từng dòng."""
    kept = [
        row
        for row in sorted(doc_rows, key=lambda row: row["order"])
        if _status_of_row(row, by_id, table)[0] != STATUS_REPEALED
    ]
    pieces: list[str] = []
    spans: list[RowSpan] = []
    cursor = 0
    for row in kept:
        if pieces:
            cursor += 1  # dấu "\n" giữa hai dòng
        start = cursor
        cursor += len(row["text"])
        pieces.append(row["text"])
        owner = row.get("id") or row.get("parent")
        spans.append(RowSpan(row=row, start=start, end=cursor, owner=owner))
    extents: dict[str, tuple[int, int]] = {}
    for span in spans:
        if span.owner is None:
            continue
        if span.owner in extents:
            start, end = extents[span.owner]
            extents[span.owner] = (min(start, span.start), max(end, span.end))
        else:
            extents[span.owner] = (span.start, span.end)
    text = "\n".join(pieces)
    return DocStream(
        doc_id=doc_id,
        label=label,
        text=text,
        spans=spans,
        extents=extents,
        tokens=tokenizer.encode(text, add_special_tokens=False),
    )


def build_corpus(rows: list[dict], documents: dict[str, dict]) -> PreparedCorpus:
    """Chuẩn bị text/offset/trạng thái dùng chung cho cả ba arm."""
    table = _status_table(rows)
    by_id = {row["id"]: row for row in rows if row.get("id")}
    repealed = {pid for pid, (status, _) in table.items() if status == STATUS_REPEALED}
    selected = [
        row
        for row in rows
        if row.get("index", True)
        and row["kind"] in _NODE_KINDS
        and documents.get(row["doc_id"], {}).get("index", True)
    ]
    by_doc: dict[str, list[dict]] = defaultdict(list)
    for row in selected:
        by_doc[row["doc_id"]].append(row)
    children = _children(rows)
    tokenizer = load_tokenizer()
    streams: dict[str, DocStream] = {}
    for doc_id in sorted(by_doc):
        label = documents[doc_id].get("label") or doc_id
        streams[doc_id] = _stream(
            doc_id, label, by_doc[doc_id], by_id, table, tokenizer
        )
    return PreparedCorpus(
        streams=streams,
        rows_by_id=by_id,
        children=children,
        lead_ins=_lead_ins(children, by_id, table),
        status=table,
        repealed=repealed,
        all_rows=rows,
        a0_chunks=[],
    )


def _lead_ins(
    children: dict[str, list[dict]],
    by_id: dict[str, dict],
    table: dict[str, tuple[str, tuple[str, ...]]],
) -> dict[str, str]:
    """Lời dẫn của mỗi Khoản/Điều (ADR-0016): text + đoạn không đánh số trước con."""
    out: dict[str, str] = {}
    for pid, group in children.items():
        row = by_id.get(pid)
        if row is None or row["kind"] not in ("clause", "article"):
            continue
        structural = [
            child["order"] for child in group if child["kind"] in ("clause", "item")
        ]
        first = min(structural, default=None)
        parts = [row["text"]]
        if first is not None:
            parts += [
                child["text"]
                for child in group
                if child["kind"] in ("content", "table")
                and child["order"] < first
                and _status_of_row(child, by_id, table)[0] != STATUS_REPEALED
            ]
        out[pid] = "\n".join(part for part in parts if part)
    return out


def _first_owner(stream: DocStream, position: int) -> str:
    """Provision chứa ký tự đầu của cửa sổ (dòng không id lấy theo cha)."""
    for span in stream.spans:
        if span.end > position and span.owner:
            return span.owner
    raise WindowBuildError(
        f"{stream.doc_id}: không tìm được provision ở offset {position}"
    )


def _header(
    stream: DocStream,
    owner: dict,
    by_id: dict[str, dict],
    lead_ins: dict[str, str],
) -> str:
    """Nhãn văn bản + tiêu đề Điều + lời dẫn Khoản của provision đầu cửa sổ."""
    parts = [stream.label]
    article = _ancestor(owner, "article", by_id)
    clause = _ancestor(owner, "clause", by_id)
    if article is not None:
        parts.append(article["text"])
    if clause is not None:
        parts.append(lead_ins.get(clause["id"], clause["text"]))
    return "\n".join(part for part in parts if part)


def _coverage(stream: DocStream, start: int, end: int) -> tuple[list[list], list[str]]:
    """Bản đồ phủ tại chỗ cắt: `[[provision_id, extent_start, extent_end]]`.

    Entry là **span text của provision** (dòng của nó + content/table con), không
    phải phần giao với cửa sổ: phủ = giao(chunk span, extent) / (extent_end -
    extent_start). Dựng tại chỗ cắt nên content/table không id vẫn quy về provision
    cha, và chunk nằm giữa một bảng dài vẫn có provision để tính phủ.
    """
    spans: list[list] = []
    owners: list[str] = []
    for pid in sorted(stream.extents, key=lambda key: stream.extents[key][0]):
        extent_start, extent_end = stream.extents[pid]
        if extent_end <= start or extent_start >= end:
            continue
        spans.append([pid, extent_start, extent_end])
        owners.append(pid)
    return spans, owners


def _window_status(
    owners: list[str],
    status: dict[str, tuple[str, tuple[str, ...]]],
) -> tuple[str, list[str]]:
    rank = {STATUS_LIVE: 0, STATUS_AMENDED: 1, STATUS_REPEALED: 2}
    worst = STATUS_LIVE
    via: list[str] = []
    for pid in owners:
        current, links = status.get(pid, (STATUS_LIVE, ()))
        if rank[current] > rank[worst]:
            worst = current
        for link in links:
            if link not in via:
                via.append(link)
    return worst, via


def _fit_plain_body(stream: DocStream, start_token: int, body_cap: int) -> int:
    """Số token thân lớn nhất để `count_tokens(thân)` ≤ 512 (A2/A3).

    Cắt đúng ranh giới token của text gốc nhưng **encode lại** đoạn cắt có thể ra
    thêm 1 token (token đầu mất ngữ cảnh dấu cách); vì vậy phải đo lại, không tin
    `body_cap`.
    """
    offsets = stream.tokens.offsets
    start = offsets[start_token][0]
    low, high = 1, body_cap
    while low < high:
        mid = (low + high + 1) // 2
        candidate = stream.text[start : offsets[start_token + mid - 1][1]]
        if count_tokens(candidate) <= WINDOW_TOKENS:
            low = mid
        else:
            high = mid - 1
    return low


def _fit_body(
    stream: DocStream,
    start_token: int,
    body_cap: int,
    header: str,
) -> int:
    """Số token thân lớn nhất để `header + "\\n" + thân` ≤ 512 token."""
    offsets = stream.tokens.offsets
    low, high = 1, body_cap
    start = offsets[start_token][0]
    if count_tokens(header + "\n" + stream.text[start : offsets[start_token][1]]) > (
        WINDOW_TOKENS
    ):
        raise WindowBuildError(
            f"{stream.doc_id}: header {count_tokens(header)} token không còn chỗ "
            f"cho thân trong {WINDOW_TOKENS} token"
        )
    while low < high:
        mid = (low + high + 1) // 2
        candidate = stream.text[start : offsets[start_token + mid - 1][1]]
        if count_tokens(header + "\n" + candidate) <= WINDOW_TOKENS:
            low = mid
        else:
            high = mid - 1
    return low


def _chunk_record(
    stream: DocStream,
    arm: Arm,
    start: int,
    end: int,
    header: str,
    pid: str,
    owner: dict,
    by_id: dict[str, dict],
    status: dict[str, tuple[str, tuple[str, ...]]],
) -> dict:
    body = stream.text[start:end]
    text = "\n".join(part for part in (header, body) if part)
    tokens = count_tokens(text)
    if tokens > MAX_LEN:
        raise WindowBuildError(
            f"{stream.doc_id}:w{start}-{end}: {tokens} token > max_len {MAX_LEN}"
        )
    spans, owners = _coverage(stream, start, end)
    worst, via = _window_status(owners, status)
    clause = _ancestor(owner, "clause", by_id)
    return {
        "chunk_id": f"{stream.doc_id}:w{start}-{end}",
        "provision_id": pid,
        "doc_id": stream.doc_id,
        "kind": owner["kind"],
        "part": None,
        "clause_id": clause["id"] if clause is not None else None,
        "chapter": owner.get("chapter"),
        "chapter_title": owner.get("chapter_title"),
        "section": owner.get("section"),
        "section_title": owner.get("section_title"),
        "header": header,
        "body": body,
        "text": text,
        "n_tokens": tokens,
        "footnotes": [],
        "status": worst,
        "via": via,
        "repealed_payload": [],
        "provision_spans": spans,
    }


def _cut_stream(
    stream: DocStream,
    arm: Arm,
    prepared: PreparedCorpus,
) -> list[dict]:
    offsets = stream.tokens.offsets
    total = len(offsets)
    if total == 0:
        return []
    chunks: list[dict] = []
    start_token = 0
    while start_token < total:
        base_end = min(start_token + BODY_TOKENS, total)
        start = offsets[start_token][0]
        pid = _first_owner(stream, start)
        owner_row = prepared.rows_by_id[pid]
        header = (
            _header(stream, owner_row, prepared.rows_by_id, prepared.lead_ins)
            if arm.header
            else ""
        )
        body_cap = base_end - start_token
        if arm.header_in_budget:
            body_tokens = _fit_body(stream, start_token, body_cap, header)
        else:
            body_tokens = _fit_plain_body(stream, start_token, body_cap)
        reaches_end = start_token + body_tokens >= total
        end = offsets[start_token + body_tokens - 1][1]
        chunks.append(
            _chunk_record(
                stream,
                arm,
                start,
                end,
                header,
                pid,
                owner_row,
                prepared.rows_by_id,
                prepared.status,
            )
        )
        if reaches_end:
            break
        start_token += max(1, body_tokens - OVERLAP_TOKENS)
    return chunks


def _count_cached(
    text: str, start: int, end: int, cache: dict[tuple[int, int], int]
) -> int:
    key = (start, end)
    if key not in cache:
        cache[key] = count_tokens(text[start:end])
    return cache[key]


def _halve(
    text: str,
    start: int,
    end: int,
    budget: int,
    cache: dict[tuple[int, int], int],
    out: list[tuple[int, int]],
) -> None:
    """Chia đôi theo ký tự cho tới khi vừa trần (đường dự phòng cuối của A5/A6)."""
    if _count_cached(text, start, end, cache) <= budget or end - start <= 1:
        out.append((start, end))
        return
    mid = (start + end) // 2
    _halve(text, start, mid, budget, cache, out)
    _halve(text, mid, end, budget, cache, out)


def _recursive_spans(body: str, budget: int) -> list[tuple[int, int]]:
    """Ranh giới cắt của A5: tách đệ quy theo `SEPARATORS`, hết dấu thì chia đôi."""
    cache: dict[tuple[int, int], int] = {}
    pieces: list[tuple[int, int]] = []

    def split(start: int, end: int, depth: int) -> None:
        if _count_cached(body, start, end, cache) <= budget:
            pieces.append((start, end))
            return
        if depth >= len(SEPARATORS):
            _halve(body, start, end, budget, cache, pieces)
            return
        separator = SEPARATORS[depth]
        cuts: list[tuple[int, int]] = []
        cursor = start
        while True:
            index = body.find(separator, cursor, end)
            if index < 0:
                break
            cuts.append((cursor, index + len(separator)))
            cursor = index + len(separator)
        if not cuts:
            split(start, end, depth + 1)
            return
        if cursor < end:
            cuts.append((cursor, end))
        for piece_start, piece_end in cuts:
            split(piece_start, piece_end, depth + 1)

    split(0, len(body), 0)
    return pieces


def _semantic_sentences(text: str) -> list[tuple[int, int]]:
    r"""Ranh giới **câu thô** của A7 — cùng luật câu với `chunker.sentence_pieces`.

    Cùng luật với A6 (ADR-0033 addendum B4): cắt sau `[.;:]` **chỉ khi** có `\s+` theo
    sau và ký tự kế tiếp là chữ hoa, chữ số, hoặc một trong `“‘"'(`. Không gom, không
    chia đôi: A7 nhúng **từng câu** nên đây là đơn vị nhúng, không phải đơn vị chunk.
    """
    sentences: list[tuple[int, int]] = []
    start = 0
    for match in _SENTENCE_BOUNDARY.finditer(text):
        end = match.end()
        following = text[end : end + 1]
        if following and (
            following.isupper()
            or following.isdigit()
            or following in _SENTENCE_OPENERS
        ):
            sentences.append((start, end))
            start = end
    if start < len(text):
        sentences.append((start, len(text)))
    return sentences


def _fit_pieces(
    text: str,
    spans: list[tuple[int, int]],
    budget: int,
    cache: dict[tuple[int, int], int],
    halved: list[tuple[tuple[int, int], list[tuple[int, int]]]] | None = None,
) -> list[tuple[int, int]]:
    """Mảnh vừa trần: giữ nguyên mảnh vừa, mảnh quá cỡ đi qua `_halve`.

    `halved` (tuỳ chọn) nhận lại đúng những mảnh bị chia đôi — chỉ để **báo cáo**
    tỷ lệ cắt giữa từ, không đổi ranh giới cắt.
    """
    pieces: list[tuple[int, int]] = []
    for start, end in spans:
        if _count_cached(text, start, end, cache) <= budget:
            pieces.append((start, end))
            continue
        before = len(pieces)
        _halve(text, start, end, budget, cache, pieces)
        if halved is not None:
            halved.append(((start, end), pieces[before:]))
    return pieces


def _sentence_spans(body: str, budget: int) -> list[tuple[int, int]]:
    """Ranh giới cắt của A6 — cùng luật câu với `chunker.sentence_pieces`."""
    cache: dict[tuple[int, int], int] = {}
    return _fit_pieces(body, _semantic_sentences(body), budget, cache)


def _pack(
    body: str, spans: list[tuple[int, int]], budget: int
) -> list[tuple[int, int]]:
    """Gom các mảnh liền kề tới `budget` token, không vượt trần."""
    cache: dict[tuple[int, int], int] = {}
    packed: list[tuple[int, int]] = []
    current: tuple[int, int] | None = None
    total = 0
    for start, end in spans:
        tokens = _count_cached(body, start, end, cache)
        if current is not None and total + tokens <= budget:
            current = (current[0], end)
            total += tokens
            continue
        if current is not None:
            packed.append(current)
        current = (start, end)
        total = tokens
    if current is not None:
        packed.append(current)
    return packed


@dataclass(frozen=True)
class LeafUnit:
    """Một con của A8: lá provision, hoặc đoạn kết của cha (`part="tail"`).

    `owner` là provision mà con **thuộc về** (lá, hoặc cha của đoạn kết); `start`/`end`
    là span ký tự của nó trong text nối của văn bản nên `provision_spans` và `chunk_id`
    vẫn dựng được bằng đường của arm cửa sổ (ADR-0033 addendum B2).
    """

    owner: dict
    start: int
    end: int
    part: str | None


def _leaf_units(stream: DocStream, prepared: PreparedCorpus) -> list[LeafUnit]:
    """Các con của A8 theo thứ tự tài liệu: lá (Điểm/Khoản/Điều) + đoạn kết của cha.

    Con = lá provision (Điểm nếu có, không thì Khoản; Điều khi Điều không có Khoản/Điểm
    con). Đoạn `content`/`table` nằm **sau** con cấu trúc cuối không thuộc lá nào nên
    thành con riêng `part="tail"` — cùng cách A0 sinh `#tail`, để không mất chữ.
    """
    children: dict[str, list[dict]] = defaultdict(list)
    for span in stream.spans:
        parent = span.row.get("parent")
        if parent:
            children[parent].append(span.row)
    for group in children.values():
        group.sort(key=lambda row: row["order"])
    span_of = {(span.row["doc_id"], span.row["order"]): span for span in stream.spans}
    live = {span.row["id"] for span in stream.spans if span.row.get("id")}
    units: list[LeafUnit] = []

    def walk(row: dict) -> None:
        group = children.get(row["id"] or "", [])
        structural = [child for child in group if child["kind"] in ("clause", "item")]
        if structural:
            for child in structural:
                walk(child)
            last = max(child["order"] for child in structural)
            tail = [
                child
                for child in group
                if child["kind"] in ("content", "table") and child["order"] > last
            ]
            if tail:
                units.append(
                    LeafUnit(
                        row,
                        span_of[(row["doc_id"], tail[0]["order"])].start,
                        span_of[(row["doc_id"], tail[-1]["order"])].end,
                        "tail",
                    )
                )
            return
        start, end = stream.extents[row["id"]]
        units.append(LeafUnit(row, start, end, None))

    for span in stream.spans:
        row = span.row
        if row["kind"] not in ("article", "clause", "item"):
            continue
        if row.get("parent") in live:
            continue
        walk(row)
    return units


def _lead_rest(node_id: str, text: str, lead_ins: dict[str, str]) -> str:
    """Phần Lời dẫn của `node_id` **sau** text của chính nó (đoạn không đánh số)."""
    lead = lead_ins.get(node_id, text)
    if not lead.startswith(text):
        return ""
    return lead[len(text) :].strip("\n")


def _leaf_header(stream: DocStream, unit: LeafUnit, prepared: PreparedCorpus) -> str:
    """Header của một con A8 — cùng luật header của A0 (ADR-0016, addendum B3).

    Nhãn văn bản + tiêu đề Điều + đoạn không đánh số trước Khoản đầu + lời dẫn Khoản.
    Text của **chính** provision gốc không vào header khi nó là phần thân (lá), nhưng
    vào header khi thân là đoạn kết (`part="tail"`), nhờ vậy không lặp và không mất chữ.
    """
    row = unit.owner
    by_id = prepared.rows_by_id
    parts = [stream.label]
    article = row if row["kind"] == "article" else _ancestor(row, "article", by_id)
    if article is not None and article is not row:
        parts.append(article["text"])
        rest = _lead_rest(article["id"], article["text"], prepared.lead_ins)
        if rest:
            parts.append(rest)
    if row["kind"] == "clause" and unit.part == "tail":
        parts.append(prepared.lead_ins.get(row["id"], row["text"]))
    if row["kind"] == "item":
        clause = _ancestor(row, "clause", by_id)
        if clause is not None:
            parts.append(prepared.lead_ins.get(clause["id"], clause["text"]))
    return "\n".join(part for part in parts if part)


def _leaf_links(row: dict, by_id: dict[str, dict]) -> tuple[str | None, str | None]:
    """`(parent_id, root_id)`: Khoản gần nhất (chính lá nếu nó là Khoản) và Điều."""
    article = row if row["kind"] == "article" else _ancestor(row, "article", by_id)
    clause = row if row["kind"] == "clause" else _ancestor(row, "clause", by_id)
    root_id = article["id"] if article is not None else None
    parent_id = clause["id"] if clause is not None else root_id
    return parent_id, root_id


# Dòng mở đầu một khoản **được trích dẫn** bên trong một lá ("1. …"), cùng regex của
# `chunker._QUOTED_CLAUSE` nhưng tìm theo dòng trong một đoạn văn bản dài.
_QUOTED_CLAUSE_LINE = re.compile(_QUOTED_CLAUSE.pattern, re.MULTILINE)
_WORD = re.compile(r"\S+")


def _clause_units(text: str, start: int, end: int) -> list[tuple[int, int]]:
    """Đơn vị tách đầu tiên của lá quá cỡ: ranh giới khoản được trích dẫn (như A0)."""
    units: list[tuple[int, int]] = []
    cursor = start
    for match in _QUOTED_CLAUSE_LINE.finditer(text, start, end):
        if match.start() > cursor:
            units.append((cursor, match.start()))
            cursor = match.start()
    units.append((cursor, end))
    return units


def _word_spans(text: str, start: int, end: int, fits) -> list[tuple[int, int]]:
    """Cắt theo từ khi một câu vẫn quá trần (cùng luật `chunker._word_pieces`)."""
    spans: list[tuple[int, int]] = []
    current: tuple[int, int] | None = None
    for match in _WORD.finditer(text, start, end):
        word = (start + match.start(), start + match.end())
        if current is None:
            current = word
            continue
        if fits(current[0], word[1]):
            current = (current[0], word[1])
            continue
        spans.append(current)
        current = word
    if current is not None:
        spans.append(current)
    return spans


def _split_span(
    text: str, start: int, end: int, header: str, budget: int
) -> list[tuple[int, int]]:
    """Tách một con quá trần theo đúng luật `chunker.split_oversized`: khoản → câu → từ.

    `fits` đo **cả header** (trần 768 của A8) nên không phụ thuộc phép cộng token gần
    đúng: mọi mảnh trả về đều thoả `count_tokens(header + "\\n" + mảnh) <= budget`.
    """
    if count_tokens(header) >= budget:
        raise WindowBuildError(
            f"header {count_tokens(header)} token không còn chỗ cho thân "
            f"trong {budget} token"
        )
    cache: dict[tuple[int, int], int] = {}

    def fits(first: int, last: int) -> bool:
        key = (first, last)
        if key not in cache:
            cache[key] = count_tokens(
                "\n".join(part for part in (header, text[first:last]) if part)
            )
        return cache[key] <= budget

    pieces: list[tuple[int, int]] = []
    for unit_start, unit_end in _clause_units(text, start, end):
        if fits(unit_start, unit_end):
            pieces.append((unit_start, unit_end))
            continue
        cursor = unit_start
        for match in _SENTENCE_BOUNDARY.finditer(text, unit_start, unit_end):
            stop = match.end()
            following = text[stop : stop + 1]
            if not following or not (
                following.isupper()
                or following.isdigit()
                or following in _SENTENCE_OPENERS
            ):
                continue
            pieces.extend(
                [(cursor, stop)]
                if fits(cursor, stop)
                else _word_spans(text, cursor, stop, fits)
            )
            cursor = stop
        if cursor < unit_end:
            pieces.extend(
                [(cursor, unit_end)]
                if fits(cursor, unit_end)
                else _word_spans(text, cursor, unit_end, fits)
            )
    spans: list[tuple[int, int]] = []
    current: tuple[int, int] | None = None
    for piece_start, piece_end in pieces:
        if current is not None and fits(current[0], piece_end):
            current = (current[0], piece_end)
            continue
        if current is not None:
            spans.append(current)
        current = (piece_start, piece_end)
    if current is not None:
        spans.append(current)
    return spans


def read_semantic(path: Path) -> dict[str, dict]:
    """Đọc `sentences.jsonl` của A7: ranh giới câu + khoảng cách cặp câu liền kề.

    Mỗi dòng = một văn bản, `distances[i]` là `1 − cos(câu i, câu i+1)`. Số khoảng
    cách phải bằng **số câu − 1** ⇒ không có cặp nào vắt qua ranh giới `doc_id`
    (ADR-0033 addendum B9); lệch là abort chứ không cắt bừa.
    """
    semantic: dict[str, dict] = {}
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        record = json.loads(line)
        doc_id = record["doc_id"]
        spans = [(int(start), int(end)) for start, end in record["spans"]]
        distances = [float(value) for value in record["distances"]]
        if len(distances) != len(spans) - 1:
            raise WindowBuildError(
                f"A7 {doc_id} (dòng {number}): {len(distances)} khoảng cách cho "
                f"{len(spans)} câu, phải bằng số câu − 1 (chỉ cặp trong cùng văn bản)"
            )
        semantic[doc_id] = {"spans": spans, "distances": distances}
    if not semantic:
        raise WindowBuildError(f"A7: {path} không có văn bản nào")
    return semantic


def _semantic_flags(
    semantic: dict[str, dict], q: float = SEMANTIC_Q
) -> tuple[dict[str, list[bool]], float]:
    """Cắt sau câu i khi `1 − cos(câu i, câu i+1) ≥ Q90` (ADR-0033 addendum B9).

    Q90 = `percentile` nội suy tuyến tính trên **toàn bộ** khoảng cách cặp câu liền kề
    trong cùng `doc_id` của cả corpus (một ngưỡng chung, không phải Q90 riêng từng
    văn bản). Trả về cờ cắt theo từng văn bản + ngưỡng đã dùng để ghi vào report.
    """
    distances = [value for doc in semantic.values() for value in doc["distances"]]
    if not distances:
        raise WindowBuildError("A7: không có khoảng cách cặp câu nào để lấy Q90")
    threshold = percentile(distances, q)
    flags = {
        doc_id: [value >= threshold for value in doc["distances"]]
        for doc_id, doc in semantic.items()
    }
    return flags, threshold


def _semantic_spans(
    stream: DocStream,
    doc_semantic: dict,
    flags: list[bool],
    budget: int = WINDOW_TOKENS,
) -> list[tuple[int, int]]:
    """Gom các câu **giữa hai điểm cắt** tới `budget` token; câu quá cỡ chia đôi.

    Cắt ở cuối câu i khi `flags[i]`, và luôn cắt ở cuối câu cuối cùng ⇒ mọi câu vào
    đúng một đoạn. Mỗi đoạn được gom **riêng**: gom chung cả văn bản rồi mới cắt thì
    điểm cắt của Q90 thành vô nghĩa (kết quả sẽ trùng A6). Không vắt qua `doc_id` vì
    `stream` chỉ chứa text của một văn bản.
    """
    text = stream.text
    spans = [(int(start), int(end)) for start, end in doc_semantic["spans"]]
    if len(flags) != len(spans) - 1:
        raise WindowBuildError(
            f"A7 {stream.doc_id}: {len(flags)} cờ cắt cho {len(spans)} câu"
        )
    cache: dict[tuple[int, int], int] = {}
    out: list[tuple[int, int]] = []
    segment: list[tuple[int, int]] = []
    for index, span in enumerate(spans):
        segment.append(span)
        if index == len(spans) - 1 or flags[index]:
            out.extend(_pack(text, _fit_pieces(text, segment, budget, cache), budget))
            segment = []
    return out


def _strategy_spans(
    stream: DocStream, arm: Arm, prepared: PreparedCorpus
) -> list[tuple[int, int]]:
    """Cặp offset ký tự của từng chunk theo chiến lược của arm (ADR-0033)."""
    offsets = stream.tokens.offsets
    total = len(offsets)
    if total == 0:
        return []
    if arm.strategy == "fixed":
        spans: list[tuple[int, int]] = []
        for start_token in range(0, total, WINDOW_TOKENS):
            last = min(start_token + WINDOW_TOKENS, total)
            spans.append((offsets[start_token][0], offsets[last - 1][1]))
        return spans
    if arm.strategy == "recursive":
        return _pack(
            stream.text, _recursive_spans(stream.text, WINDOW_TOKENS), WINDOW_TOKENS
        )
    if arm.strategy == "sentence":
        return _pack(
            stream.text, _sentence_spans(stream.text, WINDOW_TOKENS), WINDOW_TOKENS
        )
    if arm.strategy == "semantic":
        if not prepared.semantic:
            raise WindowBuildError(
                f"{arm.name}: thiếu --semantic <sentences.jsonl> "
                "(dựng bằng scripts/build_semantic_boundaries.py)"
            )
        doc_semantic = prepared.semantic.get(stream.doc_id)
        if doc_semantic is None:
            raise WindowBuildError(
                f"{arm.name} {stream.doc_id}: không có ranh giới câu trong --semantic"
            )
        flags, _threshold = _semantic_flags(prepared.semantic)
        return _semantic_spans(stream, doc_semantic, flags[stream.doc_id])
    raise WindowBuildError(f"{arm.name}: chiến lược cắt {arm.strategy!r} chưa hỗ trợ")


def _cut_by_spans(
    stream: DocStream,
    arm: Arm,
    prepared: PreparedCorpus,
) -> list[dict]:
    """Cắt theo ranh giới của chiến lược, tái dùng `_chunk_record` của arm cửa sổ."""
    chunks: list[dict] = []
    for start, end in _strategy_spans(stream, arm, prepared):
        pid = _first_owner(stream, start)
        if pid is None:
            raise WindowBuildError(
                f"{stream.doc_id}:w{start}-{end}: không rõ provision chủ"
            )
        owner_row = prepared.rows_by_id[pid]
        header = (
            _header(stream, owner_row, prepared.rows_by_id, prepared.lead_ins)
            if arm.header
            else ""
        )
        chunks.append(
            _chunk_record(
                stream,
                arm,
                start,
                end,
                header,
                pid,
                owner_row,
                prepared.rows_by_id,
                prepared.status,
            )
        )
    return chunks


def _cut_leaves(
    stream: DocStream,
    arm: Arm,
    prepared: PreparedCorpus,
) -> list[dict]:
    """Một chunk cho mỗi con A8; con quá 768 token (cả header) tách theo luật chunker.

    Mọi chunk mang `parent_id` (Khoản) + `root_id` (Điều) của lá gốc, kể cả các mảnh
    của một lá bị tách (ADR-0033 addendum B3) ⇒ khử trùng theo parent ở tầng đo vẫn
    gom đúng về một đơn vị.
    """
    chunks: list[dict] = []
    for unit in _leaf_units(stream, prepared):
        owner = unit.owner
        pid = owner["id"]
        header = _leaf_header(stream, unit, prepared)
        body = stream.text[unit.start : unit.end]
        full = "\n".join(part for part in (header, body) if part)
        spans = (
            [(unit.start, unit.end)]
            if count_tokens(full) <= LEAF_TOKENS
            else _split_span(stream.text, unit.start, unit.end, header, LEAF_TOKENS)
        )
        parent_id, root_id = _leaf_links(owner, prepared.rows_by_id)
        part = unit.part if len(spans) == 1 else "split"
        for start, end in spans:
            record = _chunk_record(
                stream,
                arm,
                start,
                end,
                header,
                pid,
                owner,
                prepared.rows_by_id,
                prepared.status,
            )
            record["part"] = part
            record["parent_id"] = parent_id
            record["root_id"] = root_id
            chunks.append(record)
    return chunks


def build_arm(prepared: PreparedCorpus, arm: Arm) -> list[dict]:
    """Dựng toàn bộ chunk của một arm từ các stream đã chuẩn bị."""
    chunks: list[dict] = []
    if arm.strategy == "leaf":
        cut = _cut_leaves
    elif arm.strategy == "window":
        cut = _cut_stream
    else:
        cut = _cut_by_spans
    for doc_id in sorted(prepared.streams):
        chunks.extend(cut(prepared.streams[doc_id], arm, prepared))
    if not chunks:
        raise WindowBuildError(f"{arm.name}: không dựng được chunk nào")
    empty = [chunk["chunk_id"] for chunk in chunks if not chunk["provision_spans"]]
    if empty:
        raise WindowBuildError(
            f"ABORT {arm.name}: {len(empty)} chunk phủ 0 provision "
            f"(ví dụ {empty[:5]}); mục hạng rỗng vẫn chiếm suất hạng"
        )
    return chunks


def _money_numbers(text: str) -> list[LegalNumber]:
    return [number for number in extract_legal_numbers(text) if number.unit == "đồng"]


def _money_keys(text: str) -> set[tuple[str, str]]:
    return {(number.value, number.unit) for number in _money_numbers(text)}


def _clause_carriers_a0(
    clause_id: str,
    items: list[dict],
    prepared: PreparedCorpus,
    chunks_by_pid: dict[str, list[int]],
    chunks: list[dict],
) -> list[int]:
    """Chunk A0 mang Khoản (hoặc Điểm con) — nơi con số tiền phải còn xuất hiện.

    Chunk gốc Khoản `#tail` chỉ có phần đuôi nên không mang Điểm; chunk gốc Điều
    chứa cả cây con nên vẫn là nơi mang Điểm.
    """
    carriers = set(chunks_by_pid.get(clause_id, []))
    if items:
        carriers = {index for index in carriers if chunks[index].get("part") != "tail"}
    for item in items:
        carriers.update(chunks_by_pid.get(item["id"], []))
    current = prepared.rows_by_id.get(clause_id, {}).get("parent")
    while current:
        carriers.update(chunks_by_pid.get(current, []))
        current = prepared.rows_by_id.get(current, {}).get("parent")
    return sorted(carriers)


def _diagnose_a0(chunks: list[dict], prepared: PreparedCorpus) -> dict:
    by_pid: dict[str, list[int]] = defaultdict(list)
    for index, chunk in enumerate(chunks):
        by_pid[chunk["provision_id"]].append(index)
    money_keys = [_money_keys(chunk["text"]) for chunk in chunks]

    cat = sum(1 for chunk in chunks if chunk.get("part") == "split")
    missing = 0
    for chunk in chunks:
        root = prepared.rows_by_id.get(chunk["provision_id"])
        if root is None or chunk.get("part") == "tail":
            items: list[dict] = []
        elif chunk.get("part") == "split":
            items = [root] if root["kind"] == "item" else []
        else:
            items = [
                prepared.rows_by_id[pid]
                for pid in _subtree_ids(root["id"], prepared.children)
                if prepared.rows_by_id[pid]["kind"] == "item"
                and pid not in prepared.repealed
            ]
        for item in items:
            clause = _ancestor(item, "clause", prepared.rows_by_id)
            if clause is not None and clause["text"] not in chunk["text"]:
                missing += 1
                break

    total_money = 0
    kept_money = 0
    for clause_id, row in prepared.rows_by_id.items():
        if row["kind"] != "clause" or clause_id in prepared.repealed:
            continue
        if not row.get("index", True):
            continue
        items = [
            prepared.rows_by_id[pid]
            for pid in _subtree_ids(clause_id, prepared.children)
            if prepared.rows_by_id[pid]["kind"] == "item"
            and pid not in prepared.repealed
        ]
        repeated = {key for item in items for key in _money_keys(item["text"])}
        candidates = [
            number
            for number in _money_numbers(row["text"])
            if (number.value, number.unit) not in repeated
        ]
        if not candidates:
            continue
        carriers = _clause_carriers_a0(clause_id, items, prepared, by_pid, chunks)
        for number in candidates:
            total_money += 1
            prefix = row["text"][: number.end]
            if any(
                prefix in chunks[index]["text"]
                and (number.value, number.unit) in money_keys[index]
                for index in carriers
            ):
                kept_money += 1
    return {
        "cat_provision": _ratio(cat, len(chunks)),
        "missing_lead_in": _ratio(missing, len(chunks)),
        "money_total": total_money,
        "money_kept": kept_money,
        "money_kept_ratio": _ratio(kept_money, total_money),
    }


def _chunk_span(chunk: dict) -> tuple[int, int]:
    """Cặp offset trong `chunk_id` tất định `<doc_id>:w<start>-<end>`."""
    _doc_id, separator, raw = chunk["chunk_id"].partition(":w")
    if not separator:
        raise WindowBuildError(
            f"chunk_id không đúng dạng w<start>-<end>: {chunk['chunk_id']}"
        )
    start, _, end = raw.partition("-")
    return int(start), int(end)


def _diagnose_windows(chunks: list[dict], prepared: PreparedCorpus) -> dict:
    cat = 0
    missing = 0
    item_carriers: dict[str, list[int]] = defaultdict(list)
    clause_carriers: dict[str, list[int]] = defaultdict(list)
    money_keys: list[set[tuple[str, str]]] = []
    for index, chunk in enumerate(chunks):
        money_keys.append(_money_keys(chunk["text"]))
        chunk_start, chunk_end = _chunk_span(chunk)
        partial = False
        for pid, start, end in chunk["provision_spans"]:
            overlap = min(chunk_end, end) - max(chunk_start, start)
            if overlap < end - start:
                partial = True
            row = prepared.rows_by_id[pid]
            if row["kind"] == "item":
                clause = _ancestor(row, "clause", prepared.rows_by_id)
                if clause is not None:
                    item_carriers[clause["id"]].append(index)
            elif row["kind"] == "clause":
                clause_carriers[pid].append(index)
        if partial:
            cat += 1
        for pid, _start, _end in chunk["provision_spans"]:
            row = prepared.rows_by_id[pid]
            if row["kind"] != "item":
                continue
            clause = _ancestor(row, "clause", prepared.rows_by_id)
            if clause is not None and clause["text"] not in chunk["text"]:
                missing += 1
                break

    total_money = 0
    kept_money = 0
    for clause_id, row in prepared.rows_by_id.items():
        if row["kind"] != "clause" or clause_id in prepared.repealed:
            continue
        if not row.get("index", True):
            continue
        items = [
            prepared.rows_by_id[pid]
            for pid in _subtree_ids(clause_id, prepared.children)
            if prepared.rows_by_id[pid]["kind"] == "item"
            and pid not in prepared.repealed
        ]
        repeated = {key for item in items for key in _money_keys(item["text"])}
        candidates = [
            number
            for number in _money_numbers(row["text"])
            if (number.value, number.unit) not in repeated
        ]
        carriers = (
            item_carriers.get(clause_id, [])
            if items
            else clause_carriers.get(clause_id, [])
        )
        for number in candidates:
            total_money += 1
            prefix = row["text"][: number.end]
            if any(
                prefix in chunks[index]["text"]
                and (number.value, number.unit) in money_keys[index]
                for index in carriers
            ):
                kept_money += 1
    return {
        "cat_provision": _ratio(cat, len(chunks)),
        "missing_lead_in": _ratio(missing, len(chunks)),
        "money_total": total_money,
        "money_kept": kept_money,
        "money_kept_ratio": _ratio(kept_money, total_money),
    }


def _quantile(values: list[int], fraction: float) -> int:
    """Phân vị theo index (cùng công thức `chunk_stats`) cho các bộ đếm nhỏ."""
    ordered = sorted(values)
    if not ordered:
        return 0
    return ordered[min(len(ordered) - 1, int(round(fraction * (len(ordered) - 1))))]


def _diagnose_leaves(chunks: list[dict], prepared: PreparedCorpus) -> dict:
    """Parent-Child Coverage của ADR-0033 §4: lá có parent/root hợp lệ + lá mỗi parent.

    Đo **trên artifact** (không phải trên lượt truy hồi): phần "% parent có ≥ 1 lá được
    truy hồi" đọc ở tầng đo nên in trong báo cáo đo, không lặp ở đây.
    """
    parents = Counter(
        chunk["parent_id"] for chunk in chunks if chunk.get("parent_id")
    )
    per_parent = list(parents.values())
    return {
        "parent_coverage": _ratio(
            sum(1 for chunk in chunks if chunk.get("parent_id") in prepared.rows_by_id),
            len(chunks),
        ),
        "root_coverage": _ratio(
            sum(1 for chunk in chunks if chunk.get("root_id") in prepared.rows_by_id),
            len(chunks),
        ),
        "parents": len(parents),
        "leaves_per_parent": {
            "median": _quantile(per_parent, 0.5),
            "p90": _quantile(per_parent, 0.9),
            "max": max(per_parent, default=0),
        },
        "split_parts": sum(1 for chunk in chunks if chunk.get("part") == "split"),
        "tails": sum(1 for chunk in chunks if chunk.get("part") == "tail"),
    }


def _diagnose_semantic(chunks: list[dict], prepared: PreparedCorpus) -> dict:
    """A7: ngưỡng Q90 đã dùng + số mảnh phải chia đôi và tỷ lệ cắt **giữa từ**.

    "Cắt giữa từ" là hệ quả **được đăng ký** của `_halve` (ADR-0033 addendum B4),
    nhưng chương trích cần con số: đếm ranh giới của các mảnh chia đôi mà hai bên
    đều không phải khoảng trắng. Đo trên đúng những câu đã đi qua `_fit_pieces`,
    không suy từ chunk cuối (mảnh chia đôi bị gom chung với câu bên cạnh).
    """
    if not prepared.semantic:
        raise WindowBuildError("A7: thiếu --semantic để chẩn đoán")
    _flags, threshold = _semantic_flags(prepared.semantic)
    halved: list[tuple[tuple[int, int], list[tuple[int, int]]]] = []
    per_doc: list[tuple[str, list[tuple[tuple[int, int], list[tuple[int, int]]]]]] = []
    sentences = 0
    for doc_id in sorted(prepared.semantic):
        stream = prepared.streams.get(doc_id)
        if stream is None:
            continue
        spans = [
            (int(start), int(end))
            for start, end in prepared.semantic[doc_id]["spans"]
        ]
        sentences += len(spans)
        cache: dict[tuple[int, int], int] = {}
        doc_halved: list[tuple[tuple[int, int], list[tuple[int, int]]]] = []
        _fit_pieces(stream.text, spans, WINDOW_TOKENS, cache, doc_halved)
        per_doc.append((doc_id, doc_halved))
        halved.extend(doc_halved)
    mid_word = 0
    boundaries = 0
    halved_parts = 0
    for doc_id, doc_halved in per_doc:
        text = prepared.streams[doc_id].text
        for _sentence, pieces in doc_halved:
            halved_parts += len(pieces)
            for position in (end for _start, end in pieces[:-1]):
                boundaries += 1
                before = text[position - 1 : position]
                after = text[position : position + 1]
                if before and after and not before.isspace() and not after.isspace():
                    mid_word += 1
    return {
        "semantic_q": SEMANTIC_Q,
        "semantic_threshold": round(threshold, 6),
        "sentences": sentences,
        "halved_sentences": len(halved),
        "halved_parts": halved_parts,
        "mid_word_cuts": mid_word,
        "mid_word_ratio": _ratio(mid_word, boundaries),
    }


def _diagnostics_of(name: str, chunks: list[dict], prepared: PreparedCorpus) -> dict:
    """Chẩn đoán biên của một arm; A8 báo thêm Parent-Child Coverage, A7 ngưỡng Q90."""
    diagnostics = _diagnose_windows(chunks, prepared)
    if ARMS[name].strategy == "leaf":
        diagnostics |= _diagnose_leaves(chunks, prepared)
    if ARMS[name].strategy == "semantic":
        diagnostics |= _diagnose_semantic(chunks, prepared)
    return diagnostics


def _ratio(numerator: int, denominator: int) -> float:
    return round(numerator / denominator, 6) if denominator else 0.0


def _arm_report(arm: Arm, chunks: list[dict], diagnostics: dict) -> dict:
    stats = chunk_stats(chunks)
    return {
        "arm": arm.name,
        "strategy": arm.strategy,
        "header": arm.header,
        "header_in_budget": arm.header_in_budget,
        "chunks": len(chunks),
        "tokens": {
            "median": stats.get("median", 0),
            "p90": stats.get("p90", 0),
            "p99": stats.get("p99", 0),
            "max": stats.get("max", 0),
            "sum": sum(chunk["n_tokens"] for chunk in chunks),
        },
        "over_512": sum(1 for chunk in chunks if chunk["n_tokens"] > 512),
        "zero_coverage": 0,
        **diagnostics,
    }


def _content_table_check(prepared: PreparedCorpus, arms: dict[str, list[dict]]) -> dict:
    """Dòng content/table A0 index phải có chỗ trong text của mỗi arm."""
    all_rows = prepared.all_rows
    content_rows = [
        row for row in all_rows if row["kind"] in ("content", "table") and row["text"]
    ]
    a0_text = "\n".join(chunk["text"] for chunk in prepared.a0_chunks)
    in_a0 = sum(
        1
        for row in all_rows
        if row["kind"] in ("content", "table")
        and row["text"]
        and row["text"] in a0_text
    )
    a0_by_doc: dict[str, list[str]] = defaultdict(list)
    for chunk in prepared.a0_chunks:
        a0_by_doc[chunk["doc_id"]].append(chunk["text"])
    a0_same_doc = sum(
        1
        for row in content_rows
        if row.get("index", True)
        and any(row["text"] in text for text in a0_by_doc.get(row["doc_id"], []))
    )
    span_of = {
        (stream.doc_id, span.row["order"]): span
        for stream in prepared.streams.values()
        for span in stream.spans
    }
    coverage: dict[str, int] = {}
    for name, chunks in arms.items():
        intervals: dict[str, list[tuple[int, int]]] = defaultdict(list)
        for chunk in chunks:
            intervals[chunk["doc_id"]].append(_chunk_span(chunk))
        merged: dict[str, list[tuple[int, int]]] = {}
        for doc_id, spans in intervals.items():
            spans.sort()
            out: list[tuple[int, int]] = []
            for start, end in spans:
                if out and start <= out[-1][1]:
                    out[-1] = (out[-1][0], max(out[-1][1], end))
                else:
                    out.append((start, end))
            merged[doc_id] = out

        def covered(doc_id: str, start: int, end: int) -> bool:
            return any(a <= start and end <= b for a, b in merged.get(doc_id, []))

        kept = 0
        for row in content_rows:
            if not row.get("index", True):
                continue
            span = span_of.get((row["doc_id"], row["order"]))
            if span is None:
                continue
            if covered(span.row["doc_id"], span.start, span.end):
                kept += 1
        coverage[name] = kept
    return {
        "rows_total": sum(
            1 for row in all_rows if row["kind"] in ("content", "table") and row["text"]
        ),
        "rows_in_a0": in_a0,
        "a0_rows_same_doc": a0_same_doc,
        "indexed_rows": sum(1 for row in content_rows if row.get("index", True)),
        "covered": coverage,
    }


def _write_meta(path: Path, corpus: dict) -> None:
    path.write_text(
        json.dumps(corpus, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _copy_shared(source: Path, target: Path) -> None:
    for name in SHARED_FILES:
        origin = source / name
        if origin.exists():
            shutil.copyfile(origin, target / name)


def _print_table(report: dict) -> None:
    print("arm   chunks  median  p90  max   cat%   missing%  money_kept")
    for name, row in report["arms"].items():
        money = (
            f"{row['money_kept']}/{row['money_total']} ({row['money_kept_ratio']:.4f})"
        )
        print(
            f"{name:<4} {row['chunks']:>6} {row['tokens']['median']:>7} "
            f"{row['tokens']['p90']:>5} {row['tokens']['max']:>4} "
            f"{row['cat_provision']:>6.4f} {row['missing_lead_in']:>8.4f}  {money}"
        )
    content = report["content_table"]
    print(
        f"content/table: {content['rows_in_a0']}/{content['rows_total']} dòng có "
        f"text trong A0 (global); index={content['indexed_rows']}; "
        f"A0 cùng văn bản={content['a0_rows_same_doc']}; "
        f"phủ đủ theo arm={content['covered']}"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--artifacts", type=Path, default=build.COMMITTED)
    parser.add_argument("--out", type=Path, default=Path("artifacts/p6-window"))
    parser.add_argument(
        "--arm",
        action="append",
        choices=sorted(ARMS),
        help="chỉ dựng arm này (mặc định: tất cả)",
    )
    parser.add_argument(
        "--semantic",
        type=Path,
        default=None,
        help="ranh giới câu + khoảng cách của A7 (sentences.jsonl)",
    )
    parser.add_argument("--built-at", default=date.today().isoformat())
    args = parser.parse_args(argv)

    try:
        digest = verify_provisions(args.artifacts / "provisions.jsonl")
    except WindowBuildError as exc:
        raise SystemExit(str(exc)) from exc

    rows = build.read_jsonl(args.artifacts / "provisions.jsonl")
    documents = {
        row["doc_id"]: row
        for row in build.read_jsonl(args.artifacts / "documents.jsonl")
    }
    prepared = build_corpus(rows, documents)

    a0_chunks, a0_code = read_chunks(args.artifacts / CHUNKS_FILENAME)
    if a0_code != CORPUS_CODE:
        raise SystemExit(
            f"ABORT: {CHUNKS_FILENAME} mang mã {a0_code!r} != {CORPUS_CODE!r}"
        )
    kept, status_stats = apply_status(a0_chunks, rows)
    if len(kept) != len(a0_chunks) or any(
        status_stats[key]
        for key in (
            "dropped_not_indexed_document",
            "dropped_repealed",
            "dropped_repealed_payload",
            "trimmed",
            "dropped_empty_after_trim",
        )
    ):
        raise SystemExit(
            "ABORT: chunks.jsonl A0 không phải artifact đã áp trạng thái "
            f"({status_stats})"
        )
    prepared.a0_chunks = a0_chunks

    names = args.arm or list(ARMS)
    if "A7" in names:
        if args.semantic is None:
            raise SystemExit(
                "ABORT: --arm A7 cần --semantic <sentences.jsonl> "
                "(dựng bằng scripts/build_semantic_boundaries.py)"
            )
        try:
            prepared.semantic = read_semantic(args.semantic)
        except WindowBuildError as exc:
            raise SystemExit(f"ABORT: {exc}") from exc
    arms: dict[str, list[dict]] = {}
    for name in names:
        arms[name] = build_arm(prepared, ARMS[name])

    report = {
        "corpus": CORPUS_CODE,
        "provisions_sha256": digest,
        "built_at": args.built_at,
        "window": {"tokens": WINDOW_TOKENS, "overlap": OVERLAP_TOKENS},
        "arms": {
            "A0": {
                "arm": "A0",
                "chunks": len(a0_chunks),
                "tokens": {
                    key: value
                    for key, value in chunk_stats(a0_chunks).items()
                    if key in ("median", "p90", "p99", "max")
                }
                | {"sum": sum(chunk["n_tokens"] for chunk in a0_chunks)},
                "over_512": sum(1 for chunk in a0_chunks if chunk["n_tokens"] > 512),
                **_diagnose_a0(a0_chunks, prepared),
            },
            **{
                name: _arm_report(
                    ARMS[name], chunks, _diagnostics_of(name, chunks, prepared)
                )
                for name, chunks in arms.items()
            },
        },
        "content_table": _content_table_check(prepared, arms),
    }

    args.out.mkdir(parents=True, exist_ok=True)
    provisions_path = (args.artifacts / "provisions.jsonl").resolve()
    try:
        shown_path = provisions_path.relative_to(REPO_ROOT)
    except ValueError:
        shown_path = provisions_path
    corpus_meta = {
        "corpus": CORPUS_CODE,
        "provisions_sha256": digest,
        "provisions": shown_path.as_posix(),
        "built_at": args.built_at,
    }
    for name, chunks in arms.items():
        directory = args.out / name
        directory.mkdir(parents=True, exist_ok=True)
        _copy_shared(args.artifacts, directory)
        _write_meta(directory / METADATA_NAME, corpus_meta)
        write_chunks(chunks, directory / CHUNKS_FILENAME, CORPUS_CODE)
        print(f"{name}: {len(chunks)} chunk -> {directory / CHUNKS_FILENAME}")
    _write_meta(args.out / REPORT_NAME, report)
    _print_table(report)
    for name, row in report["arms"].items():
        if "parents" in row:
            print(
                f"{name} parent-child: {row['parents']} parent, lá/parent p50="
                f"{row['leaves_per_parent']['median']} "
                f"max={row['leaves_per_parent']['max']}, "
                f"parent hợp lệ={row['parent_coverage']:.4f}, "
                f"root hợp lệ={row['root_coverage']:.4f}, "
                f"mảnh tách={row['split_parts']}, đuôi={row['tails']}"
            )
        if "halved_sentences" in row:
            print(
                f"{name} semantic: Q{row['semantic_q']:.2f}="
                f"{row['semantic_threshold']:.6f}, {row['sentences']} câu, "
                f"chia đôi {row['halved_sentences']} câu → {row['halved_parts']} mảnh, "
                f"cắt giữa từ {row['mid_word_cuts']} "
                f"({row['mid_word_ratio']:.4f} ranh giới chia đôi)"
            )
    print(f"report -> {args.out / REPORT_NAME}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
