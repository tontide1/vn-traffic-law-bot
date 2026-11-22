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
import tomllib
from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass, field, fields, replace
from datetime import date
from pathlib import Path

from traffic_law_chatbot.corpus import build
from traffic_law_chatbot.retrieval import rerank as R
from traffic_law_chatbot.retrieval import startup
from traffic_law_chatbot.retrieval.address_lookup import (
    AddressIndex,
    missed_address_strings,
)
from traffic_law_chatbot.retrieval.chunk_file import CHUNKS_FILENAME, read_chunks
from traffic_law_chatbot.retrieval.chunk_index import (
    STATUS_AMENDED,
    STATUS_LIVE,
    STATUS_REPEALED,
    ChunkIndex,
    provision_status,
)
from traffic_law_chatbot.retrieval.fold import fold_diacritics
from traffic_law_chatbot.retrieval.tokenizer import tokenize

__all__ = [
    "DEFAULT_VARIANT",
    "EFFECTIVITY_PATH",
    "NOTE_AMENDED",
    "NOTE_EFFECTIVE_FROM",
    "NOTE_REPEALED",
    "PROFILES",
    "STEPS",
    "STRUCTURAL_STEPS",
    "VARIANTS",
    "Evidence",
    "EvidenceChunk",
    "Query",
    "Retriever",
    "VariantConfig",
    "display_address",
    "load_query_normalization",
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
    # Hạn mức mỗi Câu hỏi con khi gộp (ticket P3-17): 0 = chia đều N cho các phần
    # (`ceil(budget / số phần)`); khác 0 thì mỗi phần lấy từng đó chunk mỗi lượt.
    part_quota: int = 0
    # Bảng chuẩn hoá truy vấn cho bước S3b (ticket P3-16): rỗng = bảng thật
    # `docs/corpus/query_normalization.toml`. Test dùng bảng tạm qua trường này.
    s3b_table: str = ""
    # "Hôm nay" của bước S3a (ticket 14): chuỗi ISO `YYYY-MM-DD` để test tất định;
    # để trống thì S3a lấy ngày hệ thống. Là **tham số** (dữ liệu cấu hình), không
    # phải ngày chôn trong code; mặc định `""` nên mã băm cấu hình ổn định.
    today: str = ""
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


def _part_quota(config: VariantConfig, n_parts: int) -> int:
    """Hạn mức mỗi phần: cấu hình, hoặc chia đều N (ticket P3-17)."""
    import math

    if config.part_quota > 0:
        return config.part_quota
    return max(1, math.ceil(config.budget / max(1, n_parts)))


def _merge_by_quota(
    per_part: list[list[tuple[dict, str]]], quota: int
) -> list[tuple[dict, str]]:
    """Gộp các danh sách theo từng phần theo hạn mức (ticket P3-17).

    Mỗi lượt lấy tới `quota` chunk của từng phần theo thứ tự; khử trùng theo
    `chunk_id` (chunk trùng không tốn ô); phần hết trước thì phần khác lấp tiếp
    nên danh sách vẫn dài khi còn ứng viên. Một phần ⇒ y hệt danh sách gốc.
    """
    merged: list[tuple[dict, str]] = []
    seen: set[str] = set()
    indices = [0] * len(per_part)
    more = True
    while more:
        more = False
        for i, hits in enumerate(per_part):
            n = 0
            while n < quota and indices[i] < len(hits):
                chunk, label = hits[indices[i]]
                indices[i] += 1
                if chunk["chunk_id"] in seen:
                    continue
                seen.add(chunk["chunk_id"])
                merged.append((chunk, label))
                n += 1
            if indices[i] < len(hits):
                more = True
    return merged


def _step_bm25(state: _Pipeline) -> None:
    """Bước nội dung của `b0`: BM25 trên tệp chunk.

    Mỗi phần (Câu hỏi con) lấy `pool` ứng viên rồi gộp theo **hạn mức mỗi phần**
    (`_merge_by_quota`, ticket P3-17) để vế nào cũng có mặt; khử trùng theo
    `chunk_id` (một chunk một ô).
    """
    depth = max(state.config.budget, state.config.pool)
    per_part = [
        [(chunk, "bm25") for chunk, _ in state.index.search(part, k=depth)]
        for part in state.query.parts
    ]
    merged = _merge_by_quota(per_part, _part_quota(state.config, len(per_part)))
    state.candidates = merged
    for chunk, _ in merged:
        state.pool.setdefault(chunk["chunk_id"], (chunk, "bm25"))
    state.steps["bm25"]["candidates"] = len(merged)
    state.steps["bm25"]["ranked"] = [c["chunk_id"] for c, _ in merged]
    state.steps["bm25"]["per_part"] = [
        [c["chunk_id"] for c, _ in hits] for hits in per_part
    ]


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
    """URL Qdrant + collection mặc định (harness đo truyền cờ riêng, ticket 11).

    URL đọc từ env `QDRANT_URL` (compose P5 đặt Qdrant ở service riêng); trước
    18/10/2026 biến này hardcode ở đây nên `.env` không có tác dụng.
    """
    from traffic_law_chatbot.retrieval import embed_index as EI, startup

    return startup.qdrant_url(), EI.COLLECTION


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

    Mỗi phần lấy `pool` ứng viên rồi gộp theo hạn mức như `bm25`; chunk mang nhãn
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
        per_part: list[list[tuple[dict, str]]] = []
        for part in state.query.parts:
            with _GPU_LOCK:
                hits = EI.search_dense(
                    backend["client"],
                    backend["model"],
                    part,
                    k=depth,
                    collection=collection,
                )
            per_part.append(
                [(by_point[h["id"]], "dense") for h in hits if h["id"] in by_point]
            )
    except Exception as exc:  # noqa: BLE001 - mọi lỗi dense đều hạ cấp, không ném
        state.degraded_reason = f"dense tắt ({type(exc).__name__}): dùng BM25"
        state.steps["dense"] = {"candidates": 0, "degraded": True}
        return
    merged = _merge_by_quota(per_part, _part_quota(state.config, len(per_part)))
    for chunk, _ in merged:
        state.pool[chunk["chunk_id"]] = (chunk, "dense")
    state.candidates = merged
    state.steps["dense"] = {
        "candidates": len(merged),
        "ranked": [c["chunk_id"] for c, _ in merged],
        "per_part": [[c["chunk_id"] for c, _ in hits] for hits in per_part],
    }


STEPS["dense"] = _step_dense


def _step_rrf(state: _Pipeline) -> None:
    """Bước gộp của `b2`: mỗi phần fuse RRF riêng rồi gộp theo hạn mức.

    Mỗi phần chạy hybrid **riêng** (fuse các bảng `per_part` của bước nguồn với k
    từ cấu hình, ticket P3-17); các bảng hybrid từng phần gộp bằng `_merge_by_quota`.
    Chunk hợp nhất mang nhãn `hop_nhat`. Chạy sau các bước nguồn trong
    `config.steps`. Một phần ⇒ y hệt fuse gộp cũ.
    """
    from traffic_law_chatbot.retrieval.eval import rrf_fuse

    sources = {
        name: info["per_part"]
        for name, info in state.steps.items()
        if isinstance(info, dict) and info.get("per_part")
    }
    n_parts = max((len(lists) for lists in sources.values()), default=1)
    fused_parts: list[list[tuple[dict, str]]] = []
    for i in range(n_parts):
        order = {
            name: {"q": lists[i] if i < len(lists) else []}
            for name, lists in sources.items()
        }
        fused = rrf_fuse(order, k=state.config.rrf_k)["q"]
        fused_parts.append(
            [
                (state.pool[chunk_id][0], "hop_nhat")
                for chunk_id in fused
                if chunk_id in state.pool
            ]
        )
    merged = _merge_by_quota(fused_parts, _part_quota(state.config, n_parts))
    state.candidates = merged
    state.steps["rrf"] = {
        "candidates": len(merged),
        "sources": sorted(sources),
        "per_part": [[c["chunk_id"] for c, _ in part] for part in fused_parts],
    }


def _rerank_backend(model_key: str, r2_weights: str):
    """Bundle reranker dùng chung, nạp lười một lần mỗi tiến trình trong khoá GPU.

    `model_key`: "r1" (HF public, revision ghim) hoặc "r2" (checkpoint-4500).
    R2 thiếu trọng số thì `ModelUnavailable` rõ ràng khi được **chọn** (giữ hành vi
    harness cũ); thiếu extra thì `ModelUnavailable` để bước hạ cấp, không lỗi.
    Monkeypatch `_RERANK_BACKEND` là seam thay bộ chấm giả (test không cần GPU).
    """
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
    """Bước chấm lại của `b2r1`/`b2r2`/`b2rj`: mỗi phần chấm pool hybrid riêng.

    Chấm đúng `chunk["text"]` (chuỗi trong tệp chunk), KHÔNG chấm text dòng
    provision. Mỗi phần chấm tới `config.rerank_pool` ứng viên của chính nó với
    câu của phần đó (ticket P3-17), rồi gộp theo hạn mức; chunk ngoài pool giữ
    nguyên phía sau, Bằng chứng vẫn đúng N. Chỉ sắp xếp lại ứng viên hybrid hiện
    có — chunk do bước cấu trúc chọn (S1/S3a/S2, ticket 13–17) không bị chấm lại.
    Model cục bộ (R1/R2) chấm trong `_GPU_LOCK`; RJ (Jev qua API, ticket P4-15)
    gọi mạng nên **không** giữ khoá GPU. Thiếu extra/API lỗi (giao dịch) thì hạ cấp
    (`degraded`), không ném; lỗi **cấu hình** của RJ (thiếu env/khoá/model) thì ném
    ra ngoài — hạ cấp toàn lượt sẽ ra số của hybrid đội `config_hash` của RJ.
    Một phần ⇒ y hệt chấm gộp cũ.
    """
    model_key = state.config.rerank or "r1"
    jev = model_key.split(":")[0] == "rj"
    # Lỗi cấu hình phải ném **trước** `try`: trong `try` nó bị `except Exception` nuốt
    # thành "rerank tắt" cho cả 255 câu (ticket P4-15 §5).
    rj_cfg = R.rj_config() if jev else None
    # Chỉ chấm lại ứng viên **nội dung**: chunk do bước cấu trúc (S1/S3a/S2) chọn
    # giữ nguyên vị trí ở đầu danh sách (ADR-0018, ticket P3-13).
    structural = [item for item in state.candidates if item[1] in STRUCTURAL_STEPS]
    content = [item for item in state.candidates if item[1] not in STRUCTURAL_STEPS]
    groups = _group_by_part(state, content)
    pools = [group[: state.config.rerank_pool] for group in groups]
    if not any(pools):
        state.steps["rerank"] = {"candidates": 0}
        return
    # Câu nhiều phần chấm nhiều lượt: **cộng dồn** phí + `max(ms)` + giữ model/provider
    # đầu tiên khác None, nếu không $/câu của chương RQ2 chỉ còn phí của phần cuối.
    jev_meta: dict = {"mode": "", "noul_sha": "", "model": None, "provider": None,
                      "cost_usd": None, "jev_ms": 0.0, "retries": 0}
    try:
        # `r2_weights` chỉ có nghĩa với R2; truyền cho R1/RJ chỉ làm lệch khoá cache.
        weights = state.config.r2_weights if model_key == "r2" else ""
        bundle = None if jev else _rerank_backend(model_key, weights)
        ordered_groups: list[list[tuple[dict, str]]] = []
        for part, pool in zip(state.query.parts, pools):
            if not pool:
                ordered_groups.append([])
                continue
            texts = [chunk["text"] for chunk, _ in pool]
            if jev:
                got = R.score_chunks_jev(part, texts, key=model_key, cfg=rj_cfg)
                scores = got.scores
                jev_meta["mode"] = got.mode
                jev_meta["noul_sha"] = R.noul_sha()
                jev_meta["model"] = jev_meta["model"] or got.model
                jev_meta["provider"] = jev_meta["provider"] or got.provider
                if got.cost_usd is not None:
                    known = jev_meta["cost_usd"] or 0.0
                    jev_meta["cost_usd"] = known + got.cost_usd
                jev_meta["jev_ms"] = max(jev_meta["jev_ms"], got.ms)
                jev_meta["retries"] += got.retries
            else:
                with _GPU_LOCK:
                    scores = R.score_pairs(bundle, part, texts)
            order = R.reranked_order([c["chunk_id"] for c, _ in pool], scores)
            by_id = {c["chunk_id"]: (c, tag) for c, tag in pool}
            ordered_groups.append([by_id[cid] for cid in order])
    except R.ModelUnavailable as exc:
        if model_key == "r2":
            # R2 được chọn mà thiếu trọng số: lỗi rõ ràng, không bịa số.
            raise
        state.degraded_reason = f"rerank tắt ({type(exc).__name__}): giữ thứ tự cũ"
        state.steps["rerank"] = {"candidates": 0, "degraded": True}
        return
    except Exception as exc:  # noqa: BLE001 - OOM/lỗi tải file/call API cũng hạ cấp, không ném
        # `JevError` mang `.reason` (timeout/het_quota/loi) — cần phân biệt được lý do
        # hạ cấp trong báo cáo lượt đo (ADR-0026), các lỗi khác thì ghi tên lớp.
        ly_do = getattr(exc, "reason", "") or type(exc).__name__
        state.degraded_reason = f"rerank tắt ({ly_do}): giữ thứ tự cũ"
        info = {"candidates": 0, "degraded": True}
        if jev:
            # Số thử lại của **phần vừa hỏng** đi theo exception (không có `JevScores`),
            # cộng với các phần trước đã chạy xong.
            info["retries"] = jev_meta["retries"] + getattr(exc, "retries", 0)
        state.steps["rerank"] = info
        return
    ranked = _merge_by_quota(
        ordered_groups, _part_quota(state.config, len(ordered_groups))
    )
    in_pool = {c["chunk_id"] for c, _ in ranked}
    rest = [item for item in content if item[0]["chunk_id"] not in in_pool]
    state.candidates = structural + ranked + rest
    # Trace của R1/R2 giữ nguyên dạng cũ (`model` = khoá model cục bộ). Với RJ, `model`
    # phải là model **API trả về** (AGENTS.md, cùng quy ước với `jev.decide`) nên khoá
    # cấu hình đổi tên thành `model_key`.
    info = {"candidates": len(ranked), "model": model_key}
    if jev:
        info["model_key"] = model_key
        info |= jev_meta
    state.steps["rerank"] = info


def _group_by_part(
    state: _Pipeline, items: list[tuple[dict, str]]
) -> list[list[tuple[dict, str]]]:
    """Nhóm ứng viên theo Câu hỏi con (ticket P3-17).

    Chunk thuộc phần đầu tiên có nó trong bảng `per_part` gần nhất (rrf, rồi tới
    dense/bm25); chunk lạ (cấu hình không qua bước nội dung) vào phần 0. Thứ tự
    trong nhóm giữ theo danh sách vào.
    """
    per_part: list[list[str]] = []
    for name in ("rrf", "dense", "bm25"):
        info = state.steps.get(name)
        if isinstance(info, dict) and info.get("per_part"):
            per_part = info["per_part"]
            break
    owner: dict[str, int] = {}
    for i, ids in enumerate(per_part):
        for cid in ids:
            owner.setdefault(cid, i)
    groups: list[list[tuple[dict, str]]] = [[] for _ in state.query.parts]
    for item in items:
        groups[owner.get(item[0]["chunk_id"], 0)].append(item)
    return groups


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


# --- S3b: Chuẩn hoá truy vấn (ticket P3-16) ----------------------------------

S3B_APPROVED = "đã duyệt"
_S3B_TABLE = (
    Path(__file__).resolve().parents[3] / "docs" / "corpus" / "query_normalization.toml"
)


def load_query_normalization(path: Path | None = None) -> list[dict]:
    """Dòng **đã được duyệt** của bảng chuẩn hoá truy vấn (ticket P3-04).

    Chỉ dòng `status = "đã duyệt"` có hiệu lực (`đề xuất` và `loại` vô hiệu). Chủ dự
    án duyệt thêm hoặc loại một dòng bằng cách đổi `status` trong
    `docs/corpus/query_normalization.toml` — bước tự có hiệu lực, không phải sửa code
    (ADR-0004 addendum, ADR-0019); tập dòng đã duyệt do test của bảng sở hữu.
    """
    import tomllib

    table = Path(path) if path else _S3B_TABLE
    if not table.exists():
        raise ValueError(f"thiếu bảng chuẩn hoá truy vấn: {table}")
    rows = tomllib.loads(table.read_text(encoding="utf-8")).get("rows", [])
    return [
        {"surface": row["surface"], "legal": row["legal"]}
        for row in rows
        if row.get("status") == S3B_APPROVED and row.get("surface") and row.get("legal")
    ]


def _s3b_matches(part: str, rows: list[dict]) -> list[dict]:
    """Dòng khớp trong `part`: **cụm dài nhất trước**, không chồng lấn, mỗi cụm một lần.

    Mọi lần xuất hiện (không phân biệt hoa thường) thành ứng viên `(dài, vị trí)`; xét
    dài nhất trước rồi bỏ ứng viên chồng lấn, nên "xe máy chuyên dùng" chiếm chỗ và
    dòng "xe máy" **không** áp tại vị trí đó. Trả theo thứ tự xuất hiện đầu tiên.
    """
    lowered = part.lower()
    candidates: list[tuple[int, int, int]] = []
    for index, row in enumerate(rows):
        surface = row["surface"].lower()
        start = lowered.find(surface)
        while start != -1:
            candidates.append((len(surface), start, index))
            start = lowered.find(surface, start + 1)
    candidates.sort(key=lambda item: (-item[0], item[1], item[2]))
    taken: list[tuple[int, int]] = []
    chosen: list[tuple[int, int]] = []
    for length, start, index in candidates:
        end = start + length
        if any(
            start < other_end and other_start < end for other_start, other_end in taken
        ):
            continue
        taken.append((start, end))
        chosen.append((start, index))
    chosen.sort()
    out: list[dict] = []
    seen: set[int] = set()
    for _start, index in chosen:
        if index in seen:
            continue
        seen.add(index)
        out.append(rows[index])
    return out


def _step_s3b(state: _Pipeline) -> None:
    """Bước Chuẩn hoá truy vấn (S3b): **thêm** cụm luật đã duyệt vào cuối mỗi câu.

    Chạy **trước** hybrid nên cùng chuỗi đi vào cả BM25 lẫn dense (hai bước đọc
    `state.query.parts`). Chữ gốc giữ nguyên, chỉ nối thêm; mỗi cụm tối đa một lần;
    khớp cụm dài nhất trước. Chỉ dòng `status = "đã duyệt"` có hiệu lực — `đề xuất`
    và `loại` vô hiệu — và bước vẫn **tắt trong mặc định** của sản phẩm (`b2s1s3a`,
    ADR-0020). `raw` (câu thô) KHÔNG đổi để S1
    vẫn đọc địa chỉ từ chữ người dùng. Không lọc theo nhãn loại phương tiện rút từ
    cấu trúc (ADR-0004 addendum).
    """
    rows = load_query_normalization(state.config.s3b_table or None)
    per_part: list[dict] = []
    normalized_parts: list[str] = []
    changed = False
    for part in state.query.parts:
        applied = _s3b_matches(part, rows)
        normalized = part
        if applied:
            normalized = part + " " + " ".join(row["legal"] for row in applied)
            changed = True
        normalized_parts.append(normalized)
        per_part.append(
            {
                "part": part,
                "applied": [
                    {"surface": row["surface"], "legal": row["legal"]}
                    for row in applied
                ],
                "normalized": normalized,
            }
        )
    if changed:
        # Các bước sau (bm25/dense) đọc `state.query.parts` ⇒ cùng chuỗi đã nối đi
        # vào cả hai nguồn mà không phải sửa bước cũ nào.
        state.query = replace(state.query, parts=tuple(normalized_parts))
    state.steps.setdefault("s3b", {}).update(
        {"approved_rows": len(rows), "per_part": per_part}
    )


STEPS["s3b"] = _step_s3b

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


# --- S3a: Hiệu lực và Ghi chú hiệu lực (ticket P3-14) ------------------------
#
# Bước Hiệu lực đọc trạng thái hiệu lực từ artifact (`provisions.jsonl`,
# `relations.jsonl` — ticket 14/15 dùng chung hai trường `_Pipeline`) và `status`/
# `via` của chunk sẵn sàng index, rồi sinh **Ghi chú hiệu lực** — dữ liệu có cấu
# trúc do code sinh (không do LLM), **không chiếm ô** trong N (ADR-0018). Bốn loại:
#
#   (a) chunk bị sửa đổi, **văn bản sửa đổi riêng nằm trong index** (nhóm G2):
#       đặt chunk của provision sửa đổi **ngay trước** chunk cũ — cặp (chunk sửa
#       đổi, chunk cũ) đi qua `promote_structural` như một khối cấu trúc (2 ô,
#       trần `cap_s3a`); kèm Ghi chú "đã bị sửa đổi bởi …";
#   (b) chunk bị sửa đổi, `via` nằm trong **chính bản hợp nhất** (nhóm G1): chỉ
#       Ghi chú, không thêm chunk;
#   (c) provision **bị bãi bỏ** (địa chỉ trỏ tới nó): không chunk, chỉ Ghi chú
#       "đã bị bãi bỏ bởi …";
#   (d) **hiệu lực tương lai** (bảng viết tay `effectivity_future.toml`): chunk
#       thuộc bảng kèm Ghi chú "có hiệu lực từ <ngày>" khi ngày đó **sau** "hôm
#       nay" (tham số `VariantConfig.today`, để trống thì lấy ngày hệ thống).
#
# Phân biệt **sửa đổi trực tiếp** (provision/chunk có `via` riêng) và **gián tiếp**
# (chỉ thừa hưởng `bi_sua_doi` từ cha — `status_inherited_from` của dòng provision):
# ghi gián tiếp **không** khẳng định chính chunk bị sửa và **không** đặt chunk sửa
# đổi lên trước (kết luận ticket 03).

# Loại Ghi chú hiệu lực (khoá `kind` của mỗi Ghi chú).
NOTE_AMENDED = "bi_sua_doi"  # đã bị sửa đổi bởi …
NOTE_REPEALED = "bi_bai_bo"  # đã bị bãi bỏ bởi …
NOTE_EFFECTIVE_FROM = "co_hieu_luc_tu"  # có hiệu lực từ <ngày>

# Bảng hiệu lực tương lai (ticket 03, mục D2): tệp viết tay có nguồn trong git,
# mỗi dòng là một provision + ngày hiệu lực + câu nêu ngày nguyên văn trong corpus.
# Đọc lười một lần; test trỏ `EFFECTIVITY_PATH` vào bảng fixture.
EFFECTIVITY_PATH = (
    Path(__file__).resolve().parents[3] / "docs" / "corpus" / "effectivity_future.toml"
)
_EFFECTIVITY: dict[str, dict] | None = None


def _load_effectivity(path: Path) -> dict[str, dict]:
    """Bảng hiệu lực tương lai: `provision_id` → dòng; thiếu tệp ⇒ rỗng."""
    if not path.exists():
        return {}
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    return {row["provision_id"]: row for row in data.get("rows", ())}


def _effectivity_rows() -> dict[str, dict]:
    global _EFFECTIVITY
    if _EFFECTIVITY is None:
        _EFFECTIVITY = _load_effectivity(EFFECTIVITY_PATH)
    return _EFFECTIVITY


def _make_note(
    kind: str,
    provision_id: str,
    *,
    direct: bool | None = None,
    via: tuple[str, ...] = (),
    source_doc: str | None = None,
    effective_from: str | None = None,
    chunk_id: str | None = None,
) -> dict:
    """Ghi chú hiệu lực dạng dữ liệu có cấu trúc (khoá ổn định cho tầng trên)."""
    source = ", ".join(display_address(item) for item in via)
    address = display_address(provision_id)
    if kind == NOTE_AMENDED:
        if direct is False:
            message = f"nội dung này nằm trong điều đã bị sửa đổi bởi {source}"
        else:
            message = f"{address} đã bị sửa đổi bởi {source}"
    elif kind == NOTE_REPEALED:
        message = f"{address} đã bị bãi bỏ bởi {source}"
    else:
        message = f"{address} có hiệu lực từ {effective_from}"
    return {
        "kind": kind,
        "provision_id": provision_id,
        "direct": direct,
        "via": list(via),
        "source_doc": source_doc,
        "effective_from": effective_from,
        "chunk_id": chunk_id,
        "message": message,
    }


def _repeal_sources(pid: str, row: dict, relations: tuple[dict, ...]) -> list[str]:
    """Provision/văn bản bãi bỏ một provision: `status_via`, nếu trống thì Quan hệ."""
    via = [str(item) for item in (row.get("status_via") or ())]
    if via:
        return via
    out: list[str] = []
    for relation in relations:
        if relation.get("target_id") != pid:
            continue
        if relation.get("kind") not in ("bai_bo", "thay_the"):
            continue
        source = relation.get("source_id") or relation.get("source_doc")
        if source and source not in out:
            out.append(source)
    return out


def _step_s3a(state: _Pipeline) -> None:
    """Bước cấu trúc S3a: đặt provision sửa đổi trước chunk cũ + sinh Ghi chú hiệu lực.

    Chunk bị sửa đổi **trực tiếp** mà văn bản sửa đổi riêng nằm trong index ⇒ cặp
    (chunk sửa đổi, chunk cũ) đi qua `promote_structural` (2 ô, trần `cap_s3a`).
    Ghi chú sinh cho chunk trong ngân sách bằng chứng và cho provision bị bãi bỏ mà
    Tra theo địa chỉ (S1) đã phân giải; Ghi chú **không chiếm ô** trong N.
    """
    cfg = state.config
    by_id = {row["id"]: row for row in state.provisions if row.get("id")}
    indexed_docs = {row["doc_id"] for row in state.provisions if row.get("index")}
    chunks_by_prov: dict[str, list[dict]] = {}
    for chunk in state.index.chunks:
        chunks_by_prov.setdefault(chunk["provision_id"], []).append(chunk)

    def amending_chunk(source_id: str) -> dict | None:
        exact = chunks_by_prov.get(source_id)
        if exact:
            return exact[0]
        for pid, chunks in chunks_by_prov.items():
            if pid.startswith(source_id + "."):
                return chunks[0]
        return None

    def amendment(chunk: dict) -> tuple[dict, dict] | None:
        """`(chunk sửa đổi cần đặt trước, Ghi chú)`; None nếu không phải ca (a)."""
        row = by_id.get(chunk["provision_id"], {})
        via = tuple(chunk.get("via") or row.get("status_via") or ())
        if not via:
            return None
        direct = not row.get("status_inherited_from")
        source = None
        if direct:
            for item in via:
                if item.split(":", 1)[0] in indexed_docs:
                    source = amending_chunk(item)
                    if source is not None:
                        break
        return source, _make_note(
            NOTE_AMENDED,
            chunk["provision_id"],
            direct=direct,
            via=via,
            source_doc=via[0].split(":", 1)[0],
            chunk_id=chunk["chunk_id"],
        )

    # (a) cặp (chunk sửa đổi, chunk cũ) theo thứ tự ứng viên: đặt chunk sửa đổi qua
    # phân bổ ô dùng chung (trần `cap_s3a`), rồi đưa chunk cũ **ngay sau** nó. Chunk
    # cũ đã ở Bằng chứng nên không tính thêm ô, chỉ đổi vị trí.
    pairs: list[tuple[dict, dict]] = []
    for chunk, _label in state.candidates:
        if chunk.get("status") != STATUS_AMENDED:
            continue
        found = amendment(chunk)
        if found is None:
            continue
        source, _note = found
        if source is not None and source["chunk_id"] != chunk["chunk_id"]:
            pairs.append((source, chunk))

    before = set(state.structural_ids)
    used = promote_structural(
        state, [(source, "s3a") for source, _ in pairs], cfg.cap_s3a, "s3a"
    )
    promoted = {cid for cid in state.structural_ids if cid not in before}
    amended_after: dict[str, list[dict]] = {}
    for source, old in pairs:
        if source["chunk_id"] in promoted:
            amended_after.setdefault(source["chunk_id"], []).append(old)
    if amended_after:
        candidate_by_id = {item[0]["chunk_id"]: item for item in state.candidates}
        ordered: list[tuple[dict, str]] = []
        placed: set[str] = set()
        for item in state.candidates:
            cid = item[0]["chunk_id"]
            if cid in placed:
                continue
            ordered.append(item)
            placed.add(cid)
            for old in amended_after.get(cid, ()):
                moved = candidate_by_id.get(old["chunk_id"])
                if moved is not None and moved[0]["chunk_id"] not in placed:
                    ordered.append(moved)
                    placed.add(moved[0]["chunk_id"])
        state.candidates = ordered

    # (b)-(d) Ghi chú cho chunk trong ngân sách bằng chứng (không chiếm ô).
    today = date.fromisoformat(cfg.today) if cfg.today else date.today()
    table = _effectivity_rows()
    notes = list(state.notes)
    seen = {(note["kind"], note["provision_id"]) for note in notes}

    def add(note: dict) -> None:
        key = (note["kind"], note["provision_id"])
        if key not in seen:
            seen.add(key)
            notes.append(note)

    for chunk, _label in state.candidates[: cfg.budget]:
        row = by_id.get(chunk["provision_id"], {})
        if chunk.get("status") == STATUS_AMENDED:
            found = amendment(chunk)
            if found is not None:
                add(found[1])
        elif chunk.get("status") == STATUS_REPEALED:
            sources = _repeal_sources(chunk["provision_id"], row, state.relations)
            add(
                _make_note(
                    NOTE_REPEALED,
                    chunk["provision_id"],
                    via=tuple(sources),
                    source_doc=sources[0].split(":", 1)[0] if sources else None,
                    chunk_id=chunk["chunk_id"],
                )
            )
        effective_rows = _effectivity_matches(chunk["provision_id"], table)
        for row in effective_rows:
            if date.fromisoformat(row["effective_from"]) > today:
                add(
                    _make_note(
                        NOTE_EFFECTIVE_FROM,
                        row["provision_id"],
                        effective_from=row["effective_from"],
                        chunk_id=chunk["chunk_id"],
                    )
                )

    # (c) địa chỉ S1 trỏ provision bị bãi bỏ: không chunk, chỉ Ghi chú.
    for pid in state.steps.get("s1", {}).get("provisions", ()):
        row = by_id.get(pid)
        if row is None or row.get("status") != STATUS_REPEALED:
            continue
        sources = _repeal_sources(pid, row, state.relations)
        add(
            _make_note(
                NOTE_REPEALED,
                pid,
                via=tuple(sources),
                source_doc=sources[0].split(":", 1)[0] if sources else None,
            )
        )

    state.notes = notes
    info = state.steps.setdefault("s3a", {})
    info.update(
        {
            "slots": used,
            "slots_cap": cfg.cap_s3a,
            "notes": len(notes),
            "kinds": sorted({note["kind"] for note in notes}),
        }
    )


def _effectivity_matches(pid: str, table: dict[str, dict]) -> list[dict]:
    """Dòng bảng hiệu lực tương lai "thuộc" chunk có provision `pid`.

    Chunk có thể ở mức **Điều** (chứa Khoản/Điểm có mốc hiệu lực tương lai) hoặc
    đúng provision của bảng ⇒ khớp khi `pid` bằng, là con, hoặc là cha của khoá bảng.
    """
    rows: list[dict] = []
    for key, row in table.items():
        if pid == key or pid.startswith(key + ".") or key.startswith(pid + "."):
            rows.append(row)
    rows.sort(key=lambda row: row["provision_id"])
    return rows


STEPS["s3a"] = _step_s3a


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
        # Chỉ dựng khi có truy vấn gõ không dấu (xem `lookup`); ~8 MB cho corpus
        # hiện tại.
        self._folded: list[str] | None = None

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

        `sources` là các nguồn ngoài để kiểm mã Bản corpus lúc khởi động (ticket P3-10).
        Mặc định (`None`): dùng `startup.LIVE_SOURCES` khi đọc **artifact đã commit** —
        đường chạy thật — nên quên truyền vẫn kiểm đủ ba nguồn; fixture/tệp tạm thì để
        `{}` để test không cần Qdrant hay PG (truyền tường minh khi cần khác).
        `dense_url`/`dense_collection` là cặp Qdrant
        của lượt đo (ticket P3-13): harness truyền cờ `--url`/`--collection`, để trống
        thì bước `dense` lấy mặc định — số đo cũ không đổi.

        Chỉ mục địa chỉ (S1) dựng từ `provisions.jsonl`/`documents.jsonl`/
        `relations.jsonl` của cùng artifact; thiếu `provisions.jsonl` thì `address`
        là `None` và bước `s1` báo lỗi rõ khi được chọn.
        """
        directory = artifacts or build.COMMITTED
        if sources is None:
            live = Path(directory).resolve() == build.COMMITTED.resolve()
            sources = startup.LIVE_SOURCES if live else {}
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

    def lookup(self, query: str, k: int = 20) -> list[tuple[dict, float]]:
        """Tra cứu văn bản cho người đọc: BM25 trên **cùng** chỉ mục của chat.

        Chỉ mục đã lọc điều hết hiệu lực (`chunk_index.apply_status`) nên kết quả tra
        cứu không bao giờ là điều đã bị bãi bỏ — giống hệt thứ chat được phép trích.

        Tokenizer giữ dấu, nên từ khoá gõ **không dấu** không khớp token nào (BM25 vẫn
        trả về ứng viên rác nhờ các âm tiết trùng tình cờ) — nhận biết bằng việc bỏ dấu
        truy vấn không đổi gì, rồi đi thẳng sang lần quét đã bỏ dấu.
        """
        query = query.strip()
        if not query:
            return []
        if fold_diacritics(query) != query.lower():
            hits = self._index.search(query, k=k)
            if hits:
                return hits
        return self._folded_scan(query, k)

    def _folded_scan(self, query: str, k: int) -> list[tuple[dict, float]]:
        """Quét tuyến tính trên chunk đã bỏ dấu (đường dự phòng cho truy vấn không dấu).

        Bắt buộc **mọi** token phải có mặt, xếp theo tổng tần suất: đo trên corpus thật
        (21/11/2026) cách này cho đúng thứ tự như truy vấn có dấu, còn xếp theo số lần
        khớp chuỗi con thì kém.
        """
        tokens = fold_diacritics(query).split()
        if not tokens:
            return []
        if self._folded is None:
            self._folded = [
                fold_diacritics(chunk["text"]) for chunk in self._index.chunks
            ]
        scored: list[tuple[dict, float]] = []
        for chunk, text in zip(self._index.chunks, self._folded):
            counts = [text.count(token) for token in tokens]
            if all(count > 0 for count in counts):
                scored.append((chunk, sum(counts) / len(tokens)))
        scored.sort(key=lambda pair: -pair[1])
        return scored[:k]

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
    # RJ (ticket P4-15, ADR-0026): rerank bằng Jev qua API. Giá trị `rerank` mang cả
    # **cách gửi** và **băm câu hỏi Noul đóng băng** ⇒ đổi chữ Noul (hoặc cách gửi)
    # là đổi `config_hash`; `b2rj` để so trực tiếp với `b2r1`/`b2r2`, `rj` thêm `s1`
    # như `r1`/`r2`. Pool 20, N = 10 (ADR-0018).
    "b2rj": VariantConfig(
        name="b2rj",
        steps=("bm25", "dense", "rrf", "rerank"),
        rerank=R.rj_key(),
    ),
    "rj": VariantConfig(
        name="rj",
        steps=("bm25", "dense", "rrf", "rerank", "s1"),
        rerank=R.rj_key(),
    ),
    "r2": VariantConfig(
        name="r2",
        steps=("bm25", "dense", "rrf", "rerank", "s1"),
        rerank="r2",
        rerank_pool=10,
        r2_weights="artifacts/reranker/checkpoint-4500",
    ),
    # S3b (ticket P3-16): hybrid + chuẩn hoá truy vấn, **mặc định tắt** (ADR-0020,
    # bước không nằm trong `b2s1s3a`). Đây là hàng ablation của bước S3b: bảng đã duyệt
    # 14/10/2026 nên bước thực sự đổi câu khi câu chứa surface đã duyệt.
    "b2s3b": VariantConfig(name="b2s3b", steps=("s3b", "bm25", "dense", "rrf")),
    # S3a (ticket 14): bước Hiệu lực + Ghi chú. Biến thể có tên `b2s3a` dùng cho
    # ablation và cho test tất định của bước; mặc định sản phẩm theo ADR-0020.
    "b2s3a": VariantConfig(name="b2s3a", steps=("bm25", "dense", "rrf", "s3a")),
    # S2 (ticket P3-15) — mở rộng tham chiếu tối thiểu: hàng ablation chạy **sau** S1
    # (đúng thứ tự ưu tiên S1 > S3a > S2) và mặc định tắt; tune m/e ở ticket 18.
    "b2s1s2": VariantConfig(
        name="b2s1s2", steps=("bm25", "dense", "rrf", "s1", "s2")
    ),
    # Cấu hình cũ của sản phẩm (ADR-0020, bị ADR-0030 thay 08/11/2026): hybrid + S1 +
    # S3a, **không** rerank. Giữ nguyên để tái lập mọi số đã công bố trên hàng này.
    "b2s1s3a": VariantConfig(
        name="b2s1s3a", steps=("bm25", "dense", "rrf", "s1", "s3a")
    ),
    "r1s3a": VariantConfig(
        name="r1s3a",
        steps=("bm25", "dense", "rrf", "rerank", "s1", "s3a"),
        rerank="r1",
    ),
    # Điểm đo cho quyết định bật rerank làm mặc định (`b2s1s3a` + Jev): giữ đúng thứ
    # tự của `r1s3a` — rerank chấm ứng viên nội dung **trước** khi S1/S3a đưa chunk
    # cấu trúc lên đầu (chunk cấu trúc không bị chấm lại, như `r1`/`rj`).
    "rjs3a": VariantConfig(
        name="rjs3a",
        steps=("bm25", "dense", "rrf", "rerank", "s1", "s3a"),
        rerank=R.rj_key(),
    ),
    # Hàng đo cho phương án (b) của bản duyệt 16/11 §2.1 (chủ dự án chốt 19/11/2026):
    # `rj` + S3b, **không** S3a — để tách tác dụng của từng bước khi quyết có bỏ S3a.
    # `s3b` đứng đầu như `b2s3b` (chuẩn hoá truy vấn trước khi truy hồi); đây là biến
    # thể **đo**, không phải profile sản phẩm, nên không vào `PROFILES`.
    "rjs3b": VariantConfig(
        name="rjs3b",
        steps=("s3b", "bm25", "dense", "rrf", "rerank", "s1"),
        rerank=R.rj_key(),
    ),
}

# Profile của sản phẩm: `jev` là mặc định (ADR-0030); `none_rerank`/`rerank` giữ để
# so sánh và để tái lập số cũ. Cả ba chạy dense trên GPU — tên profile nói về bước
# xếp lại, không về thiết bị.
PROFILES: dict[str, str] = {
    "none_rerank": "b2s1s3a",
    "rerank": "r1s3a",
    "jev": "rjs3a",
}

# Biến thể mặc định của sản phẩm: ADR-0030 — hybrid + S1 + S3a, xếp lại bằng Jev.
# Gold 95 câu: R@10 0,8825 so 0,8000, MRR 0,4630 so 0,3797 (p=0,000), hạ cấp 0/95.
DEFAULT_VARIANT = PROFILES["jev"]
