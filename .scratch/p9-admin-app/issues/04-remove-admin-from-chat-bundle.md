# 04: Bỏ quản trị khỏi ứng dụng chat

**Status:** ready-for-agent
**Blocked by:** 03
**Chạy trên:** không cần máy mạnh.

**What to build:** chat không còn đường vào quản trị: bỏ trạng thái view quản trị, bỏ nút "Quản trị" ở sidebar, bỏ import tĩnh
component quản trị. Kiểm bằng grep trên `dist/` chứ không chỉ bằng mắt.

**Tiêu chí:**

- [ ] `frontend/src` không còn import component quản trị trong cây chat; `App` không còn nhánh view quản trị.
- [ ] Sidebar: tài khoản admin đăng nhập vào chat **không** thấy nút "Quản trị".
- [ ] Sau `npm run build`: `grep -r "api/admin" frontend/dist/assets` ⇒ không khớp; grep trong `frontend/dist-admin/assets` ⇒ có khớp.
- [ ] Mã nguồn chat không còn `AdminView`/`lib/admin`; test của component quản trị đã nằm trong cây app quản trị (không xoá).
- [ ] Chat vẫn giữ: trò chuyện mới, tìm kiếm, lịch sử, cài đặt tài khoản, đổi mật khẩu, đăng xuất; composer không đổi.

## Comments
