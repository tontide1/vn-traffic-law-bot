# 08: TTFT instrumentation cho chương 8 nhóm tiêu chí

**What to build:** đo **time-to-first-token** trên đường SSE và lưu vào trace, để nhóm "performance" của bảng 8 nhóm có số thay vì
nhãn "không đo được".

Hiện chỉ có `latency_ms` tổng (`db/migrations/002_app.sql`), **không có** TTFT ở bất kỳ đâu trong `src/` (kiểm 01/11/2026).

- Đo từ lúc request được nhận tới **token đầu tiên** được ghi ra stream; giữ `latency_ms` tổng nguyên nghĩa cũ.
- Lưu cạnh `latency_ms` (cột riêng hoặc trong dict `ms` đã có ở đường SSE) — chọn cách ít chỗ đụng nhất, không đổi payload SSE
  mà frontend đang đọc (hợp đồng ở P4-16).
- Đây là **instrumentation**, không phải feature: không đổi prompt, không đổi thứ tự bước, không đổi nội dung stream.
- Chạy một lượt thật trên Arch để lấy p50/p95 trước khi bảng 8 nhóm được chốt.

**Đọc trước:** P4-07 (API SSE), P4-16 (hợp đồng event), `db/migrations/002_app.sql`, `api/app.py`.

**Tiêu chí:**

- [ ] TTFT được ghi cho mỗi lượt có stream, kèm đơn vị ms
- [ ] Trace cũ (không có TTFT) vẫn đọc được; trang admin không vỡ
- [ ] Test: một lượt stream giả có TTFT > 0 và ≤ `latency_ms` tổng
- [ ] p50/p95 TTFT của **≥ 10 lượt thật** trên Arch → Comments kèm model + ngày

**Chạy trên:** code + test ở cả hai máy; số phải chạy trên Arch.

**Status:** ready-for-agent

## Comments
