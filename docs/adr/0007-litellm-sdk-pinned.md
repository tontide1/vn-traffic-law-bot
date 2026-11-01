---
status: superseded by ADR-0028 (LiteLLM SDK đã gỡ ở addendum 21/10; CLIProxyAPI của ADR-0027 cũng đã bỏ)
date: 2026-10-05
---

# Gọi mô hình ngôn ngữ qua LiteLLM SDK in-process, pin phiên bản và hash

Mọi lần gọi mô hình ngôn ngữ đi qua LiteLLM Python SDK (`completion`/`Router`), với cấu hình `LLM_MODEL` và `LLM_API_BASE`. Như vậy một code path dùng được cho Gemini, OpenAI và mô hình local qua Ollama, bao gồm JSON theo schema (`response_format`), stream, fallback giữa các provider và chi phí của từng lần gọi (`response_cost`). LiteLLM Proxy không dùng trong v1: rate limit theo người dùng và trần ngân sách theo ngày được làm trong FastAPI dựa trên `response_cost`.

## Consequences

- **Ràng buộc bảo mật:** ngày 24/03/2026, LiteLLM 1.82.7 và 1.82.8 trên PyPI bị phát tán mã độc lấy cắp credential (supply-chain attack). Vì vậy LiteLLM phải được pin chính xác phiên bản kèm hash trong `uv.lock`, không bao giờ dùng hai phiên bản trên, không tự động nâng cấp, và mỗi lần nâng cấp phải đọc changelog.
- Container backend chỉ được giữ những secret thật sự cần.
- Provider mặc định cho bản public sẽ chốt sau khi đo chất lượng và chi phí trên dev set.

## Addendum 18/10/2026: LiteLLM Gateway cho demo/public

Chủ dự án nêu phương án gom key nhiều nhà cung cấp (OpenAI, Gemini, DeepSeek…) vào LiteLLM Gateway rồi tích hợp qua SDK, mục tiêu là
"nguồn token thoải mái" cho demo 4–5 người và bản public. **Chốt: giữ nguyên quyết định v1 — không dựng gateway**, áp dụng cả cho buổi demo.
Nguồn token cho demo/public là `LLM_FALLBACK_MODELS` (fallback theo **model**, khác provider) cộng trần `DAILY_BUDGET_USD`. Lý do:

- Trần ngân sách theo ngày và hạn mức guest đã làm trong FastAPI dựa trên `response_cost`; gateway **không** thay được hạn mức guest theo IP của
  app (addendum ADR-0008 18/10/2026), mà chỉ thêm một service phải sống (+ image 1,69 GB, + DB riêng cho virtual key) đúng lúc demo/bảo vệ.
- Gateway tự route/fallback giữa các nhà cung cấp làm một lượt có thể do model khác trả lời so với lượt đo, phá ghim model và nhà cung cấp
  upstream (ADR-0022) ⇒ số RQ2/RQ3 mất nghĩa.
- `LLM_FALLBACK_MODELS` đã cho đúng thứ cần cho "không lo hết quota": chuyển model khi model chính 401/402/403/408/429/5xx/timeout (`answer/llm.py`, trước 19/10/2026 là `api/router.py`), không
  cần xoay key vì mỗi provider chỉ có một key.

**Điều kiện dựng lại** (chỉ khi có ít nhất một điều): (a) cần **pool ≥ 2 key cùng một provider** để xoay khi hết quota — thứ
`LLM_FALLBACK_MODELS` không làm được; (b) cần virtual key để định mức/thu hồi theo từng người dùng, tức là sau khi có tài khoản (ticket P4-09).
Khi dựng thì bắt buộc:

- một route = một model, `LLM_ALLOW_FALLBACKS=false`, và trace ghi `model` + `api_base` để biết lượt đó đi qua đâu;
- bind `127.0.0.1`, **không** expose qua Cloudflare Tunnel: master key lộ là mất toàn bộ key của mọi provider;
- image ghim theo **digest**, không dùng tag trôi (`main-stable`) và **không** chạy `curl -fsSL … | sh` — cùng loại rủi ro supply-chain đã ghi ở
  mục Consequences;
- key thật chỉ nằm trong env, không vào repo.

**Harness, gold và 6 tệp prompt theo model luôn trỏ thẳng provider**, không bao giờ đi qua gateway (ADR-0009, ADR-0022).

## Addendum 19/10/2026: CLIProxyAPI thay gateway, harness cũng đi qua proxy

Xem ADR-0027. Không dựng LiteLLM Gateway; mọi lần gọi (kể cả harness/gold) đi qua CLIProxyAPI, model đo được ghim nhà cung cấp
theo alias trong config proxy. `LLM_API_BASE` và `LLM_ALLOW_FALLBACKS` đã bỏ; câu "harness luôn trỏ thẳng provider" ở trên
không còn đúng. SDK LiteLLM in-process và ràng buộc pin phiên bản + hash vẫn giữ nguyên.

## Addendum 21/10/2026: gỡ LiteLLM SDK (thay thế quyết định gốc)

Chủ dự án chốt bỏ hẳn LiteLLM (ticket P4-18). Sau ADR-0027 mọi model đi qua **một** endpoint OpenAI-compatible
(CLIProxyAPI), Router đã bỏ ở `26cc461`, Gateway đã bỏ ở ADR-0027; SDK chỉ còn bọc một lệnh `POST /chat/completions`,
`completion_cost` không định giá được `openai/<alias>`, và đổi lại là ~30 gói phụ thuộc + rủi ro supply-chain ở trên.
`answer/llm.py` gọi proxy bằng `httpx` (đã có trong dependencies): chuyển model theo mã HTTP 401/402/403/408/429/≥500 và
lỗi transport/timeout; chi phí chỉ lấy `usage.cost`. `LLM_MODEL` giữ dạng `openai/<alias>` (app bỏ tiền tố khi gửi).
- **Addendum 29/10/2026:** bỏ CLIProxyAPI, app gọi thẳng OpenRouter (ADR-0028).
