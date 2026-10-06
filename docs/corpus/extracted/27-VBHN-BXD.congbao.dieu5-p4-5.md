---
kind: annex_extracted
doc_id: "27/VBHN-BXD"
title: Bảng khối lượng chương trình đào tạo mô tô hạng A1, A, B1 (Điều 5)
source: docs/corpus/sources/27-VBHN-BXD.congbao.pdf
source_pages: 4-5
extracted_by: opencode-go/muse-spark-1.3-contributor#xhigh
extracted_at: 2026-10-07
auto_check: pass
---

<!-- Bảng do model vision trích từ ảnh trang; KHÔNG phải nguyên văn provision gốc.
     Kiểm tự động: mọi số trong bản trích phải xuất hiện trong text layer nguồn. -->

## Bảng khối lượng chương trình đào tạo mô tô hạng A1, A, B1 (Điều 5) (27-VBHN-BXD.congbao.pdf, trang 4-5)

Điều 5. Đào tạo lái xe mô tô các hạng A1, A, B1 — Khoản 1. Khối lượng chương trình và phân bổ thời gian đào tạo tối thiểu:
| STT | NỘI DUNG | ĐƠN VỊ TÍNH | Hạng A1 | Hạng A | Hạng B1 |
|---|---|---|---|---|---|
| I | Đào tạo lý thuyết |  | 9 | 20 | 36 |
| 1 | Pháp luật về giao thông đường bộ | giờ | 7 | 16 | 28 |
| 2 | Cấu tạo và sửa chữa thông thường | giờ | - | - | 4 |
| 3 | Kỹ thuật lái xe | giờ | 2 | 4 | 4 |
| II | Đào tạo thực hành |  | 3 | 12 | 8 |
| 4 | Thời gian học thực hành lái xe của 01 học viên | giờ | 3 | 12 | 8 |
| 5 | Quãng đường học thực hành lái xe của 01 học viên | km | - | - | 60 |
|  | Tổng thời gian đào tạo | giờ | 12 | 32 | 44 |

## Kiểm tự động

- Nguồn: `pdftotext -f 4 -l 5 -layout docs/corpus/sources/27-VBHN-BXD.congbao.pdf`
- Số trong bản trích không thấy ở nguồn: không có
- Output thô của model: `/tmp/p1-08-pilot/out-27-dieu5.md`

## Prompt (nguyên văn)

```text
Anh la cac trang lien tiep (theo thu tu) cua Cong bao Viet Nam (PDF render), chua MOT bang bi vat qua nhieu trang.
Hay trich NGUYEN VAN bang do thanh MOT Markdown table duy nhat: gop tieu de cot tu trang dau; giu dung tung so lieu va thu tu hang; khong suy dien, khong bia, khong bo hang; o nao khong doc duoc thi ghi [?]; bo qua header/footer Cong bao va moi van ban khong thuoc bang.
Xuat: (1) ten bang/dieu neu co, (2) bang Markdown. Khong them van ban nao khac.
```
