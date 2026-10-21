# 09: Tài khoản: đăng ký, đăng nhập JWT cookie httpOnly, lịch sử server, đổi mật khẩu

**What to build:** Đăng ký mở (email + mật khẩu, không xác minh email), đăng nhập/đăng xuất, JWT trong **cookie httpOnly**; hội thoại và tin nhắn của tài khoản lưu PG và hiện ở sidebar (nhóm theo ngày); lịch sử 6 lượt lấy từ PG; hạn mức tài khoản 100 câu/ngày (env); "Cài đặt": đổi mật khẩu, đăng xuất. Lệnh CLI seed tạo admin. Không đồng bộ lịch sử guest khi đăng nhập. Thư viện JWT/băm mật khẩu tra ctx7, pin `uv.lock`. **Cắt được (bước 4)**: khi cắt, UI hiện "(SẮP CÓ)".

**Đọc trước:** [spec](../spec.md), `CONTEXT.md`, spec (Tài khoản và admin), ADR-0005.

**Chạy trên:** Ubuntu (marker `pg`).

**Blocked by:** 03, 07, 08

**Status:** done (21/10/2026, Ubuntu, PG thật + LLM giả)

- [x] Test: đăng ký/đăng nhập/đổi mật khẩu; cookie httpOnly; tài khoản bị khoá không đăng nhập được; hạn mức tài khoản
- [x] Lịch sử tài khoản lấy từ PG, không từ client
- [x] Lệnh seed admin chạy được
- [x] `ruff check` sạch

## Comments

### 21/10/2026 — Làm trên Ubuntu

- Backend: `api/auth.py` (router `/api/auth/{register,login,logout,me,password}`, `/api/conversations[/{id}]`). JWT HS256
  bằng **PyJWT 2.15.1** (tra ctx7, pin `uv.lock`), cookie `tlc_session` httpOnly + `Secure` (`COOKIE_SECURE`, mặc định bật;
  localhost vẫn chạy) + `SameSite=Lax`, hạn 7 ngày. Băm mật khẩu bằng `hashlib.scrypt` (stdlib, không thêm dependency).
  `JWT_SECRET` thiếu ⇒ khoá ngẫu nhiên theo tiến trình (đăng nhập mất khi restart, không ký bằng khoá đoán được).
  Tài khoản bị khoá: không đăng nhập (403) và cookie cũ mất hiệu lực ngay (khoá kiểm mỗi request).
- `/api/chat`: tài khoản thay hạn mức IP bằng `ACCOUNT_DAILY_LIMIT` (mặc định 100/ngày, đếm `traces` từ 0 giờ giờ VN); lịch
  sử 6 lượt lấy từ PG (bỏ `history` client gửi); mỗi lượt ghi `messages` kèm `payload` = các sự kiện SSE (migration
  `003_message_payload.sql`) để UI phát lại khi mở hội thoại cũ (bấm được `[n]`); `done` thêm `conversation_id` (spec bảng
  hợp đồng SSE đã sửa). Lifespan tự chạy `migrate`.
- Seed: `uv run python scripts/seed_admin.py --email …` (mật khẩu từ `ADMIN_PASSWORD` hoặc hỏi 2 lần; tạo hoặc nâng
  tài khoản sẵn có lên admin; không in lỗi pydantic vì nó kèm mật khẩu).
- Frontend: modal Đăng nhập/Đăng ký, "Cài đặt" (đổi mật khẩu, đăng xuất); sidebar lấy hội thoại từ server khi đăng nhập,
  lịch sử khách ở localStorage giữ nguyên, không đồng bộ. Thông báo 429 đổi chữ cho đúng cả guest (giờ) lẫn tài khoản (ngày).
- Kiểm: `tests/test_auth.py` 4 passed (PG thật); đột biến "tài khoản dùng history client" ⇒ test lịch sử đỏ.
  `test_api_sse` + `test_db_app` + `test_auth` xanh; `ruff check .` sạch; frontend `tsc --noEmit` sạch, `vitest run` 12 passed.
  Chạy UI thật bằng Playwright (backend thử: retriever chế độ hạn chế + LLM giả, PG thật): đăng ký → hỏi 2 câu → reload ⇒
  phiên còn, hội thoại + trích dẫn dựng lại từ PG (`screenshots/p4-09/01`), đổi mật khẩu (`02`), đăng xuất về khách.
  Dữ liệu thử đã xoá khỏi DB dev.
- Chưa làm (ngoài phạm vi): đổi mật khẩu không thu hồi phiên khác đang mở (JWT không trạng thái, hết hạn sau 7 ngày);
  trang admin dùng `is_admin` là ticket 10.
