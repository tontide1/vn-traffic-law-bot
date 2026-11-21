-- Tìm kiếm hội thoại không phân biệt dấu tiếng Việt.
--
-- `unaccent` của contrib là cùng phép biến đổi với `retrieval/fold.py` (NFD + bỏ dấu +
-- đ→d), nên gõ "khong doi mu" khớp "không đội mũ". KHÔNG thêm index trigram: quy mô
-- mỗi tài khoản còn nhỏ và truy vấn đã lọc theo `account_id`; chỉ thêm
-- `pg_trgm` + GIN (cần wrapper IMMUTABLE vì `unaccent()` là STABLE) khi EXPLAIN
-- ANALYZE trên dữ liệu thật cho thấy seq scan thành điểm nghẽn.
CREATE EXTENSION IF NOT EXISTS unaccent;
