-- Vé p8/04: nhật ký thao tác quản trị trên tài khoản (cấp/thu quyền, xoá).
--
-- `target_id` cố ý KHÔNG có khoá ngoại: dòng audit của tài khoản đã xoá phải còn.
-- Cũng không lưu email/`target_email` — audit không giữ dữ liệu cá nhân của tài khoản
-- đã xoá (ADR-0008); id + số liệu trong `detail` là đủ để truy vết.
-- `actor_id` NULL khi chính người thao tác đã bị xoá (ON DELETE SET NULL).

CREATE TABLE IF NOT EXISTS admin_audit (
    id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    actor_id   BIGINT REFERENCES accounts (id) ON DELETE SET NULL,
    action     TEXT NOT NULL CHECK (action IN (
        'grant_admin', 'revoke_admin', 'delete_account'
    )),
    target_id  BIGINT NOT NULL,
    detail     JSONB NOT NULL DEFAULT '{}',
    at         TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS admin_audit_target_at_idx
    ON admin_audit (target_id, at DESC);
