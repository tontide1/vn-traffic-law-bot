"""`llm.complete`: chuyển model dự phòng (ADR-0022)."""

import asyncio
from types import SimpleNamespace

import litellm
import pytest

from traffic_law_chatbot.answer import llm

PRIMARY = "openrouter/primary-test"
FALLBACK = "openrouter/fallback-test"


def _run(monkeypatch, primary_error):
    calls = []

    async def fake_acompletion(**kwargs):
        calls.append(kwargs)
        if kwargs["model"] == PRIMARY:
            raise primary_error
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="ok"))],
            model=kwargs["model"],
        )

    monkeypatch.setattr(litellm, "acompletion", fake_acompletion)
    result = asyncio.run(
        llm.complete("generator", "{}", model=PRIMARY, fallbacks=[FALLBACK])
    )
    return result, calls


def _status_error(code):
    exc = RuntimeError(f"HTTP {code}")
    exc.status_code = code
    return exc


@pytest.mark.parametrize("code", [402, 401, 403, 429, 503])
def test_loi_nguon_chuyen_sang_du_phong(monkeypatch, code):
    """402 = OpenRouter hết credit: phải sang nguồn dự phòng, không gãy lượt."""
    result, calls = _run(monkeypatch, _status_error(code))

    assert [c["model"] for c in calls] == [PRIMARY, FALLBACK]
    assert result.model == FALLBACK


def test_loi_400_khong_chuyen(monkeypatch):
    with pytest.raises(RuntimeError):
        _run(monkeypatch, _status_error(400))


def test_api_base_chi_ap_cho_model_chinh(monkeypatch):
    """`LLM_API_BASE` là endpoint của model chính; model dự phòng đi provider của nó."""
    monkeypatch.setenv("LLM_API_BASE", "http://127.0.0.1:8000/v1")
    _, calls = _run(monkeypatch, _status_error(503))

    assert calls[0]["api_base"] == "http://127.0.0.1:8000/v1"
    assert "api_base" not in calls[1]
