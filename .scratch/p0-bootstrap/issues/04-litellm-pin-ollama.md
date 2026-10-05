# 04: Spike LiteLLM — pin phiên bản và gọi thử Ollama

**What to build:** LiteLLM SDK được pin an toàn (ADR-0007), và có một spike script gọi mô hình qua `completion` chỉ bằng cấu hình `LLM_MODEL` / `LLM_API_BASE`, kiểm 2 việc: JSON theo schema (`response_format`) và `response_cost` (không kiểm stream vì câu trả lời không stream token, ADR-0011). Ticket này chạy script với Ollama (không cần API key); các ticket 05–07 dùng lại script, chỉ đổi cấu hình.

**Blocked by:** 01

**Status:** ready-for-agent

- [ ] LiteLLM pin chính xác phiên bản kèm hash trong `uv.lock`; không phải 1.82.7 hay 1.82.8 (supply-chain attack 24/03/2026); đã đọc changelog của phiên bản chọn
- [ ] Tra docs LiteLLM hiện hành qua ctx7 (provider Ollama, `response_format`, `response_cost`), khớp phiên bản đã pin
- [ ] Với một model Ollama nhỏ vừa 6 GB VRAM: output JSON parse được và đúng schema mẫu; ghi giá trị `response_cost` trả về
- [ ] Bảng kết quả (model, 2 việc đạt/không, ghi chú) ghi vào mục Comments; việc chọn model local cho sản phẩm để sau P2

**Ollama chạy trên máy Arch** (`AGENTS.md`). Không chạy đồng thời với ticket dùng GPU khác (06, 07, 08).
