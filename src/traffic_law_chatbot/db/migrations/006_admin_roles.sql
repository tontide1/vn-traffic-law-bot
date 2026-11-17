-- Vé p9/09: Thêm vai trò quản trị (super_admin toàn quyền, admin chỉ đọc) — ADR-0034.
--
-- `role` là nguồn sự thật cho quyền GHI:
--   - 'user': người dùng thường (is_admin = FALSE)
--   - 'admin': quản trị viên chỉ đọc (is_admin = TRUE, xem được /admin nhưng không được ghi)
--   - 'super_admin': quản trị viên toàn quyền (is_admin = TRUE, được thực hiện mọi lệnh ghi)
--
-- `is_admin` giữ nguyên nghĩa: "được vào khu quản trị" (37 chỗ đang dùng).
-- Đảm bảo đồng bộ: role <> 'user' <=> is_admin.

ALTER TABLE accounts
    ADD COLUMN IF NOT EXISTS role TEXT NOT NULL DEFAULT 'user'
    CHECK (role IN ('user', 'admin', 'super_admin'));

-- Backfill: mọi tài khoản is_admin = true hiện có nâng thành super_admin
-- để không tự mất quyền ghi sau khi deploy bản mới.
-- LƯU Ý: Câu lệnh này chỉ chạy MỘT LẦN khi áp dụng migration 006 (db/migrate.py ghi nhận
-- version vào schema_migrations và bỏ qua các lần sau). Nếu về sau dữ liệu bị lệch bất biến
-- (do thao tác ngoài luồng) thì migration KHÔNG tự sửa lại; khi đó phải chạy câu lệnh SQL
-- cửa thoát khẩn cấp được hướng dẫn trong deploy/README.md.
UPDATE accounts
    SET role = 'super_admin'
    WHERE is_admin = TRUE AND role = 'user';
