---
status: accepted
date: 2026-11-17
---

# Phân vai quản trị `super_admin` toàn quyền và `admin` chỉ đọc

## Bối cảnh

Trước P9, hệ thống chỉ có một cờ boolean `is_admin` trong bảng `accounts`. Mọi tài khoản có `is_admin = TRUE` đều có toàn quyền trên toàn bộ các endpoint thuộc `/api/admin`, bao gồm các thao tác ghi nhạy cảm: cấp/thu quyền quản trị, khoá tài khoản, xoá tài khoản (ẩn danh hoá trace), đặt mật khẩu tạm, và cập nhật khoá OpenRouter lưu trong cơ sở dữ liệu (`PUT /api/admin/settings/openrouter-key`).

Mô hình đơn vai này tiềm ẩn rủi ro khi cần cấp quyền truy cập khu vực quản trị cho nhân sự kiểm tra chất lượng (xem traces, feedback, thống kê chi phí và sử dụng) mà không muốn cho phép họ thay đổi cấu hình hệ thống hay can thiệp vào tài khoản khác.

## Quyết định

1. **Hai vai quản trị**:
   - `super_admin`: toàn quyền quản trị, thực hiện được mọi thao tác đọc và ghi.
   - `admin`: quản trị viên chỉ đọc (read-only), chỉ được xem tài khoản, traces, feedback, báo cáo chi phí và trạng thái cấu hình; không có bất kỳ quyền ghi nào.
   - Tài khoản thông thường có vai `role = 'user'` (`is_admin = FALSE`).

2. **Chặn ở tầng Server (Server-enforced)**:
   - Thêm dependency `require_super_admin` trong FastAPI (`src/traffic_law_chatbot/api/admin.py`), kế thừa từ `require_admin`.
   - Trả HTTP 403 Forbidden cho vai `admin` ở đúng 5 endpoint ghi:
     1. `POST /api/admin/accounts/{id}/admin` (thay đổi vai trò / cấp thu quyền)
     2. `DELETE /api/admin/accounts/{id}` (xoá tài khoản)
     3. `POST /api/admin/accounts/{id}/lock` (khoá / mở khoá tài khoản)
     4. `POST /api/admin/accounts/{id}/password` (đặt mật khẩu tạm)
     5. `PUT /api/admin/settings/openrouter-key` (cập nhật khoá LLM)
   - Mọi endpoint đọc (`GET`) giữ nguyên cho cả `admin` và `super_admin`.

3. **Cơ sở dữ liệu & migration `006_admin_roles.sql`**:
   - Thêm cột `role TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'admin', 'super_admin'))` vào bảng `accounts`.
   - Backfill `role = 'super_admin'` cho mọi tài khoản đang có `is_admin = TRUE` để không bị mất quyền ghi sau deploy.
   - Giữ nguyên cờ `is_admin` với ngữ nghĩa "được vào khu quản trị `/admin/`" để tương thích với 37 vị trí đang sử dụng.
   - Đảm bảo bất biến `role <> 'user' ⇔ is_admin` tập trung tại một nơi (`db.app.set_admin` và `db.app.upsert_admin`).

4. **Luật tự bảo vệ**:
   - Quản trị viên không được tự hạ vai hoặc tự thu quyền của chính mình.
   - Quản trị viên không được tự khoá hoặc tự xoá tài khoản đang đăng nhập.
   - Chặn ở server (trả HTTP 400 Bad Request) mọi hành động hạ vai, thu quyền, khoá hoặc xoá `super_admin` cuối cùng của hệ thống. Kiểm tra bằng `FOR UPDATE` trong transaction để chống race condition.

5. **Nhật ký thao tác quản trị (`admin_audit`)**:
   - Giữ nguyên ràng buộc action của bảng `admin_audit` (migration `005`: `grant_admin`, `revoke_admin`, `delete_account`).
   - Các thao tác thay đổi vai trò sử dụng `grant_admin` / `revoke_admin` kèm chi tiết `{"old_role": ..., "new_role": ...}` trong trường `detail` JSONB, tránh việc phải `ALTER` drop/add CHECK constraint với tên tự sinh của PostgreSQL trong migration `006`.

6. **Giao diện quản trị (`frontend/src/admin/components/AdminTabs.tsx`)**:
   - Tài khoản vai `admin` thường không thấy các nút thao tác ghi (Thu quyền, Cấp quyền, Khoá, Mở khoá, Xoá, Đặt mật khẩu tạm) và không thấy form lưu khoá mới ở tab Cấu hình.
   - Tài khoản `super_admin` thấy select "Vai" (`admin` ↔ `super_admin`) trên các tài khoản quản trị khác.
   - Trên dòng của chính mình: ẩn hoàn toàn các nút không dùng được (Thu quyền, Khoá, Xoá) thay vì để `disabled`/`aria-disabled` kèm `sr-only`, giải quyết triệt để nợ a11y `R1` (ticket `K11-6`).

## Hệ quả

- **Phân tách trách nhiệm rõ ràng**: Cho phép cấp tài khoản kiểm tra hệ thống mà không lo ngại rủi ro thao tác nhầm trên cấu hình và dữ liệu người dùng.
- **Hệ quả khi mất `super_admin`**: Nếu hệ thống vô tình mất toàn bộ `super_admin` (ví dụ do lỗi dữ liệu hoặc thao tác ngoài luồng), API quản trị sẽ chặn mọi thao tác ghi. Khi đó, cửa thoát bắt buộc phải thực hiện trực tiếp ở tầng hạ tầng bằng câu lệnh SQL cập nhật trong PostgreSQL (ghi rõ trong `deploy/README.md`) hoặc chạy script `scripts/seed_admin.py --email <email>`.
- **Tương thích ngược**: Không làm thay đổi cấu trúc phiên JWT, cookie `tlc_admin_session` hay các luồng đăng nhập quản trị hiện hữu.
