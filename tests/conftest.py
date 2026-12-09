"""Cấu hình chung cho bộ test.

`JEV_ENABLED` mặc định **bật** từ ADR-0030 (08/11/2026), nên test nào không cố ý thử
cổng phải chạy như đang tắt: máy dev có `OPENROUTER_API_KEY` trong môi trường sẽ gọi
API thật (tốn tiền, số không tái lập). Test muốn thử cổng thì tự
`monkeypatch.setenv("JEV_ENABLED", "true")` — đè được fixture này.
"""

import pytest
from pathlib import Path as _Path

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


# --- Corpus thật không nằm trong repo public ---------------------------------
# Nguồn (`docs/corpus/sources/`) và bản dựng (`docs/corpus/artifacts/`) được giữ
# local để clone nhẹ (xem README mục "Dữ liệu corpus"). Các file test dưới đây đối
# chiếu dữ liệu thật nên không có ý nghĩa khi thiếu corpus: skip thay vì đỏ.
# Máy local có corpus thì bộ test chạy đầy đủ như cũ.

_CORPUS_PROVISIONS = (
    _Path(__file__).resolve().parent.parent
    / "docs" / "corpus" / "artifacts" / "provisions.jsonl"
)
_CORPUS_DEPENDENT_FILES = {
    "test_a1_artifact.py",
    "test_address_lookup.py",
    "test_admin.py",
    "test_admin_session.py",
    "test_amendments.py",
    "test_answer_display.py",
    "test_answer_turn.py",
    "test_api_sse.py",
    "test_auth.py",
    "test_chunk_diagnostics.py",
    "test_chunk_file.py",
    "test_chunk_search.py",
    "test_chunker.py",
    "test_cross_references.py",
    "test_db_corpus.py",
    "test_documents_lookup.py",
    "test_embed_index.py",
    "test_eval_answer.py",
    "test_eval_retrieval.py",
    "test_export_metrics.py",
    "test_generator.py",
    "test_injection_redteam.py",
    "test_legal_address.py",
    "test_registry.py",
    "test_settings.py",
    "test_startup.py",
    "test_vision_extract.py",
    "test_window_artifacts.py",
}


def pytest_collection_modifyitems(items):
    always_reason = (
        "sinh metrics.md từ registry khi docs/corpus/sources còn tracked; "
        "sources đã chuyển local-only ở bản public nên không tái sinh được"
    )
    for item in items:
        if _Path(item.path).name == "test_export_metrics.py":
            item.add_marker(pytest.mark.skip(reason=always_reason))
    if _CORPUS_PROVISIONS.exists():
        return
    reason = (
        "cần docs/corpus/artifacts (không nằm trong repo public; "
        "xem README mục Dữ liệu corpus)"
    )
    for item in items:
        if _Path(item.path).name in _CORPUS_DEPENDENT_FILES:
            item.add_marker(pytest.mark.skip(reason=reason))
