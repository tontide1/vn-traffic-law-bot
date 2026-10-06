---
kind: annex_extracted
doc_id: "58/VBHN-BXD"
title: Bảng cấu trúc chương trình tập huấn nghiệp vụ vận tải (Điều 12)
source: docs/corpus/sources/58-VBHN-BXD.congbao-p1.pdf
source_pages: 21
extracted_by: opencode-go/muse-spark-1.3-contributor#xhigh
extracted_at: 2026-10-07
auto_check: pass
---

<!-- Bảng do model vision trích từ ảnh trang; KHÔNG phải nguyên văn provision gốc.
     Kiểm tự động: mọi số trong bản trích phải xuất hiện trong text layer nguồn. -->

## Bảng cấu trúc chương trình tập huấn nghiệp vụ vận tải (Điều 12) (58-VBHN-BXD.congbao-p1.pdf, trang 21)

| TT | Nội dung tập huấn | Phân bố thời gian tập huấn |
|---|---|---|
| 1. | Bài 1<br>Kiến thức cơ bản về ngành vận tải ô tô Việt Nam và hệ thống các văn bản quy phạm pháp luật quản lý hoạt động kinh doanh vận tải | 02 giờ |
| 2. | Bài 2<br>Bồi dưỡng nghiệp vụ vận tải cho người lái xe để nâng cao chất lượng dịch vụ vận tải và bảo đảm an toàn giao thông; kỹ năng điều khiển phương tiện tiết kiệm nhiên liệu; kỹ năng xếp hàng hóa trên xe ô tô. | 16 giờ |
| 3. | Bài 3<br>Rèn luyện nâng cao đạo đức nghề nghiệp của người lái xe kinh doanh vận tải | 02 giờ |
| 4. | Bài 4<br>Trách nhiệm của tổ chức, cá nhân trong quản lý, sử dụng người lái xe kinh doanh vận tải | 02 giờ |
| 5. | Tổ chức kiểm tra | 02 giờ |
| **Tổng cộng:** |  | **24 giờ** |

## Kiểm tự động

- Nguồn: `pdftotext -f 21 -l 21 -layout docs/corpus/sources/58-VBHN-BXD.congbao-p1.pdf`
- Số trong bản trích không thấy ở nguồn: không có
- Output thô của model: `/tmp/p1-08-pilot/out-58-p1-021.md`

## Prompt (nguyên văn)

```text
Anh la cac trang lien tiep (theo thu tu) cua Cong bao Viet Nam (PDF render), chua MOT bang bi vat qua nhieu trang.
Hay trich NGUYEN VAN bang do thanh MOT Markdown table duy nhat: gop tieu de cot tu trang dau; giu dung tung so lieu va thu tu hang; khong suy dien, khong bia, khong bo hang; o nao khong doc duoc thi ghi [?]; bo qua header/footer Cong bao va moi van ban khong thuoc bang.
Xuat: (1) ten bang/dieu neu co, (2) bang Markdown. Khong them van ban nao khac.
```
