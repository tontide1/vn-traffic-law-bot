# 05: Composer mở rộng theo nội dung, tối đa 6 dòng

**Status:** done (16/11/2026)
**Blocked by:** 02 (cần `jsdom` + `@testing-library/react`); nếu cần chạy trước thì **05 sở hữu** `package.json`/lockfile và 02 rebase
**Chạy trên:** không cần máy mạnh.

**What to build:** hộp soạn câu hỏi cao dần theo **nội dung** (không đọc layout), từ 2 tới tối đa 6 dòng, quá thì cuộn trong hộp; reset
về 2 dòng sau khi gửi; giữ `Enter` gửi và `Shift+Enter` xuống dòng. Logic tính số dòng là **hàm thuần** để test được trong môi trường
không layout.

**Tiêu chí:**

- [x] Hàm thuần `rowsFor(text, maxRows = 6)`: 0–1 dòng ⇒ 2; vượt ngưỡng ⇒ tăng; không bao giờ > 6; nội dung rỗng ⇒ 2.
- [x] Component: gõ nội dung dài ⇒ hộp cao lên tới 6 dòng rồi ngừng; sau khi gửi ⇒ về 2 dòng.
- [x] `Enter` gửi, `Shift+Enter` xuống dòng, `Enter` khi đang IME composition **không** gửi.
- [x] Áp cho cả composer trang chủ và composer trong hội thoại (cùng component).
- [x] Test hàm thuần + test DOM (jsdom) cho ba hành vi trên; không thêm bộ đếm ký tự.

## Comments

### 16/11/2026 — xong

`src/lib/composer.ts` là hàm thuần `rowsFor(text, maxRows = 6)`: đếm dòng logic (`\n`) rồi cộng ước lượng wrap
(`WRAP = 60` ký tự/dòng, hằng số chứ không đọc layout), kẹp trong `[2, maxRows]`. Không đọc `scrollHeight`,
không thêm bộ đếm ký tự; `Composer.tsx` chỉ đổi `rows={2}` → `rows={rowsFor(v)}`, phần `Enter`/`Shift+Enter`/IME
giữ nguyên (đã có sẵn nhánh `!e.nativeEvent.isComposing`). Cả hai chỗ dùng composer (`App.tsx` trang chủ và trong
hội thoại) là cùng một component nên không phải sửa gì thêm. `package.json`/lockfile **không** đổi: 02 đã thêm
`jsdom` + `@testing-library/react` từ trước, nên 05 không phải sở hữu hai tệp đó.

**Test** — `src/lib/composer.test.ts` (hàm thuần, môi trường `node`) và `src/components/Composer.test.tsx`
(`@vitest-environment jsdom`, bật theo tệp):

```
$ npx vitest run
Test Files  7 passed (7)
     Tests  26 passed (26)
$ npx tsc --noEmit   # sạch
$ npm run build      # dist/ + dist-admin/ xanh
```

Ba mutation (mỗi lần hoàn nguyên sau khi chạy): bỏ `!e.nativeEvent.isComposing` ⇒ test IME đỏ (`expected "vi.fn()"
to not be called at all`); bỏ `Math.min(maxRows, …)` ⇒ 2 test đỏ (`expected 1667 to be 6`, `expected 7 to be 6`);
đổi `rows={rowsFor(v)}` về `rows={2}` ⇒ test DOM đỏ (`expected 2 to be greater than 2`).

**Kiểm tay trên trình duyệt thật** (dev `http://localhost:58081`, backend không chạy nên `/api/*` 502 — không ảnh
hưởng composer), đo `rows` và chiều cao hộp:

| nội dung | `rows` | cao | `scrollHeight` / `clientHeight` |
|---|---|---|---|
| rỗng | 2 | 43,5 px | 44 / 44 |
| 150 ký tự | 3 | 65,25 px | 65 / 65 |
| 600 ký tự | 6 | 130,5 px | 152 / 131 |
| 6000 ký tự | 6 | 130,5 px | 1392 / 131 |
| sau `Enter` | 2 | 43,5 px | 44 / 44 |

Quá 6 dòng ⇒ cao đứng yên, `scrollHeight` vượt `clientHeight` ⇒ cuộn trong hộp. `Shift+Enter` chèn `\n` và
**không** phát request `/api/chat` nào (đếm request = 0); `Enter` gửi và reset về 2 dòng.

**Chưa kiểm:** `Enter` trong lúc IME composition thật (bộ gõ tiếng Việt) — chỉ kiểm bằng jsdom với
`isComposing: true`; cần HITL trên máy có bộ gõ để xác nhận.
