"""Analyzer với LLM giả ở biên LiteLLM (ticket P4-04)."""

import asyncio
import json
from types import SimpleNamespace

import pytest

from traffic_law_chatbot.answer import analyzer

RAW = "vượt đèn đỏ xe máy phạt bao nhiêu"


def _ok(**overrides) -> str:
    data = {
        "y_dinh": "hoi_luat",
        "cau_viet_lai": "Mức phạt khi xe máy vượt đèn đỏ là bao nhiêu?",
        "cau_hoi_con": [],
        "loai_phuong_tien": ["xe máy"],
        "ten_thuong_goi": [],
    }
    data.update(overrides)
    return json.dumps(data, ensure_ascii=False)


def _run(monkeypatch, content, history=(), **kwargs):
    calls = []

    async def fake_acompletion(**call_kwargs):
        calls.append(call_kwargs)
        if isinstance(content, Exception):
            raise content
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=content))]
        )

    monkeypatch.setattr(analyzer.litellm, "acompletion", fake_acompletion)
    result = asyncio.run(analyzer.analyze(RAW, history, **kwargs))
    return result, calls


@pytest.mark.parametrize(
    "content",
    [
        "[" + _ok() + "]",  # Gemini json_object trả mảng
        json.dumps({"y_dinh": "hoi_luat"}),  # thiếu trường
        _ok(y_dinh="khac"),
        _ok(cau_hoi_con="không phải mảng"),
        "không phải JSON",
        RuntimeError("timeout"),
    ],
)
def test_bad_output_falls_back_to_raw_hoi_luat(monkeypatch, content):
    result, _ = _run(monkeypatch, content, history=[("hỏi trước", "đáp trước")])
    assert result.intent == "hoi_luat"
    assert result.query.parts == (RAW,)
    assert result.query.raw == RAW
    assert result.query.has_history
    assert result.fallback_reason


@pytest.mark.parametrize(
    ("content", "history", "always_rewrite", "parts"),
    [
        (_ok(), (), False, (RAW,)),
        (
            _ok(),
            [("ô tô vượt đèn đỏ phạt bao nhiêu", "...")],
            False,
            ("Mức phạt khi xe máy vượt đèn đỏ là bao nhiêu?",),
        ),
        (_ok(), (), True, ("Mức phạt khi xe máy vượt đèn đỏ là bao nhiêu?",)),
        (
            _ok(cau_hoi_con=["Phạt vượt đèn đỏ?", "Phạt không đội mũ bảo hiểm?"]),
            (),
            False,
            ("Phạt vượt đèn đỏ?", "Phạt không đội mũ bảo hiểm?"),
        ),
    ],
    ids=["don_luot_cau_tho", "co_lich_su_viet_lai", "co_luon_viet_lai", "cau_ghep"],
)
def test_query_parts(monkeypatch, content, history, always_rewrite, parts):
    result, _ = _run(monkeypatch, content, history, always_rewrite=always_rewrite)
    assert result.fallback_reason is None
    assert result.query.parts == parts
    assert result.query.raw == RAW
    assert result.query.has_history == bool(history)


def test_guest_history_trimmed_to_six_turns_and_char_cap(monkeypatch):
    monkeypatch.setenv("ANALYZER_HISTORY_MAX_CHARS", "5")
    history = [(f"q{i} hỏi dài", "đáp rất dài " * 50) for i in range(10)]
    _, calls = _run(monkeypatch, _ok(), history)
    payload = json.loads(calls[0]["messages"][-1]["content"])
    assert payload["lich_su"] == [
        {"hoi": f"q{i} hỏ", "dap": "đáp r"} for i in range(4, 10)
    ]
    assert payload["cau_hoi"] == RAW
