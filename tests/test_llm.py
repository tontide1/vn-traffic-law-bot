"""`llm.complete`: chuyển model dự phòng (ADR-0022), gọi proxy bằng httpx."""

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
        return llm_json(
            "ok",
            model="m",
            usage={"prompt_tokens": 20, "completion_tokens": cap},
            finish_reason="length",
        )

    monkeypatch.setattr(llm, "chat_completion", fake_acompletion)
    result = asyncio.run(llm.complete(role, "{}", model="openai/m"))

    assert calls[0]["max_tokens"] == cap
    assert result.usage["finish_reason"] == "length"


def test_goi_proxy_qua_http_429_thi_chuyen_du_phong(monkeypatch):
    """Biên HTTP thật: đúng URL + Bearer, bỏ tiền tố `openai/` (dạng `LLM_MODEL` cũ),
    429 của proxy ⇒ `LLMHTTPError` ⇒ chuyển model dự phòng."""
    monkeypatch.setenv("OPENAI_BASE_URL", "http://proxy.test/v1/")
    monkeypatch.setenv("OPENAI_API_KEY", "khoa-test")
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        seen.append((str(request.url), request.headers["authorization"], body["model"]))
        if body["model"] == "chinh":
            return httpx.Response(429, text="quota")
        return httpx.Response(200, json=llm_json("ok", model="upstream/du-phong"))

    real_client = httpx.AsyncClient
    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kw: real_client(transport=httpx.MockTransport(handler), **kw),
    )
    result = asyncio.run(
        llm.complete(
            "generator", "{}", model="openai/chinh", fallbacks=["openai/du-phong"]
        )
    )

    url = "http://proxy.test/v1/chat/completions"
    assert seen == [
        (url, "Bearer khoa-test", "chinh"),
        (url, "Bearer khoa-test", "du-phong"),
    ]
    assert result.text == "ok"
    assert result.model == "upstream/du-phong"
