---
status: accepted
date: 2026-10-05
---

# Gọi mô hình ngôn ngữ qua LiteLLM SDK in-process, pin phiên bản và hash

Mọi lần gọi mô hình ngôn ngữ đi qua LiteLLM Python SDK (`completion`/`Router`), với cấu hình `LLM_MODEL` và `LLM_API_BASE`. Như vậy một code path dùng được cho Gemini, OpenAI và mô hình local qua Ollama, bao gồm JSON theo schema (`response_format`), stream, fallback giữa các provider và chi phí của từng lần gọi (`response_cost`). LiteLLM Proxy không dùng trong v1: rate limit theo người dùng và trần ngân sách theo ngày được làm trong FastAPI dựa trên `response_cost`.

## Consequences

- **Ràng buộc bảo mật:** ngày 24/03/2026, LiteLLM 1.82.7 và 1.82.8 trên PyPI bị phát tán mã độc lấy cắp credential (supply-chain attack). Vì vậy LiteLLM phải được pin chính xác phiên bản kèm hash trong `uv.lock`, không bao giờ dùng hai phiên bản trên, không tự động nâng cấp, và mỗi lần nâng cấp phải đọc changelog.
- Container backend chỉ được giữ những secret thật sự cần.
- Provider mặc định cho bản public sẽ chốt sau khi đo chất lượng và chi phí trên dev set.
