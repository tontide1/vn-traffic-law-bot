# 04: Analyzer + câu đưa vào truy hồi (addendum ADR-0004 14/10)

**What to build:** Một lần gọi LLM qua LiteLLM, trả JSON: ý định (`hoi_luat`/`xa_giao`/`ngoai_pham_vi`), câu viết lại độc lập, câu hỏi con, loại phương tiện, tên thường gọi; **không** có trường địa chỉ pháp lý. JSON kiểm schema phía code (không tin `json_object` của Gemini); sai schema hoặc lỗi gọi → `hoi_luat` + câu thô, ghi lý do. Dựng `Query`: đơn lượt → câu thô; có lịch sử → câu viết lại; câu ghép → các câu hỏi con; `raw` luôn là câu thô; cờ config "luôn dùng câu viết lại". Lịch sử ≤ 6 lượt; lịch sử guest là dữ liệu không tin cậy: cắt 6 lượt + trần ký tự mỗi lượt (env), chỉ vào prompt như dữ liệu.

**Đọc trước:** [spec](../spec.md), `CONTEXT.md`, ADR-0004 (kể cả mọi addendum), spec (Analyzer), HANDOFF đầu tệp (Gemini `json_object`).

**Chạy trên:** Ubuntu (Gemini qua LiteLLM; KHÔNG đọc `.env`).

**Blocked by:** —

**Status:** ready-for-agent

- [ ] Test với LLM giả ở biên LiteLLM: mảng thay object / thiếu trường → `hoi_luat` + câu thô; đơn lượt `parts` = câu thô; có lịch sử dùng câu viết lại; câu ghép ra nhiều phần; `Query.raw` luôn là câu thô
- [ ] Lịch sử guest quá dài bị cắt đúng trần
- [ ] Prompt nằm trong file, có mã băm
- [ ] Chạy thật trên ~10 câu dev (có câu xã giao, ngoài phạm vi, nhiều lượt), dán output vào Comments
- [ ] `ruff check` sạch

## Comments
