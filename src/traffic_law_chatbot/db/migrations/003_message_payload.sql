-- Ticket P4-09: tin trả lời của tài khoản giữ payload SSE (bằng chứng, trạng thái,
-- lỗi kiểm trích dẫn) để mở lại hội thoại vẫn bấm được [n] như lúc vừa trả lời.
ALTER TABLE messages ADD COLUMN IF NOT EXISTS payload JSONB;
