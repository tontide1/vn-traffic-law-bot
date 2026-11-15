# 04: Bỏ quản trị khỏi ứng dụng chat

**Status:** done
**Blocked by:** 03
**Chạy trên:** không cần máy mạnh.

**What to build:** chat không còn đường vào quản trị: bỏ trạng thái view quản trị, bỏ nút "Quản trị" ở sidebar, bỏ import tĩnh
component quản trị. Kiểm bằng grep trên `dist/` chứ không chỉ bằng mắt.

**Tiêu chí:**

- [x] `frontend/src` không còn import component quản trị trong cây chat; `App` không còn nhánh view quản trị.
- [x] Sidebar: tài khoản admin đăng nhập vào chat **không** thấy nút "Quản trị".
- [x] Sau `npm run build`: `grep -r "api/admin" frontend/dist/assets` ⇒ không khớp; grep trong `frontend/dist-admin/assets` ⇒ có khớp.
- [x] Mã nguồn chat không còn `AdminView`/`lib/admin`; test của component quản trị đã nằm trong cây app quản trị (không xoá).
- [x] Chat vẫn giữ: trò chuyện mới, tìm kiếm, lịch sử, cài đặt tài khoản, đổi mật khẩu, đăng xuất; composer không đổi.

## Comments

- 2026-11 (p9-04): bỏ `view === "admin"` cùng prop `onAdmin` khỏi `App`/`Sidebar`, bỏ nhánh render nút "Quản trị"
  (`is_admin` vẫn còn trong kiểu `Account` vì là hợp đồng của `GET /api/auth/me`).
- Test canh mới `frontend/src/components/Sidebar.test.tsx`: admin đăng nhập chat vẫn thấy nav chat nhưng không có "Quản trị";
  mutation trả lại nút ⇒ đỏ.
- Bằng chứng build: `grep -r "api/admin" frontend/dist/assets` không khớp (exit 1),
  `grep -rl "api/admin" frontend/dist-admin/assets` khớp `dist-admin/assets/admin-jkkio5F8.js`.
- `npx tsc --noEmit`, `npx vitest run` (9 tệp / 35 test), `npm run build` đều xanh.
