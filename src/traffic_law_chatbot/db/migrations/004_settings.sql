-- Vé p8/03: cấu hình lúc chạy (spec P8 §1).
--
-- Khoá bí mật nằm trong PG dưới dạng đã mã hoá Fernet bằng khoá chủ `SETTINGS_KEY`
-- (env). Không lưu plaintext, không ghi vào env của tiến trình (tránh lọt /proc và
-- `docker inspect`). `version` tăng mỗi lần ghi để tầng ứng dụng biết phải dựng lại
-- đối tượng đã đọc khoá (JevGate) mà không cần restart.

CREATE TABLE IF NOT EXISTS app_settings (
    key         TEXT PRIMARY KEY,
    value_enc   BYTEA NOT NULL,
    version     BIGINT NOT NULL DEFAULT 1,
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_by  BIGINT REFERENCES accounts (id) ON DELETE SET NULL
);

-- Nhật ký ai đổi khoá nào, lúc nào, ở version nào. `actor_id` NULL khi tài khoản đã bị
-- xoá (giữ dấu vết đổi khoá).
CREATE TABLE IF NOT EXISTS settings_audit (
    id        BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    key       TEXT NOT NULL,
    actor_id  BIGINT REFERENCES accounts (id) ON DELETE SET NULL,
    action    TEXT NOT NULL CHECK (action IN ('set', 'clear')),
    version   BIGINT NOT NULL,
    at        TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS settings_audit_key_at_idx
    ON settings_audit (key, at DESC);
