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
