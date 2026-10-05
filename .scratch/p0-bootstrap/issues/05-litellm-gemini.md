# 05: Spike LiteLLM — Gemini

**What to build:** Spike script của ticket 04 chạy được với Gemini chỉ bằng cách đổi `LLM_MODEL` (và key trong `.env`), đạt cùng 2 việc: JSON theo schema và `response_cost`.

**Tiền điều kiện:** chủ dự án tự đặt `GEMINI_API_KEY` vào `.env` (quyết định ngày 05/10/2026: đặt sau). Chuyển `ready-for-agent` khi đã có key. Agent chỉ kiểm tra key có tồn tại, không đọc, in hay log giá trị.

**Blocked by:** 04

**Status:** needs-info

- [ ] Tra docs LiteLLM qua ctx7 cho provider Gemini, khớp phiên bản đã pin ở 04
- [ ] JSON parse được và đúng schema mẫu; `response_cost` khác 0 và hợp lý với số token
- [ ] Bảng kết quả ghi vào mục Comments, cùng định dạng với ticket 04

Việc nhẹ (chỉ gọi API), chạy được trên máy Ubuntu.
