# 03: Parser PDF có text layer → provision

**What to build:** Nhánh parser cho file PDF có text layer (VBHN/Công báo khi không có HTML toàn văn) → cùng schema provision như ticket 02 (cây Chương › Mục › Điều › Khoản › Điểm, ID theo ADR-0012). Mẫu để test (cổng qua thứ hai của P1, `PLAN.md`): `55-VBHN-VPQH.pdf` (Luật 36/2024 + 118/2025).

**Blocked by:** 02 (dùng chung schema provision và test harness)

**Status:** ready-for-agent

- [ ] Lọc nhiễu trước khi tách provision:
  - [ ] Header Công báo lặp lại giữa các trang: "CÔNG BÁO/Số …/Ngày …", "Người ký / Cơ quan / Thời gian ký" (đo trước: ~50 dòng ở 47-2024-TT-BGTVT)
  - [ ] Dòng chỉ có số trang
  - [ ] Footnote VBHN chen vào thân văn bản (vd "được sửa đổi, bổ sung bởi …") — tách riêng và **giữ lại** vì là bằng chứng quan hệ sửa đổi (dùng cho quan hệ ở giai đoạn sau của P1)
- [ ] Thư viện nhẹ hỗ trợ font size + vị trí ký tự để nhận diện header/footnote và tiêu đề Điều (chọn và tra docs qua ctx7 khi làm; **không thêm dependency trong ticket này**, quyết khi implement). Fallback nếu cách nhẹ không qua cổng: Docling (tắt OCR, chạy offline, chỉ chạy trên máy Arch)
- [ ] `pdftotext` báo `Bad block header in flate stream` trên 55-VBHN-VPQH.pdf — acceptance phải kiểm không mất trang và không mất chữ so với nguồn (so số trang 74 theo manifest, khớp với trang ký trong text)
- [ ] Test regression như ticket 02 (ADR-0012)

## Comments

- Bằng chứng đo ngày 06/10/2026: `pdftotext 55-VBHN-VPQH.pdf` lặp lại nhiều `Syntax Error: Bad block header in flate stream`; 47-2024 header Công báo xuất hiện ngay từ trang đầu ("CÔNG BÁO/Số 15 + 16/Ngày 06-01-2025").
- Số liệu trên chỉ mang tính "những đã đo trước", chưa cover đầy đủ các trường hợp; còn lại phải đo khi làm.
