"""Kiểm dữ liệu lúc khởi động: so mã Bản corpus giữa artifact, Qdrant và PG (P3-10).

Mục đích (spec P3, mục *Dữ liệu lúc chạy*; ADR-0008 addendum; user story 30): không
bao giờ trả trích dẫn sai địa chỉ mà không ai biết vì artifact, Qdrant và PG thuộc ba
lần build khác nhau. Ba nguồn **trùng** mã thì khởi động bình thường (mã vào
`Evidence.trace["startup"]` của **mọi** Bằng chứng); **lệch** ở bất kỳ nguồn nào thì
`verify` ném `CorpusMismatchError` nêu cả ba mã và nguồn lệch.

Nguồn **không truy cập được** (Qdrant/PG tắt) khác nguồn **lệch mã** (chủ dự án chốt
08/10/2026): chỉ ghi cảnh báo và đánh dấu "kiểm chưa đủ" trong vết, KHÔNG từ chối;
Qdrant tắt thì bộ truy hồi vào chế độ hạn chế (ticket 11). Chỉ lệch mã mới từ chối.

`Retriever.build` gọi `verify` và đưa kết quả vào vết; nguồn ngoài (Qdrant/PG) khi
`sources=None` (mặc định) lấy `LIVE_SOURCES` **nếu** artifact được dựng là bản đã commit
(đường chạy thật), ngược lại dùng `{}` để fixture/tệp tạm không cần dịch vụ:

- `Retriever.build()` không truyền gì ⇒ kiểm cả ba nguồn như sản phẩm;
- fixture nhỏ và test không truyền gì nên **không cần dịch vụ** (user story 39), giữ
  `test_truy_hoi_khong_phu_thuoc_postgres` xanh: `pg_facts` chỉ được gọi khi có trong
  `sources`, nên `psycopg` không bao giờ bị nhập trong tiến trình truy hồi thuần.

Cờ dev `TRAFFIC_LAW_ALLOW_CORPUS_MISMATCH` bỏ qua kiểm và in cảnh báo; mặc định tắt.
"""

from __future__ import annotations

import os
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path

from traffic_law_chatbot.corpus import build
from traffic_law_chatbot.retrieval.chunk_file import CHUNKS_FILENAME, read_chunks

__all__ = [
    "ALLOW_MISMATCH_ENV",
    "DEFAULT_QDRANT_URL",
    "LIVE_SOURCES",
    "QDRANT_URL",
    "QDRANT_URL_ENV",
    "CorpusMismatchError",
    "SourceFacts",
    "SourceUnavailable",
    "pg_facts",
    "qdrant_facts",
    "qdrant_url",
    "verify",
]

# Cờ dev cho phép bỏ qua kiểm (mặc định tắt; chỉ dùng khi phát triển).
ALLOW_MISMATCH_ENV = "TRAFFIC_LAW_ALLOW_CORPUS_MISMATCH"

# Qdrant mặc định (khớp `embed_index._client`). Compose P5 đặt Qdrant ở service
# riêng nên phải đọc env, không hardcode.
QDRANT_URL_ENV = "QDRANT_URL"
DEFAULT_QDRANT_URL = "http://127.0.0.1:6333"
QDRANT_URL = DEFAULT_QDRANT_URL  # tên cũ; đọc động qua `qdrant_url()`

_TRUTHY = {"1", "true", "yes", "on", "bật"}
_ARTIFACT_FILES = ("documents.jsonl", "provisions.jsonl")


class SourceUnavailable(RuntimeError):
    """Nguồn không truy cập được (dịch vụ tắt): cảnh báo, KHÔNG từ chối khởi động."""


class CorpusMismatchError(RuntimeError):
    """Mã Bản corpus lệch giữa các nguồn: từ chối khởi động (ADR-0008 addendum)."""


@dataclass(frozen=True)
class SourceFacts:
    """Mã Bản corpus (và số điểm, nếu có) đọc được từ một nguồn ngoài."""

    codes: frozenset[str]
    points: int | None = None


Reader = Callable[[], SourceFacts]


def qdrant_url(env: Mapping[str, str] | None = None) -> str:
    """URL Qdrant: env `QDRANT_URL`, mặc định localhost.

    Trước 18/10/2026 biến này có trong `.env.example` mà **không ai đọc** (URL
    hardcode ở đây và `retriever._dense_url_collection`), nên compose đặt Qdrant ở
    service riêng vẫn trỏ vào localhost. Cả hai chỗ dùng chung hàm này.
    """
    environ = os.environ if env is None else env
    return environ.get(QDRANT_URL_ENV) or DEFAULT_QDRANT_URL


def qdrant_facts(
    *, url: str | None = None, collection: str | None = None
) -> SourceFacts:
    """Mã Bản corpus trong payload + số điểm của collection Qdrant.

    Nạp `embed_index`/`qdrant_client` lười; thiếu extra `embed` hoặc Qdrant tắt đều là
    `SourceUnavailable` (cảnh báo), không phải lệch mã.
    """
    try:
        from traffic_law_chatbot.retrieval import embed_index as EI
    except ImportError as exc:  # pragma: no cover - thiếu extra embed
        raise SourceUnavailable(f"thiếu extra `embed`: {exc}") from exc
    name = collection or EI.COLLECTION
    url = url or qdrant_url()
    try:
        client = EI._client(url)
        points = EI.count_points(client, collection=name)
        payloads = EI.scroll_payloads(client, collection=name)
    except Exception as exc:  # noqa: BLE001 - Qdrant tắt/lỗi là điều kiện cảnh báo
        raise SourceUnavailable(f"Qdrant {url} không truy cập được: {exc}") from exc
    codes = frozenset(
        payload["corpus"] for payload in payloads.values() if payload.get("corpus")
    )
    return SourceFacts(codes=codes, points=points)


def pg_facts(*, dsn: str | None = None) -> SourceFacts:
    """Các mã Bản corpus đang nằm trong PostgreSQL (`documents` ∪ `provisions`).

    Nạp `psycopg` lười; chỉ gọi khi PG có trong `sources` nên tiến trình truy hồi thuần
    không bao giờ nhập `psycopg` (user story 37).
    """
    try:
        import psycopg
    except ImportError as exc:  # pragma: no cover - thiếu psycopg
        raise SourceUnavailable(f"thiếu psycopg: {exc}") from exc
    from traffic_law_chatbot.db.dsn import dsn_from_env
    from traffic_law_chatbot.db.load import current_corpora

    try:
        with psycopg.connect(dsn or dsn_from_env()) as conn:
            codes = current_corpora(conn)
    except Exception as exc:  # noqa: BLE001 - PG tắt/lệch là điều kiện cảnh báo
        raise SourceUnavailable(f"PostgreSQL không truy cập được: {exc}") from exc
    return SourceFacts(codes=frozenset(codes))


# Bộ nguồn ngoài thật, để sản phẩm truyền vào `Retriever.build(sources=...)`.
LIVE_SOURCES: dict[str, Reader] = {"qdrant": qdrant_facts, "pg": pg_facts}


def _truthy(value: str | None) -> bool:
    return (value or "").strip().lower() in _TRUTHY


def _artifact_code(directory: Path, corpus_code: str) -> list[str]:
    """Đối chiếu mã ở `documents.jsonl`/`provisions.jsonl` với mã của tệp chunk.

    Lệch ⇒ `CorpusMismatchError` (artifact tự lẫn hai mã). Thiếu tệp ⇒ chỉ ghi chú
    "kiểm chưa đủ": fixture nhỏ (ticket 08) chỉ có `chunks.jsonl` và bộ truy hồi chỉ
    cần tệp chunk để chạy.
    """
    notes: list[str] = []
    for name in _ARTIFACT_FILES:
        path = directory / name
        if not path.exists():
            notes.append(
                f"artifact thiếu {name} (kiểm chưa đủ): dựng lại bằng "
                "`uv run python -m traffic_law_chatbot.corpus.build` rồi "
                "`uv run python -m traffic_law_chatbot.retrieval.chunk_file`"
            )
            continue
        codes = {row.get("corpus") for row in build.read_jsonl(path)}
        if codes != {corpus_code}:
            shown = sorted(map(str, codes))
            raise CorpusMismatchError(
                f"artifact {directory} tự lẫn mã Bản corpus: {name} có {shown}, "
                f"tệp chunk có {corpus_code!r} — dựng lại artifact cho cùng một "
                "Bản corpus"
            )
    return notes


def _mismatch_message(
    shown: Mapping[str, str | None], mismatched: list[str], report: dict
) -> str:
    """Thông báo nêu mã của cả ba nguồn và nguồn nào lệch (user story 30/41)."""
    lines = [
        "mã Bản corpus lệch — TỪ CHỐI KHỞI ĐỘNG "
        "(artifact, Qdrant và PG phải cùng một Bản corpus):"
    ]
    for name in ("artifact", "qdrant", "pg"):
        value = shown.get(name)
        lines.append(f"  - {name}: {value if value else '(không truy cập được)'}")
    lines.append(f"  nguồn lệch: {', '.join(mismatched)}")
    counts = report.get("counts", {})
    if counts.get("qdrant") is not None and counts["qdrant"] != counts["chunks"]:
        lines.append(
            f"  số điểm Qdrant ({counts['qdrant']}) ≠ số chunk của tệp chunk "
            f"({counts['chunks']})"
        )
    lines.append(
        "  sửa: dựng lại chỉ mục Qdrant/PG theo đúng artifact "
        "(`embed_index index --recreate`, nạp lại PG) hoặc dùng đúng artifact của "
        "Bản corpus"
    )
    return "\n".join(lines)


def verify(
    artifacts: Path | None = None,
    *,
    corpus_code: str | None = None,
    chunk_count: int | None = None,
    sources: Mapping[str, Reader] | None = None,
    allow_mismatch: bool | None = None,
    env: Mapping[str, str] | None = None,
) -> dict:
    """So mã Bản corpus của artifact với các `sources` ngoài; trả vết cho
    `Evidence.trace`.

    - `artifacts`: thư mục artifact (mặc định Bản corpus đã commit).
    - `corpus_code`/`chunk_count`: giá trị người gọi đã đọc (bỏ qua đọc lại tệp chunk).
    - `sources`: `{tên: reader}`; mặc định `{}` (chỉ kiểm artifact, không cần dịch vụ).
    - `allow_mismatch`: cờ dev; `None` ⇒ đọc `TRAFFIC_LAW_ALLOW_CORPUS_MISMATCH` từ
      `env`.

    Trả vết `{"corpus", "complete", "skipped", "sources", "counts", "mismatch",
    "warnings"}`. Lệch mã ⇒ `CorpusMismatchError`; nguồn không truy cập được ⇒ cảnh báo
    + `complete=False`, không ném.
    """
    directory = Path(artifacts) if artifacts is not None else build.COMMITTED
    environ = os.environ if env is None else env
    if corpus_code is None or chunk_count is None:
        chunks, code = read_chunks(directory / CHUNKS_FILENAME)
        corpus_code = code if corpus_code is None else corpus_code
        chunk_count = len(chunks) if chunk_count is None else chunk_count

    notes = _artifact_code(directory, corpus_code)
    if allow_mismatch is None:
        allow_mismatch = _truthy(environ.get(ALLOW_MISMATCH_ENV))

    report: dict = {
        "corpus": corpus_code,
        "complete": False,
        "skipped": bool(allow_mismatch),
        "sources": {"artifact": corpus_code},
        "counts": {"chunks": chunk_count},
        "mismatch": [],
        "warnings": list(notes),
    }
    if allow_mismatch:
        warning = (
            f"bỏ qua kiểm mã Bản corpus giữa artifact/Qdrant/PG vì cờ dev "
            f"{ALLOW_MISMATCH_ENV} được bật — artifact: {corpus_code}. Chỉ dùng khi "
            "phát triển; trích dẫn có thể sai địa chỉ."
        )
        report["warnings"].append(warning)
        print(f"[startup] CẢNH BÁO: {warning}", file=sys.stderr)
        return report

    configured = dict(sources or {})
    shown: dict[str, str | None] = {"artifact": corpus_code}
    mismatched: list[str] = []
    unavailable = 0
    for name, reader in configured.items():
        shown.setdefault(name, None)
        try:
            facts = reader()
        except SourceUnavailable as exc:
            reason = str(exc)
        except Exception as exc:  # noqa: BLE001 - dịch vụ chết là cảnh báo, không từ chối
            reason = f"{type(exc).__name__}: {exc}"
        else:
            codes = {code for code in facts.codes if code}
            if facts.points is not None:
                report["counts"][name] = facts.points
            if not codes and facts.points == 0:
                reason = f"{name} rỗng (chưa nạp?)"
            else:
                reason = None
                shown[name] = "/".join(sorted(codes)) if codes else "(thiếu mã)"
                if len(codes) > 1 or codes != {corpus_code}:
                    mismatched.append(name)
                if facts.points is not None and facts.points != chunk_count:
                    if name not in mismatched:
                        mismatched.append(name)
        report["sources"][name] = shown.get(name) if reason is None else None
        if reason is not None:
            unavailable += 1
            note = f"{name}: {reason} → kiểm chưa đủ, không từ chối khởi động"
            report["warnings"].append(note)
            print(f"[startup] CẢNH BÁO: {note}", file=sys.stderr)

    report["mismatch"] = mismatched
    report["complete"] = bool(configured) and not mismatched and unavailable == 0
    if not configured and not report["warnings"]:
        # `complete=False` phải luôn kèm lý do trong vết (ticket P3-10): chưa cấu hình
        # nguồn ngoài thì artifact vẫn khớp nhưng CHƯA đối chiếu Qdrant/PG.
        note = (
            "kiểm chưa đủ: chưa có nguồn ngoài (Qdrant/PG) để đối chiếu, chỉ kiểm "
            "artifact — sản phẩm truyền `sources=startup.LIVE_SOURCES` khi khởi động"
        )
        report["warnings"].append(note)
        print(f"[startup] CẢNH BÁO: {note}", file=sys.stderr)
    if mismatched:
        raise CorpusMismatchError(_mismatch_message(shown, mismatched, report))
    return report
