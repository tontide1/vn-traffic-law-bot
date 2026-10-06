---
kind: annex_extracted
doc_id: "74/2026/VBHN-TT-BXD"
title: Bảng 1 + Bảng 2 - tốc độ khai thác tối đa (Điều 6)
source: docs/corpus/sources/74-VBHN-TT-BXD.congbao.pdf
source_pages: 4-5
extracted_by: opencode-go/muse-spark-1.3-contributor#xhigh
extracted_at: 2026-10-07
auto_check: pass
---

<!-- Bảng do model vision trích từ ảnh trang; KHÔNG phải nguyên văn provision gốc.
     Kiểm tự động: mọi số trong bản trích phải xuất hiện trong text layer nguồn. -->

## Bảng 1 + Bảng 2 - tốc độ khai thác tối đa (Điều 6) (74-VBHN-TT-BXD.congbao.pdf, trang 4-5)

Bảng 2
| Loại xe cơ giới đường bộ | Tốc độ khai thác tối đa (km/h) - Đường đôi; đường một chiều có từ hai làn xe cơ giới trở lên | Tốc độ khai thác tối đa (km/h) - Đường hai chiều; đường một chiều có một làn xe cơ giới |
|---|---|---|
| Xe ô tô chở người đến 28 chỗ không kể chỗ của người lái xe (trừ xe buýt); ô tô tải có trọng tải không lớn hơn 3,5 tấn | 90 | 80 |
| Xe ô tô chở người trên 28 chỗ không kể chỗ người lái xe (trừ xe buýt); ô tô tải có trọng tải trên 3,5 tấn (trừ ô tô xi téc) | 80 | 70 |
| Xe buýt; ô tô đầu kéo kéo sơ mi rơ moóc (trừ ô tô đầu kéo kéo sơ mi rơ moóc xi téc); xe mô tô; ô tô chuyên dùng (trừ ô tô trộn vữa, ô tô trộn bê tông lưu động) | 70 | 60 |
| Ô tô kéo rơ moóc; ô tô kéo xe khác; ô tô trộn vữa, ô tô trộn bê tông lưu động, ô tô xi téc, ô tô đầu kéo kéo sơ mi rơ moóc xi téc, ô tô kéo theo rơ moóc xi téc) | 60 | 50 |

## Kiểm tự động

- Nguồn: `pdftotext -f 4 -l 5 -layout docs/corpus/sources/74-VBHN-TT-BXD.congbao.pdf`
- Số trong bản trích không thấy ở nguồn: không có
- Output thô của model: `/tmp/p1-08-pilot/out-74-vbhn-4and5.md`

## Prompt (nguyên văn)

```text
Anh la cac trang lien tiep (theo thu tu) cua Cong bao Viet Nam (PDF render), chua MOT bang bi vat qua nhieu trang.
Hay trich NGUYEN VAN bang do thanh MOT Markdown table duy nhat: gop tieu de cot tu trang dau; giu dung tung so lieu va thu tu hang; khong suy dien, khong bia, khong bo hang; o nao khong doc duoc thi ghi [?]; bo qua header/footer Cong bao va moi van ban khong thuoc bang.
Xuat: (1) ten bang/dieu neu co, (2) bang Markdown. Khong them van ban nao khac.
```
