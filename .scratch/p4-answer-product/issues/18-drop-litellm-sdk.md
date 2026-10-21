# 18: Bỏ LiteLLM SDK — `answer/llm.py` gọi thẳng CLIProxyAPI bằng httpx

Chủ dự án chốt 21/10/2026. Gateway (ADR-0027) và Router (`26cc461`) đã bỏ từ trước; SDK chỉ còn bọc một lệnh
`POST /v1/chat/completions` tới CLIProxyAPI, lại là dependency từng bị supply-chain (ADR-0007) và `completion_cost`
không định giá được `openai/<alias>`.

**What to build:**

- [x] `answer/llm.py`: `chat_completion(**payload) -> dict` gọi `POST {OPENAI_BASE_URL}/chat/completions`
      (`Authorization: Bearer $OPENAI_API_KEY`) bằng `httpx` (đã có trong dependencies). `LLM_MODEL=openai/<alias>`
      giữ nguyên dạng (không phải sửa `.env`): bỏ tiền tố `openai/` khi gửi.
- [x] `is_fallback_error`: mã HTTP 401/402/403/408/429/≥500 + `httpx.TransportError` (gồm timeout) + `TimeoutError`.
- [x] Chi phí chỉ lấy `usage.cost` (OpenRouter trả); không có thì `None` như trước với alias proxy.
- [x] Test giả ở biên `llm.chat_completion` (thay `litellm.acompletion`), fake trả JSON dạng OpenAI.
- [x] Gỡ `litellm` khỏi `pyproject.toml`/`uv.lock`; xoá `scripts/litellm_spike.py` (spike P0 đã xong);
      `scripts/make_devset.py` đổi sang `llm.chat_completion`.
- [x] Addendum ADR-0007 + ADR-0027; đồng bộ PLAN/HANDOFF.
- [ ] Chạy thật 1 lượt trên Arch qua proxy (chưa làm được trên Ubuntu).

**Rủi ro:** đổi lớp gọi model trước gold — phải chạy thật lại trước khi đo.

**Chạy trên:** Ubuntu (test giả); kiểm thật trên Arch.

**Status:** ready-for-human (chờ chạy thật trên Arch)

## Comments

### 21/10/2026 — Làm trên Ubuntu (chưa gọi model thật)

- `answer/llm.py`: `chat_completion` (httpx, timeout 600 s / connect 10 s), `LLMHTTPError(status_code)`; `is_fallback_error`
  = mã HTTP + `httpx.TransportError`/`TimeoutError`. Test giả chuyển biên sang `llm.chat_completion`, helper chung
  `tests/llm_fake.py`; thêm test biên HTTP thật (`httpx.MockTransport`: URL, Bearer, bỏ `openai/`, 429 ⇒ dự phòng) — bỏ
  bước bỏ tiền tố thì test đỏ (mutation check).
- `uv remove litellm`: lock bớt litellm + 29 gói phụ thuộc; không file nào import các gói đó. `scripts/litellm_spike.py` xoá;
  `scripts/make_devset.py` dùng `llm.chat_completion`.
- Kiểm: `pytest -m "not integration"` llm/analyzer/generator/answer_turn/api_sse/eval_answer/injection_redteam/jev_gate/
  address_lookup **127 passed**; `test_make_devset` 24 passed; `ruff check .` sạch.
- Lưu ý: `uv remove` sync lại môi trường không kèm extra ⇒ trên Arch chạy `uv sync --extra dev --extra embed` trước.
