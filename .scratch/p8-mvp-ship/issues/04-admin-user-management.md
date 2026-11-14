# 04: Webadmin quản lý người dùng (worktree 2)

**Type:** task · **Status:** resolved (14/11/2026, merge `08dc031`, PR #6) · **Blocked by:** 03 · **Chạy trên:** Arch · **PR:** `p8/04-admin-users`

## What to build

Mở rộng trang admin đã có (list/khoá/mật khẩu tạm) thêm đúng phần còn thiếu cho MVP:

- **Cấp/thu `is_admin`**: không cho tự thu quyền mình; không cho thu quyền admin **cuối cùng**.
- **Xoá tài khoản**: một transaction — ẩn danh hoá trace (giữ câu hỏi nhưng `account_id = NULL`), xoá conversations (messages CASCADE), xoá account. Ghi audit.
- **Usage/cost 30 ngày theo tài khoản**: số lượt, `sum(cost_usd)`, trạng thái cuối, lần hoạt động cuối. Endpoint + cột trong tab Tài khoản.
- **CSRF** cho mọi endpoint ghi của admin: yêu cầu header `X-Requested-With: XMLHttpRequest`; frontend `lib/admin.ts` gửi kèm.
- **Không** làm: hạn mức riêng từng user, tìm kiếm/phân trang (đã cắt — dùng SQL).

## Vùng file sở hữu

`api/admin.py` (phần accounts, trừ settings của vé 03), `db/app.py` (helper query), `frontend/src/components/AdminView.tsx` (tab Tài khoản), `frontend/src/lib/admin.ts`, `tests/test_admin.py`. Nếu cần migration mới thì `005_admin_users.sql` (chỉ khi thật cần; thêm cột/index).

## Tiêu chí

- [ ] Test đỏ-trước: cấp admin ⇒ tài khoản đó vào được `/api/admin`; thu admin ⇒ 403; thu admin cuối cùng ⇒ 400; tự thu ⇒ 400.
- [ ] Xoá account: trace còn, `account_id IS NULL`; conversations/messages của account mất; audit có dòng. Thêm test cho `?purge_questions=true`: `cau_hoi_tho` của account đó bị xoá.
- [ ] Usage 30 ngày trả đúng số cho một account có 2 trace seed; account không có trace ⇒ 0/0.
- [ ] Thiếu header CSRF trên POST khoá/xoá/cấp quyền ⇒ 403; có header ⇒ 200.
- [ ] UI: tab Tài khoản có nút cấp/thu quyền, xoá (có xác nhận), cột lượt/chi phí; không còn `alert`.
- [ ] `uv run --extra dev pytest tests/test_admin.py tests/test_auth.py -q` xanh; `ruff` sạch; `npm run build` + `npm test` xanh.


## Answer

Đã merge `08dc031` (PR #6, rebase, 14/11/2026). Nội dung: cấp/thu `is_admin` (chặn tự thu + admin cuối, khoá dòng `FOR UPDATE`), xoá account một transaction (trace giữ + `account_id=NULL`, conversations/messages mất, audit `admin_audit`, `?purge_questions`), `GET /api/admin/usage` 30 ngày, `require_csrf` ở cấp router cho mọi lệnh ghi admin, UI tab Tài khoản (cấp/thu, xoá có xác nhận tại chỗ + tuỳ chọn purge, cột lượt/chi phí/hoạt động cuối). Migration `005_admin_users.sql` chỉ thêm `admin_audit`; không lưu email trong audit (ADR-0008).

Supervisor kiểm lại: `pytest tests/test_admin.py tests/test_auth.py tests/test_settings.py -q` ⇒ **34 passed**; `ruff check` 4 tệp vé sạch; `npm test` **14 passed**, `npm run build` xanh. PR head `63772db` rebase trên `4ec1383` (có 05).

Quyết định đã chốt: (1) **giữ** chặn tự xoá tài khoản đang đăng nhập (400) — đồng bộ với không tự thu quyền/tự khoá; (2) audit cả grant/revoke cùng bảng `admin_audit`, không lưu email; (3) ticket được cập nhật ở checkout chính (worktree không thấy file `.scratch`).

Chưa kiểm: UI trong trình duyệt thật (mới `tsc`/vite build) và test tương tác nút (repo không có `@testing-library`). Full suite còn 1 fail `test_retriever.py::test_rj_...` gọi OpenRouter thật — đã kiểm fail y hệt trên base, thuộc nợ vé 08 (venv `--extra embed` + key), không do 04.
