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
    """Khoá OpenRouter giả + profile không xếp lại cho mọi test."""
    monkeypatch.setenv("OPENROUTER_API_KEY", "khoa-gia-test")
    monkeypatch.setenv("RETRIEVAL_PROFILE", "none_rerank")


# Nguồn (`docs/corpus/sources/`) và bản dựng (`docs/corpus/artifacts/`) được giữ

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
    "test_documents.py",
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

# Test `slow` đối chiếu văn bản nguồn thật trong docs/corpus/sources/ (cũng
# local-only); thiếu nguồn thì bỏ qua các test slow, test nhanh giữ nguyên.
_SOURCES_DEPENDENT_FILES = {
    "test_chunk_index.py",
    "test_chunk_invariants.py",
    "test_corpus_build.py",
    "test_corpus_build_pdf.py",
    "test_crosscheck.py",
    "test_make_devset.py",
    "test_pdf_only_units.py",
    "test_seam_gate.py",
    "test_vbpl_html_parser.py",
    "test_vbpl_pdf_parser.py",
}
_SOURCES_PROBE = (
    _Path(__file__).resolve().parent.parent
    / "docs" / "corpus" / "sources" / "151-2024-ND-CP.vbpl.html"
)


def pytest_collection_modifyitems(items):
    always_reason = (
        "sinh metrics.md từ registry khi docs/corpus/sources còn tracked; "
        "sources đã chuyển local-only ở bản public nên không tái sinh được"
    )
    for item in items:
        if _Path(item.path).name == "test_export_metrics.py":
            item.add_marker(pytest.mark.skip(reason=always_reason))
    if not _SOURCES_PROBE.exists():
        sreason = (
            "cần docs/corpus/sources (không nằm trong repo public; "
            "xem README mục Dữ liệu corpus)"
        )
        for item in items:
            if "slow" in item.keywords and (
                _Path(item.path).name in _SOURCES_DEPENDENT_FILES
            ):
                item.add_marker(pytest.mark.skip(reason=sreason))
    if _CORPUS_PROVISIONS.exists():
        return
    reason = (
        "cần docs/corpus/artifacts (không nằm trong repo public; "
        "xem README mục Dữ liệu corpus)"
    )
    for item in items:
        if _Path(item.path).name in _CORPUS_DEPENDENT_FILES:
            item.add_marker(pytest.mark.skip(reason=reason))
        elif item.name == "test_migration_keeps_corpus_and_rerun_is_noop":
            # Cần bảng corpus đã nạp trong PG (máy dev); clone sạch chưa có.
            item.add_marker(pytest.mark.skip(reason=reason))
