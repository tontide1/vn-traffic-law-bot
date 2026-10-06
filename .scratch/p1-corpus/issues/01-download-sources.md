# 01: Tải file nguồn cho 19 đơn vị index v1

**What to build:** Repo có đủ file nguồn cho cả 19 đơn vị index trong `docs/corpus/candidates.md` § "Đơn vị index v1", kể cả các văn bản ở cột **+P**, để parser ở P1 chạy được mà không phải lên mạng. Mỗi file truy được về nguồn chính thống và ngày tải.

**Blocked by:** None (can start immediately)

**Status:** done

- [x] Với mỗi văn bản: tải bản text (HTML toàn văn hoặc DOC/DOCX) nếu có, ưu tiên vbpl.vn (ADR-0001), kèm bản PDF Công báo/VBHN nếu có. Mọi file đều được commit (ADR-0010)
- [x] Một file manifest liệt kê từng file: số hiệu (VBHN kèm ngày), đơn vị index số mấy, URL nguồn, ngày tải, định dạng
- [x] Mỗi file được đối chiếu số hiệu và ngày trong header với `candidates.md`, vì số hiệu VBHN bị dùng lại qua các năm (`MEMORY.md`). Lệch thì không commit và ghi lại để chủ dự án xem
- [x] Chốt các ô ❓ của bảng đơn vị index (41/VBHN-BCA; 24/2026/TT-BXD; 37/2026/TT-BCA có sửa 47/2024 không) bằng nội dung file tải về, cập nhật `candidates.md`
- [x] Ghi nhận cấu trúc thật cho câu hỏi đang treo: văn bản nào có Phụ lục, QCVN kèm 51/2024/TT-BGTVT đánh số thế nào. Chỉ mô tả, chưa quyết cách tách provision
- [x] Văn bản nào chỉ có PDF thì ghi rõ trong manifest để quyết ở P1 (ADR-0010)

Cần trình duyệt headless (vbpl.vn render bằng JavaScript). Việc nhẹ, chạy được trên máy Ubuntu. Chủ dự án kiểm thử ngẫu nhiên trước khi đánh dấu xong.

## Comments

- 06/10/2026: xong 6/6 checkbox, chờ chủ dự án kiểm thử ngẫu nhiên. 59 file (~144MB) trong `docs/corpus/sources/` + `docs/corpus/manifest.md`; `candidates.md` đã chốt hết ô ❓.
- Cách tải: PDF trực tiếp bằng curl từ datafiles/congbao/vanban.chinhphu.vn và CSDL Bộ Công an; HTML toàn văn vbpl.vn bằng Playwright (headless + stealth, trang chi tiết mở trực tiếp theo ID — UI search của vbpl hỏng nút bấm, nhưng API search trả về ID trong POST flight data; MCP browser bị chặn 403). Script chỉ ở /tmp, không commit.
- Kết quả đối chiếu (chi tiết trong manifest): 3 ô ❓ chốt xong (41/VBHN-BCA tồn tại; 24/2026/TT-BXD sửa cả 36/2024, 72/2025 và 47/2024; 37/2026/TT-BCA không sửa 47/2024). Phát hiện thêm 62/2026/TT-BCA (sửa 79/2024) và 71/2025/TT-BXD (sửa 47/2024) → đã tải, đã vào +P. Lệch ghi nhận: PDF VBHN để trống ô số hiệu; 3 PDF scan cần OCR (236/238/94); VBHN 14/18/19 thiếu file (dùng văn bản thành phần); ID vbpl 177981 lạ đã loại.
- 06/10/2026: chủ dự án đã spot-check, đạt.
