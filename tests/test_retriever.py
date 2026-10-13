"""Bộ truy hồi dùng chung (P3-08): kiểm hành vi ở **seam giao diện**, fixture nhỏ.

Fixture `tests/fixtures/p3-artifacts/` là ba văn bản trích dạng artifact thật (một văn
bản có ID mang hậu tố `#pN`, một chunk `bi_sua_doi` có `via`, một Điều tách hai chunk);
các ticket 13–15 **mở rộng** fixture này cho ca của mình. Chạy dense tắt nên không cần
GPU, Qdrant hay PostgreSQL (spec P3, Testing Decisions).
"""

import json
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import pytest

from traffic_law_chatbot.retrieval import chunk_index as CI
from traffic_law_chatbot.retrieval import embed_index as EI
from traffic_law_chatbot.retrieval import retriever as RT

FIXTURE = Path(__file__).parent / "fixtures" / "p3-artifacts"
REPO_ROOT = Path(__file__).resolve().parent.parent
# Ô của bộ đệm dense (url, collection) mà bước `dense` sẽ hỏi tới.
DENSE_KEY = RT._dense_url_collection()
# `QUERY_MANY` khớp hơn N chunk của fixture; `QUERY_FEW` khớp rất ít.
QUERY_MANY = "xe ô tô đường giao thông"
QUERY_FEW = "nồng độ cồn trong máu"


@pytest.fixture(scope="module")
def retriever() -> RT.Retriever:
    return RT.Retriever.build(FIXTURE)


def test_fixture_du_lon_va_co_van_ban_mang_hau_to_pN():
    rows = [
        json.loads(line)
        for line in (FIXTURE / "chunks.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    assert len(rows) >= 2 * RT.BUDGET
    assert len({row["doc_id"] for row in rows}) >= 3
    assert any("#p" in row["provision_id"].split(":", 1)[0] for row in rows)


def test_bang_chung_du_N_chunk_kem_nhan_buoc_va_hang(retriever):
    evidence = retriever.search(RT.Query.from_text(QUERY_MANY))
    chunks = evidence.chunks
    assert len(chunks) == RT.BUDGET
    assert [c.rank for c in chunks] == list(range(1, RT.BUDGET + 1))
    assert len({c.chunk_id for c in chunks}) == len(chunks)  # khử trùng theo chunk
    for chunk in chunks:
        assert chunk.step == "bm25"
        assert chunk.text.strip() and chunk.provision_id and chunk.doc_id
        assert chunk.address.endswith(chunk.doc_id.split("#", 1)[0])


def test_thieu_ung_vien_thi_tra_it_hon_ma_khong_loi(retriever):
    evidence = retriever.search(RT.Query.from_text(QUERY_FEW))
    assert 0 < len(evidence.chunks) < RT.BUDGET
    assert evidence.chunks[0].rank == 1


def test_chunk_mang_trang_thai_va_via(retriever):
    chunks = retriever.search(RT.Query.from_text("hành vi đua xe trái phép")).chunks
    amended = [chunk for chunk in chunks if chunk.status == "bi_sua_doi"]
    assert amended and amended[0].via


def test_dia_chi_hien_thi_bo_tien_to_part():
    assert (
        RT.display_address("58/VBHN-BXD@2026-07-02#p1:Điều4.Khoản4.Điểmc")
        == "Điều 4 Khoản 4 Điểm c — 58/VBHN-BXD@2026-07-02"
    )
    assert RT.display_address("168/2024/NĐ-CP:Điều6") == "Điều 6 — 168/2024/NĐ-CP"


def test_mot_phan_giong_truy_van_don_va_nhieu_phan_phu_ca_hai_ve(retriever):
    single = retriever.search(RT.Query.from_text(QUERY_MANY))
    assert retriever.search(RT.Query(parts=(QUERY_MANY,))).chunks == single.chunks
    top_few = retriever.search(RT.Query.from_text(QUERY_FEW)).chunks[0].chunk_id
    both = retriever.search(RT.Query(parts=(QUERY_MANY, QUERY_FEW), has_history=True))
    assert len(both.chunks) == RT.BUDGET
    assert top_few in [chunk.chunk_id for chunk in both.chunks[:2]]


def test_vet_co_ma_ban_corpus_ten_bien_the_va_ma_bam(retriever):
    evidence = retriever.search(RT.Query.from_text(QUERY_MANY))
    assert evidence.trace["corpus"] == "2099-01-01@fixturep308"
    assert evidence.trace["variant"] == "b0"
    assert evidence.trace["config_hash"] == RT.VARIANTS["b0"].config_hash
    assert evidence.trace["steps"]["bm25"]["candidates"] >= RT.BUDGET
    assert evidence.notes == () and evidence.degraded is False
    assert evidence.trace["degraded"] is False
    assert evidence.trace["degraded_reason"] is None


def test_ma_bam_cau_hinh_on_dinh_giua_cac_tien_trinh():
    in_process = RT.VARIANTS["b0"].config_hash
    code = (
        "from traffic_law_chatbot.retrieval.retriever import VARIANTS;"
        "print(VARIANTS['b0'].config_hash)"
    )
    out = subprocess.run(
        [sys.executable, "-c", code],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    assert out.stdout.strip() == in_process
    # Mã băm là của **cấu hình** (đổi tên Biến thể không đổi), không phải của tên.
    assert replace(RT.VARIANTS["b0"], name="khác").config_hash == in_process
    assert replace(RT.VARIANTS["b0"], budget=5).config_hash != in_process


def test_cau_hinh_mac_dinh_chi_bat_buoc_da_dang_ky():
    assert RT.DEFAULT_VARIANT in RT.VARIANTS
    assert RT.VARIANTS["b0"].steps == ("bm25",)
    for config in RT.VARIANTS.values():
        assert set(config.steps) <= set(RT.STEPS), config.name
    assert RT.VARIANTS["b0"].cap_structural == RT.BUDGET // 2


def test_buoc_chua_dang_ky_thi_loi(retriever):
    with pytest.raises(ValueError, match="chưa đăng ký"):
        retriever.search(
            RT.Query.from_text(QUERY_MANY),
            replace(RT.VARIANTS["b0"], steps=("s3b",)),
        )


def test_chi_muc_dung_mot_lan_khi_goi_lap_lai(retriever, monkeypatch):
    calls: list[int] = []
    original = CI.ChunkIndex.build

    def counted(cls, chunks, **kwargs):
        calls.append(len(chunks))
        return original(chunks, **kwargs)

    monkeypatch.setattr(CI.ChunkIndex, "build", classmethod(counted))
    for _ in range(3):
        retriever.search(RT.Query.from_text(QUERY_MANY))
    assert calls == []


def test_truy_hoi_khong_phu_thuoc_postgres(retriever):
    assert retriever.search(RT.Query.from_text(QUERY_MANY)).chunks
    assert not [name for name in sys.modules if name.startswith("psycopg")]


def test_b1_b2_la_cau_hinh_co_ten_lay_pool_va_rrf_k_tu_cau_hinh():
    assert RT.VARIANTS["b1"].steps == ("dense",)
    assert RT.VARIANTS["b2"].steps == ("bm25", "dense", "rrf")
    assert RT.VARIANTS["b1"].pool == 20 and RT.VARIANTS["b2"].rrf_k == 60


def test_nhap_bo_truy_hoi_khong_keo_torch_hay_qdrant():
    code = (
        "import sys;"
        "import traffic_law_chatbot.retrieval.retriever;"
        "print('torch' in sys.modules, 'qdrant_client' in sys.modules)"
    )
    out = subprocess.run(
        [sys.executable, "-c", code],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    assert out.stdout.strip() == "False False"


def test_hai_luong_nhung_dong_thoi_khong_chong_nhau(retriever, monkeypatch):
    """Mọi lần gọi model đi qua một khoá GPU duy nhất (ADR-0005)."""
    import threading
    import time

    from traffic_law_chatbot.retrieval import embed_index as EI

    spans: list[tuple[float, float]] = []
    lock = threading.Lock()

    def fake_search(client, model, query, *, k=5, collection=None):
        start = time.perf_counter()
        time.sleep(0.3)
        end = time.perf_counter()
        with lock:
            spans.append((start, end))
        chunk = retriever._index.chunks[0]
        return [{"id": EI.point_id(chunk["chunk_id"]), "score": 1.0, "payload": {}}]

    monkeypatch.setitem(
        RT._DENSE_BACKEND,
        ("http://127.0.0.1:6333", EI.COLLECTION),
        {"model": object(), "client": object()},
    )
    monkeypatch.setattr(EI, "search_dense", fake_search)
    threads = [
        threading.Thread(
            target=retriever.search,
            args=(RT.Query.from_text(QUERY_MANY), RT.VARIANTS["b1"]),
        )
        for _ in range(2)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    (first, second) = sorted(spans)
    assert second[0] >= first[1], spans  # lần nhúng sau chờ lần trước xong


def test_dense_tat_thi_ha_cap_co_co_khong_nem(retriever, monkeypatch):
    """Chế độ hạn chế: dense lỗi thì Bằng chứng mang cờ, không ném (spec P3)."""
    monkeypatch.setattr(
        RT,
        "_dense_backend",
        lambda url, collection: 1 / 0,  # noqa: B018
    )
    evidence = retriever.search(RT.Query.from_text(QUERY_MANY), RT.VARIANTS["b1"])
    assert evidence.degraded is True and evidence.degraded_reason
    assert evidence.chunks == ()
    hybrid = retriever.search(RT.Query.from_text(QUERY_MANY), RT.VARIANTS["b2"])
    assert hybrid.degraded is True
    assert {c.step for c in hybrid.chunks} <= {"bm25", "hop_nhat"}
    assert hybrid.chunks  # nhánh BM25 vẫn cho ứng viên


def _nem(loi: Exception):
    def boom(*args, **kwargs):
        raise loi

    return boom


def _loi_qdrant(monkeypatch) -> None:
    """(a) Qdrant tắt: nhúng đã xong nhưng `query_points` lỗi kết nối."""

    class _Client:
        def query_points(self, **kwargs):
            raise ConnectionError("Qdrant tắt")

    monkeypatch.setattr(
        RT, "_DENSE_BACKEND", {DENSE_KEY: {"model": object(), "client": _Client()}}
    )
    monkeypatch.setattr(EI, "embed_texts", lambda model, texts, **kwargs: [[0.0] * 4])


def _loi_nap_model(monkeypatch) -> None:
    """(b) mô hình nhúng chưa nạp / lỗi nạp."""
    monkeypatch.setattr(RT, "_DENSE_BACKEND", {})
    monkeypatch.setattr(EI, "load_model", _nem(RuntimeError("không nạp được model")))


def _thieu_extra_embed(monkeypatch) -> None:
    """(c) máy không có extra `embed`: `import torch` lỗi, không kéo model thật."""
    monkeypatch.setattr(RT, "_DENSE_BACKEND", {})
    monkeypatch.setitem(sys.modules, "torch", None)


@pytest.mark.parametrize(
    ("gieo_loi", "ma_loi"),
    [
        (_loi_qdrant, "ConnectionError"),
        (_loi_nap_model, "RuntimeError"),
        (_thieu_extra_embed, "ModuleNotFoundError"),
    ],
    ids=["qdrant-ngat", "model-khong-nap", "thieu-extra-embed"],
)
def test_ba_nguyen_nhan_dense_loi_deu_ha_cap_sach(
    retriever, monkeypatch, gieo_loi, ma_loi
):
    """Ba nguyên nhân hạ cấp (spec P3, mục *Chế độ hạn chế*): Bằng chứng vẫn đủ N
    chunk từ BM25, cờ hạn chế bật, lý do có ở cả Bằng chứng lẫn vết, không ném."""
    gieo_loi(monkeypatch)
    evidence = retriever.search(RT.Query.from_text(QUERY_MANY), RT.VARIANTS["b2"])
    assert len(evidence.chunks) == RT.BUDGET
    assert evidence.degraded is True
    assert ma_loi in (evidence.degraded_reason or "")
    assert evidence.trace["degraded"] is True
    assert evidence.trace["degraded_reason"] == evidence.degraded_reason
    assert evidence.trace["steps"]["dense"]["degraded"] is True
    assert {chunk.step for chunk in evidence.chunks} <= {"bm25", "hop_nhat"}


def test_dense_loi_nua_chung_ha_cap_sach_roi_tu_phuc_hoi(retriever, monkeypatch):
    """Lỗi giữa chừng (phần 1 nhúng xong, phần 2 Qdrant lỗi) không để lại trạng thái
    lửng: khoá GPU nhả, kết quả dở dang bỏ; lần gọi sau dense trở lại thì hybrid
    bình thường mà không nạp lại model hay dựng lại bộ truy hồi (spec P3)."""
    chunk = retriever._index.chunks[0]
    loads: list[int] = []
    calls: list[str] = []

    def dem_model(*args, **kwargs):
        loads.append(1)
        return object()

    def loi_giua_chung(client, model, query, *, k=5, collection=None):
        calls.append(query)
        if len(calls) == 2:
            raise ConnectionError("Qdrant ngắt giữa chừng")
        return [{"id": EI.point_id(chunk["chunk_id"]), "score": 1.0, "payload": {}}]

    monkeypatch.setattr(RT, "_DENSE_BACKEND", {})
    monkeypatch.setattr(EI, "load_model", dem_model)
    monkeypatch.setattr(EI, "_client", lambda url: object())
    monkeypatch.setattr(EI, "search_dense", loi_giua_chung)
    query = RT.Query(parts=(QUERY_MANY, QUERY_FEW))

    first = retriever.search(query, RT.VARIANTS["b2"])
    assert first.degraded is True
    assert "ConnectionError" in (first.degraded_reason or "")
    assert len(first.chunks) == RT.BUDGET  # BM25 vẫn đủ N, bỏ kết quả dở dang
    assert RT._GPU_LOCK.locked() is False  # khoá GPU đã nhả, không kẹt
    assert len(loads) == 1  # model nạp một lần, nằm trong bộ đệm

    second = retriever.search(query, RT.VARIANTS["b2"])
    assert second.degraded is False and second.degraded_reason is None
    assert second.trace["degraded"] is False
    assert second.trace["steps"]["dense"]["candidates"] >= 1
    assert len(loads) == 1  # lần sau thử lại Qdrant với backend cũ


def test_chunk_hybrid_mang_nhan_nguon(retriever, monkeypatch):
    """Chunk hybrid mang nhãn BM25 / dense / hợp nhất (ticket 09); dense bình thường
    thì cờ hạn chế tắt và kết quả không đổi (ticket 11)."""
    chunk = retriever._index.chunks[0]

    def fake_search(client, model, query, *, k=5, collection=None):
        return [{"id": EI.point_id(chunk["chunk_id"]), "score": 1.0, "payload": {}}]

    monkeypatch.setitem(
        RT._DENSE_BACKEND, DENSE_KEY, {"model": object(), "client": object()}
    )
    monkeypatch.setattr(EI, "search_dense", fake_search)
    evidence = retriever.search(RT.Query.from_text(QUERY_MANY), RT.VARIANTS["b2"])
    assert evidence.degraded is False and evidence.degraded_reason is None
    assert evidence.trace["degraded"] is False
    assert evidence.trace["degraded_reason"] is None
    assert {c.step for c in evidence.chunks} <= {"bm25", "dense", "hop_nhat"}
    assert "hop_nhat" in {c.step for c in evidence.chunks}

    # Thứ tự chunk hybrid giữ nguyên như ticket 09 (ticket 11 chỉ thêm cờ + lý do).
    assert [(c.chunk_id, c.rank) for c in evidence.chunks] == [
        ("168/2024/NĐ-CP:Điều1", 1),
        ("168/2024/NĐ-CP:Điều20", 2),
        ("35/2024/QH15:Điều11", 3),
        ("168/2024/NĐ-CP:Điều5", 4),
        ("35/2024/QH15:Điều10", 5),
        ("35/2024/QH15:Điều1", 6),
        ("168/2024/NĐ-CP:Điều17", 7),
        ("35/2024/QH15:Điều12", 8),
        ("168/2024/NĐ-CP:Điều5.Khoản5.Điểma", 9),
        ("58/VBHN-BXD@2026-07-02#p1:Điều1", 10),
    ]


def _fake_scorer(monkeypatch, seen, scores=None):
    """Bộ chấm giả: ghi chuỗi nhận được, trả điểm đảo thứ tự vào."""
    from traffic_law_chatbot.retrieval import rerank as R

    def fake_score(bundle, query, texts, *, batch_size=8):
        seen.append(list(texts))
        if scores is not None:
            return list(scores[: len(texts)])
        return [i for i in range(len(texts))]

    monkeypatch.setitem(RT._RERANK_BACKEND, ("r1", ""), object())
    monkeypatch.setattr(R, "score_pairs", fake_score)


def test_rerank_cham_dung_text_chunk_khong_phai_text_provision(retriever, monkeypatch):
    """P3-12: bộ chấm nhận đúng chuỗi chunk (kể cả chunk có Lời dẫn)."""
    seen: list[list[str]] = []
    _fake_scorer(monkeypatch, seen)
    config = replace(RT.VARIANTS["b0"], steps=("bm25", "rerank"), rerank="r1")
    evidence = retriever.search(RT.Query.from_text(QUERY_MANY), config)
    assert evidence.degraded is False
    assert len(evidence.chunks) == RT.BUDGET
    full = retriever.search(
        RT.Query.from_text(QUERY_MANY), replace(RT.VARIANTS["b0"], budget=20)
    )
    expected = [c.text for c in full.chunks]
    assert seen and seen[0] == expected
    assert all(text.strip() for text in seen[0])


def test_rerank_pool_tach_khoi_N_va_k(retriever, monkeypatch):
    """P3-12: pool = cấu hình (R1 20), độc lập với N (`budget`) và k metric."""
    seen: list[list[str]] = []
    _fake_scorer(monkeypatch, seen)
    config = replace(RT.VARIANTS["b0"], steps=("bm25", "rerank"), rerank="r1", budget=5)
    evidence = retriever.search(RT.Query.from_text(QUERY_MANY), config)
    assert len(evidence.chunks) == 5  # N vẫn đúng
    assert len(seen[0]) == 20  # pool vẫn 20, không bị chặn ở N hay k


def test_rerank_giu_dung_N_va_chunk_ngoai_pool(retriever, monkeypatch):
    """P3-12: sau rerank vẫn đúng N; thứ tự theo điểm; ngoài pool còn phía sau."""
    seen: list[list[str]] = []
    _fake_scorer(monkeypatch, seen)
    config = replace(
        RT.VARIANTS["b0"],
        steps=("bm25", "rerank"),
        rerank="r1",
        rerank_pool=3,
        budget=5,
    )
    evidence = retriever.search(RT.Query.from_text(QUERY_MANY), config)
    assert [c.rank for c in evidence.chunks] == [1, 2, 3, 4, 5]
    # Điểm giả đảo thứ tự vào: 3 chunk đầu là đảo của 3 chunk pool vào.
    bm25 = retriever.search(RT.Query.from_text(QUERY_MANY), RT.VARIANTS["b0"])
    assert [c.chunk_id for c in evidence.chunks[:3]] == [
        c.chunk_id for c in reversed(bm25.chunks[:3])
    ]
    assert [c.chunk_id for c in evidence.chunks[3:]] == [
        c.chunk_id for c in bm25.chunks[3:5]
    ]


def test_thieu_extra_thi_bo_qua_rerank_chon_r2_thieu_trong_so_thi_loi(
    retriever, monkeypatch
):
    """P3-12: không extra → hạ cấp không lỗi; R2 thiếu trọng số → lỗi rõ ràng."""
    from traffic_law_chatbot.retrieval import rerank as R

    def no_extra(source, **kwargs):
        raise R.ModelUnavailable("thiếu torch/transformers")

    monkeypatch.setattr(R, "load_reranker", no_extra)
    config = replace(RT.VARIANTS["b2r1"], budget=5)
    evidence = retriever.search(RT.Query.from_text(QUERY_MANY), config)
    assert evidence.degraded is True
    assert len(evidence.chunks) == 5
    with pytest.raises(R.ModelUnavailable, match="checkpoint-4500"):
        retriever.search(
            RT.Query.from_text(QUERY_MANY),
            replace(RT.VARIANTS["b2r2"], r2_weights=""),
        )


def test_rerank_loi_khac_model_unavailable_thi_ha_cap(retriever, monkeypatch):
    """Sửa kèm P3-13: lỗi rerank KHÁC `ModelUnavailable` (OOM, lỗi tải file…) cũng
    hạ cấp chứ không làm hỏng lượt hỏi; riêng R2 thiếu trọng số vẫn lỗi rõ ràng."""
    from traffic_law_chatbot.retrieval import rerank as R

    def boom(bundle, query, texts, *, batch_size=8):
        raise RuntimeError("CUDA out of memory")

    monkeypatch.setitem(RT._RERANK_BACKEND, ("r1", ""), object())
    monkeypatch.setitem(RT._RERANK_BACKEND, ("r2", "trong-so-gia"), object())
    monkeypatch.setattr(R, "score_pairs", boom)
    for config in (
        replace(RT.VARIANTS["b2r1"], budget=5),
        replace(RT.VARIANTS["b2r2"], budget=5, r2_weights="trong-so-gia"),
    ):
        evidence = retriever.search(RT.Query.from_text(QUERY_MANY), config)
        assert evidence.degraded is True
        assert "RuntimeError" in (evidence.degraded_reason or "")
        assert len(evidence.chunks) == 5  # ứng viên hybrid giữ nguyên
    with pytest.raises(R.ModelUnavailable, match="checkpoint-4500"):
        retriever.search(
            RT.Query.from_text(QUERY_MANY),
            replace(RT.VARIANTS["b2r2"], r2_weights=""),
        )


def test_reranker_chi_nap_mot_lan_va_dung_khoa_gpu_chung(retriever, monkeypatch):
    """P3-12: model nạp 1 lần/tiến trình; chấm đi qua cùng `_GPU_LOCK`."""
    from traffic_law_chatbot.retrieval import rerank as R

    calls: list[str] = []
    held: list[bool] = []

    def fake_load(source, **kwargs):
        calls.append(source)
        return object()

    def fake_score(bundle, query, texts, *, batch_size=8):
        held.append(RT._GPU_LOCK.locked())
        return [0.0] * len(texts)

    monkeypatch.setattr(R, "load_reranker", fake_load)
    monkeypatch.setattr(R, "score_pairs", fake_score)
    config = replace(RT.VARIANTS["b2r1"], budget=5)
    retriever.search(RT.Query.from_text(QUERY_MANY), config)
    retriever.search(RT.Query.from_text(QUERY_FEW), config)
    assert calls == [R.R1_MODEL]  # nạp đúng một lần cho cả hai lượt
    assert held and all(held)  # chấm trong khoá GPU


# --- Ticket P3-13: S1 trong bộ truy hồi (mức chunk) và phân bổ ô --------------

S1_CFG = replace(RT.VARIANTS["b0"], steps=("bm25", "s1"))  # dense tắt
S1_ONLY = RT.VARIANTS["s1"]
DEVSET = REPO_ROOT / "docs" / "gold" / "devset-v1.jsonl"


def test_fixture_co_ho_so_dia_chi_va_dieu_nhieu_hon_c_chunk(retriever):
    """Box 1: fixture mở rộng có hồ sơ địa chỉ (provision/document) cho S1 và một
    Điều tách thành nhiều hơn `s1_branch` chunk."""
    assert retriever.address is not None
    branch = [
        chunk
        for chunk in retriever._index.chunks
        if chunk["provision_id"] == "168/2024/NĐ-CP:Điều13"
    ]
    assert len(branch) > RT.VARIANTS["b0"].s1_branch
    assert any("#p1" in pid.split(":", 1)[0] for pid in retriever.address.ids)


def test_s1_diem_khoan_dung_chunk_va_dieu_lay_top_c_theo_bm25(retriever):
    """Box 2: Điểm/Khoản → chunk chứa nó; Điều → `s1_branch` chunk điểm BM25 cao
    nhất (không theo thứ tự trong văn bản); tổng S1 ≤ `cap_s1`."""
    khoan = retriever.search(
        RT.Query.from_text("Khoản 5 Điều 5 Nghị định 168/2024/NĐ-CP"), S1_CFG
    )
    assert khoan.chunks[0].chunk_id == "168/2024/NĐ-CP:Điều5.Khoản5"
    assert khoan.chunks[0].step == "s1"

    question = (
        "xe máy chuyên dùng vận chuyển hàng hoá quá tải thì phạt thế nào "
        "theo Điều 13 Nghị định 168/2024/NĐ-CP?"
    )
    evidence = retriever.search(RT.Query.from_text(question), S1_CFG)
    picked = [c.chunk_id for c in evidence.chunks if c.step == "s1"]
    assert picked == [
        "168/2024/NĐ-CP:Điều13~3",
        "168/2024/NĐ-CP:Điều13~1",
        "168/2024/NĐ-CP:Điều13~4",
    ]
    # Chunk hạng nhất KHÔNG phải chunk đầu trong văn bản (~1) và chunk hạng 4 bị loại.
    assert picked[0] != "168/2024/NĐ-CP:Điều13~1"
    assert "168/2024/NĐ-CP:Điều13~2" not in picked
    assert len(picked) <= S1_CFG.s1_branch <= S1_CFG.cap_s1

    many = retriever.search(
        RT.Query.from_text("Điều 5, Điều 6 và Điều 17 Nghị định 168/2024/NĐ-CP"),
        S1_CFG,
    )
    assert len([c for c in many.chunks if c.step == "s1"]) <= S1_CFG.cap_s1


def test_bang_chung_du_N_o_khong_lap_duoc_tra_lai_ung_vien_ke_tiep(retriever):
    """Box 3: Bằng chứng đúng N; ô S1 không lấp được trả cho ứng viên kế tiếp;
    hybrid giữ ≥ N − ⌊N/2⌋; tổng ô cấu trúc ≤ ⌊N/2⌋ dù `cap_s1` lớn."""
    question = f"{QUERY_MANY} theo Điều 21 VBHN 58/VBHN-BXD"
    few = retriever.search(RT.Query.from_text(question), S1_CFG)
    assert len(few.chunks) == RT.BUDGET
    s1_used = [c for c in few.chunks if c.step == "s1"]
    assert len(s1_used) == 1  # địa chỉ trỏ 1 chunk < trần S1
    assert len(few.chunks) - len(s1_used) >= RT.BUDGET - S1_CFG.cap_structural

    wide = replace(S1_CFG, cap_s1=10)
    many = retriever.search(
        RT.Query.from_text("Điều 5, Điều 6 và Điều 17 Nghị định 168/2024/NĐ-CP"),
        wide,
    )
    assert len(many.chunks) == RT.BUDGET
    structural = [c for c in many.chunks if c.step in RT.STRUCTURAL_STEPS]
    assert 0 < len(structural) <= wide.cap_structural
    assert len(many.chunks) - len(structural) >= RT.BUDGET - wide.cap_structural


def test_chi_neu_van_ban_phan_hoach_on_dinh_sau_rerank(retriever, monkeypatch):
    """Box 4: câu chỉ nêu văn bản không thêm chunk; chunk của văn bản đó lên đầu
    bằng phân hoạch ổn định, xảy ra SAU rerank."""
    seen: list[list[str]] = []
    _fake_scorer(monkeypatch, seen)
    question = "Nghị định 168/2024/NĐ-CP quy định gì về mũ bảo hiểm?"
    rerank_only = replace(RT.VARIANTS["b0"], steps=("bm25", "rerank"), rerank="r1")
    with_s1 = replace(RT.VARIANTS["b0"], steps=("bm25", "rerank", "s1"), rerank="r1")
    # Toàn bộ pool sau rerank (budget lớn) là mốc so: phân hoạch chỉ đổi thứ tự.
    full = retriever.search(
        RT.Query.from_text(question), replace(rerank_only, budget=99)
    )
    evidence = retriever.search(RT.Query.from_text(question), with_s1)
    assert len(evidence.chunks) == RT.BUDGET
    assert not [c for c in evidence.chunks if c.step == "s1"]

    preferred = [c.chunk_id for c in full.chunks if c.doc_id == "168/2024/NĐ-CP"]
    rest = [c.chunk_id for c in full.chunks if c.doc_id != "168/2024/NĐ-CP"]
    assert preferred and rest
    # (a) cùng tập chunk (không thêm) và (b) thứ tự tương đối trong từng nhóm giữ
    # nguyên — chỉ khác vị trí giữa hai nhóm, tức phân hoạch chạy SAU rerank.
    assert sorted(c.chunk_id for c in evidence.chunks) == sorted(
        (preferred + rest)[: RT.BUDGET]
    )
    assert [c.chunk_id for c in evidence.chunks] == (preferred + rest)[: RT.BUDGET]
    # Không có S1 thì thứ tự khác (chunk ngoài văn bản lọt top N) ⇒ có tác dụng.
    plain = retriever.search(RT.Query.from_text(question), rerank_only)
    assert [c.chunk_id for c in plain.chunks] != [c.chunk_id for c in evidence.chunks]
    assert evidence.trace["steps"]["s1"]["boost_docs"] == ["168/2024/NĐ-CP"]


def test_cau_khong_dia_chi_giong_het_bien_the_khong_s1(retriever):
    """Box 5: câu không nêu địa chỉ ⇒ kết quả y hệt biến thể không có S1."""
    question = "xe ô tô đi sai làn bị phạt bao nhiêu tiền?"
    without = retriever.search(
        RT.Query.from_text(question), replace(RT.VARIANTS["b0"], steps=("bm25",))
    )
    with_s1 = retriever.search(RT.Query.from_text(question), S1_CFG)
    assert [(c.chunk_id, c.step, c.rank) for c in with_s1.chunks] == [
        (c.chunk_id, c.step, c.rank) for c in without.chunks
    ]
    assert with_s1.trace["steps"]["s1"]["slots"] == 0


def test_dia_chi_khong_kem_so_hieu_va_chuoi_giong_dia_chi_bi_bo_sot(retriever):
    """Box 6: địa chỉ không kèm số hiệu không sinh ứng viên; vết có `resolution`
    và chuỗi giống địa chỉ mà parser bỏ sót (danh sách điểm, HANDOFF §6.8)."""
    no_number = retriever.search(RT.Query.from_text("Khoản 2 Điều 64 nói gì?"), S1_ONLY)
    assert no_number.chunks == ()
    info = no_number.trace["steps"]["s1"]
    assert info["resolution"] == "provision_khong_co" and info["slots"] == 0
    assert info["missed"] == []  # parser bắt được, chỉ thiếu số hiệu văn bản

    listed = retriever.search(
        RT.Query.from_text("điểm b c khoản 1 điều 24 nghị định 168/2024/NĐ-CP"),
        S1_ONLY,
    )
    assert listed.chunks == ()
    assert listed.trace["steps"]["s1"]["missed"] == ["điểm b c"]


def test_s1_dung_cau_tho_va_chi_thu_cau_viet_lai_khi_co_lich_su(retriever):
    """Box 7: địa chỉ phân giải từ câu thô; câu viết lại chỉ được thử khi câu thô
    không cho ứng viên VÀ cờ lịch sử bật."""
    rewritten = "Khoản 5 Điều 5 Nghị định 168/2024/NĐ-CP"
    raw = "còn khoản 5 thì sao?"
    with_history = retriever.search(
        RT.Query(parts=(rewritten,), raw=raw, has_history=True), S1_ONLY
    )
    without_history = retriever.search(
        RT.Query(parts=(rewritten,), raw=raw, has_history=False), S1_ONLY
    )
    assert with_history.chunks
    assert with_history.trace["steps"]["s1"]["used_rewrite"] == rewritten
    assert without_history.chunks == ()
    assert without_history.trace["steps"]["s1"]["used_rewrite"] == ""


def test_chunk_s1_khong_bi_rerank_cham_lai_va_s1_chay_khi_dense_tat(
    retriever, monkeypatch
):
    """Box 8: chunk S1 không bị rerank chấm lại; S1 vẫn chạy khi dense tắt."""
    seen: list[list[str]] = []
    _fake_scorer(monkeypatch, seen)
    question = "Khoản 5 Điều 5 Nghị định 168/2024/NĐ-CP"
    config = replace(RT.VARIANTS["b0"], steps=("bm25", "s1", "rerank"), rerank="r1")
    evidence = retriever.search(RT.Query.from_text(question), config)
    s1_chunks = [c for c in evidence.chunks if c.step == "s1"]
    assert s1_chunks
    assert [c.step for c in evidence.chunks[: len(s1_chunks)]] == ["s1"] * len(
        s1_chunks
    )
    assert not ({c.text for c in s1_chunks} & set(seen[0]))  # không nằm trong pool chấm

    monkeypatch.setattr(RT, "_dense_backend", lambda url, collection: 1 / 0)
    hybrid = retriever.search(RT.Query.from_text(question), RT.VARIANTS["b2s1"])
    assert hybrid.degraded is True
    assert [c for c in hybrid.chunks if c.step == "s1"]


def test_hoi_quy_dong_49_devset_van_ban_hau_to_pN(retriever):
    """Box 9: dòng 49 dev set template (VBHN 58, ID `#pN`) cho chunk đúng ở cấp
    bộ truy hồi (P3-07 hồi quy, không phải lỗi phân giải)."""
    rows = [
        json.loads(line)
        for line in DEVSET.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    row = next(
        r
        for r in rows
        if r["gold_doc_id"] == "58/VBHN-BXD@2026-07-02"
        and r["tier"] == "L1"
        and "#p1" in r["gold_provision_id"]
    )
    evidence = retriever.search(RT.Query.from_text(row["question"]), S1_ONLY)
    assert evidence.trace["steps"]["s1"]["resolution"] == "phan_giai_duoc"
    assert evidence.chunks[0].chunk_id == row["gold_provision_id"]
    assert evidence.chunks[0].doc_id == "58/VBHN-BXD@2026-07-02"


# --- Ticket P3-15: S2 trong bộ truy hồi (mở rộng tham chiếu tối thiểu) --------

# Dense tắt: fixture đủ để kiểm cơ chế; số đo hybrid để cho test `integration`.
S2_CFG = replace(RT.VARIANTS["b0"], steps=("bm25", "s2"))
# Hạt giống của `QUERY_MANY` là Điều20 và 35/2024/QH15:Điều11 (top-2 sau gộp).
S2_SEEDS = ["168/2024/NĐ-CP:Điều20", "35/2024/QH15:Điều11"]
# Ba đích đầu theo thứ tự cạnh (ra của seed 1 → vào của seed 1 → ra của seed 2).
S2_PROMOTED = [
    "168/2024/NĐ-CP:Điều32",
    "58/VBHN-BXD@2026-07-02#p1:Điều21",
    "168/2024/NĐ-CP:Điều6.Khoản16.Điểma",
]
ARTIFACTS = REPO_ROOT / "docs" / "corpus" / "artifacts"
FINE_BRANCH = "168/2024/NĐ-CP:Điều6.Khoản5"
POINT_BRANCH = "168/2024/NĐ-CP:Điều6.Khoản16"


def _cung_nhanh(provision_id: str, branch: str) -> bool:
    return provision_id == branch or provision_id.startswith(branch + ".")


def test_s2_mac_dinh_tat_va_chi_bat_khi_duoc_chon(retriever):
    """Ô 1: biến thể có tên chỉ bật S2 khi chọn; không chọn ⇒ Bằng chứng y hệt.

    Câu trả lời "y hệt" kiểm ở đây là: một cấu hình **có** `s2` nhưng không có quan
    hệ nào để mở rộng cho kết quả từng chunk/hạng/nhãn giống hệt cấu hình không S2
    (S2 không tự thêm gì). Các test ghim kết quả sẵn có của `b0`/`b2` vẫn là lưới
    chặn cho "cấu hình không chọn S2 không đổi".
    """
    assert RT.DEFAULT_VARIANT == "b0" and "s2" not in RT.VARIANTS["b0"].steps
    assert [name for name, cfg in RT.VARIANTS.items() if "s2" in cfg.steps] == [
        "b2s1s2"
    ]
    assert RT.VARIANTS["b2s1s2"].steps[-1] == "s2"
    assert RT.VARIANTS["b2s1s2"].s2_seeds == 2 and RT.VARIANTS["b2s1s2"].cap_s2 == 3

    no_edges = RT.Retriever(chunks=retriever._index.chunks, corpus_code="fixture")
    without = no_edges.search(RT.Query.from_text(QUERY_MANY), RT.VARIANTS["b0"])
    with_s2 = no_edges.search(RT.Query.from_text(QUERY_MANY), S2_CFG)
    assert [(c.chunk_id, c.step, c.rank) for c in with_s2.chunks] == [
        (c.chunk_id, c.step, c.rank) for c in without.chunks
    ]
    assert with_s2.trace["steps"]["s2"]["slots"] == 0


def test_s2_mo_rong_hai_huong_va_top1_chunk_trong_nhanh(retriever):
    """Ô 2 (a): đúng m hạt giống, đúng hướng cạnh (ra và vào), top-1 chunk mỗi đích
    theo điểm BM25, tối đa e ô, Bằng chứng vẫn đủ N."""
    config = replace(S2_CFG, steps=("bm25", "s2"))
    evidence = retriever.search(RT.Query.from_text(QUERY_MANY), config)
    info = evidence.trace["steps"]["s2"]
    assert info["seeds"] == S2_SEEDS  # đúng m = 2 hạt giống, khử trùng theo provision
    assert info["ranked"] == S2_PROMOTED + ["58/VBHN-BXD@2026-07-02#p1:Điều4"]
    assert info["slots"] == config.cap_s2 == 3  # tối đa e ô
    assert [c.chunk_id for c in evidence.chunks[:3]] == S2_PROMOTED
    assert [c.step for c in evidence.chunks[:3]] == ["s2"] * 3
    assert len(evidence.chunks) == RT.BUDGET  # thay chỗ, không cộng thêm
    assert [c.rank for c in evidence.chunks] == list(range(1, RT.BUDGET + 1))
    assert len({c.chunk_id for c in evidence.chunks}) == RT.BUDGET

    # Cạnh **vào** (Điều21 → Điều20) cũng sinh đích, không chỉ cạnh ra.
    assert "58/VBHN-BXD@2026-07-02#p1:Điều21" in info["ranked"]
    # Top-1 theo **BM25** của nhánh: nhánh Điều6 có chunk đầu tệp là `…:Điều6`,
    # nhưng điểm câu hỏi cao nhất thuộc `…:Điều6.Khoản16.Điểma`.
    assert info["anchor"]["168/2024/NĐ-CP:Điều6"] == "168/2024/NĐ-CP:Điều6"
    assert "168/2024/NĐ-CP:Điều6" not in info["ranked"]
    assert "168/2024/NĐ-CP:Điều6.Khoản16.Điểma" in info["ranked"]
    # Đích không nằm trong hạt giống ⇒ ô thay chỗ ứng viên điểm thấp nhất, hạt giống
    # vẫn còn trong Bằng chứng nhưng tụt hạng.
    assert [
        c.rank for c in evidence.chunks if c.chunk_id == "168/2024/NĐ-CP:Điều20"
    ] == [4]


def test_s2_bo_dich_bi_bai_bo_va_dich_da_co_trong_N(retriever):
    """Ô 2 (b): đích bị bãi bỏ không kéo chunk tổ tiên vào; đích đã nằm trong N không
    chiếm ô vô ích."""
    info = retriever.search(RT.Query.from_text(QUERY_MANY), S2_CFG).trace["steps"]["s2"]
    # `Điều17.Khoản1` bị bãi bỏ và không có chunk; tổ tiên `Điều17` **có** chunk nên
    # nếu thiếu kiểm trạng thái thì nó đã được kéo vào (lý do sẽ là "da_co_trong_N").
    assert info["skipped"]["168/2024/NĐ-CP:Điều17.Khoản1"] == "bi_bai_bo"
    assert "168/2024/NĐ-CP:Điều17" not in info["ranked"]
    assert info["skipped"]["168/2024/NĐ-CP:Điều5"] == "da_co_trong_N"
    assert "168/2024/NĐ-CP:Điều5" not in info["ranked"]


def test_s2_tran_e_va_neo_to_tien(retriever):
    """Ô 2 (c): trần e cắt đích cuối; nâng trần thì đích vào bằng **neo tổ tiên**
    (provision gộp vào chunk của tổ tiên)."""
    one = retriever.search(RT.Query.from_text(QUERY_MANY), replace(S2_CFG, cap_s2=1))
    assert one.trace["steps"]["s2"]["slots"] == 1
    assert [c.chunk_id for c in one.chunks if c.step == "s2"] == S2_PROMOTED[:1]

    wide = retriever.search(RT.Query.from_text(QUERY_MANY), replace(S2_CFG, cap_s2=4))
    info = wide.trace["steps"]["s2"]
    assert info["ranked"][-1] == "58/VBHN-BXD@2026-07-02#p1:Điều4"
    assert info["anchor"]["58/VBHN-BXD@2026-07-02#p1:Điều4.Khoản1"] == (
        "58/VBHN-BXD@2026-07-02#p1:Điều4"  # đích không có chunk riêng
    )
    assert [c.chunk_id for c in wide.chunks[:4]] == [
        *S2_PROMOTED,
        "58/VBHN-BXD@2026-07-02#p1:Điều4",
    ]
    assert len(wide.chunks) == RT.BUDGET


def test_s2_dung_dung_m_hat_giong(retriever):
    """Ô 2 (d): m là tham số cấu hình — m = 1 thì chỉ cạnh của hạt giống đầu."""
    one = retriever.search(RT.Query.from_text(QUERY_MANY), replace(S2_CFG, s2_seeds=1))
    info = one.trace["steps"]["s2"]
    assert info["seeds"] == S2_SEEDS[:1]
    assert info["ranked"] == S2_PROMOTED[:2]
    assert len(one.chunks) == RT.BUDGET


def test_s2_uu_tien_thap_nhat_nhuong_o_cho_s1_va_khong_vuot_tran(retriever):
    """Ô 3: S1 đã dùng hết trần ⌊N/2⌋ thì S2 không lấy thêm ô; trần không bị vượt."""
    question = (
        "xe ô tô đường giao thông theo Điều 5, Điều 6 và Điều 17 "
        "Nghị định 168/2024/NĐ-CP"
    )
    full = replace(RT.VARIANTS["b0"], steps=("bm25", "s1", "s2"), cap_s1=5)
    evidence = retriever.search(RT.Query.from_text(question), full)
    info = evidence.trace["steps"]["s2"]
    assert evidence.trace["steps"]["s1"]["slots"] == 5 == full.cap_structural
    assert info["ranked"] and info["slots"] == 0  # có đích nhưng hết trần cấu trúc
    assert not [c for c in evidence.chunks if c.step == "s2"]

    # Cùng câu, S1 nhường ô (cap_s1 = 0) thì S2 lấy được ⇒ 0 ô là do ưu tiên.
    empty_s1 = replace(RT.VARIANTS["b0"], steps=("bm25", "s1", "s2"), cap_s1=0)
    assert retriever.search(RT.Query.from_text(question), empty_s1).trace["steps"][
        "s2"
    ]["slots"] == len(info["ranked"])

    structural = [c for c in evidence.chunks if c.step in RT.STRUCTURAL_STEPS]
    assert len(structural) <= full.cap_structural
    assert len(evidence.chunks) == RT.BUDGET
    assert len(evidence.chunks) - len(structural) >= RT.BUDGET - full.cap_structural


@pytest.mark.integration
def test_s2_kich_ban_phat_kem_tru_diem_tren_ban_corpus_chot():
    """Ô 4: kịch bản "phạt kèm trừ điểm" trên Bản corpus chốt (dense bật, máy Arch).

    Câu hỏi soạn từ Khoản 5 điểm a (phạt tiền) và Khoản 16 điểm a (trừ điểm) của
    Điều 6 Nghị định 168/2024/NĐ-CP. Số đo 15/10/2026 (ghi ở `## Comments` ticket
    15): câu **nêu "Điều 6 Nghị định 168/2024/NĐ-CP"** thì S1 mang **cả hai**
    provision vào Bằng chứng; câu **không nêu địa chỉ** thì hybrid chỉ mang Khoản 5
    (Điểm e — cùng nhánh với Điểm a theo ADR-0013), còn provision trừ điểm thiếu và
    **S2 không cứu được** vì hạt giống top-2 sau gộp không phải hai provision đó.
    Test ghim đúng thực tế đó thay vì kỳ vọng sai.
    """
    import importlib.util

    if not all(
        importlib.util.find_spec(name) is not None
        for name in ("torch", "sentence_transformers", "qdrant_client")
    ):
        pytest.skip("thiếu thư viện nhúng (extra `embed`)")
    import torch

    if not torch.cuda.is_available():
        pytest.skip("cần GPU (máy Arch)")
    try:
        EI._client("http://127.0.0.1:6333").get_collections()
    except Exception:  # noqa: BLE001 - thiếu service là điều kiện skip, không phải lỗi
        pytest.skip("cần Qdrant sống (docker compose up -d qdrant)")
    retriever = RT.Retriever.build(ARTIFACTS)
    ban_co_dia_chi = (
        "Người điều khiển xe ô tô không chấp hành hiệu lệnh của đèn tín hiệu giao "
        "thông bị phạt bao nhiêu tiền và bị trừ mấy điểm giấy phép lái xe theo Điều 6 "
        "Nghị định 168/2024/NĐ-CP?"
    )
    khong_dia_chi = (
        "Người điều khiển xe ô tô không chấp hành hiệu lệnh của đèn tín hiệu giao "
        "thông thì bị phạt bao nhiêu tiền và bị trừ mấy điểm giấy phép lái xe?"
    )
    off = retriever.search(RT.Query.from_text(ban_co_dia_chi), RT.VARIANTS["b2s1"])
    on = retriever.search(
        RT.Query.from_text(ban_co_dia_chi), RT.VARIANTS["b2s1s2"]
    )
    assert off.degraded is False and on.degraded is False  # dense chạy thật
    for evidence in (off, on):
        assert [c for c in evidence.chunks if _cung_nhanh(c.provision_id, FINE_BRANCH)]
        assert [c for c in evidence.chunks if _cung_nhanh(c.provision_id, POINT_BRANCH)]
    # S2 bật mà hai provision vẫn có mặt — nhưng KHÔNG phải nhờ S2: các đích S2 mở
    # rộng nằm ngoài hai nhánh đó.
    s2_chunks = [c for c in on.chunks if c.step == "s2"]
    assert s2_chunks
    assert not [
        c
        for c in s2_chunks
        if _cung_nhanh(c.provision_id, FINE_BRANCH)
        or _cung_nhanh(c.provision_id, POINT_BRANCH)
    ]
    kich_ban = RT.Query.from_text(khong_dia_chi)
    off_plain = retriever.search(kich_ban, RT.VARIANTS["b2s1"])
    on_plain = retriever.search(kich_ban, RT.VARIANTS["b2s1s2"])
    for evidence in (off_plain, on_plain):
        assert [
            c
            for c in evidence.chunks
            if _cung_nhanh(c.provision_id, FINE_BRANCH)
        ]  # hybrid đã mang Khoản5.Điểme (cùng nhánh với Điểm a của Khoản 5)
        assert not [
            c
            for c in evidence.chunks
            if _cung_nhanh(c.provision_id, POINT_BRANCH)
        ]  # provision trừ điểm vẫn thiếu, S2 không cứu được
    info = on_plain.trace["steps"]["s2"]
    assert info["slots"] == 3 and info["ranked"]
    seeds = info["seeds"]
    assert seeds and not [
        s for s in seeds if _cung_nhanh(s, FINE_BRANCH) or _cung_nhanh(s, POINT_BRANCH)
    ]  # vì sao S2 không mang được: hạt giống top-2 không phải hai provision đó
