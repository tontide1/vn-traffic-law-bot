"""Cấu hình chung cho bộ test.

`JEV_ENABLED` mặc định **bật** từ ADR-0030 (08/11/2026), nên test nào không cố ý thử
cổng phải chạy như đang tắt: máy dev có `OPENROUTER_API_KEY` trong môi trường sẽ gọi
API thật (tốn tiền, số không tái lập). Test muốn thử cổng thì tự
`monkeypatch.setenv("JEV_ENABLED", "true")` — đè được fixture này.
"""

import pytest


@pytest.fixture(autouse=True)
def _tat_jev(monkeypatch):
    monkeypatch.setenv("JEV_ENABLED", "false")
