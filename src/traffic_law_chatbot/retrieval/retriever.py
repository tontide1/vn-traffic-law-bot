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
corpus, tên Biến thể, mã băm cấu hình, kết quả kiểm mã Bản corpus lúc khởi động —
`startup`, ticket 10 — và kết quả từng bước) để ghi trace.
"""

from __future__ import annotations

import hashlib
import json
import threading
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, fields
from pathlib import Path

from traffic_law_chatbot.corpus import build
from traffic_law_chatbot.retrieval import startup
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

# Khoá GPU duy nhất của bộ truy hồi (ADR-0005: backend một worker, gọi model
# tuần tự). Mọi lần nhúng truy vấn đều đi qua khoá này; nạp lười để nhập module
# không kéo `torch`/`qdrant_client` (test fixture chạy không cần extra `embed`).
_GPU_LOCK = threading.Lock()
_DENSE_BACKEND: dict = {}
_RERANK_BACKEND: dict = {}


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
    RRF k = 60, pool rerank tách khỏi N (R1 20, R2 10), trần S1 = 4 / S3a = 2 /
    S2 = 3. Trần tổng của các bước cấu trúc là ⌊N/2⌋, tính từ `budget` nên không
    lệch N.
    """

    name: str
    steps: tuple[str, ...]
    budget: int = BUDGET
    pool: int = 20
    rrf_k: int = 60
    rerank: str = ""
    rerank_pool: int = 20
    r2_weights: str = ""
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
    pool: dict[str, tuple[dict, str]] = field(default_factory=dict)
    degraded_reason: str | None = None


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
    for chunk, _ in merged:
        state.pool.setdefault(chunk["chunk_id"], (chunk, "bm25"))
    state.steps["bm25"]["candidates"] = len(merged)
    state.steps["bm25"]["ranked"] = [c["chunk_id"] for c, _ in merged]


def _dense_backend(url: str, collection: str) -> dict:
    """Model nhúng + client Qdrant dùng chung, nạp lười trong khoá GPU.

    Key theo `(url, collection)` để đo trỏ collection khác mà không đụng backend
    thật; monkeypatch `_DENSE_BACKEND` là seam thay bản giả (spec P3: chỉ phần
    ngoài nặng được thay, logic trong luôn chạy thật).
    """
    key = (url, collection)
    if key not in _DENSE_BACKEND:
        from traffic_law_chatbot.retrieval import embed_index as EI

        with _GPU_LOCK:
            if key not in _DENSE_BACKEND:
                _DENSE_BACKEND[key] = {
                    "model": EI.load_model(),
                    "client": EI._client(url),
                }
    return _DENSE_BACKEND[key]


def _dense_url_collection() -> tuple[str, str]:
    """URL Qdrant + collection mặc định (harness đo truyền cờ riêng, ticket 11)."""
    from traffic_law_chatbot.retrieval import embed_index as EI

    return "http://127.0.0.1:6333", EI.COLLECTION


def _step_dense(state: _Pipeline) -> None:
    """Bước nội dung của `b1`: nhúng truy vấn (qua khoá GPU) + tìm trong Qdrant.

    Mỗi phần lấy `pool` ứng viên rồi gộp round-robin như `bm25`; chunk mang nhãn
    `dense`. Dense tắt (thiếu extra, model/Qdrant lỗi) thì hạ cấp: không ứng viên
    nào, ghi `degraded_reason` để `search` bật cờ hạn chế thay vì ném lỗi (spec P3,
    mục *Chế độ hạn chế*). Hạ cấp **theo từng lần gọi**: không nhớ kết quả hỏng,
    lần sau vẫn thử lại dense (bộ đệm chỉ giữ model/client, không giữ ứng viên).
    """
    depth = max(state.config.budget, state.config.pool)
    try:
        # Trong `try`: máy thiếu extra `embed` thì chính lệnh nhập này cũng lỗi.
        from traffic_law_chatbot.retrieval import embed_index as EI

        url, collection = _dense_url_collection()
        backend = _dense_backend(url, collection)
        by_point = {EI.point_id(c["chunk_id"]): c for c in state.index.chunks}
        per_part: list[list[dict]] = []
        for part in state.query.parts:
            with _GPU_LOCK:
                hits = EI.search_dense(
                    backend["client"],
                    backend["model"],
                    part,
                    k=depth,
                    collection=collection,
                )
            per_part.append([by_point[h["id"]] for h in hits if h["id"] in by_point])
    except Exception as exc:  # noqa: BLE001 - mọi lỗi dense đều hạ cấp, không ném
        state.degraded_reason = f"dense tắt ({type(exc).__name__}): dùng BM25"
        state.steps["dense"] = {"candidates": 0, "degraded": True}
        return
    merged: list[tuple[dict, str]] = []
    seen: set[str] = set()
    for rank in range(max((len(hits) for hits in per_part), default=0)):
        for hits in per_part:
            if rank >= len(hits):
                continue
            chunk = hits[rank]
            if chunk["chunk_id"] in seen:
                continue
            seen.add(chunk["chunk_id"])
            merged.append((chunk, "dense"))
            state.pool[chunk["chunk_id"]] = (chunk, "dense")
    state.candidates = merged
    state.steps["dense"] = {
        "candidates": len(merged),
        "ranked": [c["chunk_id"] for c, _ in merged],
    }


STEPS["dense"] = _step_dense


def _step_rrf(state: _Pipeline) -> None:
    """Bước gộp của `b2`: RRF các bảng `ranked` của bước nguồn (k từ cấu hình).

    Chunk hợp nhất mang nhãn `hop_nhat`; pool mỗi nguồn lấy từ `VariantConfig`
    (`pool`), không hard-code. Chạy sau các bước nguồn trong `config.steps`.
    """
    from traffic_law_chatbot.retrieval.eval import rrf_fuse

    order = {
        name: {"q": info["ranked"]}
        for name, info in state.steps.items()
        if isinstance(info, dict) and info.get("ranked")
    }
    fused = rrf_fuse(order, k=state.config.rrf_k)["q"]
    merged = [
        (state.pool[chunk_id][0], "hop_nhat")
        for chunk_id in fused
        if chunk_id in state.pool
    ]
    state.candidates = merged
    state.steps["rrf"] = {"candidates": len(merged), "sources": sorted(order)}


def _rerank_backend(model_key: str, r2_weights: str):
    """Bundle reranker dùng chung, nạp lười một lần mỗi tiến trình trong khoá GPU.

    `model_key`: "r1" (HF public, revision ghim) hoặc "r2" (checkpoint-4500).
    R2 thiếu trọng số thì `ModelUnavailable` rõ ràng khi được **chọn** (giữ hành vi
    harness cũ); thiếu extra thì `ModelUnavailable` để bước hạ cấp, không lỗi.
    Monkeypatch `_RERANK_BACKEND` là seam thay bộ chấm giả (test không cần GPU).
    """
    from traffic_law_chatbot.retrieval import rerank as R

    key = (model_key, r2_weights)
    if key not in _RERANK_BACKEND:
        with _GPU_LOCK:
            if key not in _RERANK_BACKEND:
                if model_key == "r1":
                    bundle = R.load_reranker(R.R1_MODEL, revision=R.R1_REVISION)
                elif model_key == "r2":
                    if not r2_weights:
                        raise R.ModelUnavailable(
                            "cần trọng số checkpoint-4500 (--r2-weights): chưa có trên "
                            "máy này (thư mục UIT-DSC chỉ còn config/tokenizer, chưa "
                            "publish Hub, không có Kaggle creds)"
                        )
                    bundle = R.load_reranker(r2_weights)
                else:
                    raise ValueError(f"model rerank lạ: {model_key!r} (chỉ r1/r2)")
                _RERANK_BACKEND[key] = bundle
    return _RERANK_BACKEND[key]


def _step_rerank(state: _Pipeline) -> None:
    """Bước chấm lại của `b2r1`/`b2r2`: rerank pool ứng viên hybrid bằng text chunk.

    Chấm đúng `chunk["text"]` (chuỗi trong tệp chunk), KHÔNG chấm text dòng
    provision. Pool = `config.rerank_pool`, tách khỏi N (`budget`) và k metric;
    chunk ngoài pool giữ nguyên phía sau, Bằng chứng vẫn đúng N. Chỉ sắp xếp lại
    ứng viên hybrid hiện có — chunk do bước cấu trúc chọn (S1/S3a/S2, ticket
    13–17) không bị chấm lại. Mọi lần chấm đi qua `_GPU_LOCK` chung với nhúng.
    Thiếu extra thì hạ cấp (`degraded`), không lỗi.
    """
    from traffic_law_chatbot.retrieval import rerank as R

    model_key = state.config.rerank or "r1"
    pool = state.candidates[: state.config.rerank_pool]
    if not pool:
        state.steps["rerank"] = {"candidates": 0}
        return
    try:
        bundle = _rerank_backend(model_key, state.config.r2_weights)
        with _GPU_LOCK:
            scores = R.score_pairs(
                bundle,
                state.query.parts[0],
                [chunk["text"] for chunk, _ in pool],
            )
    except R.ModelUnavailable as exc:
        if model_key == "r2":
            # R2 được chọn mà thiếu trọng số: lỗi rõ ràng, không bịa số.
            raise
        state.degraded_reason = f"rerank tắt ({type(exc).__name__}): giữ thứ tự cũ"
        state.steps["rerank"] = {"candidates": 0, "degraded": True}
        return
    order = R.reranked_order([c["chunk_id"] for c, _ in pool], scores)
    by_id = {c["chunk_id"]: (c, tag) for c, tag in pool}
    ranked = [by_id[cid] for cid in order]
    rest = [item for item in state.candidates if item[0]["chunk_id"] not in by_id]
    state.candidates = ranked + rest
    state.steps["rerank"] = {"candidates": len(ranked), "model": model_key}


STEPS["bm25"] = _step_bm25
STEPS["dense"] = _step_dense
STEPS["rrf"] = _step_rrf
STEPS["rerank"] = _step_rerank

class Retriever:
    """Bộ truy hồi của một Bản corpus: dựng một lần, gọi đồng bộ, không phụ thuộc PG."""

    def __init__(
        self, *, chunks: list[dict], corpus_code: str, startup: dict | None = None
    ) -> None:
        self.corpus_code = corpus_code
        self.startup = startup or {}
        self._index = ChunkIndex.build(chunks)

    @classmethod
    def build(
        cls,
        artifacts: Path | None = None,
        *,
        sources: Mapping[str, startup.Reader] | None = None,
    ) -> "Retriever":
        """Dựng từ artifact của Bản corpus (tệp chunk sẵn sàng index, ADR-0008).

        `sources` là các nguồn ngoài để kiểm mã Bản corpus lúc khởi động (ticket P3-10);
        mặc định `{}` nên test/fixture không cần Qdrant hay PG (sản phẩm truyền
        `sources=startup.LIVE_SOURCES`).
        """
        directory = artifacts or build.COMMITTED
        chunks, code = read_chunks(directory / CHUNKS_FILENAME)
        report = startup.verify(
            directory, corpus_code=code, chunk_count=len(chunks), sources=sources
        )
        return cls(chunks=chunks, corpus_code=code, startup=report)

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
        degraded = state.degraded_reason is not None
        return Evidence(
            chunks=chunks,
            notes=tuple(state.notes),
            degraded=degraded,
            degraded_reason=state.degraded_reason,
            trace={
                "corpus": self.corpus_code,
                "variant": cfg.name,
                "config_hash": cfg.config_hash,
                "degraded": degraded,
                "degraded_reason": state.degraded_reason,
                "startup": self.startup,
                "steps": state.steps,
            },
        )


VARIANTS: dict[str, VariantConfig] = {
    "b0": VariantConfig(name="b0", steps=("bm25",)),
    "b1": VariantConfig(name="b1", steps=("dense",)),
    "b2": VariantConfig(name="b2", steps=("bm25", "dense", "rrf")),
    "b2r1": VariantConfig(
        name="b2r1", steps=("bm25", "dense", "rrf", "rerank"), rerank="r1"
    ),
    "b2r2": VariantConfig(
        name="b2r2",
        steps=("bm25", "dense", "rrf", "rerank"),
        rerank="r2",
        rerank_pool=10,
        r2_weights="artifacts/reranker/checkpoint-4500",
    ),
}

# Biến thể mặc định của sản phẩm: ticket 18 chốt theo quy tắc ADR-0019.
DEFAULT_VARIANT = "b0"
