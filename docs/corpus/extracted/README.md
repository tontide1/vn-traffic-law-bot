# Bảng trích bằng model vision (`kind: annex_extracted`)

Thư mục này chứa **bảng biểu trích từ ảnh trang PDF** bằng model vision
(ticket [P1-08](../../../.scratch/p1-corpus/issues/08-vision-extract-tables-figures.md)).
Đây **không phải** provision nguyên văn: mỗi file có front-matter ghi `doc_id`,
`source_pages`, `extracted_by`, `extracted_at` và `auto_check`. Khi trích dẫn phải
hiển thị khác với provision gốc (không coi là nguyên văn).

## Quy ước

- Một **unit** = toàn bộ các trang mà một bảng vắt qua; gửi cả unit trong **một** lượt gọi
  model để gộp được tiêu đề cột + tên bảng từ trang đầu.
  Pilot 07/10/2026: tách trang làm mất header (`[?]`), gộp trang thì khớp hoàn toàn.
- **Bảng có nhiều nhóm cột** (tiêu đề nhóm lặp lại ở đầu mỗi trang, vd bảng nâng hạng GPLX ở
  27/VBHN-BXD Điều 7 — 4 nhóm cột) phải nói rõ trong prompt (dùng `--extra-prompt`) là "trích đủ tất cả
  nhóm cột, mỗi nhóm một bảng". Nếu không, model trả về **chỉ nhóm cột đầu** mà `auto_check` vẫn `pass`
  (vì mọi số đều có ở nguồn) — đây là lỗi đã xảy ra thật ngày 07/10/2026, xem Comments ticket 08.
- Model: `opencode-go/muse-spark-1.3-contributor#xhigh` qua
  `opencode run --standalone -m ... -f <png>`; ảnh render `pdftoppm -r 150`.
- Prompt nguyên văn nằm trong `PROMPT` của `src/traffic_law_chatbot/corpus/vision_extract.py`
  và được chép vào từng artifact.
- **Kiểm tự động** (`auto_check`): mọi số trong bản trích phải xuất hiện trong text layer
  của chính các trang nguồn (`pdftotext`). Không khớp → `needs-review`, không index.
  Kiểm này bắt được bịa/sai số, **không** bắt được lỗi gán sai cột.

## Chạy lại / thêm bảng

```bash
uv run python -m traffic_law_chatbot.corpus.vision_extract \
    --pdf docs/corpus/sources/<file>.pdf --doc-id "<doc_id>" \
    --title "<tên bảng>" --pages <first>-<last> --out docs/corpus/extracted/<tên>.md
# đóng gói lại từ output model đã chạy (tái kiểm, không gọi model):
... --raw <file output thô>
```

`doc_id` phải khớp `docs/corpus/manifest.md` (VBHN kèm ngày, theo ADR-0002).

## Phạm vi đã trích (07/10/2026)

| File | Văn bản | Trang | Bảng |
|---|---|---|---|
| `74-VBHN-TT-BXD.congbao.dieu6-p4-5.md` | 74/2026/VBHN-TT-BXD | 4–5 | Bảng 1 + Bảng 2 tốc độ khai thác tối đa (Điều 6) |
| `74-VBHN-TT-BXD.congbao.dieu11-p7-8.md` | 74/2026/VBHN-TT-BXD | 7–8 | Bảng 3 khoảng cách an toàn (Điều 11 khoản 2 điểm a) |
| `58-VBHN-BXD.congbao-p1.dieu12-p21.md` | 58/VBHN-BXD | 21 | Khung chương trình tập huấn nghiệp vụ vận tải (Điều 12) |
| `27-VBHN-BXD.congbao.dieu5-p4-5.md` | 27/VBHN-BXD | 4–5 | Khối lượng chương trình đào tạo mô tô A1, A, B1 (Điều 5) |
| `27-VBHN-BXD.congbao.dieu6-p6-7.md` | 27/VBHN-BXD | 6–7 | Khối lượng chương trình đào tạo hạng B, C1 (Điều 6) |
| `27-VBHN-BXD.congbao.dieu7-p8-12.md` | 27/VBHN-BXD | 8–12 | Khối lượng chương trình đào tạo nâng hạng GPLX (Điều 7), **4 nhóm cột** (cần `--extra-prompt`) |

Chủ động **không** trích (có lý do, xem ticket 08):

- `51-2024-TT-BGTVT.congbao-p5.pdf`: mô tả hình biển báo chỉ dẫn, chủ dự án đã bỏ file.
- 58/VBHN-BXD p27–28: mẫu GMS tiếng Anh, chủ dự án bỏ.
- Phụ lục mẫu biểu của 27/29/65 (mẫu bảng niêm yết, biểu mẫu, bảng mã lỗi API): là biểu mẫu
  không mang quy định dạng số, giá trị retrieval thấp, và chính chúng gây trùng ID provision.

## Việc còn lại của P1-08

- Chưa nạp `annex_extracted` vào Qdrant/BM25 v1 — chờ chủ dự án chốt (draft ADR-0015).
- Chưa có node `annex_extracted` do parser sinh ra; hiện artifact `.md` là nguồn, phần nối
  parser/index sẽ làm khi chốt ADR-0015.
