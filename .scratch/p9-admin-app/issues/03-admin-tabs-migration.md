# 03: Bê năm tab nghiệp vụ sang ứng dụng quản trị

**Status:** ready-for-agent
**Blocked by:** 02
**Chạy trên:** không cần máy mạnh.

**What to build:** chuyển nguyên năm tab (Tài khoản, Trace, Feedback, Chi phí, Cấu hình) và test của chúng từ app chat sang app quản
trị, dùng phiên quản trị. Không thêm endpoint, không thêm bảng dữ liệu, không đổi hành vi nghiệp vụ (giữ cảnh báo thiếu
`SETTINGS_KEY`, giữ chặn tự thu quyền/tự khoá, giữ định dạng tiền `::float8`). Ticket này **sở hữu** client API của quản trị: gộp
`lib/admin.ts` vào **một** tệp client trong app quản trị (không để hai client, không khai `AdminAccount` hai lần).

**Tiêu chí:**

- [ ] Năm tab render đúng dữ liệu thật lấy qua phiên quản trị; chuyển tab không reload trang.
- [ ] Dòng của chính admin đang đăng nhập: nút Thu quyền/Khoá/Xoá disabled kèm tooltip như cũ.
- [ ] Tab Trace mở được chi tiết JSON; tab Feedback hiện ghi chú; tab Chi phí hiện bảng ngày; tab Cấu hình hiện khoá đã che + nguồn + Jev.
- [ ] 401 giữa chừng ⇒ về màn đăng nhập; 403 ⇒ thông báo không có quyền (không trắng trang).
- [ ] Chỉ còn **một** client API quản trị; test chuyển theo và chạy trong app quản trị.
- [ ] `grep -rn "AdminView" frontend/src` chỉ còn trong app quản trị.
- [ ] Kiểm tay cần tài khoản admin thật: `ADMIN_EMAIL`/`ADMIN_PASSWORD` trong `.env` + `make seed-admin` (việc của chủ dự án).

## Comments
