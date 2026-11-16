# 07: Nghiệm thu thiết kế hai ứng dụng (HITL — cổng duyệt, không phải slot implementer)

**Status:** done (16/11/2026)
**Blocked by:** 04, 05, 06
**Chạy trên:** không cần máy mạnh.

**What to build:** vòng nghiệm thu giao diện: chạy detector của skill `impeccable`, sửa finding hoặc ghi lý do giữ, rồi chụp ảnh hai ứng
dụng ở chế độ sáng/tối, bề rộng 412 px để chủ dự án duyệt. Không đổi ngôn ngữ thiết kế, không thêm thư viện UI.

**Tiêu chí:**

- [ ] `impeccable detect` sạch, hoặc từng finding còn lại có lý do ghi trong ticket.
- [ ] Ảnh: app quản trị (đăng nhập + 1 tab dữ liệu) và chat (composer 2 dòng + 6 dòng), sáng/tối, 412 px.
- [ ] Không lệch token so với `DESIGN.md`; font Be Vietnam Pro (sans) và JetBrains Mono (code).
- [ ] Chủ dự án duyệt ảnh và ghi "duyệt" + ngày vào Comments.
- [ ] Điều kiện tiên quyết: `ADMIN_EMAIL`/`ADMIN_PASSWORD` trong `.env` + `make seed-admin` (việc của chủ dự án).

## Comments

### 16/11/2026 — đóng 3 tiêu chí còn lại, sửa hồi quy 412 px

**1. Sáu mục nghiệm thu (bảng HITL).** Chạy bởi agent QA bằng `browse` trên Chrome thật ngày 16/11 (ảnh `artifacts/p9-07-qa/`,
gitignored): 6/6 **ĐẠT** — đăng nhập sai/đúng mật khẩu ra cùng một thông báo, sidebar 240 px/5 mục/"Phiên 8 giờ", tab Tài khoản
(vá F1 xong), Trace JSON đủ `ms.*`/`q1`/`q2`/`ly_do`/`nguong`, Feedback–Chi phí–Cấu hình (khoá che `sk-or-…f302`, cảnh báo thiếu
`SETTINGS_KEY`), chuyển tab không reload + đăng xuất chỉ hết phiên admin. Chủ dự án **đã duyệt** ngày 16/11
(`.scratch/APPROVAL-2026-11-16.md` mục 1, ô "Bạn chốt"). F2 (cột "Thao tác" bị cắt ở 1440 px do phải cuộn ngang, không có
affordance) vẫn mở như nit.

**2. Tiêu chí detector.** `impeccable detect frontend/src` → **exit 0**, 41 file, JSON `[]` (0 finding). Giữ nguyên câu của chính
công cụ: quét nguồn chỉ chạy rule regex, rule cần trang render không chạy ⇒ *"findings are an undercount, not a clean bill of
health"* — nên **không** gọi đây là "sạch". Quét trang render `detect http://127.0.0.1:8080/` → **exit 2** (7 warning + 1
advisory); 6 finding tương phản + lý do giữ được chuyển sang ticket
`.scratch/design-tokens-a11y/issues/01-contrast-below-wcag.md` (`Status: needs-triage`), badge "Sắp có" 8,5 px miễn trừ theo
`DESIGN.md:299`. Không đổi token màu nào (25/25 khớp `DESIGN.md`).

**3. Tiêu chí ảnh.** 8 PNG trong `artifacts/p9-07/` (gitignored), tất cả **412×900**: `admin-login-{light,dark}-412` (màn đăng
nhập), `admin-account-tab-{light,dark}-412` (tab Tài khoản, 5 dòng), `chat-composer-2lines-{light,dark}-412` và
`chat-composer-6lines-{light,dark}-412`. Composer 2 dòng = textarea **44 px** (khối 160 px); 6 dòng = textarea **131 px** (khối
247 px, phần bọc tự cuộn trong).

**4. Tiêu chí token/font.** Màu: **25/25 token khớp** front matter `DESIGN.md:4-30` (light + dark), đo lại trên trang thật
(`body` light `rgb(250,252,254)`, dark `rgb(15,21,32)`). Font: số hiệu văn bản (`DocumentsView.tsx:40` dùng `font-mono`) trước
đây **rơi về font mono của hệ điều hành** vì `tailwind.config.js` chỉ khai báo `sans` ⇒ đã thêm khoá
`mono: ['"JetBrains Mono"', 'ui-monospace', 'monospace']`; CSS build ra `.font-mono{font-family:JetBrains Mono,ui-monospace,monospace}`.
Không dùng class `.code` vì class đó đổi thêm `font-size: .92em` và `letter-spacing` (đổi giao diện ngoài phạm vi).
Weight: `index.html:7` chỉ request JetBrains Mono **500;600**, còn ô số hiệu khai weight 400 ⇒ đo thấy trình duyệt khớp **mặt
500 thật** (không giả lập weight, không fallback), nên **không** thêm `;400` vào URL — chi tiết ở báo cáo `dev.md` của lượt này.

**5. Hồi quy 412 px (do bản vá F1) + cách sửa.** Số đo trên trình duyệt thật: `documentElement.scrollWidth` = **839** trong khi
`document.body.scrollWidth` = 412; ẩn 3 span `sr-only` của bản vá F1 ⇒ **412**; gắn `position: relative` cho ô `<td>` chứa chúng
⇒ **412**. Nguyên nhân: ô `<td>` là `position: static` nên containing block của span `position: absolute` rơi ra ngoài khung
`overflow-x-auto` của bảng ⇒ span kéo dài vùng cuộn của document. Cách sửa: thêm class **`relative`** vào ô `<td>` Thao tác
(`frontend/src/admin/components/AdminTabs.tsx:133`), không đổi gì khác.

**Chỗ này chỉ canh được bằng trình duyệt thật** — `jsdom` không có layout nên `vitest` không thể phát hiện loại hồi quy này
(ghi theo `AGENTS.md`: trường hợp biên không test được phải nêu trong Comments). Trạng thái: **đã sửa theo cơ chế đã kiểm bằng
trình duyệt ở bản trước; chưa xác nhận lại sau rebuild — orchestrator sẽ đo lại bằng browse**.

**6. Kiểm chạy của lượt này** (worktree `.worktrees/t-p9-fix`, nhánh `t/p9-fix3`): `npx tsc --noEmit` exit 0 · `npx vitest run`
9 file / 38 test pass · `npm run build` xanh (cả `dist` và `dist-admin`) · `grep` trên CSS build thấy
`.relative{position:relative}` và `.font-mono{font-family:JetBrains Mono,ui-monospace,monospace}` (0 lần chuỗi
`SFMono-Regular` cũ).

**7. Xác nhận sau rebuild bằng trình duyệt thật** (orchestrator, 16/11/2026, `p9/integration` @ `a2a18fe`,
image `TAG=p9` build lại cho `web` + `web-admin`):
- `/admin/` tab Tài khoản ở viewport **412 px**: `document.documentElement.scrollWidth` = **412**,
  `document.body.scrollWidth` = 412, đặt `scrollLeft = 300` ⇒ vẫn **0** ⇒ hết tràn ngang (trước bản vá: 839).
- A11y còn nguyên: 3 nút vẫn có `aria-disabled="true"` và `aria-describedby` trỏ tới text thật
  (`acc-423-role/lock/delete` → "Không thể tự thu quyền admin của mình", …).
- Font số hiệu văn bản (app chat → Văn bản pháp luật, ô `09/2025/TT-BXD`): computed `font-family` =
  `"JetBrains Mono", ui-monospace, monospace`; `document.fonts.check('13.5px "JetBrains Mono"')` = true,
  face `JetBrains Mono/500` **loaded** (không giả lập weight; 400 được phục vụ bằng mặt 500 thật).
- Lưu ý vận hành: trình duyệt giữ `index.html` cũ trong cache nên lần đầu mở vẫn thấy bundle cũ — phải
  hard reload. Đã gặp đúng ca này khi đo (tải `index-C0brR_7S.css` thay vì `index-d1ik6PMR.css`).
