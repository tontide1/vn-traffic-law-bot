"""Hợp đồng đếm của `scripts/crossref_metrics.py` (ticket P7-02), fixture nhỏ.

Ba luật không ai thấy bằng mắt khi đọc bảng số: text đích **trong** chunk nguồn thì
tính, nằm ở chunk **khác** thì không, và cặp có text đích < 40 ký tự bị loại khỏi mẫu
số. Xem `tests/fixtures/p7-crossref/`.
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


def test_dem_phu_dich_chi_tinh_text_dich_nam_trong_chunk_nguon(module):
    job = module.build_job(FIXTURE)
    row = module.coverage(job)
    # 4 cặp: 1 tự tham chiếu (loại) + 1 cặp text đích < 40 ký tự (loại) ⇒ mẫu số 2.
    assert row["relations_tham_chieu_provision"] == 4
    assert row["bo_tu_tham_chieu"] == 1
    assert row["bo_text_ngan"] == 1
    assert row["cap_hop_le"] == 2
    by_name = {cell["cot"]: cell for cell in row["so_chinh"]}
    phu_200 = next(cell for name, cell in by_name.items() if "phủ@200" in name)
    phu_full = next(cell for name, cell in by_name.items() if "phủ@full" in name)
    # Điều 2 nằm trong chunk của Điều 1 ⇒ tính; Điều 3 nằm ở chunk khác ⇒ không tính.
    assert (phu_200["hit"], phu_200["n"]) == (1, 2)
    assert phu_full["hit"] == 1
    assert row["cap_do_duoc_duoi"] == 2
    # Luật "số chính" (có tổ tiên) đo được cả 2 cặp; luật "đối chiếu" cũng 2 vì nguồn
    # Điều 1 có chunk cùng id trong fixture.
    assert row["cap_do_duoc_ca_nhanh"] == 2
    doi_chieu = [cell for cell in row["doi_chieu"] if "phủ@200" in cell["cot"]]
    assert doi_chieu[0]["hit"] == 1
