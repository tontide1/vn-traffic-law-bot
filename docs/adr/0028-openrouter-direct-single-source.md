---
status: accepted
date: 2026-10-29
supersedes: [0007, 0027]
---

# Một nguồn LLM duy nhất: app gọi thẳng OpenRouter; ghim provider chỉ cho lượt đo

Thay ADR-0027. Chủ dự án chốt 29/10/2026: bỏ CLIProxyAPI, giữ **một** nguồn là OpenRouter cho mọi model, cả harness đo
RQ1–RQ3 lẫn API sản phẩm.

## Quyết định

- **Endpoint**: `https://openrouter.ai/api/v1` là mặc định trong `answer/llm.py` (`DEFAULT_BASE_URL`); `LLM_BASE_URL` chỉ để
  trỏ sang server giả khi test. App gọi bằng `httpx`, không SDK trung gian.
- **Khoá**: `OPENROUTER_API_KEY` gửi dạng `Authorization: Bearer`. Bỏ `OPENAI_API_KEY`/`OPENAI_BASE_URL` của thời proxy.
- **Model**: slug OpenRouter, gửi nguyên vẹn (`qwen/qwen3.7-flash`); bỏ tiền tố `openai/<alias>`.
- **Ghim nhà cung cấp (ADR-0022) vẫn cần** để số RQ3 tái lập được, nhưng chỉ ở lượt đo: `scripts/eval_answer.py
  --pin-provider alibaba` → `complete(pin_providers=...)` gửi `provider: {order, allow_fallbacks: false}`. Đường sản phẩm
  (API) **không** gửi `provider`; OpenRouter tự chọn.
- **Mức thinking**: proxy trước đây ép `thinkingLevel=low` theo alias. Nay `answer/llm.py` đọc `LLM_ANALYZER_EFFORT` /
  `LLM_GENERATOR_EFFORT` rồi gửi `reasoning: {effort: ...}`; để trống = không gửi (mặc định).
- **Chi phí**: OpenRouter trả `usage.cost` tự động (`usage.include` đã deprecated), nên app đọc nguyên trường đó.
- Xoá `cliproxy/config.example.yaml` khỏi repo.

## Hệ quả

- Mất pool key free/OAuth và mất mọi model chỉ tồn tại trên kênh OAuth (vd alias `gemini-3.8-flash-low` của Antigravity).
  Model chính của demo và bộ 3 model RQ3 phải là slug có thật trên OpenRouter.
- Mọi lượt đều tính tiền ⇒ `DAILY_BUDGET_USD` là chốt chặn duy nhất.
- Một key duy nhất là một điểm hỏng duy nhất: hết credit (402) hay key sai (401) vẫn chuyển model dự phòng theo
  `is_fallback_error`, nhưng mọi model dùng chung key nên lỗi khoá không cứu được.

## Considered Options

- **Giữ CLIProxyAPI**: bỏ. Hai việc còn lại của proxy (ghim provider, ép mức thinking) đều gửi được từ app bằng ba trường
  JSON; pool nhiều nguồn là thứ chủ dự án không còn muốn dùng, còn proxy là một service tự host thêm phải vận hành.
- **LiteLLM Gateway**: đã bỏ ở addendum ADR-0007 và ADR-0027, không xét lại.

## Chưa kiểm chứng (29/10/2026)

Chưa có lượt gọi thật: máy phiên này không có `OPENROUTER_API_KEY`. Cần kiểm khi có khoá: (1) response thật có `usage.cost`;
(2) `provider.order` + `allow_fallbacks` có hiệu lực; (3) `reasoning.effort` không gây 400 với model không hỗ trợ.
