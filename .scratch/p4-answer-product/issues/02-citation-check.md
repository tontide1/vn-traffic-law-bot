# 02: Kiểm tra trích dẫn tất định (ADR-0021) + bộ test owner

**What to build:** Hàm thuần trong `src/traffic_law_chatbot/answer/`: nhận câu trả lời (văn bản thường có `[n]`) và Bằng chứng, trả kết quả qua/trượt kèm danh sách lỗi **có vị trí** (dùng cho prompt sinh lại và tô vàng ở UI). Theo ADR-0021: tách câu; `[n]` ∈ 1..N; sáu loại con số pháp lý (đồng, điểm, tháng, ngày, km/h, nồng độ cồn miligam/100 mililít máu hoặc miligam/1 lít khí thở) phải có nguyên văn trong chunk mà **chính câu đó** trích; câu có số mà không trích là trượt; khoảng số bắt cả hai đầu; chỉ bỏ dấu phân cách hàng nghìn, không đổi dấu phẩy thập phân. Không có lớp kiểm loại xe (v1).

Đây là thứ quyết định RQ3: dùng skill `test-audit` trước khi viết test.

**Đọc trước:** [spec](../spec.md), `CONTEXT.md`, ADR-0021, spec (Kiểm tra trích dẫn; Testing #1).

**Chạy trên:** Ubuntu (thuần Python, fixture nhẹ).

**Blocked by:** —

**Status:** ready-for-agent

- [ ] Fixture chunk thật trích từ Bản corpus chốt (ví dụ Khoản 5 Điều 6 NĐ 168 có lời dẫn mang mức phạt; một provision km/h; một provision nồng độ cồn có "0,25")
- [ ] Test: số đúng nguyên văn → qua; số sai → trượt có vị trí; `4.000.000` vs `4000000` → qua; "4 triệu" → trượt; `[n]` ngoài 1..N → trượt; số chỉ có ở chunk câu khác trích → trượt; câu có số không trích → trượt; khoảng số sai một đầu → trượt; đủ sáu loại
- [ ] Tách câu đúng trên fixture thật có "NĐ-CP.", "Điều 6.", "đ)"
- [ ] Chạy trên ≥ 20 câu trả lời thật hoặc viết tay theo chunk thật, đọc output, ghi ví dụ vào Comments
- [ ] `ruff check` sạch

## Comments
