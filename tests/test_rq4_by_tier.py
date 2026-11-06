"""Hợp đồng của `scripts/rq4_by_tier.py` (K3-3): phép cắt tầng và **chiều** của Δ.

Fixture `tests/fixtures/p7-rq4-tier/` có 2 tầng × 2 câu, hai arm đảo nhau: A1 hơn A0
1,0 ở T1 và kém 1,0 ở T2 ⇒ nếu phép cắt tầng sai (trộn tầng, lấy mọi câu, đảo chiều
Δ) thì test đỏ. Bảng 255 câu thật đọc từ `artifacts/p6-rq4/` (ngoài repo).
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

FIXTURE = Path(__file__).parent / "fixtures" / "p7-rq4-tier"


@pytest.fixture(scope="module")
def module():
    spec = importlib.util.spec_from_file_location(
        "rq4_by_tier", "scripts/rq4_by_tier.py"
    )
    loaded = importlib.util.module_from_spec(spec)
    sys.modules["rq4_by_tier"] = loaded
    spec.loader.exec_module(loaded)
    return loaded


def test_cat_theo_tang_va_chieu_delta(module):
    arms = module.load_budget(FIXTURE, "n10")
    assert sorted(arms) == ["a0", "a1"]
    assert arms["a0"]["metric"] == "recall@10"
    rows = module.tier_rows(arms)
    assert [(row["tang"], row["so_cau"]) for row in rows] == [("T1", 2), ("T2", 2)]
    assert rows[0]["arms"]["a0"]["trung_binh"] == 0.0
    assert rows[0]["arms"]["a1"]["trung_binh"] == 1.0
    assert rows[1]["arms"]["a0"]["trung_binh"] == 1.0
    assert rows[1]["arms"]["a1"]["trung_binh"] == 0.0

    deltas = module.delta_rows(arms, rows, min_q=2, samples=200)
    by_tier = {entry["tang"]: entry for entry in deltas}
    assert by_tier["T1"]["diff"] == pytest.approx(1.0)
    assert by_tier["T2"]["diff"] == pytest.approx(-1.0)
    assert by_tier["T1"]["nhan"] == "ngoài nhiễu"

    # Dưới ngưỡng đủ lực: không in Δ, chỉ báo mô tả.
    weak = module.delta_rows(arms, rows, min_q=3, samples=200)
    assert all("diff" not in entry for entry in weak)
    assert {entry["nhan"] for entry in weak} == {"không đủ lực, chỉ báo mô tả"}
