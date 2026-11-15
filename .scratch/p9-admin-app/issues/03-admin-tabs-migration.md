# 03: Bê năm tab nghiệp vụ sang ứng dụng quản trị

**Status:** done (16/11/2026)
**Blocked by:** 02
**Chạy trên:** không cần máy mạnh.

**What to build:** chuyển nguyên năm tab (Tài khoản, Trace, Feedback, Chi phí, Cấu hình) và test của chúng từ app chat sang app quản
trị, dùng phiên quản trị. Không thêm endpoint, không thêm bảng dữ liệu, không đổi hành vi nghiệp vụ (giữ cảnh báo thiếu
`SETTINGS_KEY`, giữ chặn tự thu quyền/tự khoá, giữ định dạng tiền `::float8`). Ticket này **sở hữu** client API của quản trị: gộp
`lib/admin.ts` vào **một** tệp client trong app quản trị (không để hai client, không khai `AdminAccount` hai lần).

**Tiêu chí:**

- [x] Năm tab render đúng dữ liệu thật lấy qua phiên quản trị; chuyển tab không reload trang.
- [x] Dòng của chính admin đang đăng nhập: nút Thu quyền/Khoá/Xoá disabled kèm tooltip như cũ.
- [x] Tab Trace mở được chi tiết JSON; tab Feedback hiện ghi chú; tab Chi phí hiện bảng ngày; tab Cấu hình hiện khoá đã che + nguồn + Jev.
- [x] 401 giữa chừng ⇒ về màn đăng nhập; 403 ⇒ thông báo không có quyền (không trắng trang).
- [x] Chỉ còn **một** client API quản trị; test chuyển theo và chạy trong app quản trị.
- [x] `grep -rn "AdminView" frontend/src` chỉ còn trong app quản trị.
- [x] Kiểm tay cần tài khoản admin thật: `ADMIN_EMAIL`/`ADMIN_PASSWORD` trong `.env` + `make seed-admin` (việc của chủ dự án).

## Comments

- `frontend/src/admin/lib/admin.ts` là client duy nhất của quản trị: kiểu dữ liệu + 12 endpoint, mọi call đi qua `call` của
  `admin/lib/api.ts` (lệnh ghi tự mang `X-Requested-With`, 401 tự về màn đăng nhập). `frontend/src/lib/admin.ts`,
  `frontend/src/lib/admin.test.ts`, `frontend/src/components/AdminView.tsx` đã xoá; test CSRF chuyển thành
  `frontend/src/admin/lib/admin.test.ts`.
- Năm tab nằm trong `frontend/src/admin/components/AdminTabs.tsx`, `AdminApp` truyền `tab` + email phiên vào `AdminShell`.
  `formatDate` của chat chép thành `day()` cục bộ (hai app không import chéo). Định dạng tiền `$x.xxxx`, cảnh báo thiếu
  `SETTINGS_KEY`, chặn tự thu quyền/tự khoá/tự xoá giữ nguyên.
- Test DOM (`AdminTabs.test.tsx`): dòng của chính admin disabled + tooltip đúng chữ, mở khoá tài khoản khác POST đúng
  endpoint, Trace mở chi tiết JSON, Feedback hiện ghi chú, Chi phí ra `10/11/2026` + `$0.0421`, Cấu hình hiện khoá che +
  nguồn + Jev + cảnh báo, 403 khi tải tab thì báo lý do. `AdminApp.test.tsx` thêm ca chuyển tab không đọc lại phiên.
- `npx tsc --noEmit` sạch; `npx vitest run` 6 tệp / 28 test xanh; `npm run build` sinh `dist/` + `dist-admin/`, `api/admin`
  chỉ có trong `dist-admin/assets`, `dist/assets` không khớp.
- Mutation: `const self = false && ...` ⇒ 2 test đỏ; bỏ `if (res.status === 401) onExpired?.()` ⇒ test 401 đỏ. Đã hoàn nguyên.
- Còn lại của việc bỏ quản trị khỏi chat (trạng thái `view === "admin"` và nút "Quản trị" ở `Sidebar`) thuộc ticket 04:
  sau ticket này nút đó chỉ đưa về màn hình chat, không còn nội dung quản trị.
- Kiểm tay (cần `ADMIN_EMAIL`/`ADMIN_PASSWORD` + `make seed-admin` + endpoint phiên của p9-01) chưa chạy: việc của chủ dự án.
