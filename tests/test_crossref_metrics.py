"""Hợp đồng đếm của `scripts/crossref_metrics.py` (ticket P7-02), fixture nhỏ.

Ba luật không ai thấy bằng mắt khi đọc bảng số: text đích **trong** chunk nguồn thì
tính, nằm ở chunk **khác** thì không, và cặp có text đích < 40 ký tự bị loại khỏi mẫu
số. Luật thứ tư là luật **quyết định** (0,64 % vs 8,9 %): nguồn là nút con không có
chunk cùng id ⇒ phải tính chunk của **tổ tiên**. Xem `tests/fixtures/p7-crossref/`.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

FIXTURE = Path(__file__).parent / "fixtures" / "p7-crossref"


@pytest.fixture(scope="module")
def module():
    spec = importlib.util.spec_from_file_location(
        "crossref_metrics", "scripts/crossref_metrics.py"
    )
    loaded = importlib.util.module_from_spec(spec)
    sys.modules["crossref_metrics"] = loaded
    spec.loader.exec_module(loaded)
    return loaded


def _phu(module, cells) -> dict:
    cell = next(item for item in cells if "phủ@200" in item["cot"])
    return cell


def test_dem_phu_dich_chi_tinh_text_dich_nam_trong_chunk_nguon(module):
    job = module.build_job(FIXTURE)
    row = module.coverage(job)
    # 5 cặp: 1 tự tham chiếu (loại) + 1 cặp text đích < 40 ký tự (loại) ⇒ mẫu số 3.
    assert row["relations_tham_chieu_provision"] == 5
    assert row["bo_tu_tham_chieu"] == 1
    assert row["bo_text_ngan"] == 1
    assert row["cap_hop_le"] == 3
    phu = _phu(module, row["so_chinh"])
    # Điều 2 nằm trong chunk của Điều 1 ⇒ tính; Điều 3 ở chunk khác ⇒ không tính;
    # Điều 6 nằm trong chunk tổ tiên của nguồn item ⇒ tính (luật "số chính").
    assert (phu["hit"], phu["n"]) == (2, 3)
    assert row["cap_do_duoc_ca_nhanh"] == 3


def test_luat_so_chinh_co_toi_tien_con_doi_chieu_thi_khong(module):
    """Cặp nguồn-`item` (không chunk cùng id, chunk ở article cha) phải được **số
    chính** đếm và bị **đối chiếu** (chỉ nguồn + hậu duệ) bỏ. Đổi `ca_nhanh` thành
    `duoi` thì test này đỏ — đây là luật quyết định 0,64 % vs 8,9 %."""
    row = module.coverage(module.build_job(FIXTURE))
    assert _phu(module, row["so_chinh"])["hit"] == 2
    assert _phu(module, row["doi_chieu"])["hit"] == 1
    # Nhánh nguồn của cặp item không có chunk nào ⇒ luật hậu duệ không đo được cặp đó.
    assert row["cap_do_duoc_duoi"] == 2
    assert row["cap_do_duoc_ca_nhanh"] == 3
