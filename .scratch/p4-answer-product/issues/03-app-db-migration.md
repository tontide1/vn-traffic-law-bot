# 03: Migration 002: tài khoản, hội thoại, tin nhắn, trace, feedback

**What to build:** `src/traffic_law_chatbot/db/migrations/002_app.sql` theo cơ chế migrate hiện có (`db/migrate.py`). Bảng: tài khoản (email, hash mật khẩu, vai trò admin, khoá), hội thoại + tin nhắn (chỉ cho tài khoản), **trace** (mỗi lượt một dòng; cột có index: thời điểm, tài khoản hoặc guest, ý định, trạng thái cuối `answer`/`answer_warning`/`refusal`/`xa_giao`/`error`/`budget`, cờ chế độ hạn chế, chi phí, độ trễ tổng; cột JSONB cho phần còn lại theo spec), feedback (👍/👎 + ghi chú, gắn `trace_id`). IP chỉ lưu dạng **HMAC với secret server** (cột riêng, không IP thô). Truy vấn ghi/đọc tối thiểu cho các ticket sau.

**Đọc trước:** [spec](../spec.md), `CONTEXT.md`, spec (Trace, Feedback, Tài khoản), ADR-0005.

**Chạy trên:** Ubuntu (PG đã chạy, marker `pg`).

**Blocked by:** —

**Status:** ready-for-agent

- [ ] Migration chạy lên DB đã có corpus mà không đụng bảng corpus; chạy lại không lỗi
- [ ] Test `pg`: ghi một trace đủ trường bắt buộc rồi đọc lại; feedback gắn trace; email trùng bị từ chối
- [ ] Không có cột IP thô
- [ ] Ghi rõ cách xoá trace quá 90 ngày (một câu SQL/lệnh, chưa cần lịch chạy)
- [ ] `ruff check` sạch

## Comments
