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
from traffic_law_chatbot.retrieval import retriever as RT

FIXTURE = Path(__file__).parent / "fixtures" / "p3-artifacts"
REPO_ROOT = Path(__file__).resolve().parent.parent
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
            replace(RT.VARIANTS["b0"], steps=("dense",)),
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
