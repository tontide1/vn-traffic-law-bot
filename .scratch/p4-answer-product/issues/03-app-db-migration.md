# 03: Migration 002: tài khoản, hội thoại, tin nhắn, trace, feedback

**What to build:** `src/traffic_law_chatbot/db/migrations/002_app.sql` theo cơ chế migrate hiện có (`db/migrate.py`). Bảng: tài khoản (email, hash mật khẩu, vai trò admin, khoá), hội thoại + tin nhắn (chỉ cho tài khoản), **trace** (mỗi lượt một dòng; cột có index: thời điểm, tài khoản hoặc guest, ý định, trạng thái cuối `answer`/`answer_warning`/`refusal`/`xa_giao`/`error`/`budget`, cờ chế độ hạn chế, chi phí, độ trễ tổng; cột JSONB cho phần còn lại theo spec), feedback (👍/👎 + ghi chú, gắn `trace_id`). IP chỉ lưu dạng **HMAC với secret server** (cột riêng, không IP thô). Truy vấn ghi/đọc tối thiểu cho các ticket sau.

**Đọc trước:** [spec](../spec.md), `CONTEXT.md`, spec (Trace, Feedback, Tài khoản), ADR-0005.

**Chạy trên:** Ubuntu (PG đã chạy, marker `pg`).

**Blocked by:** —

**Status:** done (14/10/2026, pi `wA:p3`; code do agent trước viết, phiên này chỉnh index + áp lại + xác minh)

- [x] Migration chạy lên DB đã có corpus mà không đụng bảng corpus; chạy lại không lỗi (**ĐÃ KIỂM:** `DROP TABLE feedback, messages, conversations, traces, accounts CASCADE` + `DELETE FROM schema_migrations WHERE version='002_app'` rồi `migrate(conn)` → `applied: ['002_app']`; `provisions` vẫn 32040 trước/sau; `test_migration_keeps_corpus_and_rerun_is_noop` khẳng định `migrate(conn) == []` khi chạy lần hai và số dòng bảng corpus không đổi.)
- [x] Test `pg`: ghi một trace đủ trường bắt buộc rồi đọc lại; feedback gắn trace; email trùng bị từ chối (**ĐÃ KIỂM:** `tests/test_db_app.py` — `test_trace_roundtrip_with_feedback` (đủ 8 cột + `detail` JSONB, đọc lại khớp từng trường, `status='ok'` ném `CheckViolation`), `test_duplicate_email_rejected_case_insensitive` (`A@Example.vn` trùng `a@example.vn` → `UniqueViolation`).)
- [x] Không có cột IP thô (**ĐÃ KIỂM:** `test_no_raw_ip_column` — cột chứa `ip` trong 5 bảng app chỉ có `('traces','ip_hmac')`, không cột `inet`/`cidr`.)
- [x] Ghi rõ cách xoá trace quá 90 ngày (một câu SQL/lệnh, chưa cần lịch chạy) (**ĐÃ KIỂM:** xem Comments; cũng nằm ở đầu `002_app.sql`.)
- [x] `ruff check` sạch (**ĐÃ KIỂM:** `uv run ruff check` → `All checks passed!`; `uv run ruff format --check src/traffic_law_chatbot/db/app.py tests/test_db_app.py` → `2 files already formatted`.)

## Comments

### 14/10/2026 — pi `wA:p3` (Ubuntu, test nhắm đích)

**Schema (migration `002_app`)**

| Bảng | Cột | Ràng buộc/index |
|---|---|---|
| `accounts` | `id`, `email`, `password_hash`, `is_admin`, `locked`, `created_at` | unique `lower(email)` → `accounts_email_key` |
| `conversations` | `id`, `account_id` → accounts, `title`, `created_at`, `updated_at` | `(account_id, updated_at DESC)` |
| `messages` | `id`, `conversation_id` → conversations, `role` ∈ user/assistant, `content`, `trace_id` → traces, `created_at` | `(conversation_id, id)` |
| `traces` | `id`, `created_at`, `account_id` → accounts (`ON DELETE SET NULL`), `ip_hmac BYTEA`, `intent`, `status`, `degraded`, `cost_usd NUMERIC(12,6)`, `latency_ms`, `detail JSONB` | `status` ∈ answer/answer_warning/refusal/xa_giao/error/budget |
| `feedback` | `id`, `trace_id` → traces (`ON DELETE CASCADE`), `rating` ∈ -1/1, `note`, `created_at` | `feedback_trace_idx` |

- Xoá chủ sở hữu: account xoá → conversations/messages cascade; trace **giữ lại** (`account_id` = NULL) để đếm thống kê; trace xoá → feedback cascade, `messages.trace_id` = NULL.
- **Index `traces` (4, thay 8 index đơn cũ)**: `traces_created_idx (created_at)`, `traces_ip_hmac_created_idx (ip_hmac, created_at)`, `traces_account_created_idx (account_id, created_at)`, `traces_status_created_idx (status, created_at)`. Bỏ index đơn `degraded`/`cost_usd`/`latency_ms`/`intent` (truy vấn thống kê luôn có cửa sổ thời gian nên ghép là đủ; cột lọc dùng chung index ghép).
- **IP thô không tồn tại**: chỉ `ip_hmac BYTEA`. Secret HMAC tên biến **`GUEST_IP_SECRET`** (code đọc ở `api/config.py:83-96`; tên `IP_HMAC_SECRET` trong bản nháp đầu là sai, sửa 18/10/2026), đã có trong `.env.example`; hash ở tầng ứng dụng, `db/app.py` không bao giờ nhận IP thô.

**Xoá trace quá 90 ngày** (một câu, chưa cần lịch chạy):

```sql
DELETE FROM traces WHERE created_at < now() - interval '90 days';
```

(Feedback xoá theo nhờ `ON DELETE CASCADE`; tin nhắn vẫn còn, chỉ mất `trace_id`.)

**Chạy lại trên DB dev** (chỉ bảng app, không đụng corpus):

```sql
DROP TABLE IF EXISTS feedback, messages, conversations, traces, accounts CASCADE;
DELETE FROM schema_migrations WHERE version = '002_app';
```

**Lệnh đã chạy**

- `set -a; . ./.env; set +a; uv run pytest -q -m pg tests/test_db_app.py` → `4 passed in 0.47s`.
- `uv run ruff check` → `All checks passed!`.
- `uv run ruff format --check` trên 2 tệp của ticket → `2 files already formatted` (toàn repo còn 29 tệp khác chưa format — việc của phiên khác, không đụng).
- `pg_indexes` trên `traces` sau khi áp lại: `traces_pkey`, `traces_created_idx`, `traces_ip_hmac_created_idx`, `traces_account_created_idx`, `traces_status_created_idx`.
