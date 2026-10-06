# 03: Parser PDF có text layer → provision

**What to build:** Nhánh parser cho file PDF có text layer (VBHN/Công báo khi không có HTML toàn văn) → cùng schema provision như ticket 02 (cây Chương › Mục › Điều › Khoản › Điểm, ID theo ADR-0012). Mẫu để test (cổng qua thứ hai của P1, `PLAN.md`): `55-VBHN-VPQH.pdf` (Luật 36/2024 + 118/2025).

**Blocked by:** 02 (dùng chung schema provision và test harness)

**Status:** done

- [x] Lọc nhiễu trước khi tách provision:
  - [x] Header Công báo lặp lại giữa các trang: "CÔNG BÁO/Số …/Ngày …", "Người ký / Cơ quan / Thời gian ký" (đo trước: ~50 dòng ở 47-2024-TT-BGTVT)
  - [x] Dòng chỉ có số trang
  - [x] Footnote VBHN chen vào thân văn bản (vd "được sửa đổi, bổ sung bởi …") — tách riêng và **giữ lại** vì là bằng chứng quan hệ sửa đổi (dùng cho quan hệ ở giai đoạn sau của P1)
- [x] Thư viện nhẹ hỗ trợ font size + vị trí ký tự để nhận diện header/footnote và tiêu đề Điều (chọn và tra docs qua ctx7 khi làm; **không thêm dependency trong ticket này**, quyết khi implement). Fallback nếu cách nhẹ không qua cổng: Docling (tắt OCR, chạy offline, chỉ chạy trên máy Arch)
- [x] `pdftotext` báo `Bad block header in flate stream` trên 55-VBHN-VPQH.pdf — acceptance phải kiểm không mất trang và không mất chữ so với nguồn (so số trang 74 theo manifest, khớp với trang ký trong text)
- [x] Test regression như ticket 02 (ADR-0012)

## Comments

- Bằng chứng đo ngày 06/10/2026: `pdftotext 55-VBHN-VPQH.pdf` lặp lại nhiều `Syntax Error: Bad block header in flate stream`; 47-2024 header Công báo xuất hiện ngay từ trang đầu ("CÔNG BÁO/Số 15 + 16/Ngày 06-01-2025").
- Số liệu trên chỉ mang tính "những đã đo trước", chưa cover đầy đủ các trường hợp; còn lại phải đo khi làm.
- 06/10/2026 (pi): đã implement. Refactor dùng chung: phần nhận dạng Chương/Mục/Điều/Khoản/Điểm + kiểm ID trùng/thứ tự điểm tách thành `corpus/provision_parser.py` (`classify_text_blocks`), parser HTML (02) gọi lại — test của 02 vẫn xanh. Parser PDF `corpus/vbpl_pdf_parser.py` (`parse_vbhn_pdf`) nạp dòng PDF vào cùng hàm.
- Thư viện: **pdfminer.six 20260107, license MIT** (sản phẩm public/self-host — tránh AGPL như PyMuPDF), thuần Python, có font size + bbox từng ký tự (LTChar) — đủ tách footnote VBHN (12pt) khỏi thân (14pt) và bỏ số trên (9pt < 0.75×mode) dính vào thân. Không cần torch; Docling không cần đến. Đã tra docs qua ctx7 (library id /pdfminer/pdfminer.six) trước khi dùng. Thêm bằng `uv add pdfminer.six`.
- Dạng ID VBHN (ADR-0002/0012): `55/VBHN-VPQH@2026-03-23:Điều7.Khoản1.Điểma` — số hiệu VBHN + ngày hiệu lực dạng ISO (VBHN-VPQH không chứa năm; cần kèm ngày để duy nhất). doc_id truyền vào, không đoán từ text (PDF VBHN để trống ô số hiệu).
- Nhiễu lọc: header "CÔNG BÁO/Số …", khối "Người ký/Email/Cơ quan/Thời gian ký", dòng chỉ có số trang; header trang lặp "CỘNG HÒA…"/"Độc lập…" từ trang 2.
- Cổng qua 55-VBHN-VPQH.pdf: 74/74 trang (expected_pages=74, raise nếu lệch); không trang rỗng; **89 Điều liên tục 1..89** (Luật 36/2024 full), 10 Chương, 437 Khoản, 443 Điểm, không ID trùng; 30 node footnote giữ nguyên kèm marker ("1 Luật số 118/2025/QH15…", "2 Cụm từ „Bộ Lao động…"), gắn với Điều chứa tham chiếu.
- Kết quả lệnh: `uv run --extra dev pytest` 30 passed (test 55 dùng lru_cache 1 lần/phiên, ~12s); `uv run ruff check src tests` All checks passed; `uv run ruff format --check src tests` 12 files already formatted.
- Câu hỏi mở: (1) count chapter = 10 và content = 1567 — chapter cần đối chiếu số chương thật của Luật 36 (mục lục); content gồm cả dòng Phụ lục/mục lục không đánh số — ticket 05 (ranh giới Phụ lục) sẽ quyết. (2) footnote đầu tiên (trang 1) là header "CỘNG HÒA…" size 13 — giữ lại, chưa biết nên gắn đâu (parent None).
- 06/10/2026 (claude, review + sửa): số liệu ở comment trên của pi sai do 3 lỗi, đã sửa:
  (1) mỗi dòng PDF bị coi là một đoạn → khoản chỉ còn dòng đầu, phần còn lại thành `content` (1567 node); nay gộp dòng theo thụt đầu dòng (`x0` so với lề trái);
  (2) regex Chương có `re.I` nên dòng xuống hàng "chương trình…" thành Chương thứ 10; nay phân biệt hoa thường, nhận "CHƯƠNG I" và "Chương INHỮNG…" (không đổi kết quả trên HTML);
  (3) chữ số nhỏ coi hết là số chỉ footnote → xoá mất số mũ "cm3" khỏi thân và gắn footnote sai chỗ; nay chỉ nhận số chỉ khi đúng số footnote kế tiếp.
  Thêm: trang 74 là ảnh scan OCR không dấu → `_PAGE_ERRATA` (manifest mục 8), trang hỏng không có errata thì raise; đoạn không đánh số thuộc khoản đang mở (vd đoạn 2 của khoản 1 Điều 14); pin `pdfminer-six==20260107`; test PDF tách ra `tests/test_vbpl_pdf_parser.py`.
  Kết quả 55-VBHN: 9 Chương, 89 Điều (1..89), 444 khoản (có 18a, 2a), 443 điểm, 14 content, 47 footnote đánh số liên tục (45 gắn provision; số 1 và 45 gắn tiêu đề văn bản/Chương IX). `uv run --extra dev pytest` 32 passed; ruff check + format sạch.
