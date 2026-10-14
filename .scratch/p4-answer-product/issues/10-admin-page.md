# 10: Trang admin: tài khoản, trace, feedback, chi phí theo ngày

**What to build:** Chỉ admin truy cập. Tài khoản (khoá, đặt mật khẩu tạm); trace (danh sách, lọc theo trạng thái cuối, xem JSONB); feedback; chi phí theo ngày. **Cắt theo thứ tự**: phần feedback/chi phí trước (xem bằng SQL), rồi cả trang; phần bị cắt hiện "(SẮP CÓ)".

**Đọc trước:** [spec](../spec.md), `CONTEXT.md`, spec (Tài khoản và admin, thứ tự cắt).

**Chạy trên:** Ubuntu.

**Blocked by:** 09

**Status:** ready-for-agent

- [ ] Người không phải admin bị chặn ở API (test)
- [ ] Khoá tài khoản và đặt mật khẩu tạm có hiệu lực ngay
- [ ] Nếu cắt: ghi câu SQL thay thế vào Comments

## Comments
