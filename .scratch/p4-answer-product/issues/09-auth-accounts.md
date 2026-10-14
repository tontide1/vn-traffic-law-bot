# 09: Tài khoản: đăng ký, đăng nhập JWT cookie httpOnly, lịch sử server, đổi mật khẩu

**What to build:** Đăng ký mở (email + mật khẩu, không xác minh email), đăng nhập/đăng xuất, JWT trong **cookie httpOnly**; hội thoại và tin nhắn của tài khoản lưu PG và hiện ở sidebar (nhóm theo ngày); lịch sử 6 lượt lấy từ PG; hạn mức tài khoản 100 câu/ngày (env); "Cài đặt": đổi mật khẩu, đăng xuất. Lệnh CLI seed tạo admin. Không đồng bộ lịch sử guest khi đăng nhập. Thư viện JWT/băm mật khẩu tra ctx7, pin `uv.lock`. **Cắt được (bước 4)**: khi cắt, UI hiện "(SẮP CÓ)".

**Đọc trước:** [spec](../spec.md), `CONTEXT.md`, spec (Tài khoản và admin), ADR-0005.

**Chạy trên:** Ubuntu (marker `pg`).

**Blocked by:** 03, 07, 08

**Status:** ready-for-agent

- [ ] Test: đăng ký/đăng nhập/đổi mật khẩu; cookie httpOnly; tài khoản bị khoá không đăng nhập được; hạn mức tài khoản
- [ ] Lịch sử tài khoản lấy từ PG, không từ client
- [ ] Lệnh seed admin chạy được
- [ ] `ruff check` sạch

## Comments
