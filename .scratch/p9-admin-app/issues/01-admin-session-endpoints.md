# 01: Phiên quản trị độc lập (`POST`/`GET`/`DELETE /api/admin/session`)

**Status:** done (16/11/2026)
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

- [x] `POST` đúng mật khẩu admin ⇒ 200, `Set-Cookie` có `Path=/api/admin`, `HttpOnly`, `Secure`, `Max-Age=28800`; body có email + cờ admin.
- [x] `POST` sai mật khẩu ⇒ 401; tài khoản thường đúng mật khẩu ⇒ 403; hai ca không tiết lộ tài khoản có tồn tại.
- [x] `POST`/`DELETE` thiếu `X-Requested-With` ⇒ 403 cả hai (đi qua `require_csrf`).
- [x] `GET /api/admin/session` có cookie quản trị ⇒ 200; không cookie ⇒ 401; cookie chat thường ⇒ 401.
- [x] **`GET /api/admin/accounts` với cookie chat của một admin ⇒ 401** (chứng minh fallback đã bị bỏ).
- [x] `DELETE` xoá cookie; request kế tiếp với cookie cũ ⇒ 401.
- [x] Sau khi có cookie quản trị, `GET /api/auth/me` ⇒ 401 (cookie không đi ra ngoài `/api/admin`).
- [x] Bucket `admin_login` 10 lượt/phút/IP: lượt thứ 11 ⇒ 429, không ảnh hưởng bucket đăng nhập chat.
- [x] `tests/test_admin.py` chuyển sang đăng nhập bằng `POST /api/admin/session` (8 test `pg` hiện đăng nhập qua `/api/auth/login`); toàn bộ test `pg` xanh.
- [x] Test mới ở seam HTTP bằng `httpx.AsyncClient` + `ASGITransport`, marker `pg` như `tests/test_admin.py`.

## Comments

## Comments

16/11/2026 — xong ở nhánh `t/p9-01`.

- Ba endpoint ở `src/traffic_law_chatbot/api/admin_session.py`, router chỉ mang `require_csrf` (không có `require_admin`), include
  trước `admin.router`. Cookie `tlc_admin`, `Path=/api/admin`, `Max-Age=28800`, JWT `exp` 8 giờ; ký/đọc phiên dùng lại
  `auth._sign_session` / `auth._account_of_cookie` (không chép logic JWT).
- Fallback đã bỏ: `require_admin` đọc `auth.admin_account` (chỉ cookie quản trị). Hệ quả hợp đồng: cookie chat ⇒ **401** (trước là 403);
  403 chỉ còn khi có cookie quản trị nhưng tài khoản đã bị thu quyền giữa phiên.
- Bucket `admin_login` 10/phút/IP tách khỏi bucket `login`; thông điệp 429 nói rõ "đăng nhập quản trị".
- `tests/test_admin.py`: 8 test `pg` đăng nhập qua `POST /api/admin/session` (helper `_admin_login`); hai test đổi kỳ vọng
  401/403 theo hành vi mới (`test_khong_phai_admin_bi_chan_o_moi_endpoint`, `test_cap_va_thu_quyen_admin`).
- `tests/test_settings.py`: helper `_login` cũng chuyển sang phiên quản trị (3 test `pg` đang gọi `/api/admin/settings/*` bằng cookie chat).
- Test mới `tests/test_admin_session.py` (6 test, marker `pg`): cookie 8 giờ/path, 401/403 + không lộ tài khoản, CSRF cho `POST`/`DELETE`,
  cookie chat không mở đường quản trị, `DELETE` xoá cookie + cách ly path (kiểm cả header `Cookie` gửi tới `/api/auth/me`),
  bucket `admin_login` riêng.
- Đã kiểm mutation: trả fallback `current_account` vào `require_admin` / đổi `ADMIN_COOKIE_PATH` thành `/` / dùng chung bucket `login` /
  bỏ `throttle_admin_login` — mỗi ca làm test đỏ (12, 2, 1, 1 test).
- Không đụng `frontend/`: app quản trị ở vé 02 là nơi gọi ba endpoint này.


### Vòng 2 (16/11/2026) — claim `typ` phân biệt loại phiên

Probe của supervisor trong worktree: JWT chat và JWT quản trị dùng **cùng secret, cùng claims `{"sub","exp"}`**, nên đặt giá trị cookie
`tlc_session` vào cookie `tlc_admin` (`path=/api/admin`) vẫn `GET /api/admin/accounts` ⇒ **200**. Đổi tên cookie là qua được, bảo đảm
"phiên quản trị 8 giờ" vô hiệu với bất kỳ admin còn cookie chat 7 ngày.

- `_sign_session` thêm claim `typ` (`chat` | `admin`); `_account_of_cookie` nhận loại phiên kỳ vọng và từ chối token sai loại (xử như
  token hỏng). Vẫn đúng một hàm ký, một hàm đọc, không thêm đường mã hoá thứ hai.
- Hệ quả đã chấp nhận: token phát hành trước bản này (cả chat lẫn quản trị) không có `typ` nên bị từ chối — người dùng và admin phải đăng
  nhập lại một lần. Đợt P9 vốn đã buộc admin đăng nhập lại sau deploy.
- `path=/api/admin`, `Max-Age=28800`, bucket `admin_login` giữ nguyên.
- Test mới `test_token_cua_phien_khac_loai_bi_tu_choi`: chat token trong `tlc_admin` ⇒ 401 ở cả `GET /api/admin/session` và
  `/api/admin/accounts`; token quản trị trong `tlc_session` ⇒ `/api/auth/me` và `/api/conversations` 401; trả lại token quản trị thật ⇒ 200
  (chứng minh chỉ claim `typ` chặn).
- Mutation: bỏ `if claims.get("typ") != kind` ⇒ test đỏ (200 thay vì 401), đã hoàn nguyên bản vá.
