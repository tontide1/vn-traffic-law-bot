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


def test_chi_phi_lay_tu_usage_cost_khi_litellm_khong_co_bang_gia(monkeypatch):
    """Qua CLIProxyAPI model là `openai/<alias>`: litellm không định giá được, chỉ
    `usage.cost` OpenRouter trả mới có. Mất số này thì trần ngân sách ngày vô hiệu."""

    async def fake_acompletion(**kwargs):
        return litellm.ModelResponse(
            model="qwen/qwen3.7-flash",
            choices=[{"message": {"role": "assistant", "content": "ok"}}],
            usage={"prompt_tokens": 20, "completion_tokens": 5, "cost": 2.66e-05},
        )

    monkeypatch.setattr(litellm, "acompletion", fake_acompletion)
    result = asyncio.run(llm.complete("generator", "{}", model="openai/qwen3.7-flash"))

    assert result.cost == 2.66e-05


@pytest.mark.parametrize("role,cap", [("analyzer", 2048), ("generator", 4096)])
def test_tran_max_tokens_theo_vai_va_finish_reason_vao_usage(monkeypatch, role, cap):
    """Trần theo vai (ADR-0027 addendum 21/10): thiếu `max_tokens` thì OpenRouter giữ
    chỗ credit theo max của model. Gemini tính cả token thinking vào trần ⇒ câu bị cắt
    (`finish_reason="length"`) phải hiện trong usage để trace thấy."""
    calls = []

    async def fake_acompletion(**kwargs):
        calls.append(kwargs)
        return litellm.ModelResponse(
            model="m",
            choices=[
                {
                    "message": {"role": "assistant", "content": "ok"},
                    "finish_reason": "length",
                }
            ],
            usage={"prompt_tokens": 20, "completion_tokens": cap},
        )

    monkeypatch.setattr(litellm, "acompletion", fake_acompletion)
    result = asyncio.run(llm.complete(role, "{}", model="openai/m"))

    assert calls[0]["max_tokens"] == cap
    assert result.usage["finish_reason"] == "length"
