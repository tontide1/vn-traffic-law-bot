"""Analyzer với LLM giả ở biên `llm.chat_completion` (ticket P4-04)."""

import asyncio
import hashlib
import json

import pytest

from llm_fake import llm_json

from traffic_law_chatbot.answer import llm
from traffic_law_chatbot.answer import analyzer

RAW = "vượt đèn đỏ xe máy phạt bao nhiêu"


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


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


def _run(monkeypatch, content, history=(), *, resp_model=None, usage=None, **kwargs):
    calls = []

    async def fake_acompletion(**call_kwargs):
        calls.append(call_kwargs)
        if isinstance(content, Exception):
            raise content
        return llm_json(
            content,
            model=resp_model,
            usage=usage,
        )

    monkeypatch.setattr(llm, "chat_completion", fake_acompletion)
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


def _prompts_tmp(tmp_path, monkeypatch, *models: str) -> dict[str, str]:
    """Prompt mặc định + prompt riêng cho từng `models` trong thư mục tạm (ADR-0022)."""
    chung = "prompt chung\n"
    (tmp_path / "analyzer_prompt.md").write_text(chung, encoding="utf-8")
    texts: dict[str, str] = {}
    for model in models:
        key = model.rsplit("/", 1)[-1]
        text = f"prompt riêng cho {key}\n"
        (tmp_path / f"analyzer_prompt.{key}.md").write_text(text, encoding="utf-8")
        texts[model] = text
    monkeypatch.setattr(analyzer.prompts, "_DIR", tmp_path)
    return texts


def test_chon_prompt_theo_model_va_fallback_ve_ban_chung(monkeypatch, tmp_path):
    gemini = "openrouter/gemini-3.5-flash-lite"
    rieng = _prompts_tmp(tmp_path, monkeypatch, gemini)
    monkeypatch.delenv("LLM_MODEL", raising=False)

    co_tep, calls = _run(monkeypatch, _ok(), model=gemini)
    assert calls[0]["messages"][0]["content"] == rieng[gemini]
    assert co_tep.prompt_sha256 == _sha(rieng[gemini])

    khong_tep, calls = _run(monkeypatch, _ok(), model="openrouter/qwen3.7-flash")
    assert calls[0]["messages"][0]["content"] == "prompt chung\n"
    assert khong_tep.prompt_sha256 == _sha("prompt chung\n")

    mac_dinh, calls = _run(monkeypatch, _ok())  # None = LLM_MODEL trong env (đang rỗng)
    assert calls[0]["messages"][0]["content"] == "prompt chung\n"
    assert mac_dinh.prompt_sha256 == _sha("prompt chung\n")

    # Hai model dùng hai prompt khác nhau ⇒ hai mã băm khác nhau (RQ3).
    assert co_tep.prompt_sha256 != khong_tep.prompt_sha256


def test_model_hieu_dung_tu_env_van_chon_prompt_rieng(monkeypatch, tmp_path):
    """`model=None` mà `LLM_MODEL` trỏ model có tệp riêng thì phải dùng tệp riêng."""
    gemini = "openrouter/gemini-3.5-flash-lite"
    rieng = _prompts_tmp(tmp_path, monkeypatch, gemini)
    monkeypatch.setenv("LLM_MODEL", gemini)

    result, calls = _run(monkeypatch, _ok())

    assert calls[0]["model"] == gemini
    assert calls[0]["messages"][0]["content"] == rieng[gemini]
    assert result.prompt_sha256 == _sha(rieng[gemini])


def test_model_tuong_minh_thang_llm_model(monkeypatch, tmp_path):
    gemini = "openrouter/gemini-3.5-flash-lite"
    qwen = "openrouter/qwen3.7-flash"
    rieng = _prompts_tmp(tmp_path, monkeypatch, gemini, qwen)
    monkeypatch.setenv("LLM_MODEL", qwen)

    result, calls = _run(monkeypatch, _ok(), model=gemini)

    assert calls[0]["model"] == gemini
    assert calls[0]["messages"][0]["content"] == rieng[gemini]
    assert result.prompt_sha256 == _sha(rieng[gemini])


def test_model_ghi_model_that_tra_loi_khong_phai_tham_so(monkeypatch):
    result, calls = _run(
        monkeypatch,
        _ok(),
        model="openrouter/gemini-3.5-flash-lite",
        resp_model="openrouter/google/gemini-3.5-flash-lite-20260101",
        usage={"prompt_tokens": 10, "completion_tokens": 3},
    )

    assert calls[0]["model"] == "openrouter/gemini-3.5-flash-lite"
    assert result.model == "openrouter/google/gemini-3.5-flash-lite-20260101"
    assert result.model != calls[0]["model"]
    assert result.usage == {
        "prompt_tokens": 10,
        "completion_tokens": 3,
        "finish_reason": "stop",
    }


def test_model_van_ghi_khi_sai_schema(monkeypatch):
    """RQ3: phải biết model nào trả JSON hỏng, không chỉ biết là có fallback."""
    that = "openrouter/google/gemini-3.5-flash-lite"
    result, _ = _run(monkeypatch, "không phải JSON", resp_model=that)

    assert result.fallback_reason
    assert result.model == that
    assert result.usage is None


def _khoi_pham_vi(text: str) -> str:
    """Đoạn định nghĩa phạm vi trong một tệp prompt (từ dòng tiêu đề tới `Chốt:`)."""
    lines = text.splitlines()
    start = next(
        i for i, line in enumerate(lines) if line.startswith("PHẠM VI TRẢ LỜI ĐƯỢC")
    )
    end = next(
        i for i, line in enumerate(lines[start:], start) if line.startswith("Chốt:")
    )
    return "\n".join(lines[start : end + 1])


def test_hai_prompt_analyzer_cung_mot_dinh_nghia_pham_vi():
    """Phạm vi = 50 văn bản của corpus phải giống nhau ở cả hai tệp prompt (ADR-0031).

    `prompts.prompt_for` chọn bản riêng theo model: lệch định nghĩa ở đây là sản phẩm
    đổi hành vi theo model mà không ai biết.
    """
    chung = (analyzer.prompts._DIR / "analyzer_prompt.md").read_text(encoding="utf-8")
    rieng = (
        analyzer.prompts._DIR / "analyzer_prompt.deepseek-v4.1-flash-1017.md"
    ).read_text(encoding="utf-8")

    khoi = _khoi_pham_vi(chung)
    assert khoi == _khoi_pham_vi(rieng)
    assert '"hoi_luat"' in khoi
    assert '"ngoai_pham_vi"' in chung.replace(khoi, "")


def test_ma_bam_hai_prompt_analyzer_khop_ban_da_dang_ky():
    """Ghim prompt vào đúng bản đã đăng ký trước lượt đo (ADR-0031, ticket P4-20).

    Đổi câu chữ phân loại = đổi mã băm = phải đăng ký lượt đo mới; test này làm
    việc đó không thể xảy ra âm thầm.
    """
    assert analyzer.PROMPT_SHA256 == (
        "51e428a10a018ee1f3783d60db1947eab4a50b5b1202afb3864922ea0204d20b"
    )
    assert analyzer.prompts.prompt_for("analyzer", "deepseek/deepseek-v4.1-flash-1017")[
        1
    ] == ("71e30da152319f153cf303ecbea89841a25064b59e4ca9a0ce3f3d4e9277325b")
