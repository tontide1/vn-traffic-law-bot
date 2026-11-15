# 05: Composer mở rộng theo nội dung, tối đa 6 dòng

**Status:** ready-for-agent
**Blocked by:** 02 (cần `jsdom` + `@testing-library/react`); nếu cần chạy trước thì **05 sở hữu** `package.json`/lockfile và 02 rebase
**Chạy trên:** không cần máy mạnh.

**What to build:** hộp soạn câu hỏi cao dần theo **nội dung** (không đọc layout), từ 2 tới tối đa 6 dòng, quá thì cuộn trong hộp; reset
về 2 dòng sau khi gửi; giữ `Enter` gửi và `Shift+Enter` xuống dòng. Logic tính số dòng là **hàm thuần** để test được trong môi trường
không layout.

**Tiêu chí:**

- [ ] Hàm thuần `rowsFor(text, maxRows = 6)`: 0–1 dòng ⇒ 2; vượt ngưỡng ⇒ tăng; không bao giờ > 6; nội dung rỗng ⇒ 2.
- [ ] Component: gõ nội dung dài ⇒ hộp cao lên tới 6 dòng rồi ngừng; sau khi gửi ⇒ về 2 dòng.
- [ ] `Enter` gửi, `Shift+Enter` xuống dòng, `Enter` khi đang IME composition **không** gửi.
- [ ] Áp cho cả composer trang chủ và composer trong hội thoại (cùng component).
- [ ] Test hàm thuần + test DOM (jsdom) cho ba hành vi trên; không thêm bộ đếm ký tự.

## Comments
