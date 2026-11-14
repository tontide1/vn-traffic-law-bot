"""Cấu hình chung cho bộ test.

`JEV_ENABLED` mặc định **bật** từ ADR-0030 (08/11/2026), nên test nào không cố ý thử
cổng phải chạy như đang tắt: máy dev có `OPENROUTER_API_KEY` trong môi trường sẽ gọi
API thật (tốn tiền, số không tái lập). Test muốn thử cổng thì tự
`monkeypatch.setenv("JEV_ENABLED", "true")` — đè được fixture này.
"""

import pytest

from traffic_law_chatbot.api import auth


@pytest.fixture(autouse=True)
def _tat_jev(monkeypatch):
    monkeypatch.setenv("JEV_ENABLED", "false")


@pytest.fixture(autouse=True)
def _xoa_gioi_han_dang_ky_dang_nhap():
    """Bộ đếm giới hạn của `api/auth.py` nằm ở mức module: mỗi test bắt đầu từ 0,
    nếu không test sau ăn 429 của các lượt đăng ký/đăng nhập của test trước (cùng IP).
    """
    auth.reset_rate_limits()
    yield
    auth.reset_rate_limits()


@pytest.fixture(autouse=True)
def _khoa_gia_va_profile_khong_rerank(monkeypatch):
    """Khoá OpenRouter giả + profile không xếp lại cho mọi test.

    Từ vé p8/03, `/api/chat` chặn trước khi gọi LLM khi **không** có khoá ở đâu (báo lỗi
    cấu hình rõ thay vì để lượt chết ở tầng LLM); test giả lập `llm.chat_completion`
    vẫn phải đi qua cửa đó nên cần một khoá giả. Nhánh "không có khoá" được test riêng
    trong `tests/test_settings.py`.

    `RETRIEVAL_PROFILE=none_rerank` để biến thể mặc định vẫn là `b2s1s3a` như khi chưa
    có khoá: có khoá thì profile `jev` bật bước xếp lại RJ, cần `JEV_MODEL` và gọi
    System One thật. Test nào cần profile khác thì tự đặt biến.
    """
    monkeypatch.setenv("OPENROUTER_API_KEY", "khoa-gia-test")
    monkeypatch.setenv("RETRIEVAL_PROFILE", "none_rerank")
