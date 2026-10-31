"""`llm.complete`: chuyển model dự phòng (ADR-0022), gọi thẳng OpenRouter (ADR-0028)."""

import asyncio
import json

import httpx
import pytest
from llm_fake import llm_json

from traffic_law_chatbot.answer import llm

PRIMARY = "openrouter/primary-test"
FALLBACK = "openrouter/fallback-test"


def _run(monkeypatch, primary_error):
    calls = []

    async def fake_acompletion(**kwargs):
        calls.append(kwargs)
        if kwargs["model"] == PRIMARY:
            raise primary_error
        return llm_json("ok", model=kwargs["model"])

    monkeypatch.setattr(llm, "chat_completion", fake_acompletion)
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


def test_chi_phi_lay_tu_usage_cost(monkeypatch):
    """Chỉ `usage.cost` OpenRouter trả mới có chi phí. Mất số này thì trần ngân sách
    ngày vô hiệu."""

    async def fake_acompletion(**kwargs):
        return llm_json(
            "ok",
            model="qwen/qwen3.7-flash",
            usage={"prompt_tokens": 20, "completion_tokens": 5},
            cost=2.66e-05,
        )

    monkeypatch.setattr(llm, "chat_completion", fake_acompletion)
    result = asyncio.run(llm.complete("generator", "{}", model="qwen/qwen3.7-flash"))

    assert result.cost == 2.66e-05


@pytest.mark.parametrize("role,cap", [("analyzer", 8192), ("generator", 8192)])
def test_tran_max_tokens_theo_vai_va_finish_reason_vao_usage(monkeypatch, role, cap):
    """Trần theo vai (ADR-0027 addendum 21/10): thiếu `max_tokens` thì OpenRouter giữ
    chỗ credit theo max của model. Gemini tính cả token thinking vào trần ⇒ câu bị cắt
    (`finish_reason="length"`) phải hiện trong usage để trace thấy."""
    calls = []

    async def fake_acompletion(**kwargs):
        calls.append(kwargs)
        return llm_json(
            "ok",
            model="m",
            usage={"prompt_tokens": 20, "completion_tokens": cap},
            finish_reason="length",
        )

    monkeypatch.setattr(llm, "chat_completion", fake_acompletion)
    result = asyncio.run(llm.complete(role, "{}", model="m"))

    assert calls[0]["max_tokens"] == cap
    assert result.usage["finish_reason"] == "length"


def test_goi_thang_openrouter_429_thi_chuyen_du_phong(monkeypatch):
    """Biên HTTP thật: endpoint mặc định của OpenRouter + Bearer từ
    `OPENROUTER_API_KEY`, slug model gửi nguyên vẹn; 429 ⇒ `LLMHTTPError` ⇒ chuyển
    model dự phòng."""
    monkeypatch.delenv("LLM_BASE_URL", raising=False)
    monkeypatch.setenv("OPENROUTER_API_KEY", "khoa-test")
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        seen.append((str(request.url), request.headers["authorization"], body["model"]))
        if body["model"] == "qwen/chinh":
            return httpx.Response(429, text="quota")
        return httpx.Response(200, json=llm_json("ok", model="qwen/du-phong"))

    real_client = httpx.AsyncClient
    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kw: real_client(transport=httpx.MockTransport(handler), **kw),
    )
    result = asyncio.run(
        llm.complete(
            "generator", "{}", model="qwen/chinh", fallbacks=["qwen/du-phong"]
        )
    )

    url = "https://openrouter.ai/api/v1/chat/completions"
    assert seen == [
        (url, "Bearer khoa-test", "qwen/chinh"),
        (url, "Bearer khoa-test", "qwen/du-phong"),
    ]
    assert result.text == "ok"
    assert result.model == "qwen/du-phong"


def test_ghim_provider_chi_khi_harness_yeu_cau(monkeypatch):
    """Lượt đo RQ ghim thứ tự provider và tắt fallback của OpenRouter; lượt sản phẩm
    không gửi trường `provider` để OpenRouter tự chọn (ADR-0028)."""
    calls = []

    async def fake_acompletion(**kwargs):
        calls.append(kwargs)
        return llm_json("ok", model=kwargs["model"])

    monkeypatch.setattr(llm, "chat_completion", fake_acompletion)
    asyncio.run(llm.complete("generator", "{}", model="m"))
    asyncio.run(llm.complete("generator", "{}", model="m", pin_providers=["alibaba"]))

    assert "provider" not in calls[0]
    assert calls[1]["provider"] == {"order": ["alibaba"], "allow_fallbacks": False}


def test_muc_thinking_lay_tu_env_theo_vai(monkeypatch):
    """Mức thinking chỉ gửi khi có env, và chỉ cho đúng vai (ADR-0028)."""
    calls = []

    async def fake_acompletion(**kwargs):
        calls.append(kwargs)
        return llm_json("ok", model=kwargs["model"])

    monkeypatch.setattr(llm, "chat_completion", fake_acompletion)
    monkeypatch.setenv("LLM_ANALYZER_EFFORT", "low")
    monkeypatch.delenv("LLM_GENERATOR_EFFORT", raising=False)
    asyncio.run(llm.complete("analyzer", "{}", model="m"))
    asyncio.run(llm.complete("generator", "{}", model="m"))

    assert calls[0]["reasoning"] == {"effort": "low"}
    assert "reasoning" not in calls[1]


def test_dem_phan_hoi_openrouter_chi_bat_o_profile_demo(monkeypatch):
    """Biên HTTP: `APP_PROFILE=demo` gửi header bộ đệm + TTL; profile benchmark hoặc
    biến trống thì không gửi — lượt HIT trả `usage` = 0 nên số đo chi phí sai."""
    monkeypatch.setenv("OPENROUTER_API_KEY", "khoa-test")
    monkeypatch.delenv("APP_PROFILE", raising=False)
    monkeypatch.delenv("LLM_RESPONSE_CACHE_TTL", raising=False)
    seen: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(dict(request.headers))
        return httpx.Response(200, json=llm_json("ok", model="m"))

    real_client = httpx.AsyncClient
    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kw: real_client(transport=httpx.MockTransport(handler), **kw),
    )

    asyncio.run(llm.complete("generator", "{}", model="m"))
    monkeypatch.setenv("APP_PROFILE", "benchmark")
    asyncio.run(llm.complete("generator", "{}", model="m"))
    monkeypatch.setenv("APP_PROFILE", "demo")
    asyncio.run(llm.complete("generator", "{}", model="m"))
    monkeypatch.setenv("LLM_RESPONSE_CACHE_TTL", "600")
    asyncio.run(llm.complete("generator", "{}", model="m"))

    assert "x-openrouter-cache" not in seen[0]
    assert "x-openrouter-cache" not in seen[1]
    assert seen[2]["x-openrouter-cache"] == "true"
    assert seen[2]["x-openrouter-cache-ttl"] == "3600"
    assert seen[3]["x-openrouter-cache-ttl"] == "600"
