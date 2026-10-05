# 07: Spike LiteLLM — llama.cpp

**What to build:** Biết spike script của ticket 04 có chạy được với server llama.cpp local trên GTX 1660S 6 GB (chỉ đổi `LLM_MODEL` / `LLM_API_BASE`) và đạt 2 việc: JSON theo schema và `response_cost`.

Chỉ là spike: `local-llm` profile trong ADR-0008 hiện dùng Ollama. Muốn đưa llama.cpp vào compose thì phải cập nhật ADR-0008.

**Blocked by:** 04

**Status:** ready-for-agent

- [ ] Tra docs llama.cpp server và provider tương ứng của LiteLLM qua ctx7, khớp phiên bản đã pin ở 04
- [ ] Với một model GGUF nhỏ vừa 6 GB VRAM: ghi đạt/không cho từng việc trong 2 việc
- [ ] Nếu có việc không đạt (ví dụ JSON schema không được server hỗ trợ), ghi lý do kèm log; đây vẫn là kết quả hợp lệ
- [ ] Bảng kết quả ghi vào mục Comments, cùng định dạng với ticket 04

**Chạy trên máy Arch** (`AGENTS.md`). Không chạy đồng thời với ticket dùng GPU khác (04, 06, 08).
