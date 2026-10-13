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
            replace(RT.VARIANTS["b0"], steps=("rerank",)),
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
        RT._DENSE_BACKEND, ("http://127.0.0.1:6333", EI.COLLECTION),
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
        RT, "_dense_backend", lambda url, collection: 1 / 0  # noqa: B018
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
