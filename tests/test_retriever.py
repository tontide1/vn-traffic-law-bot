"""Bộ truy hồi dùng chung (P3-08): kiểm hành vi ở **seam giao diện**, fixture nhỏ.

Fixture `tests/fixtures/p3-artifacts/` là ba văn bản trích dạng artifact thật (một văn
bản có ID mang hậu tố `#pN`, một chunk `bi_sua_doi` có `via`, một Điều tách hai chunk);
các ticket 13–15 **mở rộng** fixture này cho ca của mình. Chạy dense tắt nên không cần
GPU, Qdrant hay PostgreSQL (spec P3, Testing Decisions).
"""

import importlib.util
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
HAS_EMBED_LIBS = all(
    importlib.util.find_spec(name) is not None
    for name in ("torch", "sentence_transformers", "qdrant_client")
)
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
    # Hợp đồng của test là **b0** (BM25 thuần) — truyền tường minh, không mượn mặc định.
    evidence = retriever.search(RT.Query.from_text(QUERY_MANY), RT.VARIANTS["b0"])
    chunks = evidence.chunks
    assert len(chunks) == RT.BUDGET
    assert [c.rank for c in chunks] == list(range(1, RT.BUDGET + 1))
    assert len({c.chunk_id for c in chunks}) == len(chunks)
    for chunk in chunks:
        assert chunk.step == "bm25"
        assert chunk.text.strip() and chunk.provision_id and chunk.doc_id
        assert chunk.address.endswith(chunk.doc_id.split("#", 1)[0])


def test_thieu_ung_vien_thi_tra_it_hon_ma_khong_loi(retriever):
    evidence = retriever.search(RT.Query.from_text(QUERY_FEW), RT.VARIANTS["b0"])
    assert 0 < len(evidence.chunks) < RT.BUDGET
    assert evidence.chunks[0].rank == 1


def test_chunk_mang_trang_thai_va_via(retriever):
    chunks = retriever.search(
        RT.Query.from_text("hành vi đua xe trái phép"), RT.VARIANTS["b0"]
    ).chunks
    amended = [chunk for chunk in chunks if chunk.status == "bi_sua_doi"]
    assert amended and amended[0].via


def test_dia_chi_hien_thi_bo_tien_to_part():
    assert (
        RT.display_address("58/VBHN-BXD@2026-07-02#p1:Điều4.Khoản4.Điểmc")
        == "Điều 4 Khoản 4 Điểm c — 58/VBHN-BXD@2026-07-02"
    )
    assert RT.display_address("168/2024/NĐ-CP:Điều6") == "Điều 6 — 168/2024/NĐ-CP"


def test_mot_phan_giong_truy_van_don_va_nhieu_phan_phu_ca_hai_ve(retriever):
    single = retriever.search(RT.Query.from_text(QUERY_MANY), RT.VARIANTS["b0"])
    assert (
        retriever.search(RT.Query(parts=(QUERY_MANY,)), RT.VARIANTS["b0"]).chunks
        == single.chunks
    )
    top_few = retriever.search(
        RT.Query.from_text(QUERY_FEW), RT.VARIANTS["b0"]
    ).chunks[0].chunk_id
    both = retriever.search(
        RT.Query(parts=(QUERY_MANY, QUERY_FEW), has_history=True), RT.VARIANTS["b0"]
    )
    assert len(both.chunks) == RT.BUDGET
    # Quota chia đều N (P3-17): vế ít ứng viên vẫn có mặt trong N, không cần ở 2 đầu.
    assert top_few in [chunk.chunk_id for chunk in both.chunks]


def test_mot_phan_y_het_truy_van_don_tung_chunk_va_hang(retriever):
    """P3-17: một phần chính là pipeline đơn (so từng chunk và hạng)."""
    for variant in ("b0", "b2s1"):
        config = RT.VARIANTS[variant]
        single = retriever.search(RT.Query.from_text(QUERY_MANY), config)
        one_part = retriever.search(RT.Query(parts=(QUERY_MANY,)), config)
        assert [(c.chunk_id, c.step) for c in one_part.chunks] == [
            (c.chunk_id, c.step) for c in single.chunks
        ]
        assert [c.rank for c in one_part.chunks] == [c.rank for c in single.chunks]


def test_hai_phan_chia_deu_N_va_ve_yeu_khong_bi_lan(retriever):
    """P3-17: quota chia đều N; vế lặp từ khoá mạnh không lấn vế kia.

    Ca chứng minh: vế 1 lặp "đua xe trái phép phạt tiền" 6 lần — gộp một câu chỉ
    còn 1 chunk VBHN-BXD trong top-10, còn hai phần giữ 3 chunk.
    """
    strong = " ".join(["đua xe trái phép phạt tiền"] * 6)
    weak = "kiểm định xe ô tô"
    merged = retriever.search(RT.Query.from_text(f"{strong} {weak}"), RT.VARIANTS["b0"])
    quota = retriever.search(
        RT.Query(parts=(strong, weak), raw=f"{strong} {weak}"), RT.VARIANTS["b0"]
    )
    assert len(quota.chunks) == RT.BUDGET
    merged_vbhn = sum(1 for c in merged.chunks if c.chunk_id.startswith("58/"))
    quota_vbhn = sum(1 for c in quota.chunks if c.chunk_id.startswith("58/"))
    assert quota_vbhn == 3
    assert quota_vbhn > merged_vbhn


def test_o_thua_duoc_phan_khac_dung_va_khu_trung_trong_N(retriever):
    """P3-17: phần ít ứng viên nhường ô; chunk trùng chỉ chiếm một ô."""
    query = RT.Query(parts=("đua xe", "từ không tồn tại xyzzy"), raw="đua xe")
    evidence = retriever.search(query, RT.VARIANTS["b0"])
    assert len(evidence.chunks) == RT.BUDGET
    assert len({c.chunk_id for c in evidence.chunks}) == len(evidence.chunks)
    dup = retriever.search(
        RT.Query(parts=(QUERY_MANY, QUERY_MANY), raw=QUERY_MANY),
        RT.VARIANTS["b0"],
    )
    single = retriever.search(RT.Query.from_text(QUERY_MANY), RT.VARIANTS["b0"])
    assert [c.chunk_id for c in dup.chunks] == [c.chunk_id for c in single.chunks]


def test_buoc_cau_truc_ap_tren_danh_sach_da_gop(retriever):
    """P3-17: S1 + hai phần — S1 lên đầu, vẫn tuân trần ⌊N/2⌋."""
    raw = "Theo Điều 20 Nghị định 168, đua xe bị phạt thế nào và dây an toàn ở đâu?"
    evidence = retriever.search(
        RT.Query(
            parts=(
                "Theo Điều 20 Nghị định 168, đua xe bị phạt thế nào?",
                "dây an toàn quy định ở đâu?",
            ),
            raw=raw,
        ),
        RT.VARIANTS["b2s1"],
    )
    assert len(evidence.chunks) == RT.BUDGET
    assert evidence.chunks[0].step == "s1"
    assert evidence.chunks[0].chunk_id == "168/2024/NĐ-CP:Điều20"
    structural = [c for c in evidence.chunks if c.step == "s1"]
    assert len(structural) <= RT.BUDGET // 2
    docs = {c.doc_id for c in evidence.chunks}
    assert "168/2024/NĐ-CP" in docs and "35/2024/QH15" in docs


def test_vet_co_ma_ban_corpus_ten_bien_the_va_ma_bam(retriever):
    evidence = retriever.search(RT.Query.from_text(QUERY_MANY), RT.VARIANTS["b0"])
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
    """Chủ sở hữu hợp đồng "cấu hình mặc định" (ADR-0030).

    Đây là chỗ **duy nhất** được ghim cấu hình mặc định; test khác cần hành vi
    BM25 thì truyền tường minh `RT.VARIANTS["b0"]`.
    """
    assert RT.DEFAULT_VARIANT in RT.VARIANTS
    assert RT.VARIANTS["b0"].steps == ("bm25",)
    for config in RT.VARIANTS.values():
        assert set(config.steps) <= set(RT.STEPS), config.name
    assert RT.VARIANTS["b0"].cap_structural == RT.BUDGET // 2

    # Mặc định = hybrid + S1 + S3a, xếp lại bằng Jev (ADR-0030); không S2/S3b.
    assert RT.DEFAULT_VARIANT == RT.PROFILES["jev"] == "rjs3a"
    mac_dinh = RT.VARIANTS[RT.DEFAULT_VARIANT]
    assert mac_dinh.steps == ("bm25", "dense", "rrf", "rerank", "s1", "s3a")
    assert (mac_dinh.rerank or "").split(":")[0] == "rj"
    assert {"s2", "s3b"}.isdisjoint(mac_dinh.steps)
    # Xếp lại chấm ứng viên nội dung **trước** khi S1/S3a đẩy chunk cấu trúc lên đầu.
    assert mac_dinh.steps.index("rerank") < mac_dinh.steps.index("s1")
    # Hàng cũ giữ nguyên để tái lập số đã công bố (ADR-0020).
    assert RT.PROFILES["none_rerank"] == "b2s1s3a"
    assert RT.VARIANTS["b2s1s3a"].steps == ("bm25", "dense", "rrf", "s1", "s3a")
    rerank = RT.VARIANTS[RT.PROFILES["rerank"]]
    assert "rerank" in rerank.steps and rerank.rerank == "r1"
    # Rerank chấm ứng viên **nội dung** rồi mới áp các bước cấu trúc (S1 > S3a).
    assert (
        rerank.steps.index("rerank")
        < rerank.steps.index("s1")
        < rerank.steps.index("s3a")
    )


def test_buoc_chua_dang_ky_thi_loi(retriever):
    with pytest.raises(ValueError, match="chưa đăng ký"):
        retriever.search(
            RT.Query.from_text(QUERY_MANY),
            replace(RT.VARIANTS["b0"], steps=("buoc-khong-ton-tai",)),
        )


def test_chi_muc_dung_mot_lan_khi_goi_lap_lai(retriever, monkeypatch):
    calls: list[int] = []
    original = CI.ChunkIndex.build

    def counted(cls, chunks, **kwargs):
        calls.append(len(chunks))
        return original(chunks, **kwargs)

    monkeypatch.setattr(CI.ChunkIndex, "build", classmethod(counted))
    for _ in range(3):
        retriever.search(RT.Query.from_text(QUERY_MANY), RT.VARIANTS["b0"])
    assert calls == []


def test_truy_hoi_khong_phu_thuoc_postgres(retriever):
    """Truy hồi không nạp `psycopg` — kiểm ở **tiến trình con**.

    Không dùng `sys.modules` của tiến trình test: cả suite có tệp test khác
    `import psycopg` ở module level nên cách kiểm đó đỏ oan khi chạy full suite
    (lỗi thứ tự chạy, không phải lỗi sản phẩm).
    """
    assert retriever.search(RT.Query.from_text(QUERY_MANY), RT.VARIANTS["b0"]).chunks
    code = (
        "import sys;"
        "from pathlib import Path;"
        "from traffic_law_chatbot.retrieval import retriever as RT;"
        "r = RT.Retriever.build(Path('tests/fixtures/p3-artifacts'));"
        f"r.search(RT.Query.from_text({QUERY_MANY!r}), RT.VARIANTS['b0']);"
        "print('psycopg' in sys.modules)"
    )
    out = subprocess.run(
        [sys.executable, "-c", code],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    assert out.stdout.strip() == "False"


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


def test_mac_dinh_ha_cap_duoc_khi_thieu_dense(retriever, monkeypatch):
    """ADR-0030: mặc định `rjs3a` chạy được trên máy **không** có dense, Jev cũng hỏng.

    Gọi `search()` **không** truyền cấu hình (đúng đường sản phẩm): Qdrant lỗi **và**
    bước xếp lại không gọi được ⇒ không ném, cả hai bước tự hạ cấp, vẫn đủ N chunk.
    Đây là lưới bắt hồi quy "mặc định chết trên máy CPU / mất mạng" — dạng
    `bm25 → dense → rrf → rerank → s1 → s3a` trước đây chưa có trong lưới này.
    """
    from traffic_law_chatbot.retrieval import rerank as RR

    _loi_qdrant(monkeypatch)
    _set_jev_env(monkeypatch)

    def boom(*args, **kwargs):
        raise RuntimeError("jev không gọi được")

    monkeypatch.setattr(RR, "score_chunks_jev", boom)
    assert RT.DEFAULT_VARIANT == "rjs3a"
    evidence = retriever.search(RT.Query.from_text(QUERY_MANY))
    assert len(evidence.chunks) == RT.BUDGET
    assert evidence.degraded is True
    assert evidence.trace["steps"]["dense"]["degraded"] is True
    assert evidence.trace["steps"]["rerank"]["degraded"] is True
    assert evidence.trace["variant"] == RT.DEFAULT_VARIANT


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
    assert RT._GPU_LOCK.locked() is False
    assert len(loads) == 1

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
    # Ticket 14 mở rộng fixture dùng chung (+4 chunk S3a) nên N/IDF đổi ⇒ pin cập nhật
    # (cùng tập chunk, chỉ đổi thứ tự giữa hai chunk cùng hạng cũ: Điều5 lên trước
    # 35/Điều11). Ticket 15/17 mở rộng tiếp sẽ cập nhật lại pin này.
    assert [(c.chunk_id, c.rank) for c in evidence.chunks] == [
        ("168/2024/NĐ-CP:Điều1", 1),
        ("168/2024/NĐ-CP:Điều20", 2),
        ("168/2024/NĐ-CP:Điều5", 3),
        ("35/2024/QH15:Điều11", 4),
        ("35/2024/QH15:Điều10", 5),
        ("35/2024/QH15:Điều1", 6),
        ("168/2024/NĐ-CP:Điều17", 7),
        ("35/2024/QH15:Điều12", 8),
        ("58/VBHN-BXD@2026-07-02#p1:Điều1", 9),
        ("58/VBHN-BXD@2026-07-02#p1:Điều21", 10),
    ]


def _set_jev_env(monkeypatch) -> None:
    """Env tối thiểu để bước RJ dựng được `NoulConfig` (scorer đã bị thay)."""
    monkeypatch.setenv("JEV_MODEL", "typesafe/jev-1.14-20261014")
    monkeypatch.setenv("OPENROUTER_API_KEY", "khoa-gia")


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
    assert len(evidence.chunks) == 5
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
    assert calls == [R.R1_MODEL]
    assert held and all(held)


# --- Ticket P3-13: S1 trong bộ truy hồi (mức chunk) và phân bổ ô --------------

S1_CFG = replace(RT.VARIANTS["b0"], steps=("bm25", "s1"))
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
    assert not ({c.text for c in s1_chunks} & set(seen[0]))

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


# --- Ticket P3-16: bước Chuẩn hoá truy vấn (S3b) ------------------------------


def _s3b_table(tmp_path, rows: list[tuple[str, str, str]]) -> Path:
    """Bảng chuẩn hoá **tạm** cho test: (surface, legal, status)."""
    lines: list[str] = []
    for surface, legal, status in rows:
        lines += [
            "[[rows]]",
            f'surface = "{surface}"',
            f'legal = "{legal}"',
            'group = "zero_hit"',
            f'status = "{status}"',
            "ambiguous = false",
            'note = "tạm cho test P3-16"',
            "",
        ]
    path = tmp_path / "bang-tam.toml"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def test_s3b_mac_dinh_tat_va_chi_ap_dong_da_duyet(retriever, tmp_path):
    """Box 1+3: mặc định tắt; dòng `đề xuất`/`loại` **không** có hiệu lực.

    Nội dung bảng thật (dòng nào đã duyệt) do test của bảng sở hữu
    (`tests/test_query_normalization_table.py`); ở đây kiểm hợp đồng của **bước**,
    dùng bảng tạm nên không phụ thuộc việc chủ dự án duyệt dòng nào.
    """
    assert "s3b" not in RT.VARIANTS["b0"].steps
    question = "Xe máy của tôi vượt đèn đỏ thì bị phạt bao nhiêu?"
    without = retriever.search(
        RT.Query.from_text(question), replace(RT.VARIANTS["b0"], steps=("bm25",))
    )
    table = _s3b_table(
        tmp_path,
        [
            ("bấm còi", "sử dụng còi", "loại"),
            ("phạt nguội", "thiết bị kỹ thuật nghiệp vụ", "đề xuất"),
        ],
    )
    with_s3b = retriever.search(
        RT.Query.from_text(question),
        replace(RT.VARIANTS["b0"], steps=("s3b", "bm25"), s3b_table=str(table)),
    )
    assert [(c.chunk_id, c.step, c.rank) for c in with_s3b.chunks] == [
        (c.chunk_id, c.step, c.rank) for c in without.chunks
    ]
    info = with_s3b.trace["steps"]["s3b"]
    assert info["approved_rows"] == 0
    assert info["per_part"][0]["applied"] == []
    assert info["per_part"][0]["normalized"] == question


def test_s3b_them_cum_luat_giu_chu_goc_va_bo_qua_dong_de_xuat(retriever, tmp_path):
    """Box 2+3: thêm cụm luật vào cuối, giữ nguyên chữ gốc; dòng `đề xuất` vô hiệu."""
    table = _s3b_table(
        tmp_path,
        [
            ("gplx", "giấy phép lái xe", "đã duyệt"),
            ("csgt", "cảnh sát giao thông", "đề xuất"),
        ],
    )
    question = "CSGT có được giữ GPLX của tôi không?"
    config = replace(RT.VARIANTS["b0"], steps=("s3b", "bm25"), s3b_table=str(table))
    info = retriever.search(RT.Query.from_text(question), config).trace["steps"]["s3b"]
    assert info["approved_rows"] == 1
    entry = info["per_part"][0]
    assert entry["normalized"] == question + " giấy phép lái xe"
    assert entry["normalized"].startswith(question)
    assert [row["surface"] for row in entry["applied"]] == ["gplx"]
    assert "cảnh sát giao thông" not in entry["normalized"]


def test_s3b_khop_cum_dai_nhat_truoc(retriever, tmp_path):
    """Box 3: "xe máy chuyên dùng" KHÔNG kích hoạt dòng "xe máy"; cụm dài thắng."""
    table = _s3b_table(
        tmp_path,
        [
            ("xe máy", "xe mô tô, xe gắn máy", "đã duyệt"),
            ("xe máy chuyên dùng", "xe máy chuyên dùng", "đã duyệt"),
        ],
    )
    config = replace(RT.VARIANTS["b0"], steps=("s3b", "bm25"), s3b_table=str(table))
    long_one = retriever.search(
        RT.Query.from_text("xe máy chuyên dùng có phải kiểm định không?"), config
    )
    assert [
        row["surface"]
        for row in long_one.trace["steps"]["s3b"]["per_part"][0]["applied"]
    ] == ["xe máy chuyên dùng"]
    short_one = retriever.search(
        RT.Query.from_text("xe máy của tôi bị phạt bao nhiêu?"), config
    )
    assert [
        row["surface"]
        for row in short_one.trace["steps"]["s3b"]["per_part"][0]["applied"]
    ] == ["xe máy"]


def test_s3b_moi_cum_toi_da_mot_lan_va_ap_cho_moi_cau_hoi_con(retriever, tmp_path):
    """Box 2+4: mỗi cụm nối tối đa một lần; bước áp cho **từng** Câu hỏi con."""
    table = _s3b_table(tmp_path, [("gplx", "giấy phép lái xe", "đã duyệt")])
    config = replace(RT.VARIANTS["b0"], steps=("s3b", "bm25"), s3b_table=str(table))
    query = RT.Query(
        parts=(
            "GPLX bị mất thì làm sao?",
            "GPLX của tôi bị giữ vì GPLX đã hết hạn",
        )
    )
    info = retriever.search(query, config).trace["steps"]["s3b"]
    assert len(info["per_part"]) == 2
    assert (
        info["per_part"][0]["normalized"] == "GPLX bị mất thì làm sao? giấy phép lái xe"
    )
    assert info["per_part"][1]["normalized"].count("giấy phép lái xe") == 1


def test_s3b_chay_truoc_hybrid_cung_chuoi_vao_bm25_va_dense(
    retriever, tmp_path, monkeypatch
):
    """Box 2+4: bước chạy trước hybrid; cùng chuỗi đã nối đi vào BM25 và dense."""
    from traffic_law_chatbot.retrieval import embed_index as EI

    table = _s3b_table(tmp_path, [("gplx", "giấy phép lái xe", "đã duyệt")])
    question = "GPLX của tôi bị mất thì làm sao?"
    normalized = question + " giấy phép lái xe"
    config = replace(
        RT.VARIANTS["b2"], steps=("s3b", "bm25", "dense", "rrf"), s3b_table=str(table)
    )
    seen: list[str] = []

    def fake_search(client, model, query, *, k=5, collection=None):
        seen.append(query)
        return []

    monkeypatch.setitem(
        RT._DENSE_BACKEND,
        RT._dense_url_collection(),
        {"model": object(), "client": object()},
    )
    monkeypatch.setattr(EI, "search_dense", fake_search)
    evidence = retriever.search(RT.Query.from_text(question), config)
    assert seen == [normalized]
    same = retriever.search(RT.Query.from_text(normalized), RT.VARIANTS["b0"])
    assert [c.chunk_id for c in evidence.chunks] == [c.chunk_id for c in same.chunks]


def test_dense_url_doc_env_qdrant(monkeypatch):
    """`QDRANT_URL` phải thật sự được đọc ở bước dense.

    Trước 18/10/2026 URL hardcode nên biến trong `.env.example` là biến chết.
    """
    monkeypatch.setenv("QDRANT_URL", "http://qdrant:6333")
    assert RT._dense_url_collection()[0] == "http://qdrant:6333"
    monkeypatch.delenv("QDRANT_URL")
    assert RT._dense_url_collection()[0] == "http://127.0.0.1:6333"


def test_s3b_co_ten_bat_va_dat_truoc_hybrid():
    """Box 1+4: biến thể có tên bật S3b và đặt bước TRƯỚC hybrid."""
    assert RT.VARIANTS["b2s3b"].steps == ("s3b", "bm25", "dense", "rrf")
    assert "s3b" in RT.STEPS
    assert "s3b" not in RT.STRUCTURAL_STEPS
    assert "s3b" not in RT.VARIANTS["b2"].steps
    assert "s3b" not in RT.VARIANTS["b0"].steps


# --- Ticket P3-14: S3a (Hiệu lực) và Ghi chú hiệu lực ------------------------

# Fixture dùng chung: Điều 2 Khoản 1 NĐ 301/2025 bị sửa đổi **trực tiếp** bởi
# Điều 1 Khoản 1 NĐ 300/2026 (văn bản sửa đổi **được index** — nhóm G2); Điều 20
# NĐ 168/2024 bị sửa đổi **trực tiếp** nhưng văn bản sửa đổi (236/2026) **không**
# nằm trong index (nhóm G1); Điều 4 Khoản 1 NĐ 301 **gián tiếp** (thừa hưởng từ
# Điều 4); Điều 3 Khoản 2 NĐ 301 **bị bãi bỏ** (bãi bỏ nêu ở `relations.jsonl`);
# Điều 5 Khoản 1 NĐ 301 thuộc **bảng hiệu lực tương lai**.
EFFECTIVITY = FIXTURE / "effectivity_future.toml"
S3A_CFG = replace(RT.VARIANTS["b0"], steps=("bm25", "s3a"))
S3A_S1_CFG = replace(RT.VARIANTS["b0"], steps=("bm25", "s1", "s3a"))
AMENDED_G2 = "301/2025/NĐ-CP:Điều2.Khoản1"
AMENDING_G2 = "300/2026/NĐ-CP:Điều1.Khoản1"
AMENDED_G1 = "168/2024/NĐ-CP:Điều20"
AMENDED_INDIRECT = "301/2025/NĐ-CP:Điều4.Khoản1"
REPEALED = "301/2025/NĐ-CP:Điều3.Khoản2"
FUTURE = "301/2025/NĐ-CP:Điều5.Khoản1"

NOTE_KEYS = {
    "kind",
    "provision_id",
    "direct",
    "via",
    "source_doc",
    "effective_from",
    "chunk_id",
    "message",
}


@pytest.fixture
def effectivity(monkeypatch):
    """Trỏ S3a vào bảng hiệu lực tương lai của fixture (tất định, đã reset cache)."""
    monkeypatch.setattr(RT, "EFFECTIVITY_PATH", EFFECTIVITY)
    monkeypatch.setattr(RT, "_EFFECTIVITY", None)
    return EFFECTIVITY


def _note(evidence, provision_id, kind):
    return next(
        (
            note
            for note in evidence.notes
            if note["provision_id"] == provision_id and note["kind"] == kind
        ),
        None,
    )


def test_s3a_chunk_sua_doi_dat_ngay_truoc_kem_ghi_chu_va_dung_o(effectivity, retriever):
    """Box 1+2: văn bản sửa đổi riêng nằm trong index ⇒ chunk sửa đổi **ngay trước**
    chunk cũ + Ghi chú; tổng ô S3a ≤ `cap_s3a`; Bằng chứng vẫn đủ N."""
    evidence = retriever.search(
        RT.Query.from_text("nghị định lệ phí bảo trì kết cấu hạ tầng"), S3A_CFG
    )
    ids = [chunk.chunk_id for chunk in evidence.chunks]
    assert len(ids) == RT.BUDGET  # Ghi chú không chiếm ô
    assert ids.index(AMENDING_G2) + 1 == ids.index(AMENDED_G2)
    slots = [chunk for chunk in evidence.chunks if chunk.step == "s3a"]
    assert [chunk.chunk_id for chunk in slots] == [AMENDING_G2]
    assert len(slots) <= S3A_CFG.cap_s3a <= S3A_CFG.cap_structural
    amended = evidence.chunks[ids.index(AMENDED_G2)]
    assert amended.step == "bm25"  # chunk cũ giữ nhãn bước đã đề xuất
    note = _note(evidence, AMENDED_G2, RT.NOTE_AMENDED)
    assert note is not None
    assert note["direct"] is True
    assert note["via"] == [AMENDING_G2]
    assert note["source_doc"] == "300/2026/NĐ-CP"
    assert note["chunk_id"] == AMENDED_G2
    assert set(note) == NOTE_KEYS
    assert evidence.trace["steps"]["s3a"]["slots"] == len(slots)


def test_s3a_via_trong_ban_hop_nhat_chi_ghi_chu_khong_them_chunk(
    effectivity, retriever
):
    """Box 3: `via` nằm trong bản hợp nhất (văn bản sửa đổi không index) ⇒ chỉ Ghi
    chú, không thêm chunk (danh sách y hệt biến thể không S3a)."""
    question = "hành vi đua xe trái phép"
    without = retriever.search(RT.Query.from_text(question), RT.VARIANTS["b0"])
    evidence = retriever.search(RT.Query.from_text(question), S3A_CFG)
    assert [c.chunk_id for c in evidence.chunks] == [c.chunk_id for c in without.chunks]
    assert all(chunk.step == "bm25" for chunk in evidence.chunks)
    note = _note(evidence, AMENDED_G1, RT.NOTE_AMENDED)
    assert note is not None and note["direct"] is True
    assert note["via"] == ["236/2026/NĐ-CP:Điều16.Khoản1"]
    assert evidence.trace["steps"]["s3a"]["slots"] == 0


def test_s3a_sua_doi_gian_tiep_khong_khang_dinh_cung_khong_dat_chunk(
    effectivity, retriever
):
    """Box 4: provision chỉ thừa hưởng `bi_sua_doi` từ cha ⇒ Ghi chú **gián tiếp**,
    không khẳng định chính chunk bị sửa và không đặt chunk sửa đổi lên trước."""
    evidence = retriever.search(
        RT.Query.from_text("thời hạn cấp phù hiệu cho tổ chức"), S3A_CFG
    )
    assert AMENDED_INDIRECT in [chunk.chunk_id for chunk in evidence.chunks]
    assert not [chunk for chunk in evidence.chunks if chunk.step == "s3a"]
    note = _note(evidence, AMENDED_INDIRECT, RT.NOTE_AMENDED)
    assert note is not None and note["direct"] is False
    assert "nội dung này nằm trong điều đã bị sửa đổi" in note["message"]
    assert evidence.trace["steps"]["s3a"]["slots"] == 0


def test_s3a_dia_chi_tro_provision_bi_bai_bo_chi_ghi_chu(effectivity, retriever):
    """Box 5: địa chỉ trỏ provision bị bãi bỏ ⇒ không chunk, Ghi chú nêu provision
    bãi bỏ (nguồn lấy từ Quan hệ `bai_bo` khi `status_via` trống)."""
    evidence = retriever.search(
        RT.Query.from_text("Khoản 2 Điều 3 Nghị định 301/2025/NĐ-CP"), S3A_S1_CFG
    )
    assert REPEALED not in {chunk.provision_id for chunk in evidence.chunks}
    note = _note(evidence, REPEALED, RT.NOTE_REPEALED)
    assert note is not None
    assert note["via"] == ["300/2026/NĐ-CP:Điều2"]
    assert note["source_doc"] == "300/2026/NĐ-CP"
    assert note["chunk_id"] is None
    assert REPEALED in note["message"] or "301/2025/NĐ-CP" in note["message"]


def test_s3a_hieu_luc_tuong_lai_ghi_chu_theo_tham_so_hom_nay(effectivity, retriever):
    """Box 6: chunk thuộc bảng hiệu lực tương lai có Ghi chú ngày **chỉ khi** ngày
    đó sau "hôm nay" (`VariantConfig.today` là tham số, test tất định)."""
    after = retriever.search(
        RT.Query.from_text("phù hiệu điện tử"),
        replace(S3A_CFG, today="2026-10-14"),
    )
    note = _note(after, FUTURE, RT.NOTE_EFFECTIVE_FROM)
    assert note is not None
    assert note["effective_from"] == "2030-01-01"
    assert note["chunk_id"] == FUTURE

    # Ngày hiệu lực đã qua (hoặc đúng hôm nay) ⇒ không Ghi chú.
    for today in ("2031-01-01", "2030-01-01"):
        passed = retriever.search(
            RT.Query.from_text("phù hiệu điện tử"), replace(S3A_CFG, today=today)
        )
        assert _note(passed, FUTURE, RT.NOTE_EFFECTIVE_FROM) is None, today


def test_s3a_ghi_chu_khong_chiem_o_va_bang_chung_du_N(effectivity, retriever):
    """Box 7: Ghi chú là dữ liệu có cấu trúc, đi kèm Bằng chứng, không chiếm ô N."""
    evidence = retriever.search(
        RT.Query.from_text("nghị định lệ phí bảo trì kết cấu hạ tầng"), S3A_CFG
    )
    assert evidence.chunks and len(evidence.chunks) == RT.BUDGET
    assert evidence.notes
    for note in evidence.notes:
        assert set(note) == NOTE_KEYS
        assert note["message"].strip()
        assert note["kind"] in {
            RT.NOTE_AMENDED,
            RT.NOTE_REPEALED,
            RT.NOTE_EFFECTIVE_FROM,
        }


def test_s3a_va_s1_o_chung_bo_phan_bo_uu_tien_s1(effectivity, retriever):
    """Box 8: S1 > S3a dùng chung phân bổ ô; tổng ô cấu trúc ≤ ⌊N/2⌋; chunk sửa
    đổi vẫn ngay trước chunk cũ khi S1 đã ghim chunk cũ."""
    evidence = retriever.search(
        RT.Query.from_text("Khoản 1 Điều 2 Nghị định 301/2025/NĐ-CP"), S3A_S1_CFG
    )
    structural = [c for c in evidence.chunks if c.step in RT.STRUCTURAL_STEPS]
    assert len(evidence.chunks) == RT.BUDGET
    assert 0 < len(structural) <= S3A_S1_CFG.cap_structural
    assert {chunk.step for chunk in structural} == {"s1", "s3a"}
    ids = [chunk.chunk_id for chunk in evidence.chunks]
    assert ids.index(AMENDING_G2) + 1 == ids.index(AMENDED_G2)
    assert evidence.chunks[ids.index(AMENDED_G2)].step == "s1"


def test_bien_the_b2s3a_bat_s3a_trong_cau_hinh_co_ten():
    """Box 9: S3a bật trong cấu hình **có tên** (`b2s3a`); mặc định sản phẩm ở
    ticket 18. Trần S3a lấy từ cấu hình, không hard-code."""
    assert RT.VARIANTS["b2s3a"].steps[-1] == "s3a"
    assert RT.VARIANTS["b2s3a"].cap_s3a == 2
    assert "s3a" in RT.STEPS
    assert RT.VARIANTS["b2s3a"].cap_s3a == RT.VARIANTS["b2s1s3a"].cap_s3a

# --- Ticket P3-15: S2 trong bộ truy hồi (mở rộng tham chiếu tối thiểu) --------

# Dense tắt: fixture đủ để kiểm cơ chế; số đo hybrid để cho test `integration`.
S2_CFG = replace(RT.VARIANTS["b0"], steps=("bm25", "s2"))
# Câu hỏi **có từ khoá riêng**: "đua" chỉ có ở Điều 20, "ngồi" chỉ có ở Điều 21 của
# 58/VBHN-BXD ⇒ đúng hai chunk đó có điểm BM25 > 0, nên hạt giống và kết quả S2
# không phụ thuộc việc ticket khác thêm dòng vào fixture dùng chung.
S2_QUERY = "đua ngồi"
ARTIFACTS = REPO_ROOT / "docs" / "corpus" / "artifacts"
FINE_BRANCH = "168/2024/NĐ-CP:Điều6.Khoản5"
POINT_BRANCH = "168/2024/NĐ-CP:Điều6.Khoản16"


def _cung_nhanh(provision_id: str, branch: str) -> bool:
    return provision_id == branch or provision_id.startswith(branch + ".")


def _s2_pipeline(retriever, question: str = S2_QUERY) -> RT._Pipeline:
    """Trạng thái vào bước S2 (chỉ cần chỉ mục) để kiểm phần chọn chunk của đích."""
    return RT._Pipeline(
        query=RT.Query.from_text(question), config=S2_CFG, index=retriever._index
    )


def _hang_nhanh(retriever, base: str) -> list[dict]:
    """Chunk của nhánh provision `base` (chính nó + con cháu), theo thứ tự tệp."""
    return [
        chunk
        for chunk in retriever._index.chunks
        if _cung_nhanh(chunk["provision_id"], base)
    ]


def _diem_bm25(retriever, question: str) -> dict[str, float]:
    """Bảng điểm BM25 của câu hỏi trên chỉ mục — oracle độc lập cho "top-1 nhánh"."""
    from traffic_law_chatbot.retrieval.tokenizer import tokenize

    index = retriever._index
    return {
        index.chunks[i]["chunk_id"]: score
        for i, score in index.bm25.search(tokenize(question), k=len(index.chunks))
    }


def _top_nhanh_theo_bm25(retriever, question: str, base: str) -> str:
    """Chunk điểm BM25 cao nhất trong nhánh `base` (hoà thì theo thứ tự tệp)."""
    score = _diem_bm25(retriever, question)
    position = {chunk["chunk_id"]: n for n, chunk in enumerate(retriever._index.chunks)}
    return min(
        _hang_nhanh(retriever, base),
        key=lambda chunk: (
            -score.get(chunk["chunk_id"], 0.0),
            position[chunk["chunk_id"]],
        ),
    )["chunk_id"]


def _hat_giong_ky_vong(retriever, evidence, m: int) -> list[str]:
    """m provision phân biệt đầu tiên theo thứ tự ứng viên của bước trước S2."""
    by_id = {c["chunk_id"]: c["provision_id"] for c in retriever._index.chunks}
    seeds: list[str] = []
    for chunk_id in evidence.trace["steps"]["bm25"]["ranked"]:
        provision_id = by_id[chunk_id]
        if provision_id not in seeds:
            seeds.append(provision_id)
        if len(seeds) >= m:
            break
    return seeds


def _dich_theo_huong(retriever, seed: str, *, huong_ra: bool) -> set[str]:
    """Provision đích của các Quan hệ tham chiếu của `seed` theo một hướng."""
    rows = [r for r in retriever.relations if r.get("kind") == "tham_chieu"]
    if huong_ra:
        return {
            r["target_id"]
            for r in rows
            if r.get("source_id") == seed and r.get("target_id")
        }
    return {
        r["source_id"]
        for r in rows
        if r.get("target_id") == seed and r.get("source_id")
    }


def test_s2_mac_dinh_tat_va_chi_bat_khi_duoc_chon(retriever):
    """Ô 1: biến thể có tên chỉ bật S2 khi chọn; không chọn ⇒ Bằng chứng y hệt.

    Câu trả lời "y hệt" kiểm ở đây là: một cấu hình **có** `s2` nhưng không có quan
    hệ nào để mở rộng cho kết quả từng chunk/hạng/nhãn giống hệt cấu hình không S2
    (S2 không tự thêm gì). Các test ghim kết quả sẵn có của `b0`/`b2` vẫn là lưới
    chặn cho "cấu hình không chọn S2 không đổi".
    """
    assert "s2" not in RT.VARIANTS[RT.DEFAULT_VARIANT].steps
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


def test_s2_hat_giong_va_hai_huong_canh(retriever):
    """Ô 2 (a): đúng m hạt giống lấy từ top-m ứng viên nội dung; theo **cả cạnh ra và
    cạnh vào**; đích bãi bỏ bị bỏ; đích đã nằm trong N không tiêu ô.

    Kỳ vọng suy từ chính bước trước S2 (`bm25` trong vết) và từ dữ liệu quan hệ của
    fixture, không chép tay danh sách theo thứ hạng.
    """
    evidence = retriever.search(RT.Query.from_text(S2_QUERY), S2_CFG)
    info = evidence.trace["steps"]["s2"]
    assert info["seeds"] == _hat_giong_ky_vong(retriever, evidence, S2_CFG.s2_seeds)
    assert len(info["seeds"]) == S2_CFG.s2_seeds
    assert len(set(info["seeds"])) == len(info["seeds"])

    tried = set(info["anchor"]) | set(info["skipped"])
    out_edges = set().union(
        *[_dich_theo_huong(retriever, seed, huong_ra=True) for seed in info["seeds"]]
    )
    in_edges = set().union(
        *[_dich_theo_huong(retriever, seed, huong_ra=False) for seed in info["seeds"]]
    )
    assert tried & out_edges
    assert tried & in_edges
    assert tried <= (out_edges | in_edges)

    # Đích **đã nằm trong N** (chính hạt giống): bỏ, không tiêu ô, vẫn ở lại Bằng chứng.
    in_n = {t for t in info["skipped"] if t in info["seeds"]}
    assert in_n and {info["skipped"][t] for t in in_n} == {"da_co_trong_N"}
    assert not (in_n & set(info["ranked"]))
    assert in_n <= {chunk.provision_id for chunk in evidence.chunks}
    assert not (in_n & {c.chunk_id for c in evidence.chunks if c.step == "s2"})

    # Đích bị bãi bỏ: không chunk, không vào Bằng chứng (dù tổ tiên có chunk).
    repealed = {
        row.get("id")
        for row in retriever.provisions
        if row.get("status") == "bi_bai_bo"
    }
    targets_repealed = tried & repealed
    assert targets_repealed  # fixture có đích bãi bỏ trên đường đi của hạt giống
    assert {info["skipped"][t] for t in targets_repealed} == {"bi_bai_bo"}
    assert not (targets_repealed & set(info["ranked"]))


def test_s2_chunk_dich_la_top1_chunk_cua_nhanh_theo_bm25(retriever):
    """Ô 2 (b): mỗi đích lấy **top-1 chunk trong nhánh theo điểm BM25**; neo là chính
    đích hoặc tổ tiên gần nhất có chunk; không lấy chunk ngoài nhánh."""
    info = retriever.search(RT.Query.from_text(S2_QUERY), S2_CFG).trace["steps"]["s2"]
    assert len(info["ranked"]) > S2_CFG.cap_s2  # có đích vượt trần để kiểm cả hai
    assert len(info["anchor"]) == len(info["ranked"])
    for chunk_id, target in zip(info["ranked"], info["anchor"]):
        anchor = info["anchor"][target]
        assert anchor == target or target.startswith(anchor + ".")
        assert chunk_id == _top_nhanh_theo_bm25(retriever, S2_QUERY, anchor)
        assert _cung_nhanh(
            next(
                c["provision_id"]
                for c in retriever._index.chunks
                if c["chunk_id"] == chunk_id
            ),
            anchor,
        )


def test_s2_tran_e_va_bang_chung_du_N(retriever):
    """Ô 2 (c): tối đa e = `cap_s2` ô; thay chỗ ứng viên thấp nhất nên Bằng chứng vẫn
    đủ N khi còn ứng viên; ô không lấp được trả lại ứng viên kế tiếp."""
    for cap in (1, 2, S2_CFG.cap_s2, S2_CFG.cap_s2 + 1):
        config = replace(S2_CFG, cap_s2=cap)
        evidence = retriever.search(RT.Query.from_text(S2_QUERY), config)
        info = evidence.trace["steps"]["s2"]
        assert info["slots"] == min(cap, S2_CFG.cap_structural, len(info["ranked"]))
        promoted = [c.chunk_id for c in evidence.chunks if c.step == "s2"]
        assert promoted == info["ranked"][: info["slots"]]
        # bỏ đúng `slots` ô chứ không cộng thêm: ứng viên gộp + ô cấu trúc
        assert len(evidence.chunks) == min(
            RT.BUDGET,
            evidence.trace["steps"]["bm25"]["candidates"] + info["slots"],
        )

    # Câu nhiều ứng viên (≥ N) ⇒ Bằng chứng đúng N, trần cấu trúc không bị vượt.
    full = retriever.search(RT.Query.from_text(QUERY_MANY), S2_CFG)
    assert len(full.chunks) == RT.BUDGET
    assert [c.rank for c in full.chunks] == list(range(1, RT.BUDGET + 1))
    assert len({c.chunk_id for c in full.chunks}) == RT.BUDGET
    structural = [c for c in full.chunks if c.step in RT.STRUCTURAL_STEPS]
    assert len(structural) <= S2_CFG.cap_structural
    assert len(full.chunks) - len(structural) >= RT.BUDGET - S2_CFG.cap_structural


def test_s2_dung_dung_m_hat_giong(retriever):
    """Ô 2 (d): m là tham số cấu hình — m = 1 chỉ theo cạnh của hạt giống đầu; m lớn
    hơn số provision phân biệt của câu thì không bịa thêm hạt giống."""
    two = retriever.search(RT.Query.from_text(S2_QUERY), S2_CFG)
    seeds = two.trace["steps"]["s2"]["seeds"]
    one = retriever.search(RT.Query.from_text(S2_QUERY), replace(S2_CFG, s2_seeds=1))
    info_one = one.trace["steps"]["s2"]
    assert info_one["seeds"] == seeds[:1]
    for target in list(info_one["anchor"]) + list(info_one["skipped"]):
        assert (
            target in _dich_theo_huong(retriever, seeds[0], huong_ra=True)
            or target in _dich_theo_huong(retriever, seeds[0], huong_ra=False)
        )
    nhieu = retriever.search(RT.Query.from_text(S2_QUERY), replace(S2_CFG, s2_seeds=5))
    assert nhieu.trace["steps"]["s2"]["seeds"] == seeds


def test_s2_neo_to_tien_va_dich_khong_co_chunk(retriever):
    """Ô 2 (e): đích gộp vào chunk tổ tiên thì neo là tổ tiên gần nhất có chunk; đích
    bãi bỏ bị bỏ (dù tổ tiên có chunk); hết đường leo ⇒ không có chunk."""
    state = _s2_pipeline(retriever)
    # Provision không có chunk riêng: text nằm trong chunk của tổ tiên.
    gop = "58/VBHN-BXD@2026-07-02#p1:Điều4.Khoản1"
    assert not _hang_nhanh(retriever, gop)
    chunk, anchor, reason = RT._s2_target_chunk(state, gop, S2_QUERY, set())
    assert reason == "" and anchor == "58/VBHN-BXD@2026-07-02#p1:Điều4"
    assert _cung_nhanh(chunk["provision_id"], anchor)
    assert chunk["chunk_id"] == _top_nhanh_theo_bm25(retriever, S2_QUERY, anchor)

    # Đích bãi bỏ: tổ tiên **có** chunk nên nếu thiếu kiểm trạng thái thì đã kéo vào.
    bai_bo = "168/2024/NĐ-CP:Điều17.Khoản1"
    assert not _hang_nhanh(retriever, bai_bo)
    assert _hang_nhanh(retriever, "168/2024/NĐ-CP:Điều17")
    assert RT._s2_target_chunk(state, bai_bo, S2_QUERY, {bai_bo}) == (
        None,
        "",
        "bi_bai_bo",
    )

    # Đích ngoài corpus: hết đường leo ⇒ không có chunk (không bịa địa chỉ).
    assert RT._s2_target_chunk(state, "999/9999/NĐ-CP:Điều1", S2_QUERY, set()) == (
        None,
        "",
        "khong_co_chunk",
    )


def test_s2_chunk_dich_khong_phai_chunk_dau_tep_khi_bm25_phan_biet(retriever):
    """Ô 2 (b): trong nhánh, chunk được chọn là chunk **điểm BM25 cao nhất** của câu
    hỏi, không phải chunk đầu tiên trong văn bản/tệp."""
    question = "không chấp hành hiệu lệnh của đèn tín hiệu giao thông"
    target = "168/2024/NĐ-CP:Điều6"
    branch = _hang_nhanh(retriever, target)
    assert len(branch) > 1
    dau_tep = branch[0]["chunk_id"]
    score = _diem_bm25(retriever, question)
    chunk, anchor, reason = RT._s2_target_chunk(
        _s2_pipeline(retriever, question), target, question, set()
    )
    assert reason == "" and anchor == target
    assert chunk["chunk_id"] == _top_nhanh_theo_bm25(retriever, question, target)
    assert score[chunk["chunk_id"]] > score.get(dau_tep, 0.0)  # câu hỏi phân biệt được
    assert chunk["chunk_id"] != dau_tep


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


def test_rj_ha_cap_khi_jev_loi_giu_thu_tu_hybrid(retriever, monkeypatch):
    """P4-15: Jev lỗi/timeout ⇒ hạ cấp (không ném): thứ tự hybrid y nguyên, có
    `degraded_reason` và `steps.rerank.candidates = 0` để đếm được số câu hạ cấp."""
    from traffic_law_chatbot.answer import jev
    from traffic_law_chatbot.retrieval import rerank as R

    _set_jev_env(monkeypatch)
    def boom(question, texts, *, key, cfg=None):
        raise jev.JevError("timeout", "hết giờ chờ Jev")

    monkeypatch.setattr(R, "score_chunks_jev", boom)
    cfg = replace(
        RT.VARIANTS["b2"],
        steps=("bm25", "dense", "rrf", "rerank"),
        rerank=R.rj_key("batch"),
    )
    evidence = retriever.search(RT.Query.from_text(QUERY_MANY), cfg)
    hybrid = retriever.search(
        RT.Query.from_text(QUERY_MANY), replace(cfg, steps=("bm25", "dense", "rrf"))
    )
    assert [c.chunk_id for c in evidence.chunks] == [c.chunk_id for c in hybrid.chunks]
    assert evidence.degraded is True
    assert "timeout" in (evidence.degraded_reason or "")
    info = evidence.trace["steps"]["rerank"]
    assert info["candidates"] == 0 and info["degraded"] is True


# Biến thể `b2` có bước `dense`: thiếu extra `embed` (CI chỉ cài `--extra dev`) thì
# `Retriever` hạ cấp và `evidence.degraded = True`, trace không còn bước `rerank`.
@pytest.mark.skipif(
    not HAS_EMBED_LIBS, reason="cần extra embed cho bước dense của `b2`"
)
def test_rj_ghi_model_api_tra_ve_va_cach_gui_vao_trace(retriever, monkeypatch):
    """P4-15 + AGENTS.md: trace bước rerank ghi `model` **API trả về** (không chỉ khoá
    cấu hình), cách gửi, băm Noul và phí để chương RQ2 trích đúng phiên bản."""
    from traffic_law_chatbot.retrieval import rerank as R

    _set_jev_env(monkeypatch)
    def fake(question, texts, *, key, cfg=None):
        return R.JevScores(
            scores=[0.9] * len(texts),
            model="typesafe/jev-1.14-20261014",
            provider="openrouter",
            cost_usd=0.0004,
            ms=812.0,
            mode="batch",
        )

    monkeypatch.setattr(R, "score_chunks_jev", fake)
    cfg = replace(
        RT.VARIANTS["b2"],
        steps=("bm25", "dense", "rrf", "rerank"),
        rerank=R.rj_key("batch"),
    )
    evidence = retriever.search(RT.Query.from_text(QUERY_MANY), cfg)
    info = evidence.trace["steps"]["rerank"]
    assert evidence.degraded is False
    assert info["model"] == "typesafe/jev-1.14-20261014"
    assert info["model_key"] == R.rj_key("batch")
    assert info["provider"] == "openrouter"
    assert info["mode"] == "batch"
    assert info["noul_sha"] == R.noul_sha()
    assert info["cost_usd"] == 0.0004
    assert info["jev_ms"] == 812.0
    assert info["candidates"] > 0


def test_rj_ha_cap_het_quota_cung_giu_thu_tu_hybrid(retriever, monkeypatch):
    """P4-15: 429/529 (`het_quota`) hạ cấp như timeout, lý do ghi riêng."""
    from traffic_law_chatbot.answer import jev
    from traffic_law_chatbot.retrieval import rerank as R

    _set_jev_env(monkeypatch)
    def boom(question, texts, *, key, cfg=None):
        raise jev.JevError("het_quota", "HTTP 429")

    monkeypatch.setattr(R, "score_chunks_jev", boom)
    cfg = replace(
        RT.VARIANTS["b2"],
        steps=("bm25", "dense", "rrf", "rerank"),
        rerank=R.rj_key("per_chunk"),
    )
    evidence = retriever.search(RT.Query.from_text(QUERY_MANY), cfg)
    hybrid = retriever.search(
        RT.Query.from_text(QUERY_MANY), replace(cfg, steps=("bm25", "dense", "rrf"))
    )
    assert [c.chunk_id for c in evidence.chunks] == [c.chunk_id for c in hybrid.chunks]
    assert "het_quota" in (evidence.degraded_reason or "")


def test_rj_khong_cham_lai_chunk_s1(retriever, monkeypatch):
    """P4-15: hàng rào "chunk cấu trúc không bị rerank chấm lại" áp cả cho RJ.

    Biến thể thật (`rj`, `r1`) đặt `s1` **sau** rerank nên hàng rào chỉ chạy khi cấu
    hình xếp `s1` trước — dựng tường minh như test của R1 (`b0` + `s1` + `rerank`).
    """
    from traffic_law_chatbot.retrieval import rerank as R

    _set_jev_env(monkeypatch)
    seen: list[list[str]] = []

    def fake(question, texts, *, key, cfg=None):
        seen.append(list(texts))
        return R.JevScores(scores=[0.0] * len(texts))

    monkeypatch.setattr(R, "score_chunks_jev", fake)
    question = "Khoản 5 Điều 5 Nghị định 168/2024/NĐ-CP"
    cfg = replace(
        RT.VARIANTS["b0"], steps=("bm25", "s1", "rerank"), rerank=R.rj_key("batch")
    )
    evidence = retriever.search(RT.Query.from_text(question), cfg)
    s1_chunks = [c for c in evidence.chunks if c.step == "s1"]
    assert s1_chunks
    head = [c.step for c in evidence.chunks[: len(s1_chunks)]]
    assert head == ["s1"] * len(s1_chunks)
    assert not ({c.text for c in s1_chunks} & {t for texts in seen for t in texts})


def test_rj_cau_nhieu_phan_cham_pool_rieng_va_cong_don_phi(retriever, monkeypatch):
    """P4-15 + B1: mỗi phần chấm **pool** và **câu** của phần đó; phí cộng dồn,
    `jev_ms` lấy max, `model` giữ giá trị đầu tiên khác None."""
    from traffic_law_chatbot.retrieval import rerank as R

    _set_jev_env(monkeypatch)
    seen: list[tuple[str, list[str]]] = []
    costs = [0.001, 0.0004]

    def fake(question, texts, *, key, cfg=None):
        seen.append((question, list(texts)))
        return R.JevScores(
            scores=[0.5] * len(texts),
            model=f"model-{len(seen)}",
            provider="openrouter" if len(seen) == 1 else None,
            cost_usd=costs[len(seen) - 1],
            ms=100.0 * len(seen),
            retries=len(seen) - 1,
        )

    monkeypatch.setattr(R, "score_chunks_jev", fake)
    strong = " ".join(["đua xe trái phép phạt tiền"] * 6)
    weak = "kiểm định xe ô tô"
    parts = (strong, weak)
    cfg = replace(
        RT.VARIANTS["b2"],
        steps=("bm25", "dense", "rrf", "rerank"),
        # fixture nhỏ: pool 20 thì phần 1 phủ hết corpus, phần 2 không còn ứng viên.
        pool=5,
        rerank=R.rj_key("batch"),
    )
    evidence = retriever.search(RT.Query(parts=parts, raw=f"{strong} {weak}"), cfg)

    assert [part for part, _texts in seen] == list(parts)
    assert all(texts for _part, texts in seen)
    info = evidence.trace["steps"]["rerank"]
    assert info["cost_usd"] == pytest.approx(0.0014)
    assert info["jev_ms"] == 200.0
    assert info["model"] == "model-1"
    assert info["provider"] == "openrouter"
    assert info["retries"] == 1


def test_rj_khong_giu_khoa_gpu_con_r1_thi_giu(retriever, monkeypatch):
    """P4-15: RJ chờ mạng nên **không** giữ `_GPU_LOCK`; R1 vẫn chấm trong khoá."""
    from traffic_law_chatbot.retrieval import rerank as R

    seen: dict[str, bool] = {}

    _set_jev_env(monkeypatch)
    def fake_rj(question, texts, *, key, cfg=None):
        seen["rj"] = RT._GPU_LOCK.locked()
        return R.JevScores(scores=[0.5] * len(texts))

    monkeypatch.setattr(R, "score_chunks_jev", fake_rj)
    base = replace(
        RT.VARIANTS["b2"], steps=("bm25", "dense", "rrf", "rerank")
    )
    retriever.search(RT.Query.from_text(QUERY_MANY), replace(base, rerank=R.rj_key()))
    assert seen["rj"] is False

    def fake_r1(bundle, query, texts, *, batch_size=8):
        seen["r1"] = RT._GPU_LOCK.locked()
        return [0.5] * len(texts)

    monkeypatch.setitem(RT._RERANK_BACKEND, ("r1", ""), object())
    monkeypatch.setattr(R, "score_pairs", fake_r1)
    retriever.search(RT.Query.from_text(QUERY_MANY), replace(base, rerank="r1"))
    assert seen["r1"] is True


def test_rj_thieu_env_thi_nem_khong_ha_cap(retriever, monkeypatch):
    """P4-15 §5: lỗi **cấu hình** (thiếu `JEV_MODEL`/khoá) phải ném xuyên qua bước
    rerank; hạ cấp toàn lượt sẽ ra số của hybrid đội `config_hash` của RJ."""
    from traffic_law_chatbot.retrieval import rerank as R

    for name in ("JEV_MODEL", "JEV_API_KEY", "OPENROUTER_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    cfg = replace(
        RT.VARIANTS["b2"],
        steps=("bm25", "dense", "rrf", "rerank"),
        rerank=R.rj_key("batch"),
    )
    with pytest.raises(RuntimeError, match="JEV_MODEL|OPENROUTER_API_KEY"):
        retriever.search(RT.Query.from_text(QUERY_MANY), cfg)


def test_rj_ha_cap_ghi_so_lan_thu_lai_cua_phan_hong(retriever, monkeypatch):
    """P4-15: khi retry cạn, số lần **thử lại** của chính phần hỏng phải vào
    `steps.rerank.retries` (quy ước: không tính lần gọi đầu) — không có số này thì lượt
    429 dồn dập in "0 lần" và không phân biệt được rate limit với lỗi cứng."""
    from traffic_law_chatbot.answer import jev
    from traffic_law_chatbot.retrieval import rerank as R

    _set_jev_env(monkeypatch)
    monkeypatch.setattr(R, "RJ_RETRY_DELAYS", (0.0, 0.0))
    calls: list[str] = []

    async def always_429(state, questions, **_kwargs):
        calls.append(state)
        raise jev.JevError("het_quota", "HTTP 429")

    monkeypatch.setattr(jev, "ask_jev_noul", always_429)
    cfg = replace(
        RT.VARIANTS["b2"],
        steps=("bm25", "dense", "rrf", "rerank"),
        rerank=R.rj_key("per_chunk"),
    )
    evidence = retriever.search(RT.Query.from_text(QUERY_MANY), cfg)

    info = evidence.trace["steps"]["rerank"]
    assert info["candidates"] == 0 and info["degraded"] is True
    assert info["retries"] == len(R.RJ_RETRY_DELAYS) == 2
    # `per_chunk`: mỗi đoạn một request, mỗi request thử 1 + 2 lần; `gather` dừng ở lỗi
    # đầu tiên nên chỉ cần khẳng định "có thử lại", không đếm chính xác số request.
    assert len(calls) >= 1 + len(R.RJ_RETRY_DELAYS)
    assert "het_quota" in (evidence.degraded_reason or "")


def test_trace_rerank_khong_ro_meta_jev_sang_r1_r2(retriever, monkeypatch):
    """P4-15: trace bước rerank của R1/R2 giữ **đúng** dạng cũ `{candidates, model}`;
    chỉ RJ mới có `model_key`/`noul_sha`/`mode`/`cost_usd`/`retries`."""
    from traffic_law_chatbot.retrieval import rerank as R

    def fake_score(bundle, query, texts, *, batch_size=8):
        return [0.5] * len(texts)

    monkeypatch.setattr(R, "score_pairs", fake_score)
    base = replace(RT.VARIANTS["b2"], steps=("bm25", "dense", "rrf", "rerank"))
    for key in ("r1", "r2"):
        monkeypatch.setitem(RT._RERANK_BACKEND, (key, ""), object())
        info = retriever.search(
            RT.Query.from_text(QUERY_MANY), replace(base, rerank=key)
        ).trace["steps"]["rerank"]
        assert set(info) - {"ms"} == {"candidates", "model"}
        assert info["model"] == key

    _set_jev_env(monkeypatch)

    def fake_rj(question, texts, *, key, cfg=None):
        return R.JevScores(
            scores=[0.5] * len(texts),
            model="typesafe/jev-1.14-20261014",
            cost_usd=0.0001,
            retries=1,
        )

    monkeypatch.setattr(R, "score_chunks_jev", fake_rj)
    info = retriever.search(
        RT.Query.from_text(QUERY_MANY), replace(base, rerank=R.rj_key())
    ).trace["steps"]["rerank"]
    assert set(info) - {"ms"} == {
        "candidates",
        "model",
        "model_key",
        "mode",
        "noul_sha",
        "provider",
        "cost_usd",
        "jev_ms",
        "retries",
    }
    assert info["model"] == "typesafe/jev-1.14-20261014"
    assert info["model_key"] == R.rj_key()
