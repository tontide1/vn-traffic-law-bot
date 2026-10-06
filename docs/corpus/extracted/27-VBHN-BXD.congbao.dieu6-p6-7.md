---
kind: annex_extracted
doc_id: "27/VBHN-BXD"
title: Bảng khối lượng chương trình đào tạo hạng B, C1 (Điều 6)
source: docs/corpus/sources/27-VBHN-BXD.congbao.pdf
source_pages: 6-7
extracted_by: opencode-go/muse-spark-1.3-contributor#xhigh
extracted_at: 2026-10-07
auto_check: pass
---

<!-- Bảng do model vision trích từ ảnh trang; KHÔNG phải nguyên văn provision gốc.
     Kiểm tự động: mọi số trong bản trích phải xuất hiện trong text layer nguồn. -->

## Bảng khối lượng chương trình đào tạo hạng B, C1 (Điều 6) (27-VBHN-BXD.congbao.pdf, trang 6-7)

Điều 6. Đào tạo lái xe các hạng B, C1 - 1. Khối lượng chương trình và phân bổ thời gian đào tạo tối thiểu:

| STT | NỘI DUNG | ĐƠN VỊ TÍNH | Hạng B - Học xe chuyển số tự động (bao gồm cả xe ô tô điện) | Hạng B - Học xe chuyển số cơ khí (số sàn) | Hạng C1 |
|---|---|---|---|---|---|
| | I. Đào tạo lý thuyết | giờ | 136 | 152 | 152 |
| 1 | Pháp luật về giao thông đường bộ | giờ | 90 | 90 | 90 |
| 2 | Cấu tạo và sửa chữa thông thường | giờ | 8 | 18 | 18 |
| 3 | Đạo đức, văn hóa giao thông và phòng chống tác hại của rượu, bia khi tham gia giao thông | giờ | 10 | 16 | 16 |
| | Kỹ năng phòng cháy, chữa cháy và cứu nạn, cứu hộ | giờ | 4 | 4 | 4 |
| 4 | Kỹ thuật lái xe | giờ | 20 | 20 | 20 |
| 5 | Học phần mềm mô phỏng các tình huống giao thông | giờ | 4 | 4 | 4 |
| | II. Đào tạo thực hành | giờ | 60 | 76 | 85 |
| 1 | Thời gian học thực hành lái xe trên sân tập lái của 01 học viên | giờ | 34 | 34 | 35 |
| 2 | Thời gian học thực hành lái xe trên đường giao thông của 01 học viên | giờ | 24 | 40 | 48 |
| 3 | Thời gian học thực hành trên cabin học lái xe ô tô của 01 học viên | giờ | 2 | 2 | 2 |
| 4 | Tổng quãng đường học thực hành của 01 học viên | km | 950 | 1.050 | 1.050 |
| Trong đó | Quãng đường học thực hành lái xe trên sân tập lái của 01 học viên | km | 240 | 240 | 225 |
| | Quãng đường học thực hành lái xe trên đường giao thông của 01 học viên | km | 710 | 810 | 825 |
| | III. Tổng thời gian đào tạo | giờ | 196 | 228 | 237 |

## Kiểm tự động

- Nguồn: `pdftotext -f 6 -l 7 -layout docs/corpus/sources/27-VBHN-BXD.congbao.pdf`
- Số trong bản trích không thấy ở nguồn: không có
- Output thô của model: `/tmp/p1-08-pilot/out-27-dieu6.md`

## Prompt (nguyên văn)

```text
Anh la cac trang lien tiep (theo thu tu) cua Cong bao Viet Nam (PDF render), chua MOT bang bi vat qua nhieu trang.
Hay trich NGUYEN VAN bang do thanh MOT Markdown table duy nhat: gop tieu de cot tu trang dau; giu dung tung so lieu va thu tu hang; khong suy dien, khong bia, khong bo hang; o nao khong doc duoc thi ghi [?]; bo qua header/footer Cong bao va moi van ban khong thuoc bang.
Xuat: (1) ten bang/dieu neu co, (2) bang Markdown. Khong them van ban nao khac.
```
