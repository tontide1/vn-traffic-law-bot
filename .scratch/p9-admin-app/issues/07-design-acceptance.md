# 07: Nghiệm thu thiết kế hai ứng dụng (HITL — cổng duyệt, không phải slot implementer)

**Status:** ready-for-human
**Blocked by:** 04, 05, 06
**Chạy trên:** không cần máy mạnh.

**What to build:** vòng nghiệm thu giao diện: chạy detector của skill `impeccable`, sửa finding hoặc ghi lý do giữ, rồi chụp ảnh hai ứng
dụng ở chế độ sáng/tối, bề rộng 412 px để chủ dự án duyệt. Không đổi ngôn ngữ thiết kế, không thêm thư viện UI.

**Tiêu chí:**

- [ ] `impeccable detect` sạch, hoặc từng finding còn lại có lý do ghi trong ticket.
- [ ] Ảnh: app quản trị (đăng nhập + 1 tab dữ liệu) và chat (composer 2 dòng + 6 dòng), sáng/tối, 412 px.
- [ ] Không lệch token so với `DESIGN.md`; font Be Vietnam Pro (sans) và JetBrains Mono (code).
- [ ] Chủ dự án duyệt ảnh và ghi "duyệt" + ngày vào Comments.
- [ ] Điều kiện tiên quyết: `ADMIN_EMAIL`/`ADMIN_PASSWORD` trong `.env` + `make seed-admin` (việc của chủ dự án).

## Comments
