# 01: Phiên quản trị độc lập (`POST`/`GET`/`DELETE /api/admin/session`)

**Status:** ready-for-agent
**Blocked by:** None - can start immediately
**Chạy trên:** không cần máy mạnh.

**What to build:** một phiên quản trị tách hẳn phiên chat, dùng được bằng HTTP trước khi có UI. Ba endpoint (`POST` tạo phiên,
`GET` đọc phiên hiện tại, `DELETE` xoá phiên) cùng đường `/api/admin/session`, đăng ký trên router **không** mang `require_admin`
(nếu mang, chính endpoint đăng nhập sẽ 401), vẫn đi qua `require_csrf` nên client gửi `X-Requested-With: XMLHttpRequest`.
Cookie quản trị: tên riêng, `httponly`, `samesite=lax`, `secure` theo `COOKIE_SECURE`, `path=/api/admin`, `Max-Age=28800`; JWT `exp`
cũng 8 giờ. Chỉ tài khoản `is_admin` đăng nhập được (sai mật khẩu 401, không đủ quyền 403, thông điệp không tiết lộ tài khoản tồn
tại). Rate limit bucket riêng 10 lượt/phút/IP.

**Điều kiện bắt buộc của ticket này (blocker B1 của review):** `require_admin` của các endpoint `/api/admin/*` **chỉ** đọc cookie
quản trị; **bỏ nhánh fallback** sang phiên chat. Cookie chat của một admin **không** được mở quyền quản trị — nếu không, bảo đảm
"8 giờ" vô hiệu vì phiên chat sống 7 ngày.

**Tiêu chí:**

- [ ] `POST` đúng mật khẩu admin ⇒ 200, `Set-Cookie` có `Path=/api/admin`, `HttpOnly`, `Secure`, `Max-Age=28800`; body có email + cờ admin.
- [ ] `POST` sai mật khẩu ⇒ 401; tài khoản thường đúng mật khẩu ⇒ 403; hai ca không tiết lộ tài khoản có tồn tại.
- [ ] `POST`/`DELETE` thiếu `X-Requested-With` ⇒ 401/403 (đi qua `require_csrf`).
- [ ] `GET /api/admin/session` có cookie quản trị ⇒ 200; không cookie ⇒ 401; cookie chat thường ⇒ 401.
- [ ] **`GET /api/admin/accounts` với cookie chat của một admin ⇒ 401** (chứng minh fallback đã bị bỏ).
- [ ] `DELETE` xoá cookie; request kế tiếp với cookie cũ ⇒ 401.
- [ ] Sau khi có cookie quản trị, `GET /api/auth/me` ⇒ 401 (cookie không đi ra ngoài `/api/admin`).
- [ ] Bucket `admin_login` 10 lượt/phút/IP: lượt thứ 11 ⇒ 429, không ảnh hưởng bucket đăng nhập chat.
- [ ] `tests/test_admin.py` chuyển sang đăng nhập bằng `POST /api/admin/session` (8 test `pg` hiện đăng nhập qua `/api/auth/login`); toàn bộ test `pg` xanh.
- [ ] Test mới ở seam HTTP bằng `httpx.AsyncClient` + `ASGITransport`, marker `pg` như `tests/test_admin.py`.

## Comments
