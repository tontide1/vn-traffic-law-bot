# 09: Phân vai quản trị super_admin toàn quyền và admin chỉ đọc

**Type:** task
**Status:** done (17/11/2026)
**Blocked by:** 08
**Chạy trên:** không cần GPU.

## What to build

Thêm vai quản trị thứ hai: `super_admin` toàn quyền, `admin` chỉ đọc (xem tài khoản, trace, feedback, chi phí; không có thao tác ghi). Chặn quyền tại Server (HTTP 403) trên 5 endpoint ghi nhạy cảm (`POST /accounts/{id}/admin`, `DELETE /accounts/{id}`, `POST /accounts/{id}/lock`, `POST /accounts/{id}/password`, `PUT /settings/openrouter-key`).

Đồng thời đóng nợ a11y `R1` (`K11-6`): dòng của chính admin đang đăng nhập ẩn hoàn toàn các nút không dùng được (Thu quyền, Khoá, Xoá) thay vì disable kèm `sr-only`.

## Tiêu chí

- [x] Migration `006_admin_roles.sql` thêm cột `role TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('user','admin','super_admin'))` và backfill `role = 'super_admin'` cho mọi tài khoản `is_admin = TRUE`.
- [x] `is_admin` giữ nguyên nghĩa "được vào khu quản trị" (tương thích 37 vị trí), đảm bảo bất biến `role <> 'user' ⇔ is_admin` tại `db.app.set_admin` / `upsert_admin`.
- [x] Server FastAPI (`api/admin.py`): dependency `require_super_admin` trả HTTP 403 cho vai `admin` ở đúng 5 endpoint ghi; các endpoint đọc (`GET`) giữ nguyên 200 cho cả 2 vai.
- [x] Luật tự bảo vệ: không tự hạ vai/thu quyền/khoá/xoá chính mình; không thu hạ `super_admin` cuối cùng (chặn HTTP 400 có `FOR UPDATE`).
- [x] `scripts/seed_admin.py` tạo `super_admin`.
- [x] UI (`frontend/src/admin/components/AdminTabs.tsx`): vai `admin` thường không thấy các nút ghi và không thấy form lưu khoá mới; vai `super_admin` thấy select "Vai" (`admin` ↔ `super_admin`); dòng chính mình ẩn nút không dùng được (đóng R1/K11-6).
- [x] ADR-0034 (`docs/adr/0034-admin-roles.md`) ghi nhận quyết định và lựa chọn `admin_audit`.
- [x] `deploy/README.md` bổ sung câu lệnh SQL cửa thoát khẩn cấp để nâng `super_admin`.
- [x] `TODO.md` tick `K11-6`; ghi chú 1 dòng vào `.scratch/APPROVAL-2026-11-16.md` mục nợ R1.

## Comments

### 17/11/2026 — Hoàn thành triển khai và kiểm chứng

**Bằng chứng kiểm chứng:**
1. **Linter & Typecheck**:
   - `uv run --extra dev ruff check .` → All checks passed!
   - `cd frontend && npx tsc --noEmit` → exit 0.
   - `cd frontend && npm run build` → build chat & admin thành công sạch sẽ.

2. **Backend Unit & Integration Test trên Postgres thật**:
   - `uv run --extra dev pytest -q -m pg tests/test_admin.py` → 11 passed in 4.14s.
   - `uv run --extra dev pytest -q -m pg` → 60 passed, 1112 deselected in 34.12s.
   - Kiểm tra migration 006 trên DB thật: backfill đúng `super_admin` cho tài khoản `is_admin = TRUE`, `user` cho tài khoản thường.

3. **Frontend Test**:
   - `cd frontend && npx vitest run` → 9 test files passed (40 tests passed).
   - Kiểm tra các trường hợp: ẩn nút trên dòng của mình (đóng R1), `super_admin` thấy select Vai và đổi vai được, `admin` chỉ đọc không thấy nút ghi và form cấu hình.

4. **Mutation testing**:
   - Thay `require_super_admin` bằng `require_admin` tại endpoint `POST /accounts/{id}/lock` (`src/traffic_law_chatbot/api/admin.py:233`).
   - Chạy `uv run --extra dev pytest -q -m pg tests/test_admin.py` → Test quyền lập tức **ĐỎ**:
     `AssertionError: Reader phải nhận 403 ở POST /api/admin/accounts/2499/lock, nhận: 200`.
   - Khôi phục `require_super_admin` → Test lập tức **XANH** (11/11 passed).

### 18/11/2026 — Reviewer Round 1 & Round 2 (Đóng F1-F7 và ghi nhận Known Gaps)

1. **Đóng các finding F1-F7 qua Reviewer Round 1 & Round 2**:
   - **F1**: API session trả trường `role`; UI chuyển mặc định an toàn `role = "admin"` (fail-safe), loại bỏ nguy cơ flash nút ghi/lộ form cấu hình.
   - **F2**: Guard `FOR UPDATE` và lệnh ghi (`delete_account`, `set_locked`) được gộp vào CÙNG transaction.
   - **F3**: Sửa comment migration 006 làm rõ câu lệnh UPDATE chỉ chạy 1 lần duy nhất khi migrate.
   - **F4**: `db_app.create_account` hỗ trợ `role` bảo toàn bất biến `role <> 'user' <=> is_admin`.
   - **F5**: Canh test assert detail `cuối cùng`, mutation testing ĐỎ/XANH rõ ràng; viết lại test migration 006 chạy `migrate.migrate(conn)` thật trên PostgreSQL.
   - **F6+F7**: Dọn dẹp dead code `SELF_WHY` và comment sr-only/aria-disabled đã chết.

2. **Known Gaps (3 khoảng trống đã ghi nhận)**:
   - (1) Race condition khi hai super_admin cùng xoá/khoá nhau đồng thời: hiện KHÔNG có test tái hiện tự động (do cần 2 connection chạy đồng thời) — tính an toàn được chứng minh bằng đọc code (khoá dòng `FOR UPDATE` trong cùng transaction với lệnh ghi).
   - (2) Test migration (`test_migration_006_backfill_role_va_default_user`) đột biến schema DB chung (`ALTER TABLE accounts DROP COLUMN role`), chấp nhận được do repo chạy test tuần tự (không cài `pytest-xdist`), sẽ phá nhau nếu sau này bật chạy test song song.
   - (3) Round 2 reviewer đã verdict pass, toàn bộ F1-F7 đã đóng hoàn chỉnh.
