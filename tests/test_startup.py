"""Khởi động an toàn: so mã Bản corpus giữa artifact, Qdrant và PG (ticket P3-10).

Hai nhóm, theo quy tắc chốt 08/10/2026:

1. **Không cần dịch vụ** — ba nguồn giả: trùng thì khởi động bình thường và mã vào
   vết của mọi Bằng chứng; lệch thì từ chối với thông báo nêu cả ba mã; nguồn không
   truy cập được (Qdrant/PG giả bị ngắt) chỉ cảnh báo + "kiểm chưa đủ", không từ chối;
   tệp chunk/artifact thiếu thì báo lỗi kèm cách dựng lại.
2. **Tích hợp** (`@pytest.mark.integration`, máy Arch) — Qdrant thật phải khớp
   `2026-10-08@bfc575b04422` và số điểm bằng số chunk.

PG thật **chưa kiểm** ở đây (container dev lệch `.env`, chủ dự án chưa quyết): mọi ca
PG dùng nguồn giả.
"""

from __future__ import annotations

import importlib.util
import json
import shutil
from pathlib import Path

import pytest

from traffic_law_chatbot.retrieval import retriever as RT
from traffic_law_chatbot.retrieval import startup
from traffic_law_chatbot.retrieval.embed_index import COLLECTION

FIXTURE = Path(__file__).parent / "fixtures" / "p3-artifacts"
FIXTURE_CODE = "2099-01-01@fixturep308"
REAL_CODE = "2026-10-08@bfc575b04422"
QDRANT_URL = "http://127.0.0.1:6333"

_HAS_EMBED_LIBS = all(
    importlib.util.find_spec(name) is not None
    for name in ("sentence_transformers", "qdrant_client")
)


def _qdrant_alive() -> bool:
    if not _HAS_EMBED_LIBS:
        return False
    try:
        from qdrant_client import QdrantClient

        QdrantClient(url=QDRANT_URL).get_collection(COLLECTION)
    except Exception:  # noqa: BLE001 - thiếu service là điều kiện skip, không phải lỗi
        return False
    return True


requires_qdrant = pytest.mark.skipif(
    not (_HAS_EMBED_LIBS and _qdrant_alive()),
    reason="cần Qdrant sống + thư viện nhúng (máy Arch)",
)


def _facts(codes: str | set[str], points: int | None = None) -> startup.SourceFacts:
    if isinstance(codes, str):
        codes = {codes}
    return startup.SourceFacts(codes=frozenset(codes), points=points)


def _down(service: str):
    def reader() -> startup.SourceFacts:
        raise startup.SourceUnavailable(f"{service} tắt (nguồn giả)")

    return reader


def _artifact(tmp_path: Path) -> Path:
    """Bản sao fixture chunk trong thư mục tạm để thêm/xoá tệp artifact."""
    shutil.copy(FIXTURE / "chunks.jsonl", tmp_path / "chunks.jsonl")
    return tmp_path


# --- ba nguồn giả, không cần dịch vụ ----------------------------------------


def test_ba_nguon_trung_thi_khoi_dong_binh_thuong():
    retriever = RT.Retriever.build(
        FIXTURE,
        sources={
            "qdrant": lambda: _facts(FIXTURE_CODE),
            "pg": lambda: _facts(FIXTURE_CODE),
        },
    )
    # Test này kiểm **vết khởi động**; truyền `b0` để không kéo dense/Qdrant vào.
    evidence = retriever.search(
        RT.Query.from_text("xe ô tô đường giao thông"), RT.VARIANTS["b0"]
    )
    check = evidence.trace["startup"]
    assert check["corpus"] == FIXTURE_CODE
    assert check["complete"] is True and check["mismatch"] == []
    assert check["sources"] == {
        "artifact": FIXTURE_CODE,
        "qdrant": FIXTURE_CODE,
        "pg": FIXTURE_CODE,
    }


def test_artifact_commit_mac_dinh_kiem_ca_ba_nguon(monkeypatch):
    """Không truyền `sources` với artifact đã commit (đường chạy thật) ⇒ mặc định kiểm
    cả Qdrant và PG; quên truyền cũng không lọt cổng khởi động."""
    monkeypatch.setattr(
        startup,
        "LIVE_SOURCES",
        {
            "qdrant": lambda: _facts(REAL_CODE),
            "pg": lambda: _facts(REAL_CODE),
        },
    )
    check = RT.Retriever.build().startup
    assert check["complete"] is True
    assert check["sources"]["qdrant"] == REAL_CODE
    assert check["sources"]["pg"] == REAL_CODE


def test_ma_ban_corpus_co_trong_vet_moi_bang_chung_khong_can_dich_vu():
    """Mặc định (không nguồn ngoài): vẫn ghi mã + "kiểm chưa đủ", không cần dịch vụ."""
    retriever = RT.Retriever.build(FIXTURE)
    check = retriever.search(
        RT.Query.from_text("xe ô tô đường giao thông"), RT.VARIANTS["b0"]
    ).trace["startup"]
    assert check["corpus"] == FIXTURE_CODE
    assert check["complete"] is False and check["skipped"] is False
    assert check["sources"]["artifact"] == FIXTURE_CODE
    assert any("kiểm chưa đủ" in note for note in check["warnings"])


def test_lech_ma_thi_tu_choi_voi_thong_bao_neu_ca_ba_ma():
    with pytest.raises(startup.CorpusMismatchError) as error:
        startup.verify(
            FIXTURE,
            sources={
                "qdrant": lambda: _facts("2026-10-08@aa"),
                "pg": lambda: _facts("2026-10-08@bb"),
            },
        )
    message = str(error.value)
    assert FIXTURE_CODE in message  # artifact
    assert "2026-10-08@aa" in message and "2026-10-08@bb" in message
    assert "nguồn lệch: qdrant, pg" in message


def test_qdrant_lan_hai_ma_bi_phat_hien_la_lech():
    with pytest.raises(startup.CorpusMismatchError, match="nguồn lệch: qdrant"):
        startup.verify(
            FIXTURE,
            sources={"qdrant": lambda: _facts({FIXTURE_CODE, "2026-10-08@khac"})},
        )


def test_so_diem_qdrant_khac_so_chunk_bi_phat_hien_la_lech():
    with pytest.raises(startup.CorpusMismatchError, match="số điểm Qdrant"):
        startup.verify(
            FIXTURE, sources={"qdrant": lambda: _facts(FIXTURE_CODE, points=999_999)}
        )


def test_mac_dinh_khong_bo_qua_kiem():
    with pytest.raises(startup.CorpusMismatchError):
        startup.verify(
            FIXTURE,
            env={},  # không có cờ dev ⇒ mặc định tắt
            sources={"qdrant": lambda: _facts("2026-10-08@khac")},
        )


def test_co_dev_bo_qua_thi_khong_tu_choi_va_in_canh_bao(monkeypatch, capsys):
    monkeypatch.setenv(startup.ALLOW_MISMATCH_ENV, "1")
    check = startup.verify(
        FIXTURE, sources={"qdrant": lambda: _facts("2026-10-08@khac")}
    )
    assert check["skipped"] is True and check["complete"] is False
    assert check["mismatch"] == []
    assert "CẢNH BÁO" in capsys.readouterr().err


@pytest.mark.parametrize("service", ["qdrant", "pg"])
def test_nguon_khong_truy_cap_duoc_chi_canh_bao_khong_tu_choi(service, capsys):
    # Nguồn kia vẫn khớp: chỉ nguồn hỏng bị đánh dấu, tổng thể "kiểm chưa đủ".
    other = "pg" if service == "qdrant" else "qdrant"
    check = startup.verify(
        FIXTURE, sources={service: _down(service), other: lambda: _facts(FIXTURE_CODE)}
    )
    assert check["sources"][service] is None
    assert check["sources"][other] == FIXTURE_CODE
    assert check["complete"] is False and check["mismatch"] == []
    assert any("kiểm chưa đủ" in note for note in check["warnings"])
    assert "CẢNH BÁO" in capsys.readouterr().err


def test_qdrant_gia_bi_ngat_thi_bang_chung_van_tra_va_danh_dau_chua_du(capsys):
    retriever = RT.Retriever.build(FIXTURE, sources={"qdrant": _down("qdrant")})
    evidence = retriever.search(
        RT.Query.from_text("xe ô tô đường giao thông"), RT.VARIANTS["b0"]
    )
    assert evidence.chunks
    assert evidence.trace["startup"]["sources"]["qdrant"] is None
    assert evidence.trace["startup"]["complete"] is False


@pytest.mark.parametrize("kind", ["thu muc rong", "thu muc khong ton tai"])
def test_thieu_tep_chunk_thi_bao_loi_kem_cach_dung_lai(kind, tmp_path):
    directory = tmp_path / "artifact" if kind == "thu muc rong" else tmp_path / "thieu"
    directory.mkdir(exist_ok=True)
    with pytest.raises((FileNotFoundError, ValueError)) as error:
        startup.verify(directory)
    message = str(error.value)
    assert "chunks.jsonl" in message
    assert "traffic_law_chatbot.retrieval.chunk_file" in message


def test_artifact_tu_lan_hai_ma_thi_tu_choi(tmp_path):
    directory = _artifact(tmp_path)
    (directory / "provisions.jsonl").write_text(
        json.dumps({"corpus": "2026-10-08@khac", "id": "D:Điều1"}) + "\n",
        encoding="utf-8",
    )
    with pytest.raises(startup.CorpusMismatchError, match="provisions.jsonl"):
        startup.verify(directory)


# --- Qdrant URL từ env (compose P5) ----------------------------------------


def test_qdrant_url_doc_env_va_mac_dinh(monkeypatch):
    """`.env.example` từng có `QDRANT_URL` mà không ai đọc; biến này là đường duy nhất
    để compose trỏ Qdrant."""
    monkeypatch.delenv("QDRANT_URL", raising=False)
    assert startup.qdrant_url() == "http://127.0.0.1:6333"
    monkeypatch.setenv("QDRANT_URL", "http://qdrant:6333")
    assert startup.qdrant_url() == "http://qdrant:6333"
    assert startup.qdrant_url({"QDRANT_URL": ""}) == "http://127.0.0.1:6333"


# --- tích hợp: Qdrant thật (máy Arch) ---------------------------------------


@pytest.mark.integration
@requires_qdrant
def test_qdrant_that_khop_ma_ban_corpus_va_so_diem():
    check = startup.verify(sources={"qdrant": startup.qdrant_facts})
    assert check["corpus"] == REAL_CODE
    assert check["sources"]["qdrant"] == REAL_CODE
    assert check["counts"] == {"chunks": 3190, "qdrant": 3190}
    assert check["complete"] is True and check["mismatch"] == []
