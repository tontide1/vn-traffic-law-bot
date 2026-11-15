# 02: Ứng dụng quản trị riêng — entry build, khung, màn đăng nhập

**Status:** done (16/11/2026)
**Blocked by:** None - can start immediately (hợp đồng HTTP đã đăng ký ở 01; test DOM mock `fetch`)
**Chạy trên:** không cần máy mạnh.

**What to build:** một entry build riêng cho ứng dụng quản trị, base `/admin/`, **output `frontend/dist-admin/`** (gitignored như `dist/`),
và khung ứng dụng: màn đăng nhập riêng gọi endpoint phiên, sau khi đăng nhập hiện shell có sidebar + vùng nội dung rỗng, đăng xuất
được. 401 ở bất kỳ call nào ⇒ về màn đăng nhập; 403 ⇒ thông báo không có quyền. Ứng dụng **không** dùng `/api/auth/me` (cookie quản
trị không được gửi tới path đó). Ticket này **sở hữu** `frontend/package.json`, `package-lock.json`, `vite.config.ts`, `frontend/admin.html`;
thêm `jsdom` + `@testing-library/react` làm devDependency, bật theo từng tệp bằng `@vitest-environment jsdom`, không đổi `environment`
mặc định. **Không** sửa `frontend/Dockerfile`.

**Tiêu chí:**

- [x] `npm run build` sinh cả `dist/` (chat) và `dist-admin/` (quản trị); bundle quản trị dùng base `/admin/`.
- [x] Mở màn đăng nhập, nhập admin ⇒ vào shell (sidebar + vùng nội dung rỗng); sai mật khẩu ⇒ lỗi tại chỗ, không rời màn.
- [x] Tài khoản thường ⇒ thông báo không có quyền; 401 từ call sau ⇒ tự về màn đăng nhập.
- [x] Đăng xuất gọi `DELETE /api/admin/session` rồi xoá trạng thái cục bộ, quay về màn đăng nhập.
- [x] `Enter` trong ô mật khẩu submit form; form có nhãn cho screen reader.
- [x] Test DOM: đăng nhập thành công, 401, 403, đăng xuất (mock `fetch`, kiểm header `X-Requested-With` ở `POST`/`DELETE`).
- [x] Chạy dev ở cổng 58081, không đụng 8080/58080.

## Comments

### 16/11/2026 — xong (commit `dd0248f`)

**Entry build.** `frontend/admin.html` → `src/admin/main.tsx`; `vite.config.ts` chọn cấu hình theo `mode`:
`vite build` = chat (`dist/`, base `/`), `vite build --mode admin` = quản trị (`dist-admin/`, base `/admin/`,
input `admin.html`). Plugin `admin-index-html` đổi tên tệp vào thành `index.html` vì nginx ngoài bỏ tiền tố
`/admin/` ⇒ container quản trị phải có `index.html` ở gốc (`dist-admin/admin.html` sẽ 404 ở `/admin/`).

```
$ cd frontend && npm ci && npm run build
dist/index.html                   0.57 kB │ gzip:  0.39 kB
dist/assets/index-GH2lX3cb.js   299.13 kB │ gzip: 90.40 kB
dist-admin/admin.html             0.65 kB │ gzip:  0.42 kB
dist-admin/assets/admin-C_0kmX7X.js  233.51 kB │ gzip: 73.82 kB
$ grep -o 'src="[^"]*"' dist/index.html dist-admin/index.html
dist/index.html:src="/assets/index-GH2lX3cb.js"
dist-admin/index.html:src="/admin/assets/admin-C_0kmX7X.js"
```

**Phiên quản trị.** `src/admin/lib/api.ts` đi qua đúng một hàm `call`: lệnh ghi (`POST`/`DELETE`) tự gắn
`X-Requested-With: XMLHttpRequest`; 401 ở bất kỳ call nào gọi handler do root đăng ký ⇒ về màn đăng nhập;
403/422/429 ra `ApiError` để màn gọi hiện thông điệp. `src/admin/lib/session.ts` chỉ có ba endpoint
`POST`/`GET`/`DELETE /api/admin/session`; **không** có `/api/auth/me` (`grep -c "api/auth"
dist-admin/assets/*.js` ⇒ 0).

**Test DOM** (`src/admin/AdminApp.test.tsx`, `@vitest-environment jsdom`, `fetch` mock — 6 test):

```
$ npx vitest run
Test Files  5 passed (5)
     Tests  20 passed (20)
```

Ba mutation để chắc test có canh: bỏ header CSRF ⇒ 2 test đỏ; bỏ gọi handler 401 ⇒ test "401 ở call sau" đỏ;
đổi thông điệp 403 ⇒ test 403 đỏ (mỗi lần hoàn nguyên sau khi chạy).

**Kiểm tay trên trình duyệt thật** (dev `http://localhost:58081/admin.html`, API giả ở `/tmp` chỉ để dựng UI —
không nằm trong repo): `Enter` trong ô mật khẩu submit form; sai mật khẩu ⇒ "Email hoặc mật khẩu không đúng."
ngay dưới ô, vẫn ở màn đăng nhập; tài khoản thường ⇒ "Tài khoản này không có quyền quản trị."; đăng xuất ⇒
`DELETE /api/admin/session` 204 (server giả trả 403 nếu thiếu header ⇒ 204 chứng minh header có gửi) rồi về màn
đăng nhập; 412 px hiện nút mở drawer, sáng/tối đều đúng tông. Ảnh: `.playwright-mcp/p9-02-final-*.png` (gitignored).

**impeccable.** `detect frontend/src/admin` ⇒ sạch. `detect http://localhost:58081/admin.html`: lượt đầu bắt
`span.text-[11px]` (#8296a9 trên #fafcfe, 3.0:1) — đã đổi nhãn "Quản trị"/"Phiên 8 giờ"/"Chưa có nội dung."
sang `--ink-soft`; còn lại **một** finding có lý do: `button` trắng trên `--brand-400` = 2.5:1. Đó là token
`button-primary` của DESIGN.md (nút chat đang dùng y hệt), sửa phải đổi bảng màu ⇒ để ticket 07 (HITL) quyết.

### Ghi chú cho các vé sau

- **Cho 03:** shell sở hữu thanh bên với đúng năm mục (`ADMIN_TABS` trong `components/AdminShell.tsx`) và state
  `tab` nằm ở `AdminApp`; truyền nội dung qua `children` của `AdminShell`, thay chỗ "Chưa có nội dung.".
  Client API để ở `lib/api.ts` (`call`) — gộp `lib/admin.ts` vào đó thay vì dựng client thứ hai.
- **Cho 04:** `Brand.tsx` chép SVG logo từ `src/components/ui.tsx` (spec cấm import chéo). Đổi logo phải sửa cả hai.
- **Cho 06:** `dist-admin/` phải có `index.html` (plugin đã đổi tên); asset nằm dưới `dist-admin/assets/` với URL
  `/admin/assets/...`.
- **Cho 07:** ứng dụng quản trị chỉ **đọc** `tlc.theme` từ localStorage (fallback `prefers-color-scheme`), không có
  nút đổi tông — muốn chụp ảnh tối thì đặt `localStorage['tlc.theme']='dark'` hoặc bật dark ở hệ điều hành.
- **Cổng:** dev của vé này là **58081** (`strictPort`). Vé 06 cũng dùng `WEB_PORT=58081` cho compose — đừng chạy
  dev server và compose cùng lúc.
- **Giả định chưa đối chứng:** body của `GET /api/admin/session` là `{email, is_admin}` (vé 01 mới chỉ mô tả
  `POST` trả email + cờ admin). `git merge p9/integration` lúc báo xong = "Already up to date" (vé 01 chưa vào
  nhánh tích hợp), nên UI mới kiểm với `fetch` mock + API giả, **chưa** kiểm với backend thật.
- `HANDOFF.md` không sửa (AGENTS.md cấm); dòng `dist-admin/` thêm vào `.gitignore` gốc vì ignore hiện chỉ có `dist/`.
