# 05: Generator + sinh lại một lần (G0/G1) + hàm một lượt

**What to build:** Generator (một lần gọi LLM) trả văn bản thường theo khuôn Kết luận + Chi tiết với `[n]`; prompt nhận chunk đánh số (địa chỉ hiển thị thứ tự tự nhiên + text), Ghi chú hiệu lực, cờ `degraded` (cấm kết luận "không tìm thấy căn cứ" khi degraded); dặn chép nguyên văn con số. Thêm **hàm định dạng địa chỉ hiển thị thứ tự tự nhiên** ở `answer/` ("Điểm b khoản 5 Điều 6 Nghị định 168/2024/NĐ-CP"); **không** đổi `display_address` ở `retrieval/retriever.py:85`. Hàm một lượt (không phụ thuộc FastAPI): câu hỏi + lịch sử → analyzer → truy hồi → generator → kiểm tra → (G1: trượt thì sinh lại một lần kèm danh sách lỗi; vẫn trượt → cờ cảnh báo + vị trí số trượt) → kết quả + bản trace (đủ trường spec, gồm mã băm prompt, `cost_unknown` khi `response_cost` rỗng). Xã giao/ngoài phạm vi → câu mẫu, không truy hồi. Phát sự kiện tiến trình qua callback để API đẩy SSE. Chế độ G0 (bỏ kiểm) cho harness.

**Đọc trước:** [spec](../spec.md), `CONTEXT.md`, spec (Generator, Kiểm tra trích dẫn, Truy hồi trong sản phẩm), ADR-0011, ADR-0020, HANDOFF §C2 (`sources=startup.LIVE_SOURCES`).

**Chạy trên:** Ubuntu (truy hồi chế độ hạn chế + Gemini).

**Blocked by:** 02, 04

**Status:** ready-for-agent

- [ ] Test với LLM giả: lần đầu trượt, lần hai qua → câu trả lời không cảnh báo; hai lần trượt → cờ cảnh báo + vị trí; G0 không gọi kiểm; xã giao không gọi generator; degraded truyền vào prompt
- [ ] Hàm định dạng địa chỉ có test trên provision thật (Điều / Khoản / Điểm / VBHN)
- [ ] Trace có mã Bản corpus, biến thể, mã băm cấu hình, mã băm prompt
- [ ] Chạy thật trên ~10 câu dev, đọc output, ghi tỷ lệ phải sinh lại và ví dụ vào Comments
- [ ] `ruff check` sạch

## Comments
