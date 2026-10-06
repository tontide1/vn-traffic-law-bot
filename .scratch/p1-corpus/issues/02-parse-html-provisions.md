# 02: Parser HTML vbpl → provision

**What to build:** Parser đọc HTML toàn văn từ `docs/corpus/sources/*.vbpl.html` và tách văn bản thành provision theo cây cấu trúc Chương › Mục › Điều › Khoản › Điểm (`CONTEXT.md`). Output là danh sách provision với ID suy ra tất định từ địa chỉ pháp lý theo ADR-0012: số hiệu văn bản (VBHN kèm ngày, theo ADR-0002) + đường dẫn Điều › Khoản › Điểm (giữ nguyên ký hiệu gốc như "Điều 5a", "điểm đ"); Chương và Mục không vào ID vì số Điều duy nhất trong một văn bản.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] Parser chạy regex trên dòng text lấy theo thứ tự DOM; class `prov-*` trong HTML chỉ dùng để đối chiếu, không làm nguồn chính. Tệ nhất đã đo: `79-2024-TT-BCA.vbpl.html` có 40 dòng tiêu đề "Điều N." trong text nhưng chỉ 2 `prov-article` / 3 `prov-clause` / 2 `prov-item`; `37-2026-TT-BCA.vbpl.html` không có `prov-*` nào
- [ ] Mẫu để test (cổng qua thứ nhất của P1, `PLAN.md`): NĐ 168/2024 (`168-2024-ND-CP.vbpl.html`). File này có class `prov-*` đầy đủ (10 chapter / 25 section / 55 article / 332 clause / 909 item) nên dùng làm đối chứng: số Chương/Mục/Điều/Khoản/Điểm parser tách ra phải khớp, hoặc chênh lệch được giải thích trong test
- [ ] Bảng giữ dạng text (không parse thành cấu trúc); tệ nhất: `236-2026-ND-CP.vbpl.html` có 38 thẻ `<table>`
- [ ] 3 PDF scan 236/238/94 KHÔNG OCR — parser dùng HTML toàn văn vbpl tương ứng (manifest lưu ý 2)
- [ ] Test regression theo ADR-0012: đổi cách tách Điều/Khoản phải làm test fail trước khi gold set (ADR-0009) bị ảnh hưởng
- [ ] Test phát hiện provision bị gán nhầm cha (Khoản/Điểm dính sang Điều kề bên → sai ID theo ADR-0012)

## Quyết định

- 06/10/2026: chủ dự án chốt đơn vị 15 dùng 41/VBHN-BCA (.doc) theo ADR-0002 + ADR-0012 (ID theo số hiệu VBHN kèm ngày, tránh đổi ID khi gold set đã gắn); văn bản thành phần 79/2024 + 13/2025 + 51/2025 chỉ dùng đối chứng. Chuyển đổi ở ticket 04.

## Comments

- Số liệu bằng chứng đo trên file nguồn ngày 06/10/2026 (grep): 79-2024 40 tiêu đề "Điều N." (216 lần chữ "Điều" kể cả tham chiếu) / 2 prov-article; 37-2026 0 `prov-*`; 236 38 `<table>`; `pdftotext` báo `Bad block header in flate stream` trên 55-VBHN (đưa vào ticket 03).
