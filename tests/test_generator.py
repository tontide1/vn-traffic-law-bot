"""Generator với LLM giả: chọn prompt theo model + ghim provider (ADR-0022)."""

import asyncio
import hashlib
from types import SimpleNamespace

from traffic_law_chatbot.answer import generator

CHUNK = SimpleNamespace(
    provision_id="168/2024/NĐ-CP:Điều6.Khoản5.Điểma",
    text="Phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng.",
)
DAP = "Phạt 4.000.000 đồng đến 6.000.000 đồng [1]."


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _run(
    monkeypatch,
    *,
    model=None,
    extra_body=None,
    resp_model=None,
    text=DAP,
) -> tuple:
    calls = []

    async def fake_acompletion(**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=text))],
            model=resp_model,
            usage=None,
        )

    monkeypatch.setattr(generator.llm.litellm, "acompletion", fake_acompletion)
    result = asyncio.run(
        generator.generate(
            "vượt đèn đỏ xe máy phạt bao nhiêu",
            [CHUNK],
            model=model,
            extra_body=extra_body,
        )
    )
    return result, calls


def test_khong_co_model_thi_giu_prompt_mac_dinh(monkeypatch):
    """`model=None` = hành vi cũ: `LLM_MODEL` trong env + prompt mặc định."""
    monkeypatch.delenv("LLM_MODEL", raising=False)
    result, calls = _run(monkeypatch)

    assert calls[0]["model"] == ""
    assert calls[0]["messages"][0]["content"] == generator.PROMPT
    assert result.prompt_sha256 == generator.PROMPT_SHA256
    assert result.model is None  # LLM giả không trả `model`


def test_model_hieu_dung_tu_env_van_chon_prompt_rieng(monkeypatch, tmp_path):
    """`model=None` mà `LLM_MODEL` trỏ model có tệp riêng thì phải dùng tệp riêng."""
    gemini = "openrouter/gemini-3.5-flash-lite"
    rieng = "prompt generator cho gemini\n"
    (tmp_path / "generator_prompt.md").write_text("chung\n", encoding="utf-8")
    (tmp_path / "generator_prompt.gemini-3.5-flash-lite.md").write_text(
        rieng, encoding="utf-8"
    )
    monkeypatch.setattr(generator.llm.prompts, "_DIR", tmp_path)
    monkeypatch.setenv("LLM_MODEL", gemini)

    result, calls = _run(monkeypatch)

    assert calls[0]["model"] == gemini
    assert calls[0]["messages"][0]["content"] == rieng
    assert result.prompt_sha256 == _sha(rieng)


def test_chon_prompt_theo_model_va_fallback_ve_ban_chung(monkeypatch, tmp_path):
    chung = "prompt generator chung\n"
    rieng = "prompt generator cho gemini-3.5-flash-lite\n"
    (tmp_path / "generator_prompt.md").write_text(chung, encoding="utf-8")
    (tmp_path / "generator_prompt.gemini-3.5-flash-lite.md").write_text(
        rieng, encoding="utf-8"
    )
    monkeypatch.setattr(generator.llm.prompts, "_DIR", tmp_path)

    co_tep, calls = _run(monkeypatch, model="openrouter/gemini-3.5-flash-lite")
    assert calls[0]["messages"][0]["content"] == rieng
    assert co_tep.prompt_sha256 == _sha(rieng)

    khong_tep, calls = _run(monkeypatch, model="openrouter/deepseek/v4.1-flash")
    assert calls[0]["messages"][0]["content"] == chung
    assert khong_tep.prompt_sha256 == _sha(chung)
    assert co_tep.prompt_sha256 != khong_tep.prompt_sha256


def test_model_ghi_model_that_tra_loi_khong_phai_tham_so(monkeypatch):
    result, calls = _run(
        monkeypatch,
        model="openrouter/qwen3.7-flash",
        resp_model="openrouter/alibaba/qwen3.7-flash-20260101",
    )

    assert calls[0]["model"] == "openrouter/qwen3.7-flash"
    assert result.model == "openrouter/alibaba/qwen3.7-flash-20260101"


def test_extra_body_ghim_nha_cung_cap_tu_env(monkeypatch):
    model = "openrouter/gemini-3.5-flash-lite"
    monkeypatch.setenv("LLM_PROVIDER_ORDER", "google-vertex, google")
    monkeypatch.setenv("LLM_ALLOW_FALLBACKS", "false")
    _, calls = _run(monkeypatch, model=model)

    assert calls[0]["extra_body"] == {
        "provider": {"order": ["google-vertex", "google"], "allow_fallbacks": False}
    }

    monkeypatch.delenv("LLM_PROVIDER_ORDER", raising=False)
    _, calls = _run(monkeypatch, model=model)
    assert "extra_body" not in calls[0]  # không ghim gì khi env rỗng


def test_chi_ghim_provider_cho_model_qua_openrouter(monkeypatch):
    """Gửi trường `provider` cho Google gọi thẳng dễ bị 400 (ADR-0022)."""
    monkeypatch.setenv("LLM_PROVIDER_ORDER", "google")

    _, calls = _run(monkeypatch, model="gemini/gemini-3.5-flash-lite")
    assert "extra_body" not in calls[0]

    _, calls = _run(monkeypatch, model="openrouter/gemini-3.5-flash-lite")
    assert calls[0]["extra_body"] == {
        "provider": {"order": ["google"], "allow_fallbacks": False}
    }
