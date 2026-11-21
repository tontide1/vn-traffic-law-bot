-- Báo lỗi trích dẫn: dùng CHUNG bảng `feedback` với đánh giá 👍/👎.
--
-- Một bảng cho cả hai loại vì cùng gắn vào `trace_id`, cùng hiện ở tab Feedback của
-- admin; `kind` phân biệt. `rating` cho phép NULL vì báo lỗi trích dẫn không phải đánh
-- giá hài lòng/không hài lòng; CHECK cũ `rating IN (-1, 1)` vẫn đúng khi giá trị NULL.
--
-- `address` là địa chỉ pháp lý do server chép từ evidence của trace (không tin client),
-- để admin đọc được báo lỗi mà không phải mở trace JSON.

ALTER TABLE feedback
    ALTER COLUMN rating DROP NOT NULL;

ALTER TABLE feedback
    ADD COLUMN IF NOT EXISTS kind TEXT NOT NULL DEFAULT 'rating'
    CHECK (kind IN ('rating', 'citation'));

ALTER TABLE feedback
    ADD COLUMN IF NOT EXISTS chunk_id TEXT,
    ADD COLUMN IF NOT EXISTS reason TEXT
        CHECK (
            reason IS NULL
            OR reason IN ('sai_so_hieu', 'sai_dieu_khoan', 'noi_dung_lech', 'het_hieu_luc')
        ),
    ADD COLUMN IF NOT EXISTS address TEXT;

-- Mỗi lượt chỉ báo lỗi một lần cho một trích dẫn: người dùng bấm lại không sinh dòng mới.
CREATE UNIQUE INDEX IF NOT EXISTS feedback_citation_once_idx
    ON feedback (trace_id, chunk_id)
    WHERE kind = 'citation';
