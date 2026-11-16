# 01: 6 điểm tương phản dưới WCAG AA — chờ quyết ở tầng token

**Status:** needs-triage
**Loại:** task (quyết định thiết kế đã chốt, **không** phải lỗi của P9)
**Chạy trên:** không cần máy mạnh (đọc file + chạy detector).
**Nguồn số:** `~/.herdr-orch/vn-traffic-law-bot/task-p9-07-remaining/dev.md` (mục A2 — đo ngày 16/11/2026, Chrome thật, viewport 412 px).
**Ảnh:** `artifacts/p9-07/` (gitignored, `.gitignore:24 /artifacts/`) — 8 PNG 412×900; ảnh chat sáng/tối là nơi thấy finding 1, 2.

## Bối cảnh

`impeccable detect http://127.0.0.1:8080/` → **exit 2**: 7 warning + 1 advisory. Trong đó 6 finding tương phản dưới đây và
2 finding `undersized-ui-text` cho badge "Sắp có" (xem mục miễn trừ).

Điểm quan trọng: **25/25 token màu khớp `DESIGN.md`** (script đối chiếu front matter `DESIGN.md:4-30` với
`frontend/src/index.css:6-23`, gồm cả nhóm dark `index.css:16-22`). Nghĩa là các tỉ lệ dưới đây là **hệ quả của bảng màu đã
chốt trong `DESIGN.md`**, không phải chỗ code lệch thiết kế. Vì vậy lượt P9-07 **không** đổi token; ticket này là nơi chốt
hướng xử lý (đổi token, đổi cách dùng token, hay ghi ngoại lệ vào `DESIGN.md`).

## 6 finding tương phản

Ngưỡng WCAG AA: **4,5:1** cho chữ thường; 3:1 chỉ cho chữ lớn (≥ 24 px, hoặc ≥ 18,66 px bold) — không finding nào đạt cỡ chữ lớn.

| # | Finding | Selector (DOM) | Nguồn code | `DESIGN.md` quy định | Đo | Mức |
|---|---|---|---|---|---|---|
| 1 | Placeholder composer `--ink-ghost` | `textarea.w-full.resize-none` | `frontend/src/components/Composer.tsx:31` (`placeholder:text-ink-ghost`) | `:278` "placeholder `--ink-ghost`" | **1,9:1** (`#AEBDCC`/`#FFF`) | warning |
| 2 | Nhãn "Hỏi thử" `--brand-500` trên `--surface` | `button.qrow > span.qhint` | `frontend/src/index.css:55` | `:292` "nhãn phải "Hỏi thử" 12px/600 `--brand-500`" | **3,1:1** (`#4D94F2`/`#FFF`) | warning |
| 3 | CTA "Cuộc trò chuyện mới": chữ trắng trên `--brand-400` | `button.new-chat-btn > span` | `frontend/src/index.css:60-61` | `:257` "nền `--brand-400`, chữ trắng" | **2,5:1** (`#FFF`/`#60A5FA`) | warning |
| 4 | Empty state trong drawer `--ink-faint` | `p.text-[12.5px].text-ink-faint` | `frontend/src/components/Sidebar.tsx:45` | `:173` "Ink Mute / Faint / Ghost: nhãn phụ, metadata, placeholder" | **3,1:1** (`#8296A9`/`#FFF`) | warning |
| 5 | Metadata tài khoản trong drawer `--ink-faint` | `span.text-[11px].text-ink-faint` | `frontend/src/components/Sidebar.tsx:53` (cùng token ở `:36` — nhãn nhóm ngày) | `:285` "nhãn nhóm ngày 12,5px semibold `--ink-faint`" | **2,9:1** (`#8296A9`/`#F5F9FD`) | warning |
| 6 | Nhãn nút Topbar `--ink-mute` | `button... > span.hidden.sm:inline` | `frontend/src/components/Topbar.tsx:13-14` (nhãn `hidden sm:inline` ⇒ **ẩn ở 412 px**) | `:258` "chữ `--ink-mute` 12,5px semibold" | **4,4:1** (`#68788E`/`#FAFCFE`) | advisory |

Mâu thuẫn trong `DESIGN.md` cần nêu (không tự chọn hộ): `:166` ghi nhãn chữ trên nền nhấn nhạt ("Hỏi thử") dùng
`--brand-600 #3B7DD8`, còn `:292` ghi `--brand-500`; code theo `:292`. Đổi sang `--brand-600` cũng chỉ đạt **4,4:1**, vẫn dưới 4,5:1.

Hiện trên màn chính 412 px: **1, 2**. Chỉ hiện khi mở drawer sidebar: **3, 4, 5** (drawer đóng ở 412 px). **6** là advisory cho
nhãn đã ẩn ở 412 px, không có trong ảnh.

## Vì sao giữ nguyên (chưa sửa trong P9-07)

1. **Token đã chốt, không phải lỗi code.** 25/25 màu khớp `DESIGN.md`; sửa các tỉ lệ này = đổi bảng màu = đổi ngôn ngữ thiết
   kế, phải sửa front matter `DESIGN.md` + chụp lại ảnh nghiệm thu + duyệt lại. Việc đó ngoài phạm vi vé `p9-07` (vé nghiệm thu,
   không phải vé thiết kế lại).
2. **Đổi màu là đổi cả hai theme.** Mỗi token có cặp sáng/tối (`index.css:6-23`); đổi một chiều mà không đo lại dark mode sẽ
   tạo finding mới ở theme tối.
3. **Một số là lựa chọn có chủ đích.** `--ink-faint` dùng cho metadata phụ (nhãn nhóm ngày, dòng "Lịch sử lưu trên máy chủ")
   để không tranh độ đậm với nội dung chính — chấp nhận dưới 4,5:1 như nợ a11y. `--ink-ghost` là màu cho trạng thái *chưa có
   nội dung* (placeholder, icon mờ) theo thiết kế, không phải chữ cần đọc.
4. **Ghi lý do thay vì sửa là tiêu chí của vé.** Vé `p9-07` cho phép "sửa finding **hoặc** ghi lý do giữ" (`.scratch/p9-admin-app/issues/07-design-acceptance.md:12`).

## Việc cần chốt (gợi ý, chưa quyết)

| # | Hướng | Ghi chú |
|---|---|---|
| 1 | Đổi placeholder sang `--ink-soft` (**6,81:1** trên `--paper`, số đã ghi ở `DESIGN.md:291`) hoặc ghi ngoại lệ | Đây là finding đắt nhất: hiện ngay ở 412 px, và placeholder là chữ người dùng phải đọc để biết hỏi gì |
| 2 | `--brand-600` chỉ đạt **4,4:1** (vẫn dưới 4,5) ⇒ cần token chữ nhấn riêng đạt ≥ 4,5:1 | Đừng chỉ đổi sang brand-600 rồi coi là xong |
| 3 | Đổi nền CTA sang `--brand-600`, hoặc ghi nợ | Ảnh hưởng "One Signal Rule" (`DESIGN.md`) — cần chủ dự án quyết |
| 4, 5 | Dùng `--ink-soft` cho metadata, hoặc ghi nợ | Chỉ hiện khi mở drawer |
| 6 | Bỏ qua (advisory, ẩn ở 412 px) | Nit |

## Miễn trừ (không phải tương phản)

`span.text-[8.5px].font-bold` — badge "Sắp có" (`frontend/src/components/ui.tsx:6`) bị `undersized-ui-text` (8,5 px < 11 px) ở
**cả hai** badge trong composer (2 warning). **Miễn trừ**: 8,5 px in hoa là cỡ chữ đã chốt đúng tại `DESIGN.md:299`
("badge 8,5px in hoa nền `--line`"); badge là nhãn phụ cạnh control đã `disabled`, không mang nội dung cần đọc. Không sửa.

## Cách kiểm lại

```
.agents/skills/impeccable/scripts/impeccable detect http://127.0.0.1:8080/        # exit 2, 7 warning + 1 advisory
.agents/skills/impeccable/scripts/impeccable detect --json http://127.0.0.1:8080/ # 8 item
.agents/skills/impeccable/scripts/impeccable detect frontend/src                 # exit 0 / 41 file / 0 finding
```

Lưu ý của chính công cụ khi quét nguồn (giữ nguyên câu chữ): chỉ quét regex, rule cần trang render (tương phản, chữ quá nhỏ)
**không chạy** ⇒ "findings are an undercount, not a clean bill of health".
