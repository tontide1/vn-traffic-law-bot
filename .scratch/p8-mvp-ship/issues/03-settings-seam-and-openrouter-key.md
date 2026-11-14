# 03: Seam settings + OPENROUTER_API_KEY trong PG (worktree 1)

**Type:** task · **Status:** resolved (14/11/2026, merge `01c2acf`, PR #3) · **Blocked by:** — · **Chạy trên:** Arch · **PR:** `p8/03-settings-key`

## What to build

Admin đặt được `OPENROUTER_API_KEY` lúc chạy; một hàm resolve khoá duy nhất dùng ở **cả 4 điểm đọc env** hiện nay. Không đổi hợp đồng khởi động (B4 `LLM_MODEL`, B5 `GUEST_IP_SECRET` vẫn bắt buộc, vẫn hard-fail).

- Bảng `app_settings` (migration `004_settings.sql`): `key`, `value_enc`, `version`, `updated_at`, `updated_by`; audit `settings_audit(id, key, actor_id, at, action)`.
- `api/settings.py`: `resolve_openrouter_key()` (DB **thắng** env), `set_openrouter_key()`, `key_status()`. Mã hoá Fernet, khoá chủ `SETTINGS_KEY` (env). Thiếu `SETTINGS_KEY` ⇒ PUT trả **503**, GET báo "chưa cấu hình khoá chủ", app dùng env như cũ.
- Gọi `resolve_openrouter_key()` tại: `answer/llm.py` (header Authorization), `answer/jev.py::co_khoa` + `noul_config()`, và chỗ dựng `JevGate` (`jev.from_env`/`app.py`). **Không** mutate `os.environ`.
- `JevGate` rebuild lười khi `version` đổi (không restart). Trạng thái Jev bật/tắt + lý do hiện ở API admin.
- Endpoint `GET/PUT /api/admin/settings/openrouter-key`: GET chỉ trả bản che (`sk-or-…abcd`) + version + trạng thái; PUT yêu cầu header `X-Requested-With: XMLHttpRequest` (CSRF), ghi audit.
- Key **không bao giờ** vào `traces.detail`, log, hay response lỗi.
- Frontend: tab **Cấu hình** trong `AdminView.tsx` (ô key, trạng thái, nút lưu); `lib/admin.ts` thêm 2 hàm.

## Vùng file sở hữu (không sửa ngoài)

`api/settings.py` (mới), `db/migrations/004_settings.sql` (mới), `answer/llm.py`, `answer/jev.py`, `api/admin.py` (**chỉ** phần settings), `api/app.py` (wiring + rebuild hook), `frontend/src/components/AdminView.tsx` + `frontend/src/lib/admin.ts` (tab Cấu hình), `tests/test_settings.py` (mới). **Không** sửa `docker-compose.yml`, `Dockerfile`, `api/auth.py`, `frontend/src/App.tsx`, `db/app.py` phần account.

## Tiêu chí

- [ ] `rg "OPENROUTER_API_KEY" src/` chỉ còn trong `api/settings.py` (+ docstring); mọi nơi khác đi qua resolver.
- [ ] Test đỏ-trước: env trống + key trong DB ⇒ `default_config()` vẫn ra biến thể `jev` (không rơi `none_rerank`), và request LLM giả lập nhận `Authorization: Bearer <key DB>`.
- [ ] DB thắng env khi cả hai có; xoá DB quay lại env.
- [ ] GET chỉ trả bản che; PUT ghi audit (actor, thời điểm, version); PUT thiếu CSRF ⇒ 400/403; `SETTINGS_KEY` thiếu ⇒ PUT 503.
- [ ] Không có key ở đâu: app vẫn boot, chat trả `error` với reason cấu hình (không stack trace), admin hiện "chưa cấu hình".
- [ ] Bump version ⇒ lượt sau dựng lại gate (đếm số lần dựng trong test); key không xuất hiện trong `traces.detail` (test quét chuỗi).
- [ ] `uv run --extra dev pytest tests/test_settings.py tests/test_admin.py tests/test_auth.py -q` xanh; `uv run --extra dev ruff check .` sạch; `cd frontend && npm run build` sạch.

## Verify

```bash
uv run --extra dev pytest tests/test_settings.py -q
uv run --extra dev ruff check .
cd frontend && npm run build
```

## Answer

Đã merge `01c2acf` (PR #3, rebase, 14/11/2026). Nội dung: `app_settings` + `settings_audit` (migration 004), resolver DB-thắng-env ở 4 điểm đọc khoá, Fernet bằng `SETTINGS_KEY`, endpoint admin GET/PUT có CSRF + audit + mask, gate Jev dựng lại theo `version`, tab Cấu hình. Không mutate `os.environ`; không sửa `api/auth.py`/compose/Dockerfile.

Supervisor kiểm lại sau vòng 2:

- `env -u SETTINGS_KEY -u OPENROUTER_API_KEY pytest tests/test_settings.py -q` ⇒ **11 passed** (fixture sinh khoá chủ tại chỗ, hết phụ thuộc shell).
- `pytest tests/test_settings.py tests/test_admin.py tests/test_auth.py tests/test_api_sse.py -q` ⇒ **35 passed**.
- `rg OPENROUTER_API_KEY src/` chỉ còn `api/settings.py`; `conn_autocommit` dùng `_connect()` của test DB (SKIP thay vì ERROR); test concurrency đếm đúng `trace_ids == 40`, `len(reads) == 80` + trạng thái `IDLE`; đường ghi không `conn` mở connection riêng; `decrypt_failed` khi `SETTINGS_KEY` đổi; khoá non-ASCII/control ⇒ 422.
- Hai finding vòng 1 đã đóng đúng: test không còn phụ thuộc `SETTINGS_KEY` từ shell, và test concurrency không còn đếm cả bảng `traces`.

Còn mở (không chặn vé): `.env.example` thêm `SETTINGS_KEY` do vé 05 sở hữu (đã giao trong review 05); full suite phải chạy bằng venv có `--extra embed` (vé 08).
