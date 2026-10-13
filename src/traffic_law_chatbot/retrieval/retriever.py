"""Bộ truy hồi dùng chung: truy vấn + cấu hình → Bằng chứng (ticket P3-08).

Đây là **điểm vào truy hồi duy nhất** mà sản phẩm và harness đo cùng gọi (spec P3,
mục *Điểm vào truy hồi*): nhận một `Query` (1..n phần, mỗi phần một Câu hỏi con độc
lập) và một `VariantConfig` — Biến thể của bảng ablation là **dữ liệu**, không phải
nhánh code — rồi trả `Evidence` gồm đúng ngân sách N chunk khi còn đủ ứng viên.

Vòng đời: `Retriever.build(artifacts)` đọc **tệp chunk sẵn sàng index** của artifact
(ADR-0008, addendum) và dựng chỉ mục BM25 **một lần**; `search` chạy đồng bộ, gọi lặp
lại không dựng lại gì, không đọc PostgreSQL.

Phạm vi ticket này: biến thể `b0` (BM25) với bước `bm25`. Các bước còn lại của spec
(dense + RRF, rerank, Tra theo địa chỉ, Hiệu lực S3a, Mở rộng tham chiếu S2, Chuẩn
hoá truy vấn, Câu hỏi con) đăng ký thêm vào `STEPS` ở ticket 09–17; tham số và trần
ngân sách của chúng nằm trong `VariantConfig`, không hard-code trong từng bước.

Tầng trên (chủ đề 2/3) đọc: `Evidence.chunks` (đủ trường để làm Kiểm tra trích dẫn),
`Evidence.notes` (Ghi chú hiệu lực — dữ liệu có cấu trúc do code sinh, ticket 14 điền),
`Evidence.degraded` (cờ chế độ hạn chế, ticket 11 điền), `Evidence.trace` (mã Bản
corpus, tên Biến thể, mã băm cấu hình, kết quả từng bước) để ghi trace.
"""

from __future__ import annotations

import hashlib
import json
import time
from collections.abc import Callable
from dataclasses import dataclass, field, fields
from pathlib import Path

from traffic_law_chatbot.corpus import build
from traffic_law_chatbot.retrieval.chunk_file import CHUNKS_FILENAME, read_chunks
from traffic_law_chatbot.retrieval.chunk_index import STATUS_LIVE, ChunkIndex

__all__ = [
    "DEFAULT_VARIANT",
    "STEPS",
    "VARIANTS",
    "Evidence",
    "EvidenceChunk",
    "Query",
    "Retriever",
    "VariantConfig",
    "display_address",
]

# Giá trị khởi đầu của ngân sách bằng chứng (ADR-0018, spec P3): N = 10 chunk.
BUDGET = 10

_KINDS = ("Điều", "Khoản", "Điểm")


def display_address(provision_id: str) -> str:
    """Địa chỉ pháp lý hiển thị của một provision.

    `168/2024/NĐ-CP:Điều6.Khoản5.Điểmb` → `Điều 6 Khoản 5 Điểm b — 168/2024/NĐ-CP`.
    Tiền tố part của văn bản hợp nhất (`#pN`) là chi tiết ID máy, không hiện trong
    địa chỉ người đọc.
    """
    doc, _, tail = provision_id.partition(":")
    doc = doc.split("#", 1)[0]
    parts: list[str] = []
    for piece in tail.split(".") if tail else ():
        for kind in _KINDS:
            if piece.startswith(kind):
                parts.append(f"{kind} {piece[len(kind) :]}")
                break
        else:
            parts.append(piece)
    return f"{' '.join(parts)} — {doc}" if parts else doc


@dataclass(frozen=True)
class Query:
    """Truy vấn thô của một lượt hỏi: 1..n phần, mỗi phần một câu độc lập.

    Không có trường địa chỉ pháp lý — địa chỉ do code nhận diện từ câu thô
    (ADR-0004, addendum). `has_history` cho biết lượt này nối tiếp hội thoại
    (bước Tra theo địa chỉ dùng khi câu thô không cho ứng viên, ticket 13).
    """

    parts: tuple[str, ...]
    has_history: bool = False

    def __post_init__(self) -> None:
        if not self.parts or any(not part.strip() for part in self.parts):
            raise ValueError("truy vấn phải có ít nhất một phần không rỗng")

    @classmethod
    def from_text(cls, text: str) -> "Query":
        """Truy vấn một phần (chưa có analyzer: chính câu thô của người dùng)."""
        return cls(parts=(text,))


@dataclass(frozen=True)
class EvidenceChunk:
    """Một chunk trong Bằng chứng: đủ trường cho Kiểm tra trích dẫn."""

    chunk_id: str
    provision_id: str
    doc_id: str
    address: str
    text: str
    status: str
    via: tuple[str, ...]
    step: str
    rank: int


@dataclass(frozen=True)
class Evidence:
    """Bằng chứng của một lần truy hồi.

    `notes`: Ghi chú hiệu lực (ticket 14 điền) — không chiếm ô trong N.
    `degraded` / `degraded_reason`: chế độ hạn chế (ticket 11 điền).
    `trace`: vết từng bước để tầng API ghi trace.
    """

    chunks: tuple[EvidenceChunk, ...] = ()
    notes: tuple[dict, ...] = ()
    degraded: bool = False
    degraded_reason: str | None = None
    trace: dict = field(default_factory=dict)


@dataclass(frozen=True)
class VariantConfig:
    """Cấu hình có tên của một Biến thể.

    Giá trị khởi đầu theo ADR-0018 và spec P3: N = 10, pool hybrid 20 mỗi nguồn,
    RRF k = 60, trần S1 = 4 / S3a = 2 / S2 = 3. Trần tổng của các bước cấu trúc là
    ⌊N/2⌋, tính từ `budget` nên không lệch N.
    """

    name: str
    steps: tuple[str, ...]
    budget: int = BUDGET
    pool: int = 20
    rrf_k: int = 60
    cap_s1: int = 4
    cap_s3a: int = 2
    cap_s2: int = 3
    s1_branch: int = 3

    @property
    def cap_structural(self) -> int:
        """Trần tổng số ô dành cho các bước cấu trúc: ⌊N/2⌋ (ADR-0018)."""
        return self.budget // 2

    @property
    def config_hash(self) -> str:
        """Mã băm ổn định của cấu hình (không gồm tên Biến thể)."""
        payload = {
            f.name: getattr(self, f.name) for f in fields(self) if f.name != "name"
        }
        canon = json.dumps(
            payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")
        )
        return hashlib.sha256(canon.encode("utf-8")).hexdigest()[:16]


@dataclass
class _Pipeline:
    """Trạng thái nội bộ của một lần gọi; các bước chỉ đọc/ghi ở đây."""

    query: Query
    config: VariantConfig
    index: ChunkIndex
    candidates: list[tuple[dict, str]] = field(default_factory=list)
    notes: list[dict] = field(default_factory=list)
    steps: dict[str, dict] = field(default_factory=dict)


# Bước của pipeline: đăng ký thêm ở ticket 09–17, không sửa `Retriever`.
Step = Callable[[_Pipeline], None]
STEPS: dict[str, Step] = {}


def _step_bm25(state: _Pipeline) -> None:
    """Bước nội dung của `b0`: BM25 trên tệp chunk.

    Mỗi phần (Câu hỏi con) lấy `pool` ứng viên rồi gộp **round-robin theo hạng** để
    vế nào cũng có mặt; hạn mức riêng cho từng phần là việc của ticket 17. Khử trùng
    theo `chunk_id` (một chunk một ô).
    """
    depth = max(state.config.budget, state.config.pool)
    per_part = [state.index.search(part, k=depth) for part in state.query.parts]
    merged: list[tuple[dict, str]] = []
    seen: set[str] = set()
    for rank in range(max((len(hits) for hits in per_part), default=0)):
        for hits in per_part:
            if rank >= len(hits):
                continue
            chunk = hits[rank][0]
            if chunk["chunk_id"] in seen:
                continue
            seen.add(chunk["chunk_id"])
            merged.append((chunk, "bm25"))
    state.candidates = merged
    state.steps["bm25"]["candidates"] = len(merged)


STEPS["bm25"] = _step_bm25


class Retriever:
    """Bộ truy hồi của một Bản corpus: dựng một lần, gọi đồng bộ, không phụ thuộc PG."""

    def __init__(self, *, chunks: list[dict], corpus_code: str) -> None:
        self.corpus_code = corpus_code
        self._index = ChunkIndex.build(chunks)

    @classmethod
    def build(cls, artifacts: Path | None = None) -> "Retriever":
        """Dựng từ artifact của Bản corpus (tệp chunk sẵn sàng index, ADR-0008)."""
        directory = artifacts or build.COMMITTED
        chunks, code = read_chunks(directory / CHUNKS_FILENAME)
        return cls(chunks=chunks, corpus_code=code)

    def search(self, query: Query, config: VariantConfig | None = None) -> Evidence:
        """Chạy các bước của `config` theo thứ tự, cắt đúng N chunk, trả Bằng chứng."""
        cfg = config or VARIANTS[DEFAULT_VARIANT]
        state = _Pipeline(query=query, config=cfg, index=self._index)
        for name in cfg.steps:
            step = STEPS.get(name)
            if step is None:
                raise ValueError(
                    f"bước chưa đăng ký: {name!r} (các bước có: {sorted(STEPS)})"
                )
            started = time.perf_counter()
            state.steps[name] = {}
            step(state)
            state.steps[name]["ms"] = round((time.perf_counter() - started) * 1000, 3)
        chunks = tuple(
            EvidenceChunk(
                chunk_id=chunk["chunk_id"],
                provision_id=chunk["provision_id"],
                doc_id=chunk["doc_id"],
                address=display_address(chunk["provision_id"]),
                text=chunk["text"],
                status=chunk.get("status") or STATUS_LIVE,
                via=tuple(chunk.get("via") or ()),
                step=label,
                rank=rank,
            )
            for rank, (chunk, label) in enumerate(
                state.candidates[: cfg.budget], start=1
            )
        )
        return Evidence(
            chunks=chunks,
            notes=tuple(state.notes),
            trace={
                "corpus": self.corpus_code,
                "variant": cfg.name,
                "config_hash": cfg.config_hash,
                "steps": state.steps,
            },
        )


VARIANTS: dict[str, VariantConfig] = {
    "b0": VariantConfig(name="b0", steps=("bm25",)),
}

# Biến thể mặc định của sản phẩm: ticket 18 chốt theo quy tắc ADR-0019.
DEFAULT_VARIANT = "b0"
