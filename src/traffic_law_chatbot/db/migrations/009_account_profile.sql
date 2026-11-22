-- Hồ sơ cơ bản của tài khoản chat: tên hiển thị do người dùng tự đặt.
--
-- Email là định danh đăng nhập (unique theo lower(email)) nên KHÔNG đổi ở hồ sơ:
-- đổi email là đổi luôn thứ dùng để đăng nhập và làm lệch dữ liệu đã có.
-- `display_name` NULL nghĩa là "chưa đặt tên", UI rơi về email.
--
-- Ràng buộc độ dài ở DB để dữ liệu vào bằng đường khác (script, psql) không lọt
-- tên rỗng hoặc quá dài; API cũng kiểm bằng Pydantic (max_length=40).

ALTER TABLE accounts
    ADD COLUMN IF NOT EXISTS display_name TEXT
    CHECK (display_name IS NULL OR char_length(display_name) BETWEEN 1 AND 40);
