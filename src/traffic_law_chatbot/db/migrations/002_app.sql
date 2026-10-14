-- Ticket P4-03: app DB (spec P4: Tài khoản, Trace, Feedback; ADR-0005).
-- Không đụng bảng corpus. IP chỉ lưu dạng HMAC với secret server (tính ở tầng
-- ứng dụng), KHÔNG có cột IP thô.
--
-- Giữ trace 90 ngày (chưa có lịch chạy):
--   DELETE FROM traces WHERE created_at < now() - interval '90 days';
-- feedback gắn trace xoá theo (ON DELETE CASCADE).

CREATE TABLE IF NOT EXISTS accounts (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    email TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    is_admin BOOLEAN NOT NULL DEFAULT FALSE,
    locked BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
-- Email so không phân biệt hoa thường: "A@x.vn" trùng "a@x.vn".
CREATE UNIQUE INDEX IF NOT EXISTS accounts_email_key ON accounts (lower(email));

-- Hội thoại + tin nhắn chỉ cho tài khoản (guest giữ lịch sử ở trình duyệt).
CREATE TABLE IF NOT EXISTS conversations (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    account_id BIGINT NOT NULL REFERENCES accounts (id) ON DELETE CASCADE,
    title TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS conversations_account_idx
    ON conversations (account_id, updated_at DESC);

-- Mỗi lượt một dòng; tài khoản (account_id) hoặc guest (account_id NULL,
-- ip_hmac có giá trị).
CREATE TABLE IF NOT EXISTS traces (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    account_id BIGINT REFERENCES accounts (id) ON DELETE SET NULL,
    ip_hmac BYTEA,
    intent TEXT,
    status TEXT NOT NULL CHECK (status IN (
        'answer', 'answer_warning', 'refusal', 'xa_giao', 'error', 'budget'
    )),
    degraded BOOLEAN NOT NULL DEFAULT FALSE,
    cost_usd NUMERIC(12, 6) NOT NULL DEFAULT 0,
    latency_ms INTEGER NOT NULL,
    -- Phần còn lại theo spec: mã Bản corpus, biến thể, mã băm cấu hình/prompt,
    -- câu thô, đầu ra analyzer, Evidence.trace, chunk, các lần sinh + kiểm,
    -- token/chi phí từng lần gọi, độ trễ từng bước, cờ cost_unknown.
    detail JSONB NOT NULL DEFAULT '{}'
);
-- Truy vấn trace luôn kèm mốc thời gian (thống kê theo cửa sổ), nên index
-- ghép (cột lọc, created_at) phục vụ cả lọc lẫn sắp xếp.
CREATE INDEX IF NOT EXISTS traces_created_idx ON traces (created_at);
CREATE INDEX IF NOT EXISTS traces_ip_hmac_created_idx
    ON traces (ip_hmac, created_at);
CREATE INDEX IF NOT EXISTS traces_account_created_idx
    ON traces (account_id, created_at);
CREATE INDEX IF NOT EXISTS traces_status_created_idx
    ON traces (status, created_at);

CREATE TABLE IF NOT EXISTS messages (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    conversation_id BIGINT NOT NULL
        REFERENCES conversations (id) ON DELETE CASCADE,
    role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content TEXT NOT NULL,
    -- Câu trả lời nối về trace của lượt; trace bị xoá sau 90 ngày thì giữ tin.
    trace_id BIGINT REFERENCES traces (id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS messages_conversation_idx
    ON messages (conversation_id, id);

CREATE TABLE IF NOT EXISTS feedback (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    trace_id BIGINT NOT NULL REFERENCES traces (id) ON DELETE CASCADE,
    rating SMALLINT NOT NULL CHECK (rating IN (-1, 1)),
    note TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS feedback_trace_idx ON feedback (trace_id);
