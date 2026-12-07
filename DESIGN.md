---
name: Trợ lý luật giao thông
description: Tra cứu pháp luật giao thông đường bộ, mỗi câu trả lời kèm trích dẫn nguyên văn điều khoản
colors:
  signal-sky: "#60A5FA"
  signal-sky-deep: "#2F6BC0"
  signal-sky-soft: "#E1ECFC"
  signal-sky-wash: "#EFF5FE"
  case-file-navy: "#2E3E58"
  ink-body: "#34445E"
  ink-soft: "#4A5A72"
  ink-mute: "#5B6B82"
  ink-faint: "#6F8197"
  ink-ghost: "#9AAAB9"
  paper: "#FAFCFE"
  surface: "#FFFFFF"
  surface-2: "#EEF4FB"
  line: "#DCE6F4"
  line-2: "#C8D8ED"
  line-3: "#B3C7E2"
  cite-wash: "#EAF2FE"
  cite-line: "#C5DBFA"
  cite-ink: "#2A64B8"
  warn-wash: "#FFFBEB"
  warn-line: "#FCD34D"
  warn-ink: "#92400E"
  warn-body: "#9A5B06"
  success: "#15803D"
  danger: "#B42318"
  scrim: "rgba(46,62,88,0.30)"
typography:
  display:
    fontFamily: "Inter, -apple-system, BlinkMacSystemFont, sans-serif"
    fontSize: "32px"
    fontWeight: 800
    lineHeight: 1.15
    letterSpacing: "-0.02em"
  headline:
    fontFamily: "Inter, -apple-system, BlinkMacSystemFont, sans-serif"
    fontSize: "19px"
    fontWeight: 800
    lineHeight: 1.25
  title:
    fontFamily: "Inter, -apple-system, BlinkMacSystemFont, sans-serif"
    fontSize: "15px"
    fontWeight: 600
    lineHeight: 1.35
  body:
    fontFamily: "Inter, -apple-system, BlinkMacSystemFont, sans-serif"
    fontSize: "15px"
    fontWeight: 400
    lineHeight: 1.8
  ui:
    fontFamily: "Inter, -apple-system, BlinkMacSystemFont, sans-serif"
    fontSize: "13.5px"
    fontWeight: 400
    lineHeight: 1.55
  label:
    fontFamily: "Inter, -apple-system, BlinkMacSystemFont, sans-serif"
    fontSize: "11px"
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: "0.05em"
  code:
    fontFamily: "JetBrains Mono, ui-monospace, monospace"
    fontSize: "0.92em"
    lineHeight: 1.4
    letterSpacing: "-0.01em"
rounded:
  xs: "4px"
  sm: "6px"
  md: "8px"
  lg: "12px"
  xl: "16px"
  full: "999px"
spacing:
  hair: "2px"
  xs: "4px"
  sm: "8px"
  md: "12px"
  lg: "16px"
  xl: "24px"
  xxl: "40px"
components:
  button-primary:
    backgroundColor: "{colors.signal-sky}"
    textColor: "#FFFFFF"
    typography: "{typography.title}"
    rounded: "{rounded.lg}"
    padding: "0 20px"
    height: "40px"
  button-send:
    backgroundColor: "{colors.signal-sky}"
    textColor: "#FFFFFF"
    rounded: "{rounded.full}"
    width: "40px"
    height: "40px"
  button-ghost:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink-mute}"
    typography: "{typography.ui}"
    rounded: "{rounded.lg}"
    padding: "6px 12px"
  input-field:
    backgroundColor: "{colors.surface-2}"
    textColor: "{colors.case-file-navy}"
    typography: "{typography.ui}"
    rounded: "{rounded.lg}"
    padding: "0 12px"
    height: "40px"
  chip-cite:
    backgroundColor: "{colors.cite-wash}"
    textColor: "{colors.cite-ink}"
    typography: "{typography.label}"
    rounded: "{rounded.xs}"
    padding: "0 7px"
    height: "20px"
  card-evidence:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink-soft}"
    typography: "{typography.ui}"
    rounded: "{rounded.lg}"
    padding: "12px"
  nav-item-active:
    backgroundColor: "{colors.signal-sky-wash}"
    textColor: "{colors.case-file-navy}"
    typography: "{typography.ui}"
    rounded: "{rounded.lg}"
    padding: "8px 10px"
  callout-warning:
    backgroundColor: "{colors.warn-wash}"
    textColor: "{colors.warn-body}"
    typography: "{typography.ui}"
    rounded: "{rounded.lg}"
    padding: "12px 16px"
---

# Design System: Trợ lý luật giao thông

## Overview

**Creative North Star: "The Open Case File"**

Hệ thống này là một hồ sơ được mở, không phải một câu trả lời tự tin. Mỗi khẳng định pháp lý đều có dấu vết về nguồn: chip trích dẫn nằm ngay trong câu, panel nguyên văn là phụ lục mở được, và con số chưa đối chiếu được thì bị đánh dấu thay vì bị ẩn. Bề mặt giữ giọng **điềm tĩnh và đáng tin**: nền sáng hơi lạnh, viền mảnh, không đồ hoạ trang trí, để văn bản pháp lý là nhân vật chính.

Mật độ thuộc kiểu công cụ (Operate): chữ UI 13,5px, nhãn nhỏ in hoa, icon 16–20px, điều khiển cao 40px. Mọi thứ nằm trên một lưới nền chấm mờ 22px, gợi giấy kẻ ô của hồ sơ giấy, nhưng không bao giờ tranh chỗ với chữ.

Chiều sâu đến từ **phân tầng bề mặt**, không từ đổ bóng: `--paper` → `--surface` → `--surface-2`, tách nhau bằng viền 1px `--line`. Bóng chỉ xuất hiện khi một lớp thực sự nổi trên trang.

**Key Characteristics:**
- Nền chấm mờ 22px, bề mặt phẳng, viền 1px thay cho đổ bóng.
- Một màu nhấn duy nhất (Signal Sky) dùng cho hành động, lựa chọn và trích dẫn.
- Chữ là nội dung: câu trả lời 15px/1.8, tối đa 70ch; UI 13,5px; nhãn 11px in hoa.
- Trạng thái luôn nói thật: thiếu căn cứ thì tô vàng, không đạt kiểm tra thì không hiển thị câu trả lời, nút nào không bấm được thì nói rõ vì sao (từ 21/11/2026 không còn nhãn "Sắp có" — bốn chỗ stub cũ đã có chức năng thật).
- Sáng/tối là hai bộ giá trị của cùng một bảng biến, không phải hai giao diện.

## Colors

Bảng màu lạnh, ít bão hoà, một cực nhấn xanh trời — cảm giác giấy tờ chứ không phải dashboard.

Mọi giá trị đều là biến CSS khai báo ở `frontend/src/index.css`; Tailwind map biến thành utility trong `tailwind.config.js`, nên không có hex nào rải trong component. Giao diện tối chỉ đổi giá trị biến dưới `[data-theme="dark"]`.

### Primary

- **Signal Sky** (#60A5FA, `--brand-400`): màu hành động duy nhất — nút gửi, "Cuộc trò chuyện mới", chip trích dẫn đang chọn (`.cite.is-active`), gạch chân tab đang mở, chấm trạng thái. Ở dark theme thành `#60A5FA` vẫn giữ vai trò, nhưng chữ/viền nhấn dùng `--brand-500 #7DB5FB` và `--brand-600 #93C2FC` để đủ tương phản trên nền tối.
- **Signal Sky Deep** (#2F6BC0, `--brand-600`): nhãn chữ trên nền nhấn nhạt ("Hỏi thử", bước tiến trình đang chạy); nút chứa chữ trắng dùng `--brand-700` (#255AA8 light / #2F6BC0 dark).
- **Signal Sky Soft / Wash** (#E1ECFC / #EFF5FE, dark `#233B5F` / `#1D314F`): nền của mục đang chọn trong sidebar/bảng và của trạng thái hover nhẹ; không dùng làm nền khối lớn.

### Neutral

- **Case-file Navy** (#2E3E58, `--ink`, dark `#E6EDF7`): tiêu đề, tên văn bản, chữ cần đọc chính xác. Cũng là màu logo và màu scrim (`scrim` = navy 30%).
- **Ink Body / Soft** (#34445E / #4A5A72, dark `#D4DFED` / `#BCC9DC`): thân câu trả lời và chữ UI mặc định.
- **Ink Mute / Faint / Ghost** (#5B6B82 / #6F8197 / #9AAAB9, dark `#96A7BE` / `#798BA3` / `#5D6E85`): nhãn phụ, metadata, placeholder (`--ink-mute`) và icon không tương tác.
- **Paper / Surface / Surface-2** (#FAFCFE / #FFFFFF / #EEF4FB, dark `#0F1520` / `#161D2A` / `#1F293B`): ba bậc nền; `--dot #E3EBF6` (dark `#1E2735`) vẽ lưới chấm trên `--paper`.
- **Line / Line-2 / Line-3** (#DCE6F4 / #C8D8ED / #B3C7E2, dark `#2D3A50` / `#3B4C68` / `#4D6182`): viền theo độ nhấn — `line` cho divider trong danh sách/hàng bảng, `line-2` cho khung bảng và điều khiển, `line-3` cho khối cần tách rõ (Composer, callout).

### Semantic

- **Citation wash / line / ink** (#EAF2FE / #C5DBFA / #2A64B8, dark `#1B2D49` / `#325282` / `#93C2FC`): toàn bộ ngôn ngữ trích dẫn — chip `.cite`, khối nguyên văn `.hl`, highlight trong câu trả lời.
- **Warn wash / line / ink / body** (#FFFBEB / #FCD34D / #92400E / #9A5B06, dark `#2B2210` / `#6E5419` / `#FCD34D` / `#F0C95A`): con số chưa đối chiếu (`.num-warn`), callout cảnh báo. Đây là màu duy nhất được phép ấm.
- **Success** (#15803D, dark `#4ADE80`): bước tiến trình đã xong, thông báo thành công. **Danger** (#B42318, dark `#F87171`, nền nhẹ `--err-bg`): lỗi, nút xoá. Không dùng đỏ cho nhấn thẩm mỹ.

### Named Rules

**The One Signal Rule.** Signal Sky xuất hiện trên ≤10% diện tích một màn hình. Sự hiếm của nó là điểm nhấn; nếu một khối cần "nổi bật" mà không phải hành động hay trích dẫn, hãy dùng bề mặt hoặc viền, không dùng xanh.
**The Citation Palette Rule.** Xanh nhạt của trích dẫn (`cite-*`) chỉ dành cho nội dung pháp lý có nguồn. Không dùng nó cho badge, thông báo hay nhãn trang trí, vì người dùng đã học rằng "xanh nhạt = bấm được để xem nguyên văn".

## Typography

**Display Font:** Inter (fallback `-apple-system, BlinkMacSystemFont, sans-serif`)
**Body Font:** Inter (cùng stack)
**Label/Mono Font:** JetBrains Mono cho số hiệu văn bản và `.code` (fallback `ui-monospace, monospace`)

**Đổi 21/11/2026:** chủ dự án chốt thay Be Vietnam Pro bằng **Inter** (Google Fonts, subset `vietnamese` đủ dấu, đủ 5 weight 400–800); lý do là độ dễ đọc ở cỡ UI 13,5px.

**Character:** Một family duy nhất, tiếng Việt đủ dấu ở mọi weight; phân cấp bằng weight và kích thước chứ không bằng family thứ hai. Số hiệu văn bản (`168/2024/NĐ-CP`) chuyển sang mono để dễ đối chiếu từng ký tự khi người dùng so với bản giấy. Toàn trang bật `font-variant-numeric: tabular-nums` — số tiền trong các khoản phạt phải thẳng cột khi đọc nhanh.

### Hierarchy

- **Display** (800, 26→32px qua `sm`, line-height 1.15, tracking −0.02em): chỉ tiêu đề trang chủ "Trợ lý luật giao thông".
- **Headline** (800, 19px; 18px cho tiêu đề view; 17px bold cho địa chỉ pháp lý trong panel): tiêu đề dialog, tên view, địa chỉ provision.
- **Title** (600–700, 14–15px): tên nút, tên cuộc trò chuyện, nhãn khối; đậm nhất khi là hành động.
- **Body** (400, 15px, line-height 1.8, tối đa 92ch): thân câu trả lời (`.answer`), chữ mang nội dung pháp lý (mở rộng >30% để tối ưu diện tích đọc).
- **UI** (400–600, 13,5px, line-height 1.55): mặc định cho mọi vùng điều khiển, bảng, danh sách; 12,5px cho metadata; 12px cho lỗi nhỏ.
- **Label** (700, 11px, tracking 0.05em, in hoa): nhãn nhóm gợi ý và caption cấu trúc ("Địa chỉ pháp lý", "Xử phạt vi phạm").

### Named Rules

**The 70ch Rule.** Thân câu trả lời không bao giờ rộng quá 70ch kể cả trên màn hình lớn; cột chat giữ 720px để dòng không vượt ngưỡng đó.
**The Tabular Numbers Rule.** Mọi con số hiển thị trên UI (mức phạt, ngày hiệu lực, số trang, chi phí) phải dùng `tabular-nums`; không tắt ở bất kỳ component nào.

## Layout

Khung một màn hình, không cuộn toàn trang: `h-dvh overflow-hidden flex`, chỉ vùng nội dung giữa cuộn.

- **Sidebar** 280px cố định từ `lg` (1024px); dưới `lg` thành drawer phủ scrim navy 30%, mở bằng nút menu ở Topbar.
- **Topbar** cao 56px, padding ngang 12px → 24px từ `sm`; tiêu đề cuộc trò chuyện bên trái, cụm nút ghost bên phải.
- **Cột chat** `max-w-[1000px]` canh giữa, padding ngang 16px → 24px; Composer ghim đáy cột, không ghim viewport toàn trang.
- **Trang chủ** `max-w-[1000px]`: logo, tiêu đề, composer, 3 câu gợi ý phẳng.
- **View danh sách văn bản** `max-w-[960px]`; bảng cuộn ngang trong khung có viền, `min-w-[560px]`.
- **Panel nguyên văn** cột phải 540px từ 1184px (kèm padding trái 0 để dính sát cột chat); dưới 1184px (bao gồm dải 1024–1183px) là sheet cao 78vh trượt từ đáy kèm scrim.
- **Nền** `.bg-dot-grid`: `radial-gradient(var(--dot) 1.1px, transparent 1.1px)` bước 22px trên `--paper`; chỉ đặt trên vùng `main`, không đặt trong panel/dialog.
- **Nhịp dọc**: cách 8px trong cụm, 12px giữa các phần tử điều khiển, 16px giữa các khối, 24px giữa các section; nhịp ngang theo thang 4px (8/12/16/24/40).
- **Breakpoint**: `sm` 640px, `lg` 1024px, và điểm chuyển panel tĩnh `1184px` (tránh nghẽn cột khi cả sidebar 280px và panel 540px mở cùng lúc).

## Elevation & Depth

**Phẳng, phân tầng bằng bề mặt.** Không có hệ thống đổ bóng. Chiều sâu diễn đạt bằng ba bậc nền (`--paper` ngoài cùng, `--surface` cho khối nội dung, `--surface-2` cho khối lùi lại như ô tìm kiếm, nền input, header bảng) và viền 1px theo ba bậc `--line`/`--line-2`/`--line-3`.

### Shadow Vocabulary

- **Overlay sheet** (`box-shadow: 0 20px 25px -5px rgb(0 0 0 / 0.1), 0 8px 10px -6px rgb(0 0 0 / 0.1)`, Tailwind `shadow-xl`): duy nhất cho panel nguyên văn ở mobile và màn hình ≤1183px, nơi một lớp thực sự nằm trên trang. Từ 1184px nó thành cột tĩnh và bóng bị tắt (`min-[1184px]:shadow-none`).

### Named Rules

**The Surface-Not-Shadow Rule.** Khối ở trạng thái nghỉ không có bóng. Muốn tách khối, đổi bậc nền hoặc đổi bậc viền; muốn báo "đang nổi trên trang", mới dùng `shadow-xl`.
**The Flat Scrim Rule.** Lớp phủ dùng scrim phẳng `rgba(46,62,88,0.30)` — không blur, không gradient, không vignette.

## Shapes

Ngôn ngữ hình học mềm, bo tròn theo vai trò, không theo kích thước:

- **Điều khiển** (nút, input, mục nav, thẻ nội dung): bo 12px (`rounded-xl`) — bán kính chủ đạo của hệ thống.
- **Mục nhỏ / nút phụ 32–36px**: 8px (`rounded-lg`).
- **Chip và nhãn**: 4px (`rounded-xs`), cố ý sắc hơn để đọc như "thẻ chỉ mục" trong hồ sơ, không lẫn với nút.
- **Sheet và dialog**: 16px ở mép bo (`rounded-t-2xl` cho sheet mobile, `rounded-xl` cho dialog).
- **Tròn hoàn toàn**: chỉ avatar, nút gửi và chấm trạng thái.
- **Viền**: 1px là mặc định; 2px chỉ cho gạch chân tab đang mở (`border-b-2`). Không dùng viền dày và không dùng viền màu một cạnh ở bất kỳ đâu, kể cả khối nguyên văn.

### Named Rules

**The No-Side-Stripe Rule.** Không khối nào được đánh dấu bằng thanh màu một cạnh (`border-left: 3px solid …`). Màu nhấn theo chiều dọc chỉ tồn tại dưới dạng gạch chân 2px của tab đang mở; mọi phân biệt khác dùng nền nhạt + viền 1px.

## Components

### Buttons

- **Shape:** bo 12px, cao 40px (nút chính), chữ 14px semibold.
- **Primary:** nền `--brand-400`, chữ trắng, padding ngang 20px; disabled thì nền `--line-2` chữ `--ink-ghost` (nút gửi tròn 40×40 giữ nguyên dạng tròn).
- **Ghost (Topbar):** nền `--surface` 90%, viền `--line-2`, chữ `--ink-mute` 12,5px semibold, padding 6px/12px; icon 16px màu `--ink-faint`.
- **Icon button:** 32–36px vuông bo 8–12px, không nền cho tới khi hover; luôn có `aria-label` tiếng Việt.
- **Hover / Focus:** không khai báo transition — trạng thái đổi tức thì; focus dựa trên viền `--brand-400` (input) hoặc outline mặc định của trình duyệt, không tự vẽ glow.
- **Disabled:** giảm opacity hoặc đổi sang nền `--line-2`, không đổi hình dạng.

### Chips (trích dẫn)

- **Style:** nền `--cite-bg`, viền 1px `--cite-line`, chữ `--cite-text` 11px semibold, cao 20px, bo 4px; số bên trong đậm 800 (`.cite .n`).
- **State:** `.cite.is-active` đảo sang nền Signal Sky + chữ trắng khi panel đang mở đúng trích dẫn đó. Đây là trạng thái duy nhất được đảo màu.

### Cards / Containers

- **Corner Style:** 12px.
- **Background:** `--surface` (khối chính) hoặc `--surface/90` khi nằm trên lưới chấm; `--surface-2` cho khối lùi (header bảng, note hiệu lực).
- **Shadow Strategy:** không có — xem Elevation.
- **Border:** 1px `--line` cho khối trong danh sách, `--line-3` cho khối cần tách khỏi nền (Composer, callout).
- **Internal Padding:** 12px (khối danh sách) → 16px (khối nội dung), 20–24px cho dialog.

### Inputs / Fields

- **Style:** cao 40px, bo 12px, nền `--surface-2`, viền 1px `--line`, chữ 14px `--ink`, placeholder `--ink-ghost`.
- **Composer:** khối nền `--surface`, viền `--line-3`, bo 12px, padding 12–16px; textarea 2 dòng, 14,5px medium, không viền riêng, chừa `padding-right` (48px / 112px khi đang tạo) cho nút hành động; nút gửi tròn nằm **trong** khung ở góc dưới phải và nút "Dừng tạo" thay đúng chỗ đó; không còn dải nút phụ phía trên khung (bỏ 22/11/2026 — trùng đường vào với nút "Văn bản pháp luật" trên topbar, và hàng đó làm khung gõ lùi xuống).
- **Focus:** viền đổi sang `--brand-400`; không đổi bóng, không đổi nền.
- **Error / Disabled:** lỗi dùng chữ `--err`/`#B42318` 12–13px ngay dưới field, không viền đỏ toàn khối; disabled thì nền `--surface-2` và `cursor-not-allowed`.

### Navigation

- **Sidebar:** nền `--paper` (trùng nền dot-grid khu chat, không `--surface` trắng — chốt 21/11/2026), divider phải 1px `--line`; tên sản phẩm `.sidebar-brand` **một dòng** 13,5px/700 `--ink`, tracking −0,015em, `white-space: nowrap` + ellipsis (không dùng `<br>`); nhãn nhóm ngày 12,5px semibold `--ink-faint`; mục 13,5px, cao ~36px, bo 12px; mục đang chọn nền `--paper` (hoà nền, chỉ còn viền) viền `--brand-200`, chữ `--ink` semibold, icon `--brand-400`.
- **Topbar:** không nền, không viền dưới; chỉ tiêu đề + cụm nút ghost.
- **Tabs (panel):** nhãn 13,5px semibold; tab đang mở chữ `--ink` + gạch chân 2px `--brand-400`, tab còn lại `--ink-mute`. Hai tab đều bấm được: "Nguyên văn trích dẫn" (chunk đang chọn + pager) và "Toàn văn" (nạp cả văn bản một lần theo `doc_id`, cuộn tới điều đang trích, điều bị sửa đổi/bãi bỏ có nhãn hiệu lực).

### Trạng thái & phản hồi (signature)

- **Ghi chú dưới composer** (`.home-note`, trang chủ): hai tầng canh giữa, cách 2px, `margin-top` 24px. Câu về giới hạn AI (`Chatbot là một AI và có thể mắc sai sót.`) 12,5px/600 `--ink-soft`; dòng dưới chỉ còn câu miễn trừ (`Thông tin chỉ mang tính tham khảo, không thay thế tư vấn pháp lý.`) 12px/1,55 `--ink-soft`, tối đa 56ch. Thông tin lưu dữ liệu KHÔNG nằm ở đây — nó ở note của `Composer` (chế độ chat) và `GuideModal`. Dùng `--ink-soft` (**6,81:1** trên `--paper`) chứ không `--ink-faint` (2,97:1 — dưới ngưỡng 4,5:1 cho chữ nhỏ).
- **Câu hỏi mẫu** (`.home-suggest`, trang chủ): danh sách phẳng 3 hàng, **không nhãn nhóm** (bỏ "XỬ PHẠT VI PHẠM" / "THỦ TỤC & PHẠT NGUỘI" — craft-floor ban kicker/eyebrow trên heading). Hàng là `button` bo 8px, viền 1px `--line`, nền `--surface`, padding 8/12, cách nhau 6px, chữ 13,5px/500 `--ink-soft`; nhãn phải "Hỏi thử" 12px/600 `--brand-500`; hover đổi viền `--line-3` + chữ `--ink`; focus `outline: 2px solid --brand-400`.
- **Hàng "Cuộc trò chuyện mới" + tìm kiếm** (`.new-chat-row`, sidebar): một khối cao 40px, bo 12px, nền `--brand-400`; CTA `.new-chat-btn` chiếm `flex: 1` (14px/600 trắng, icon `Plus` 16px stroke 2.5, padding ngang 14px); segment search `.new-chat-search-btn` rộng 40px, ngăn bằng `border-left: 1px rgba(255,255,255,0.35)`, icon `Search` 16px trắng `opacity: .8`. Search là stub: `disabled` + wrapper `title` "(SẮP CÓ)" + `cursor: not-allowed`, **không có hover** vì control không tương tác.
- **Callout** (`Notice`): khối bo 12px, viền 1px, 3 tông — `plain` (surface + line-3), `soft` (surface-2 + line-3), `warn` (warn-wash + warn-line, tiêu đề `warn-ink`, thân `warn-body`); icon 20px bên trái, tiêu đề semibold, thân 13,5px.
- **Tiến trình 5 bước** (Phân tích › Tra cứu › Bằng chứng › Viết câu trả lời › Kiểm tra trích dẫn): bước xong dùng `--ok` + icon check, bước đang chạy là pill nền `--brand-50`, viền `--brand-200`, chữ `--brand-600` kèm spinner, bước chưa tới là `--ink-ghost`. Thanh **chỉ hiện khi đang xử lý hoặc lỗi**; màn đã trả lời khớp mockup 03 — hết thanh bước, chỉ còn dòng "Đã kiểm tra N trích dẫn với nguyên văn" (đổi 21/11/2026, bỏ badge "✓ Hoàn tất").
- **Skeleton:** nền `--line`, bo 6px, `pulse-soft` 1,6s ease-in-out (opacity 1 → 0,55). Đây là animation duy nhất ngoài spinner.
- **Nguyên văn** (`.hl`): nền `--cite-bg`, viền 1px `--cite-line` đủ bốn cạnh, bo 12px, padding 10px/12px, chữ 13,5px/1,75 `--ink`, `overflow-wrap: anywhere`. Rằng đây là nguyên văn do panel nói (tab "Nguyên văn trích dẫn" + địa chỉ pháp lý ngay trên khối), không do một thanh màu bên cạnh.
- **Con số chưa đối chiếu** (`.num-warn`): nền `--warn-bg`, chữ `--warn-title`, gạch chân chấm `--warn-line`, weight 700 (tự đổi theo light/dark).
- **Tìm kiếm hội thoại** (sidebar): icon kính lúp trong `.new-chat-row` mở ô nhập tại chỗ (cùng khối 40px, nền `--brand-400`; input nền `--surface`, chữ `--ink`), debounce 250ms, tối thiểu 2 ký tự; kết quả một dòng mỗi hội thoại: tiêu đề + snippet quanh chỗ khớp (phần khớp `--brand-100`), Esc/× đóng và trả lại danh sách theo ngày. Khách lọc trên lịch sử `localStorage`, tài khoản gọi `GET /api/conversations?q=`.
- **Trang tra cứu văn bản** (`DocumentsView`): ô tìm ở đầu trang, dưới 2 ký tự hiện danh sách văn bản đầy đủ (3 cột như cũ); từ 2 ký tự hiện kết quả BM25 nhóm theo văn bản (số hiệu, tên, địa chỉ pháp lý, snippet tô sáng), bấm một kết quả mở toàn văn và cuộn tới điều khớp.

## Do's and Don'ts

### Do:

- **Do** lấy mọi màu từ biến CSS trong `frontend/src/index.css` và thêm cặp sáng/tối cùng lúc; không viết hex trực tiếp trong component.
- **Do** dùng Signal Sky cho đúng một vai trò mỗi khối: hành động chính, mục đang chọn, hoặc trích dẫn đang mở.
- **Do** tách khối bằng bậc nền và viền (`--surface-2`, `--line-2`, `--line-3`) trước khi nghĩ tới bóng.
- **Do** giữ thân câu trả lời ở 15px/1.8, tối đa 70ch, và bật `tabular-nums` cho mọi con số.
- **Do** nói thật về giới hạn: nút không bấm được thì `disabled` + `title` nói rõ vì sao (không dùng nhãn "Sắp có" nữa); câu trả lời không đạt kiểm tra trích dẫn thì không hiển thị, kèm lý do.
- **Do** viết mọi nhãn, `aria-label`, thông báo lỗi bằng tiếng Việt, giọng trung tính.

### Don't:

- **Don't** dùng gradient, glow hay shimmer trên chữ, nền, viền hay nút — chúng làm mờ ranh giới giữa nguyên văn và diễn giải.
- **Don't** dùng `backdrop-filter`, kính mờ hay ảnh nền mờ sau chữ.
- **Don't** dùng tím "AI", orb, sao lấp lánh, robot hay bất kỳ biểu tượng "chatbot thông minh" nào.
- **Don't** dùng pastel nhạt cho trạng thái cảnh báo hay lỗi: `warn-*` và `err` phải đủ tương phản để đọc trên nền sáng và tối.
- **Don't** thêm bóng cho card ở trạng thái nghỉ, và don't dùng viền dày hơn 1px (ngoại lệ duy nhất: gạch chân tab 2px).
- **Don't** đánh dấu khối bằng thanh màu một cạnh (`border-left: 3px solid …`): đó là tell của UI do máy sinh. Dùng nền nhạt + viền 1px, hoặc để tiêu đề dữ liệu có sẵn nói.
- **Don't** thêm breakpoint `md`/`xl` hay bậc thang mới khi `sm`/`lg` đã đủ; đừng đổi bán kính 12px của điều khiển sang hình dạng khác.
