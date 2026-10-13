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
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

from traffic_law_chatbot.corpus import build
from traffic_law_chatbot.retrieval import startup
from traffic_law_chatbot.retrieval.address_lookup import (
    AddressIndex,
    missed_address_strings,
)
from traffic_law_chatbot.retrieval.chunk_file import CHUNKS_FILENAME, read_chunks
from traffic_law_chatbot.retrieval.chunk_index import (
    STATUS_LIVE,
    STATUS_REPEALED,
    ChunkIndex,
    provision_status,
)
from traffic_law_chatbot.retrieval.tokenizer import tokenize

__all__ = [
    "DEFAULT_VARIANT",
    "STEPS",
    "STRUCTURAL_STEPS",
    "VARIANTS",
    "Evidence",
    "EvidenceChunk",
    "Query",
    "Retriever",
    "VariantConfig",
    "display_address",
    "promote_structural",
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
    (bước Tra theo địa chỉ dùng khi câu thô không cho ứng viên, ticket 13):
    `parts` là các câu độc lập (câu viết lại của analyzer, hoặc chính câu thô khi
    chưa có analyzer), `raw` là câu thô người dùng gõ — S1 parse câu thô trước,
    chỉ khi nó **không** cho ứng viên và `has_history` bật mới thử `parts`.
    """

    parts: tuple[str, ...]
    has_history: bool = False
    raw: str = ""

    def __post_init__(self) -> None:
        if not self.parts or any(not part.strip() for part in self.parts):
            raise ValueError("truy vấn phải có ít nhất một phần không rỗng")

    @classmethod
    def from_text(cls, text: str) -> "Query":
        """Truy vấn một phần (chưa có analyzer: chính câu thô của người dùng)."""
        return cls(parts=(text,), raw=text)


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
    lệch N. `s2_seeds` = m của S2 (số hạt giống, ticket P3-15).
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
    s2_seeds: int = 2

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
    address: AddressIndex | None = None
    # Dữ liệu Bản corpus đọc từ artifact (ticket 14/15 dùng): dòng provision (trạng
    # thái hiệu lực, `status_via`) và dòng quan hệ (tham chiếu chéo).
    provisions: tuple[dict, ...] = ()
    relations: tuple[dict, ...] = ()
    dense_url: str = ""
    dense_collection: str = ""
    candidates: list[tuple[dict, str]] = field(default_factory=list)
    notes: list[dict] = field(default_factory=list)
    steps: dict[str, dict] = field(default_factory=dict)
    pool: dict[str, tuple[dict, str]] = field(default_factory=dict)
    degraded_reason: str | None = None
    # Chunk đã được bước cấu trúc đưa lên đầu (giữ thứ tự ưu tiên S1 > S3a > S2).
    structural_ids: list[str] = field(default_factory=list)


# Bước của pipeline: đăng ký thêm ở ticket 09–17, không sửa `Retriever`.
Step = Callable[[_Pipeline], None]
STEPS: dict[str, Step] = {}

# Nhãn của các bước **cấu trúc** (S1/S3a/S2): chúng thay chỗ ứng viên điểm thấp
# nhất theo phân bổ ô dùng chung (ADR-0018) và không bị rerank chấm lại.
STRUCTURAL_STEPS = ("s1", "s3a", "s2")


def promote_structural(
    state: _Pipeline, entries: list[tuple[dict, str]], cap: int, label: str
) -> int:
    """Phân bổ ô dùng chung cho một bước cấu trúc (ADR-0018) — trả số ô đã dùng.

    `entries`: [(chunk, nhãn)] theo **thứ tự ưu tiên của bước**; `cap`: trần riêng
    của bước; `label`: nhãn ghi vào Bằng chứng. Quy tắc:

    - tổng ô của mọi bước cấu trúc ≤ `config.cap_structural` (⌊N/2⌋);
    - chunk đưa lên **đầu** danh sách ứng viên (`search` cắt đúng N nên ô mới thay
      chỗ ứng viên điểm thấp nhất, không cộng thêm);
    - chunk đã nằm ở khối cấu trúc không tính thêm ô;
    - ô không lấp được để trống, ứng viên kế tiếp giữ nguyên ⇒ danh sách vẫn đủ N
      khi còn ứng viên, hybrid giữ ≥ N − ⌊N/2⌋ ô.

    Đây là seam để ticket 14 (S3a) và 15 (S2) cắm vào cùng cơ chế, không dựng
    thêm đường phân bổ riêng.
    """
    limit = min(cap, state.config.cap_structural - len(state.structural_ids))
    if limit <= 0:
        return 0
    taken: list[tuple[dict, str]] = []
    for chunk, _tag in entries:
        if len(taken) >= limit:
            break
        chunk_id = chunk["chunk_id"]
        if chunk_id in state.structural_ids:
            continue
        if any(chunk_id == c["chunk_id"] for c, _ in taken):
            continue
        taken.append((chunk, label))
    if not taken:
        return 0
    promoted = {chunk["chunk_id"] for chunk, _ in taken}
    state.candidates = taken + [
        item for item in state.candidates if item[0]["chunk_id"] not in promoted
    ]
    state.structural_ids.extend(chunk["chunk_id"] for chunk, _ in taken)
    return len(taken)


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


def _dense_endpoint(state: _Pipeline) -> tuple[str, str]:
    """Cặp (URL, collection) của lượt hỏi.

    `Retriever.build(dense_url=…, dense_collection=…)` truyền cặp của harness đo
    (ticket P3-13, sửa lỗi `--url`/`--collection` bị bỏ qua im lặng); để trống thì
    lấy mặc định **lười** như trước, nên số đo cũ không đổi.
    """
    default_url, default_collection = _dense_url_collection()
    return (
        state.dense_url or default_url,
        state.dense_collection or default_collection,
    )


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

        url, collection = _dense_endpoint(state)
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
    # Chỉ chấm lại ứng viên **nội dung**: chunk do bước cấu trúc (S1/S3a/S2) chọn
    # giữ nguyên vị trí ở đầu danh sách (ADR-0018, ticket P3-13).
    structural = [item for item in state.candidates if item[1] in STRUCTURAL_STEPS]
    content = [item for item in state.candidates if item[1] not in STRUCTURAL_STEPS]
    pool = content[: state.config.rerank_pool]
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
    except Exception as exc:  # noqa: BLE001 - OOM/lỗi tải file cũng hạ cấp, không ném
        state.degraded_reason = f"rerank tắt ({type(exc).__name__}): giữ thứ tự cũ"
        state.steps["rerank"] = {"candidates": 0, "degraded": True}
        return
    order = R.reranked_order([c["chunk_id"] for c, _ in pool], scores)
    by_id = {c["chunk_id"]: (c, tag) for c, tag in pool}
    ranked = [by_id[cid] for cid in order]
    rest = [item for item in content if item[0]["chunk_id"] not in by_id]
    state.candidates = structural + ranked + rest
    state.steps["rerank"] = {"candidates": len(ranked), "model": model_key}


# --- S1: Tra theo địa chỉ pháp lý ở mức chunk (ticket P3-13) ------------------


def _s1_lookup(state: _Pipeline) -> tuple[str, object, str]:
    """Tra địa chỉ của lượt hỏi: `(câu thô, kết quả, câu viết lại đã dùng)`.

    Câu **thô** trước (ADR-0004, addendum); chỉ khi câu thô KHÔNG cho ứng viên
    **và** `has_history` bật mới thử các phần câu viết lại.
    """
    if state.address is None:
        raise ValueError("bước s1 cần chỉ mục địa chỉ: artifact thiếu provisions.jsonl")
    raw = state.query.raw or state.query.parts[0]
    result = state.address.lookup(raw)
    used_rewrite = ""
    if not result.provision_ids and state.query.has_history:
        for part in state.query.parts:
            if part == raw:
                continue
            alternative = state.address.lookup(part)
            if alternative.provision_ids:
                result, used_rewrite = alternative, part
                break
    return raw, result, used_rewrite


def _s1_branch_chunks(state: _Pipeline, base: str, question: str) -> list[dict]:
    """Chunk của nhánh Điều `base` (kể cả Khoản/Điểm con), xếp theo điểm BM25 của
    `question` — không theo thứ tự trong văn bản; hoà điểm thì theo thứ tự chunk."""
    branch = [
        chunk
        for chunk in state.index.chunks
        if chunk["provision_id"] == base or chunk["provision_id"].startswith(base + ".")
    ]
    if len(branch) <= 1:
        return branch
    hits = state.index.bm25.search(tokenize(question), k=len(state.index.chunks))
    score = {state.index.chunks[index]["chunk_id"]: value for index, value in hits}
    position = {
        chunk["chunk_id"]: index for index, chunk in enumerate(state.index.chunks)
    }
    branch.sort(
        key=lambda chunk: (
            -score.get(chunk["chunk_id"], 0.0),
            position[chunk["chunk_id"]],
        )
    )
    return branch


def _s1_chunks(state: _Pipeline, result, question: str) -> list[tuple[dict, str]]:
    """Chunk cho từng ứng viên địa chỉ, theo thứ tự cụ thể giảm dần.

    - mức **Điểm/Khoản**: mọi chunk của đúng provision đó (chunk `~n` của cùng
      provision là nhiều ô khác nhau, `search` cắt theo N);
    - mức **Điều**: top-`config.s1_branch` chunk của nhánh theo điểm BM25.
    """
    by_provision: dict[str, list[dict]] = {}
    for chunk in state.index.chunks:
        by_provision.setdefault(chunk["provision_id"], []).append(chunk)
    picked: list[dict] = []
    seen: set[str] = set()
    for candidate in result.candidates:
        if candidate.reason == "dieu":
            chunks = _s1_branch_chunks(state, candidate.provision_id, question)[
                : state.config.s1_branch
            ]
        else:
            chunks = by_provision.get(candidate.provision_id, [])
        for chunk in chunks:
            if chunk["chunk_id"] in seen:
                continue
            seen.add(chunk["chunk_id"])
            picked.append(chunk)
    return [(chunk, "s1") for chunk in picked]


def _stable_partition_by_doc(
    candidates: list[tuple[dict, str]], docs: set[str]
) -> list[tuple[dict, str]]:
    """Chunk thuộc `docs` lên đầu, **giữ nguyên thứ tự tương đối** trong từng nhóm."""
    preferred = [
        item for item in candidates if item[0]["doc_id"].split("#", 1)[0] in docs
    ]
    rest = [
        item for item in candidates if item[0]["doc_id"].split("#", 1)[0] not in docs
    ]
    return preferred + rest


def _step_s1(state: _Pipeline) -> None:
    """Bước cấu trúc S1: địa chỉ pháp lý → chunk, dưới ngân sách bằng chứng N.

    Địa chỉ mức Điểm/Khoản → chunk chứa nó; mức Điều → top-`s1_branch` chunk của
    nhánh theo điểm **BM25** (chạy được cả khi dense tắt). Câu **chỉ nêu văn bản**:
    không thêm chunk, chỉ phân hoạch ổn định chunk thuộc văn bản đó lên đầu — S1 là
    bước cuối của `config.steps` nên việc này xảy ra **sau rerank**. Chunk S1 mang
    nhãn `s1` nên rerank không chấm lại (xem `_step_rerank`).
    """
    raw, result, used_rewrite = _s1_lookup(state)
    question = used_rewrite or raw
    entries = _s1_chunks(state, result, question)
    used = promote_structural(state, entries, state.config.cap_s1, "s1")
    docs = {mention.doc_id for mention in result.mentions if mention.doc_id}
    info = state.steps.setdefault("s1", {})
    info.update(
        {
            "resolution": result.resolution,
            "mentions": [asdict(mention) for mention in result.mentions],
            "missed": missed_address_strings(raw, result),
            "used_rewrite": used_rewrite,
            "provisions": list(result.provision_ids),
            "candidates": len(entries),
            "slots": used,
            "ranked": [chunk["chunk_id"] for chunk, _ in entries],
        }
    )
    if not result.provision_ids and docs:
        state.candidates = _stable_partition_by_doc(
            state.candidates, {doc.split("#", 1)[0] for doc in docs}
        )
        info["boost_docs"] = sorted(docs)


STEPS["s1"] = _step_s1


# --- S2: Mở rộng tham chiếu tối thiểu (ticket P3-15) -------------------------


def _s2_edges(state: _Pipeline, seed: str) -> list[str]:
    """Provision đích của các Quan hệ tham chiếu **ra và vào** của `seed`.

    Khớp **đúng ID hoặc subtree** của seed: chunk neo ở mức provision còn quan hệ
    nằm ở provision con (seed `…:Điều6.Khoản16` không có cạnh nào — cạnh nằm ở
    `…:Điều6.Khoản16.Điểma`), nên khớp đúng ID thôi thì cơ chế gần như không chạy.
    Thứ tự: cạnh ra trước rồi cạnh vào, theo thứ tự dòng tệp (tất định), khử trùng.
    Dòng thiếu `source_id`/`target_id` (ngoài corpus) bị bỏ.
    """
    outs: list[str] = []
    ins: list[str] = []
    for row in state.relations:
        if row.get("kind") != "tham_chieu":
            continue
        source, target = row.get("source_id"), row.get("target_id")
        if not source or not target:
            continue
        if source == seed or source.startswith(seed + "."):
            outs.append(target)
        elif target == seed or target.startswith(seed + "."):
            ins.append(source)
    picked: list[str] = []
    for provision_id in outs + ins:
        if provision_id not in picked:
            picked.append(provision_id)
    return picked


def _s2_target_chunk(
    state: _Pipeline, target_id: str, question: str, repealed: set[str]
) -> tuple[dict | None, str, str]:
    """`(chunk, provision neo, lý do)` cho một provision đích.

    Nhánh con của đích (`_s1_branch_chunks`) lấy top-1 theo điểm BM25 của câu hỏi.
    Nhánh rỗng — đa số provision không có chunk riêng (32.040 provision / 3.190
    chunk: text của Điểm nằm trong chunk của Khoản/Điều cha) — thì leo lên tổ tiên
    gần nhất có chunk, dừng trước mức văn bản. Đích hoặc tổ tiên trên đường leo bị
    bãi bỏ ⇒ không lấy (`bi_bai_bo`); hết đường leo ⇒ `khong_co_chunk`.
    """
    base = target_id
    while base:
        if base in repealed:
            return None, "", "bi_bai_bo"
        branch = _s1_branch_chunks(state, base, question)
        if branch:
            return branch[0], base, ""
        head, sep, _tail = base.rpartition(".")
        if not sep:  # hết mức provision: không leo xuống cả văn bản
            break
        base = head
    return None, "", "khong_co_chunk"


def _step_s2(state: _Pipeline) -> None:
    """Bước cấu trúc S2: Mở rộng tham chiếu tối thiểu, **ưu tiên thấp nhất**.

    Hạt giống = top-`config.s2_seeds` ứng viên **nội dung** sau gộp (chunk do S1/S3a
    ghim không làm hạt giống: chúng là bước cấu trúc, không phải kết quả gộp). Mỗi
    hạt giống lấy provision đích của Quan hệ tham chiếu hai chiều rồi **top-1** chunk
    trong nhánh theo điểm BM25 của câu hỏi; tối đa `config.cap_s2` ô qua
    `promote_structural` (chung trần ⌊N/2⌋, thứ tự S1 > S3a > S2). Đích đã nằm trong
    N hoặc bị bãi bỏ thì bỏ qua, ô không lấp được trả lại ứng viên kế tiếp.

    **Mặc định tắt**: chỉ chạy khi `s2` có trong `config.steps`; không chọn thì
    Bằng chứng y hệt trước.
    """
    question = state.query.raw or state.query.parts[0]
    seeds: list[str] = []
    for chunk, label in state.candidates:
        if label in STRUCTURAL_STEPS:
            continue
        if chunk["provision_id"] not in seeds:
            seeds.append(chunk["provision_id"])
        if len(seeds) >= state.config.s2_seeds:
            break
    repealed = {
        row.get("id")
        for row in state.provisions
        if provision_status(row) == STATUS_REPEALED
    }
    used = {
        chunk["chunk_id"] for chunk, _ in state.candidates[: state.config.budget]
    }
    entries: list[tuple[dict, str]] = []
    anchors: dict[str, str] = {}
    skipped: dict[str, str] = {}
    for seed in seeds:
        for target in _s2_edges(state, seed):
            if target in skipped:
                continue
            chunk, anchor, reason = _s2_target_chunk(state, target, question, repealed)
            if chunk is None:
                skipped[target] = reason
                continue
            if chunk["chunk_id"] in used:
                skipped[target] = "da_co_trong_N"
                continue
            used.add(chunk["chunk_id"])
            anchors[target] = anchor
            entries.append((chunk, "s2"))
    state.steps["s2"] = {
        "seeds": seeds,
        "anchor": anchors,
        "skipped": skipped,
        "slots": promote_structural(state, entries, state.config.cap_s2, "s2"),
        "ranked": [chunk["chunk_id"] for chunk, _ in entries],
    }


STEPS["s2"] = _step_s2


STEPS["bm25"] = _step_bm25
STEPS["dense"] = _step_dense
STEPS["rrf"] = _step_rrf
STEPS["rerank"] = _step_rerank


def _read_rows(path: Path) -> tuple[dict, ...]:
    """Dòng của một tệp jsonl artifact; thiếu tệp ⇒ rỗng (fixture cũ không có).

    Bước S3a (ticket 14) và S2 (ticket 15) đọc `provisions.jsonl`/`relations.jsonl`
    từ đây, nên hai ticket đó không phải sửa `Retriever.build`.
    """
    if not path.exists():
        return ()
    return tuple(build.read_jsonl(path))


class Retriever:
    """Bộ truy hồi của một Bản corpus: dựng một lần, gọi đồng bộ, không phụ thuộc PG."""

    def __init__(
        self,
        *,
        chunks: list[dict],
        corpus_code: str,
        startup: dict | None = None,
        address: AddressIndex | None = None,
        dense_url: str = "",
        dense_collection: str = "",
        provisions: tuple[dict, ...] = (),
        relations: tuple[dict, ...] = (),
    ) -> None:
        self.corpus_code = corpus_code
        self.startup = startup or {}
        self.address = address
        self.dense_url = dense_url
        self.dense_collection = dense_collection
        self.provisions = provisions
        self.relations = relations
        self._index = ChunkIndex.build(chunks)

    @classmethod
    def build(
        cls,
        artifacts: Path | None = None,
        *,
        sources: Mapping[str, startup.Reader] | None = None,
        dense_url: str = "",
        dense_collection: str = "",
    ) -> "Retriever":
        """Dựng từ artifact của Bản corpus (tệp chunk sẵn sàng index, ADR-0008).

        `sources` là các nguồn ngoài để kiểm mã Bản corpus lúc khởi động (ticket P3-10);
        mặc định `{}` nên test/fixture không cần Qdrant hay PG (sản phẩm truyền
        `sources=startup.LIVE_SOURCES`). `dense_url`/`dense_collection` là cặp Qdrant
        của lượt đo (ticket P3-13): harness truyền cờ `--url`/`--collection`, để trống
        thì bước `dense` lấy mặc định — số đo cũ không đổi.

        Chỉ mục địa chỉ (S1) dựng từ `provisions.jsonl`/`documents.jsonl`/
        `relations.jsonl` của cùng artifact; thiếu `provisions.jsonl` thì `address`
        là `None` và bước `s1` báo lỗi rõ khi được chọn.
        """
        directory = artifacts or build.COMMITTED
        chunks, code = read_chunks(directory / CHUNKS_FILENAME)
        report = startup.verify(
            directory, corpus_code=code, chunk_count=len(chunks), sources=sources
        )
        return cls(
            chunks=chunks,
            corpus_code=code,
            startup=report,
            address=AddressIndex.from_artifact(directory),
            dense_url=dense_url,
            dense_collection=dense_collection,
            provisions=_read_rows(directory / "provisions.jsonl"),
            relations=_read_rows(directory / "relations.jsonl"),
        )

    def search(self, query: Query, config: VariantConfig | None = None) -> Evidence:
        """Chạy các bước của `config` theo thứ tự, cắt đúng N chunk, trả Bằng chứng."""
        cfg = config or VARIANTS[DEFAULT_VARIANT]
        state = _Pipeline(
            query=query,
            config=cfg,
            index=self._index,
            address=self.address,
            provisions=self.provisions,
            relations=self.relations,
            dense_url=self.dense_url,
            dense_collection=self.dense_collection,
        )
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
    # S1 là **bước** của bộ truy hồi (ticket P3-13), không phải nhánh ghép riêng:
    # `s1` = chỉ tra theo địa chỉ (mức chunk, trần `cap_s1`); `b2s1` = hybrid + S1.
    # `r1`/`r2` = rerank ứng viên **nội dung** của hybrid rồi áp S1 (chunk S1 không
    # bị chấm lại); `b2r1`/`b2r2` giữ nguyên là rerank trên hybrid, không S1.
    "s1": VariantConfig(name="s1", steps=("s1",)),
    "b2s1": VariantConfig(name="b2s1", steps=("bm25", "dense", "rrf", "s1")),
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
    "r1": VariantConfig(
        name="r1", steps=("bm25", "dense", "rrf", "rerank", "s1"), rerank="r1"
    ),
    "r2": VariantConfig(
        name="r2",
        steps=("bm25", "dense", "rrf", "rerank", "s1"),
        rerank="r2",
        rerank_pool=10,
        r2_weights="artifacts/reranker/checkpoint-4500",
    ),
    # S2 (ticket P3-15) — mở rộng tham chiếu tối thiểu: hàng ablation chạy **sau** S1
    # (đúng thứ tự ưu tiên S1 > S3a > S2) và mặc định tắt; tune m/e ở ticket 18.
    "b2s1s2": VariantConfig(
        name="b2s1s2", steps=("bm25", "dense", "rrf", "s1", "s2")
    ),
}

# Biến thể mặc định của sản phẩm: ticket 18 chốt theo quy tắc ADR-0019.
DEFAULT_VARIANT = "b0"
