# 02: Ứng dụng quản trị riêng — entry build, khung, màn đăng nhập

**Status:** ready-for-agent
**Blocked by:** None - can start immediately (hợp đồng HTTP đã đăng ký ở 01; test DOM mock `fetch`)
**Chạy trên:** không cần máy mạnh.

**What to build:** một entry build riêng cho ứng dụng quản trị, base `/admin/`, **output `frontend/dist-admin/`** (gitignored như `dist/`),
và khung ứng dụng: màn đăng nhập riêng gọi endpoint phiên, sau khi đăng nhập hiện shell có sidebar + vùng nội dung rỗng, đăng xuất
được. 401 ở bất kỳ call nào ⇒ về màn đăng nhập; 403 ⇒ thông báo không có quyền. Ứng dụng **không** dùng `/api/auth/me` (cookie quản
trị không được gửi tới path đó). Ticket này **sở hữu** `frontend/package.json`, `package-lock.json`, `vite.config.ts`, `frontend/admin.html`;
thêm `jsdom` + `@testing-library/react` làm devDependency, bật theo từng tệp bằng `@vitest-environment jsdom`, không đổi `environment`
mặc định. **Không** sửa `frontend/Dockerfile`.

**Tiêu chí:**

- [ ] `npm run build` sinh cả `dist/` (chat) và `dist-admin/` (quản trị); bundle quản trị dùng base `/admin/`.
- [ ] Mở màn đăng nhập, nhập admin ⇒ vào shell (sidebar + vùng nội dung rỗng); sai mật khẩu ⇒ lỗi tại chỗ, không rời màn.
- [ ] Tài khoản thường ⇒ thông báo không có quyền; 401 từ call sau ⇒ tự về màn đăng nhập.
- [ ] Đăng xuất gọi `DELETE /api/admin/session` rồi xoá trạng thái cục bộ, quay về màn đăng nhập.
- [ ] `Enter` trong ô mật khẩu submit form; form có nhãn cho screen reader.
- [ ] Test DOM: đăng nhập thành công, 401, 403, đăng xuất (mock `fetch`, kiểm header `X-Requested-With` ở `POST`/`DELETE`).
- [ ] Chạy dev ở cổng 58081, không đụng 8080/58080.

## Comments
