# 10: Trang admin: tài khoản, trace, feedback, chi phí theo ngày

**What to build:** Chỉ admin truy cập. Tài khoản (khoá, đặt mật khẩu tạm); trace (danh sách, lọc theo trạng thái cuối, xem JSONB); feedback; chi phí theo ngày. **Cắt theo thứ tự**: phần feedback/chi phí trước (xem bằng SQL), rồi cả trang; phần bị cắt hiện "(SẮP CÓ)".

**Đọc trước:** [spec](../spec.md), `CONTEXT.md`, spec (Tài khoản và admin, thứ tự cắt).

**Chạy trên:** Ubuntu.

**Blocked by:** 09

**Status:** done (21/10/2026, Ubuntu, PG thật + chạy UI thật bằng Playwright)

- [x] Người không phải admin bị chặn ở API (test)
- [x] Khoá tài khoản và đặt mật khẩu tạm có hiệu lực ngay
- [x] Nếu cắt: ghi câu SQL thay thế vào Comments (không cắt mục nào, nên không cần)

## Comments

### 21/10/2026 — Làm trên Ubuntu

- Backend: `api/admin.py` (router `/api/admin`, guard `require_admin` gắn ở cấp router: chưa đăng nhập hoặc khoá → 401,
  không phải admin → 403). Endpoint:
  - `GET /accounts`; `POST /accounts/{id}/lock` body `{locked}` (tự khoá → 400, id không có → 404);
    `POST /accounts/{id}/password` body `{password}` (validate bằng `Password` có sẵn, băm bằng `auth.hash_password`).
  - `GET /traces?status=&limit=&offset=` (mới nhất trước, `limit` tối đa 100, không trả `ip_hmac`); `GET /traces/{id}` trả
    cả JSONB `detail`.
  - `GET /feedback?limit=&offset=` (join trace lấy trạng thái, câu hỏi); `GET /cost/daily?days=` (tổng `cost_usd` và số lượt
    theo ngày giờ VN).
  - Helper ở `db/app.py` (cuối file): `list_accounts`, `set_locked`, `list_traces`, `list_feedback`, `cost_by_day`. Không có
    migration mới.
  - Khoá có hiệu lực ngay vì `current_account` kiểm `locked` mỗi request (ticket 09). Mật khẩu tạm có hiệu lực ngay vì đổi
    `password_hash`; mật khẩu cũ hết hiệu lực.
- Cắt: không cắt mục nào. Feedback và chi phí theo ngày là SQL đơn giản trên `feedback`/`traces` (có sẵn cột `status`,
  `cost_usd`, `created_at`), nên làm luôn; không có "(SẮP CÓ)" trong trang admin.
- Frontend: nút "Quản trị" trong sidebar chỉ hiện khi `account.is_admin` (`Sidebar.tsx`); `components/AdminView.tsx` với 4
  tab: Tài khoản (khoá/mở khoá, đặt mật khẩu tạm qua form ngay trong bảng), Trace (lọc trạng thái, phân trang, bấm dòng để
  xem JSON trong `<pre>`), Feedback, Chi phí. `lib/admin.ts` gọi API; `call` ở `lib/account.ts` được export để dùng lại.
  Không thêm dependency, không router.
- Kiểm:
  - `tests/test_admin.py` 4 passed (PG thật): khách 401 và thành viên 403 trên mọi endpoint admin, admin 200; khoá có
    hiệu lực ngay (phiên cũ 401, đăng nhập 403, mở khoá lại đăng nhập được); tự khoá 400; mật khẩu tạm (cũ 401, mới 200);
    lọc trace theo trạng thái + limit 101 → 422 + chi tiết JSONB không có `ip_hmac`; feedback có trace/trạng thái đúng,
    chi phí hôm nay ≥ 0.25 đã chèn.
  - Đột biến: bỏ `dependencies=[Depends(require_admin)]` ở router ⇒ `test_khong_phai_admin_bi_chan_o_moi_endpoint` đỏ
    (`200 == 401`); đã khôi phục và so khớp byte với bản sao.
  - `tests/test_auth.py` + `tests/test_api_sse.py` + `tests/test_admin.py`: 22 passed; `tests/test_db_app.py`: 4 passed.
  - `uv run ruff check .` sạch. `frontend`: `npm run build` (tsc + vite) sạch, `npm test` 12 passed.
- Chưa làm / giới hạn:
  - Đặt mật khẩu tạm không buộc đổi ở lần đăng nhập sau; đổi mật khẩu không thu hồi phiên đang mở của tài khoản khác (JWT
    không trạng thái, như ticket 09).
  - Admin có thể khoá admin khác (chỉ chặn tự khoá). Danh sách tài khoản không phân trang (quy mô đồ án).
  - Trang phân trang không có tổng số: "Sau" bật khi trang đầy đủ, không biết trước số trang.
  - Chưa test: lọc trace theo ngày hoặc tài khoản; chi phí theo ngày kiểm `≥` (DB dev có dữ liệu sẵn) chứ không kiểm bằng.

### 21/10/2026: Chạy UI thật (Playwright)

- Backend thử: retriever chế độ hạn chế, LLM giả, PG thật (như ticket 09). Tài khoản thường không thấy nút "Quản trị",
  admin thấy. Các bước: khoá `pw-user`, đặt mật khẩu tạm qua UI; API: mật khẩu cũ 401, mật khẩu tạm 403 (đang khoá);
  mở khoá thì mật khẩu tạm 200. Trace: lọc, bấm dòng xem JSONB; feedback và chi phí hiện đúng
  (`screenshots/p4-10/01`–`04`). Console không còn lỗi.
- **Lỗi tìm ra và đã sửa:**
  - Tab Trace crash (`n.toFixed is not a function`) do `traces.cost_usd` là `NUMERIC`: psycopg trả `Decimal`, ra JSON
    thành chuỗi `"0.000000"`. Sửa: `list_traces` ép `cost_usd::float8` (như `cost_by_day`). Đã thêm assert kiểu `float`
    vào test lọc trace, assert đỏ trước khi sửa.
  - Test để sót dữ liệu vào DB dev (25 tài khoản `t-…@example.vn`, mỗi lần chạy `test_auth` + `test_admin` sót thêm 3):
    `migrate` đã commit nên connection về idle, `with conn.transaction()` của register thành transaction ngoài cùng và
    COMMIT thật. Sửa ở fixture `conn` của hai file: `conn.execute("SELECT 1")` sau `migrate` để mở transaction ngoài,
    `conn.transaction()` của app thành savepoint. Chạy lại: số tài khoản test giữ nguyên. Production dùng autocommit nên
    không bị ảnh hưởng.
- Dữ liệu thử (27 tài khoản test, trace và feedback của chúng) đã xoá khỏi DB dev.
