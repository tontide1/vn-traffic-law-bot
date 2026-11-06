"""Rerank R1/R2 (RQ2): hàm thuần + cấu hình, đường thiếu model/activity."""

import pytest

from traffic_law_chatbot.retrieval import rerank as R


def test_reranked_order_sorts_by_score_descending_stable():
    assert R.reranked_order(["a", "b", "c"], [0.1, 0.9, 0.5]) == ["b", "c", "a"]
    assert R.reranked_order(["a", "b", "c"], [0.5, 0.5, 0.5]) == ["a", "b", "c"]
    assert R.reranked_order([], []) == []


def test_r1_model_source_pinned():
    assert R.R1_MODEL == "AITeamVN/Vietnamese_Reranker"
    assert R.R1_REVISION == "f536976248403314225d7fdfdbc87f0e9516a54e"
    assert R.RERANK_MAX_LENGTH == 2304


def test_load_reranker_missing_weights_raises_model_unavailable(tmp_path):
    with pytest.raises(R.ModelUnavailable):
        R.load_reranker(str(tmp_path / "khong-co-trong-so"))


def test_rerank_base_maps_variants():
    import importlib.util
    from pathlib import Path

    path = Path("scripts") / "eval_retrieval.py"
    spec = importlib.util.spec_from_file_location("eval_retrieval", path)
    harness = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(harness)

    assert harness.rerank_base("b2r1") == ("b2", "r1")
    assert harness.rerank_base("b2r2") == ("b2", "r2")
    assert harness.rerank_base("r1") == ("b2s1", "r1")
    assert harness.rerank_base("r2") == ("b2s1", "r2")
    with pytest.raises(SystemExit):
        harness.rerank_base("r3")


def test_khoa_rj_dong_bang_va_hash_cu_khong_doi():
    """Bất biến P4-15: thêm RJ **không** được đổi `config_hash` của biến thể đã đăng ký.

    Số mốc: `da7cd78817744376` (b2, ticket 06), `0f505b39d692ef31` (mặc định sản phẩm,
    ADR-0020) và 5 số của lưới pool (ticket 06) + đường cong (ticket 10):
    `8ce2df7b5d3ed317`, `7416d353915ee480`, `6a163fbe7d364237`, `1b098a766f02e1de`,
    `bebf982732bc83b7`. Đổi một số là vỡ audit trail của bảng đã công bố.
    """
    from dataclasses import replace

    from traffic_law_chatbot.retrieval import retriever as RT

    # Khoá RJ mang **cách gửi** + **băm câu hỏi Noul** ⇒ hai mode hai hash; sửa chữ
    # Noul mà không đổi NOUL_VERSION là hash đổi.
    assert R.rj_key("batch") != R.rj_key("per_chunk")
    assert R.parse_rj_key(R.rj_key("batch")) == ("batch", R.noul_sha())
    assert RT.VARIANTS["b2rj"].rerank == R.rj_key(R.RJ_DEFAULT_MODE)
    assert RT.VARIANTS["rj"].rerank == R.rj_key(R.RJ_DEFAULT_MODE)
    assert RT.VARIANTS["b2rj"].steps == ("bm25", "dense", "rrf", "rerank")
    assert RT.VARIANTS["rj"].steps == ("bm25", "dense", "rrf", "rerank", "s1")
    assert RT.VARIANTS["b2rj"].rerank_pool == 20
    assert RT.VARIANTS["b2rj"].budget == RT.BUDGET

    weights = "artifacts/reranker/checkpoint-4500"
    # Ghim cả hash của hai biến thể RJ: sửa câu chữ Noul/khung state mà quên đăng ký lại
    # là test đỏ (audit trail cho P6-07/K2-3).
    assert RT.VARIANTS["b2rj"].config_hash == "1aaa0d4d60463a63"
    assert RT.VARIANTS["rj"].config_hash == "447db17b6ca633a3"
    assert RT.VARIANTS["b2"].config_hash == "da7cd78817744376"
    assert RT.VARIANTS["b2s1s3a"].config_hash == "0f505b39d692ef31"
    for cfg, rc, expected in (
        ("b2r1", 20, "8ce2df7b5d3ed317"),
        ("b2r2", 20, "7416d353915ee480"),
        ("b2r1", 10, "6a163fbe7d364237"),
        ("b2r1", 50, "1b098a766f02e1de"),
        ("b2r2", 50, "bebf982732bc83b7"),
    ):
        got = replace(
            RT.VARIANTS[cfg], budget=10, rerank_pool=rc, r2_weights=weights
        ).config_hash
        assert got == expected, f"{cfg} rc={rc}"


def test_score_chunks_jev_dung_state_theo_mode_va_giu_thu_tu_dau_vao(monkeypatch):
    """Hợp đồng: `per_chunk` = một request mỗi đoạn, `batch` = một request cả pool; điểm
    trả về **theo thứ tự đầu vào** (bước rerank mới là chỗ sắp)."""
    from traffic_law_chatbot.answer import jev

    monkeypatch.setenv("OPENROUTER_API_KEY", "k")
    monkeypatch.setenv("JEV_MODEL", "typesafe/jev-1.14-20261014")
    calls: list[tuple[str, list[str]]] = []

    async def fake(state: str, questions: dict, **_kwargs) -> jev.NoulResult:
        calls.append((state, list(questions)))
        probs = {q: 0.1 * int(q.rsplit("_", 1)[1]) for q in questions}
        return jev.NoulResult(
            probs=probs, ms=5.0, cost_usd=0.001, model="typesafe/jev-1.14-20261014"
        )

    monkeypatch.setattr(jev, "ask_jev_noul", fake)

    batch = R.score_chunks_jev(
        "câu hỏi về nồng độ cồn", ["đoạn A", "đoạn B"], key=R.rj_key("batch")
    )
    assert len(calls) == 1
    assert "câu hỏi về nồng độ cồn" in calls[0][0]
    assert "1. đoạn A" in calls[0][0] and "2. đoạn B" in calls[0][0]
    assert batch.scores == [0.1, 0.2]
    assert batch.mode == "batch" and batch.model == "typesafe/jev-1.14-20261014"

    calls.clear()
    per = R.score_chunks_jev(
        "câu hỏi về nồng độ cồn", ["đoạn A", "đoạn B"], key=R.rj_key("per_chunk")
    )
    assert len(calls) == 2
    assert [q for _state, qs in calls for q in qs] == ["doan_1", "doan_2"]
    assert per.scores == [0.1, 0.2]


def test_score_chunks_jev_thu_lai_429_roi_moi_ha_cap(monkeypatch):
    """Chống 429: `het_quota` được thử lại theo `RJ_RETRY_DELAYS` (đếm vào `retries`),
    lỗi khác thì ném ngay lần đầu."""
    from traffic_law_chatbot.answer import jev

    monkeypatch.setenv("OPENROUTER_API_KEY", "k")
    monkeypatch.setenv("JEV_MODEL", "typesafe/jev-1.14-20261014")
    monkeypatch.setattr(R, "RJ_RETRY_DELAYS", (0.0, 0.0))
    calls: list[str] = []

    async def flaky(state: str, questions: dict, **_kwargs) -> jev.NoulResult:
        calls.append(state)
        raise jev.JevError("het_quota", "HTTP 429")

    monkeypatch.setattr(jev, "ask_jev_noul", flaky)
    with pytest.raises(jev.JevError) as excinfo:
        R.score_chunks_jev("câu hỏi", ["đoạn A"], key=R.rj_key("per_chunk"))
    assert len(calls) == 1 + len(R.RJ_RETRY_DELAYS)
    assert excinfo.value.retries == len(R.RJ_RETRY_DELAYS) == 2

    calls.clear()

    async def ok(state: str, questions: dict, **_kwargs) -> jev.NoulResult:
        calls.append(state)
        if len(calls) == 1:
            raise jev.JevError("het_quota", "HTTP 429")
        return jev.NoulResult(probs={"doan_1": 0.7}, ms=10.0, cost_usd=0.001)

    monkeypatch.setattr(jev, "ask_jev_noul", ok)
    got = R.score_chunks_jev("câu hỏi", ["đoạn A"], key=R.rj_key("per_chunk"))
    assert got.scores == [0.7]
    assert got.retries == 1
    assert len(calls) == 2
