# 05: Spike LiteLLM — Gemini

**What to build:** Spike script của ticket 04 chạy được với Gemini chỉ bằng cách đổi `LLM_MODEL` (và key trong `.env`), đạt cùng 2 việc: JSON theo schema và `response_cost`.

**Tiền điều kiện:** chủ dự án tự đặt `GEMINI_API_KEY` vào `.env` (quyết định ngày 05/10/2026: đặt sau). Chuyển `ready-for-agent` khi đã có key. Agent chỉ kiểm tra key có tồn tại, không đọc, in hay log giá trị.

**Blocked by:** 04

## Comments

- 06/10/2026: xong. Key do chủ dự án đặt vào `.env` (agent chỉ kiểm tra tồn tại, không đọc/in/log giá trị). Tra docs qua ctx7 (`/berriai/litellm`: model dạng `gemini/<tên>`). Script P0-04 dùng lại nguyên vẹn, chỉ đổi env; có sửa nhỏ `scripts/litellm_spike.py` để không ép `api_base` khi chạy provider cloud (kẻo route nhầm sang Ollama).
- Chọn model: `gemini-2.5-flash` trả 404 "no longer available to new users"; `gemini-3.8-flash` (do API gợi ý) 503 quá tải 2 lần; liệt kê `/v1beta/models` rồi chốt `gemini-3.5-flash-lite` theo ý chủ dự án.

  | model | JSON theo schema | response_cost | ghi chú |
  |---|---|---|---|
  | gemini/gemini-3.5-flash-lite | đạt (parse OK, đủ 2 key) | 0.0004205 (khác 0) | Nội dung model bịa: bảo "NĐ 168 không tồn tại", trích NĐ 100/2019 (đã bị thay thế) — đúng động lực RQ3 |

  Lệnh chạy: `LLM_MODEL=gemini/gemini-3.5-flash-lite uv run python scripts/litellm_spike.py` (key lấy từ `.env`, exit 0).

**Status:** done

- [x] Tra docs LiteLLM qua ctx7 cho provider Gemini, khớp phiên bản đã pin ở 04
- [x] JSON parse được và đúng schema mẫu; `response_cost` khác 0 và hợp lý với số token
- [x] Bảng kết quả ghi vào mục Comments, cùng định dạng với ticket 04

Việc nhẹ (chỉ gọi API), chạy được trên máy Ubuntu.
