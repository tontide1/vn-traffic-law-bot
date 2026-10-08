# Báo cáo của các agent (pi, opencode, omp) — phiên 07–08/10/2026

Các báo cáo gốc nằm ở `/tmp` của máy Ubuntu nên đã chép vào đây để dùng được trên máy khác.
**Đây là tài liệu tham khảo, không phải nguồn sự thật**: kết luận đã được kiến trúc sư kiểm lại
độc lập và ghi vào `## Comments` của từng ticket (`../issues/`); khi hai nơi khác nhau thì tin
`## Comments` và code. Mỗi báo cáo ghi số liệu của lúc viết, có thể đã đổi sau các vòng sửa.

## pi (luồng A: parser, registry, chunker, index) — viết code

| File | Nội dung |
|---|---|
| `pi-ticket09-report.md` | parser làm sạch (footer vbpl, tiêu đề Chương/Mục, đoạn nối, chữ ký) |
| `pi-ticket10-report.md` | tracer NĐ 168: nguồn → chunk → BM25 |
| `pi-ticket11-report1.md`, `pi-ticket11-report2.md` | registry v2 + 16 văn bản HTML; vòng 2: lọc 13/2025 theo đơn vị, errata 41/VBHN Điều 31 |
| `pi-ticket12-report1.md`, `pi-ticket12-report2.md` | chunker đầy đủ + bất biến; vòng 2: sửa Khoản lá lặp header/body |
| `pi-ticket18-and-vision-label-report.md` | kiểm nhãn `Bảng N` ở `vision_extract`; index BM25 áp trạng thái (phần HTML) |
| `pi-ticket17-ubuntu-part-report.md` | registry 13 văn bản PDF, ngày trích từ trang 1, cổng seam, nhật ký nhiễu PDF; **danh sách 6 mục phải chạy trên Arch** |

## opencode (luồng B: quan hệ) — viết code

| File | Nội dung |
|---|---|
| `opencode-ticket09-review.md` | review chéo parser ticket 09 |
| `opencode-ticket14-report.md` | bộ phân tích địa chỉ pháp lý |
| `opencode-ticket16-report1.md` / `report2.md` / `report3.md` | quan hệ sửa đổi/bãi bỏ: trích xuất; trạng thái lan xuống con; đích theo Chương + nhiều neo |
| `opencode-ticket15-report.md` | tham chiếu chéo (trích xuất). **Lỗi 151 Điều 1 trong báo cáo này đã được sửa sau đó** (xem `HANDOFF.md`) |

## omp (QA độc lập, chỉ đọc; chạy model Muse Spark 1.3 Contributor)

| File | Nội dung |
|---|---|
| `omp-vision-audit-ticket08.md` | kiểm bằng mắt 6 bản trích bảng: phát hiện 74 Điều 6 thiếu Bảng 1 (đã trích lại) |
| `omp-corpus-audit-ticket11.md` | soát 16 văn bản HTML: cấu trúc, parent, chú thích 41/VBHN. Hai mục "phát hiện mới" của báo cáo này là báo động giả (xem Comments ticket 11) |
| `omp-chunker-review-ticket12.md` | review code chunker và đọc 55 chunk |
| `omp-status-review-ticket18.md` | review `apply_status`, dựng trạng thái thật độc lập (28 / 8 / 2) |
| `omp-ticket16-crossgrade-round1.md`, `omp-ticket16-regrade-round3.md` | chấm chéo quan hệ sửa đổi (round 1: 55/62; round 3 sau sửa: 66/66, kiểm cả văn bản đích) |
| `omp-xref-grade-ticket15.md` | chấm chéo tham chiếu chéo: 74/82, 7 sai đều là 151 Điều 1 |
| `omp-embedding-model-research.md` | model nhúng `AITeamVN/Vietnamese_Embedding`: không tách từ, trần 2048, CLS + L2 |
| `../lexical-audit-16-html.md` | khoảng cách từ vựng đời thường ↔ chữ luật (BM25, 16 văn bản HTML; bản 19 đơn vị ở Comments ticket 17) |

## `prompts/`

Phong bì giao việc (đã dùng hoặc còn dở) để giao lại cho agent khác trên máy mới:

- `integrate-ticket-16-and-15-into-build.md`: tích hợp quan hệ sửa đổi, tham chiếu chéo và trạng thái vào bộ dựng (**đã làm xong** 08/10/2026, xem `HANDOFF.md` §3).
- `ticket-17-ubuntu-part-done.md`: phong bì phần Ubuntu của ticket 17 (đã làm xong).
- `lexical-audit-method.md`: cách đo khoảng cách từ vựng; **đã chạy lại trên đủ 19 đơn vị** (omp, 08/10/2026), kết quả ở Comments ticket 17, mục "Mốc (7)".
