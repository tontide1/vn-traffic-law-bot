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
- [x] Chạy thật 1 lượt trên Arch (29/10/2026, OpenRouter trực tiếp — proxy đã bỏ theo ADR-0028).

**Rủi ro:** đổi lớp gọi model trước gold — phải chạy thật lại trước khi đo.

**Chạy trên:** Ubuntu (test giả); kiểm thật trên Arch.

**Status:** done (21–29/10/2026 — SDK gỡ khỏi `pyproject.toml`/`uv.lock`, `answer/llm.py` gọi thẳng OpenRouter bằng httpx;
đã chạy thật 1 lượt trên Arch ngày 29/10: analyzer/generator `stop`, `usage.cost` cộng đúng, $0,00134/câu g0. Khoá
`litellm` không còn trong lock)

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

### 29/10/2026 — Chạy thật trên Arch (OpenRouter trực tiếp)

Proxy đã bỏ 29/10 (`a3e230c`, ADR-0028) nên "qua proxy" nay là gọi thẳng OpenRouter; phần SDK thì đã gỡ từ ticket này.

- Lượt thật đầu tiên đi qua `answer/llm.chat_completion` (httpx): analyzer `finish_reason=stop` (1.168 → 329 token,
  reasoning 289), generator `stop` (4.912 → 632 token, reasoning 302) ⇒ không chạm trần `MAX_TOKENS`, không bị cắt.
- `usage.cost` có ở mọi lượt và `chi_phi.total_usd` cộng đúng: lượt mẫu $0.001197 = analyzer $0.000176 + generator
  $0.001021, `cost_unknown=false`.
- `is_fallback_error` không kích hoạt lần nào (eval 5 câu: fallback analyzer 0/5), nên chưa có dịp kiểm chuyển model
  dự phòng bằng lỗi thật — chỉ mới kiểm bằng `httpx.MockTransport` (429/402/401/403/503).
- Chi phí/latency thật của model này: $0.00134/câu (g0), $0.00115/câu (g1); p50 10,0 s / 5,6 s; p95 16,5 s / 13,9 s.
- Liên quan: bộ đệm phản hồi OpenRouter (`a946fe3`) chỉ bật khi `APP_PROFILE=demo`; `eval_answer.py` từ chối chạy nếu
  bộ đệm đang bật để số đo chi phí/latency không bị nhiễu.
