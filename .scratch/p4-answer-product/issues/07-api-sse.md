# 07: API FastAPI: SSE, khoá model, ngân sách, giới hạn guest, trace, feedback

**What to build:** `src/traffic_law_chatbot/api/`: endpoint hỏi trả SSE (Queue riêng mỗi request; sự kiện `analyzing`→`retrieving`→`evidence`→`generating`→`checking`→`answer`|`refusal`|`error`→`done`; câu trả lời chỉ trong `answer`); truy hồi trong threadpool với **một khoá toàn cục** quanh suy luận model; LLM `litellm.acompletion`; timeout 60 s; tối đa 4 request đồng thời (429). Trần ngân sách toàn cục/ngày từ `response_cost` ($1, env; rỗng → cộng 0 + `cost_unknown`). Giới hạn guest 20 câu/giờ/IP: peer IP mặc định, `CF-Connecting-IP` chỉ khi bật cờ "sau Cloudflare". Ghi trace + endpoint feedback. Endpoint thông tin corpus (mã Bản corpus, số văn bản, ngày) cho badge. Khởi động `Retriever.build(..., sources=startup.LIVE_SOURCES)`, chọn profile `mac_dinh`/`gpu` bằng env. Thư viện mới tra docs bằng ctx7, pin `uv.lock`.

**Đọc trước:** [spec](../spec.md), `CONTEXT.md`, spec (API và SSE, Giới hạn và ngân sách, Trace), ADR-0005, ADR-0007, ADR-0011, ADR-0020.

**Chạy trên:** Ubuntu (chế độ hạn chế, marker `pg`); test dense đánh dấu `integration` cho Arch.

**Blocked by:** 03, 05

**Status:** ready-for-agent

- [ ] Test luồng trọn vẹn: sự kiện SSE đúng thứ tự, `answer` một lần sau `checking`, trace ghi đủ (LLM giả, truy hồi thật chế độ hạn chế)
- [ ] Hai request song song không lẫn sự kiện
- [ ] Vượt trần ngày → từ chối, không gọi LLM; guest vượt hạn mức → 429; cờ "sau Cloudflare" tắt thì header `CF-Connecting-IP` giả không đổi IP tính hạn mức
- [ ] Timeout và 429 khi quá 4 request
- [ ] `ruff check` sạch

## Comments
