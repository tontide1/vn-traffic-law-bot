# 07: Parser PDF trên các đơn vị chỉ có PDF (đo 06/10/2026, cập nhật 07/10/2026)

**What to build:** Đưa `parse_vbhn_pdf` (ticket 03) qua cổng trên các đơn vị chỉ có PDF: 49/VBHN-VPQH, 58/VBHN-BXD, 65/VBHN-BXD, 74/2026/VBHN-TT-BXD, 27/VBHN-BXD, 29/VBHN-BXD, 47/2024/TT-BGTVT, 51/2024/TT-BGTVT (p1..p4), 36/2024/TT-BYT. Chuẩn đo như 55-VBHN (số Chương/Điều liên tục, ID trùng/raise, khoản trọn đoạn, footnote gắn đúng, trang OCR hỏng, header Công báo lọc đúng). `doc_id` 49/VBHN-VPQH là `49/VBHN-VPQH@2026-03-17` (chủ dự án chốt 07/10/2026; text layer p66 đọc được "ngay … thang 3 nam 2026", ngày 17 đọc từ ảnh trang).

**Blocked by:** 03 (parser). Liên quan 05 (ranh giới Phụ lục/văn bản sửa đổi — 4/6 lỗi dưới là cùng lớp với 05).

**Status:** done (08/10/2026; code ở `4ed736e`, `21c1695` — kiểm hồi quy lần đầu trên máy Arch, xem `## Comments`)

- [ ] Trang hỏng/trống — chốt 07/10/2026: chép **errata RỖNG có ghi nhận** vào manifest + `_PAGE_ERRATA` (mỗi trang: file, số trang, lý do, nội dung thô dưới đây) để recheck sau; tiêu chí "không mất trang" = **trang đọc được = trang parse + trang trong errata**. Chưa cần code trong ticket này; code + ghi manifest khi implement. Bảng errata rỗng (đo 06/10/2026, pdfminer):
  | File | Trang | Lý do | Nội dung thô |
  |---|---|---|---|
  | 47-2024-TT-BGTVT.congbao.pdf | 95 (cuối) | trang 0 dòng | — |
  | 51-2024-TT-BGTVT.congbao-p1..p4.pdf | 95 (cuối mỗi part) | trang 0 dòng (kèm dòng "(Xem tiếp Công báo số …)" ở trang trước) | — |
  | 65-VBHN-BXD.signed.pdf | 109 (giữa 2 mẫu biểu Phụ lục) | chỉ có số trang | `109` |
  | 58-VBHN-BXD.congbao-p2.pdf | 30, 31 | chỉ có số trang | `30` / `31` |
  Riêng 49-p66 (OCR không dấu, Điều 86 + chữ ký) và 58-p2-p27/28 (bỏ có chủ đích, xem dưới) là errata **có nội dung**, cũng ghi manifest + `_PAGE_ERRATA` khi implement.
- [ ] Ranh giới Phụ lục/mẫu biểu/QCVN (làm chung với 05) — chốt 07/10/2026: Phụ lục **có text layer** (bảng tốc độ 74-VBHN Điều 6/11, bảng khung chương trình trong Điều 12 của 58-p1, Phụ lục chương trình của 27, Phụ lục mẫu bảng của 29 và 65, QCVN 41:2024 trong 51) index dạng node **`kind="annex"` riêng, không thành Điều** (không sinh provision, không ID trùng thân văn bản). Bảng biểu phức tạp cần trích xuất ảnh/model vision chuyển sang **ticket 08**, parser text không xử lý phần hình.
- [ ] 47-2024: tiêu đề Chương căn giữa + dòng Điều đầu chương bị gộp một đoạn ("QUY ĐỊNH CHUNG Điều 1. …") nên 0 Điều — tách tiêu đề Chương/Điều khi gộp dòng
- [ ] 36-2024-TT-BYT — SỬA NHẬN ĐỊNH (07/10/2026): text layer **dùng được**, không phải font hỏng toàn văn. pdfminer trích đủ **Điều 1..10 trên p1–p4** (20 hit `Điều N`, xem Comments); parser ra 0 Điều vì tiêu đề Điều bị gộp vào giữa đoạn do body_size và rác bảng. Sửa gộp dòng trong parser để nhận dạng Điều 1..10; giữ nguyên PDF.
- [ ] 58-p2-p27/28 (mẫu GMS tiếng Anh, vi_ratio ~0) — chốt 07/10/2026: **BỎ, ghi errata "bỏ có chủ đích"** kèm lý do. `51-2024-TT-BGTVT.congbao-p5.pdf`: **BỎ** (chủ dự án chốt 07/10/2026 vì chỉ gồm hình vẽ biển báo chỉ dẫn không cần thiết).
- [ ] Header Công báo: kiểm lại leftover trên các file sau khi hết raise (hiện chỉ xác nhận được ở 74)
- [ ] Test: mỗi file parse không raise, 36-BYT nhận đủ Điều 1..10, số Điều/Chương khớp mục lục văn bản, không ID trùng, footnote gắn đúng provision, 1–2 khoản mẫu trọn đoạn

## Comments

- Đo ngày 06/10/2026 trên máy Arch bằng `uv run --extra dev python /tmp/measure_pdf_only.py` (+ `/tmp/deep_pdf.py`, `/tmp/measure_skip.py` đo bù bằng cách bỏ trang hỏng ở runtime — script ở `/tmp`, không commit). `doc_id` đo dùng ngày tạm (`@2026-03-XX`…); ngày chính xác chốt khi làm, theo ADR-0002 (lưu ý: ngày ký 49/VBHN nằm ở chính trang 66 đang hỏng).
- Kết quả từng file (trang = số trang pdfminer đọc / manifest):

| File | Trang | Parse | Chương/Điều | Footnote | Header CB |
|---|---|---|---|---|---|
| 49-VBHN-VPQH.pdf | 66/66 | RAISE `[66]` (OCR không dấu: "Di~u 86. Quy dinh chuy~n ti~p") | Bỏ p66 ở runtime: 6 Chương I–VI, **85 Điều 1..85 liên tục**, 384 khoản (4 short), 382 điểm, 40 content; khoản mẫu trọn đoạn | 41 (2 parentNone) | leftover 0 (bản ký số, không có header CB) |
| 58-VBHN-BXD.congbao-p1.pdf | 111 | RAISE ID trùng `Điều12.Khoản4` (lần đầu `"4. 5."` — ô "4."/"5." của **bảng** khung chương trình p21; lần sau `"4. Cán bộ tập huấn…"`) | chưa đo được | chưa đo được | raw 0 dòng CB (đúng, Công báo tách header kiểu khác) |
| 58-VBHN-BXD.congbao-p2.pdf | 153 | RAISE `[27, 28, 30, 31]`: p27–28 mẫu GMS **tiếng Anh** (vi≈0.006–0.035), p30–31 chỉ có số trang | Bỏ 4 trang: 3619 preamble, **0 Điều** (p2 toàn Phụ lục mẫu/biểu) | 1 (parentNone, ô bảng "Chuyến đi (Trip)…") | — |
| 65-VBHN-BXD.signed.pdf | 192/192 | RAISE `[109]` (trang chỉ có số trang, kẹp giữa 2 mẫu biểu Phụ lục) | Bỏ p109: RAISE tiếp ID trùng `Điều70.Khoản1` (khoản thật vs `"1. Mục đích, lý do… (1) quản lý… (4)"` trong mẫu biểu) | chưa đo được | leftover 0 ở lần đo bù |
| 74-VBHN-TT-BXD.congbao.pdf | 9/9 | **PASS duy nhất** | 3 Chương, **12 Điều 1..12**, 32 khoản (0 short), 10 điểm, 53 content (31 ở Điều 6 + 12 ở Điều 11 là ô **bảng** tốc độ/khoảng cách; đuôi Điều 12.Khoản2 dính chữ ký "Lê Anh Tuấn") | 4 (1 parentNone: footnote 1 về căn cứ ban hành của 09/2025; footnote 4 trích dài Điều 31/32 của 09/2025) | 9 dòng header CB lọc hết, leftover 0 |
| 27-VBHN-BXD.congbao.pdf | 151/151 | RAISE ID trùng `Điều34.Khoản1` (`"1. Đối với các khóa đào tạo…"` vs `"1. Mục đích, yêu cầu"` lặp từ p40 trong **Phụ lục** chương trình) | chưa đo được | footnote marker 25/26 dính sau "Điều 33./34." (cơ chế như 55) | raw 151 dòng CB |
| 29-VBHN-BXD.congbao.pdf + .signed.pdf | 90/90 cả hai | Cùng RAISE ID trùng `Điều47.Khoản1` (khoản hiệu lực vs `"1. Mẫu Bảng niêm yết…"` ở **Phụ lục** p56+) — hai nguồn giống nhau tới lúc raise | chưa đo được | marker 75 sau "Điều 47." | bản congbao raw 90 dòng CB, bản signed 0 dòng |
| 47-2024-TT-BGTVT.congbao.pdf | 95/95 | RAISE `[95]` (trang 0 dòng). Bỏ p95: **1281 preamble, 0 Điều** — đoạn `"QUY ĐỊNH CHUNG Điều 1. Phạm vi điều chỉnh…"` (Chương I gộp Điều 1), Chương II gộp Điều 4 tương tự; body_size mode rơi vào 13.0 trong khi tiêu đề Điều 14.0 | 6 Chương (text lẫn Điều), 6 section | 1 (parentNone, "Hướng dẫn ghi…") | leftover CB 0 nhưng vô nghĩa vì 0 Điều |
| 51-2024-TT-BGTVT.congbao-p1..p4.pdf | p1–p4 mỗi 95 trang (CB 1359+1360 → 1365+1366 nối tiếp; 3.1/7.8/20.4/30.8MB); part 5 đã BỎ 07/10/2026 | p1–p4 RAISE `[95]` (trang trống cuối mỗi part, kèm dòng "(Xem tiếp Công báo số …)"). Bỏ p95 ở p1: RAISE ID trùng `Điều1` (**Điều 1 TT** `"Ban hành kèm theo… QCVN"` vs **Điều 1 QCVN 41:2024** `"Phạm vi điều chỉnh"` — QCVN đánh số lại). | Thân TT chỉ có 2 Điều (Điều 1 ban hành QCVN + Điều 2 thi hành), còn lại là QCVN | — | p1 raw 94 dòng CB |
| 36-2024-TT-BYT.vanban.pdf | 14/14 | Không raise nhưng chỉ **34 preamble, 0 Điều** — NHẬN ĐỊNH CŨ SAI, sửa 07/10/2026: text layer trích đủ **Điều 1..10 (p1–p4)** (20 hit `Điều N`); parser hụt vì tiêu đề Điều bị gộp giữa đoạn + rác bảng, xem checklist | 0 | 0 | — |

- Việc cần sửa parser (chi tiết acceptance ở checklist trên): (1) cơ chế trang trống/hỏng thống nhất; (2) ranh giới Phụ lục + bảng trong Điều + QCVN (làm chung 05); (3) tách Chương/Điều khi gộp dòng ở 47; (4) sửa gộp dòng/header cho 36-BYT; (5) chính sách trang tiếng Anh 58-p2; (6) kiểm leftover CB sau khi hết raise.

## Kiểm độc lập 08/10/2026 (kiến trúc sư, máy Arch/Omarchy)

- Hồi quy nhánh PDF lần đầu chạy: `uv run --extra dev pytest tests/test_vbpl_pdf_parser.py tests/test_pdf_only_units.py tests/test_seam_gate.py -q`
  → **58 passed** (185s), trong đó có phép đọc thật bằng `pdftotext` từng trang đối chiếu `_PAGE_ERRATA`
  cho các PDF nhỏ. Toàn bộ `pytest tests/ -q` → **500 passed**; `ruff check .` sạch.
- Status chuyển `ready-for-agent` → `done` theo HANDOFF mục 3. Các ô checklist **không tick lại từng ô**:
  cổng ở đây là “parser chạy qua các đơn vị chỉ có PDF”, đã kiểm bằng test trên PDF thật; code ở
  `4ed736e` (parse đơn vị PDF qua errata trang + tách header) và `21c1695` (51-p1: Điều của Thông tư với
  QCVN là annex, bỏ latch 36).
- **Chưa kiểm trong lượt này** (việc của ticket 17, wave 2): cổng trang cho **cả** PDF lớn (29/VBHN 90 trang,
  218/2026 112 trang), nhật ký nhiễu trên trang thật, audit tiêu đề Chương/Mục trên 12 đơn vị,
  số chunk của 12 đơn vị PDF.



1. Trang trống (47-p95, 51-p1..p4-p95, 65-p109, 58-p2-p30/31): errata RỖNG có ghi nhận (bảng ở checklist); "không mất trang" = trang đọc được = trang parse + trang errata.
2. Phụ lục text layer → node `kind="annex"` (gộp ý ticket 05); Phụ lục dạng bảng phức tạp/ký hiệu → ticket 08.
3. 58-p2-p27/28 BỎ (errata "bỏ có chủ đích"); 51-p5 BỎ (chủ dự án chốt 07/10/2026 vì chỉ gồm hình vẽ biển báo chỉ dẫn không cần thiết).
4. 36-2024-TT-BYT: giữ PDF, sửa nhận định + sửa parser (checklist) — không đổi sang HTML vbpl.
5. 49/VBHN-VPQH: ngày ký 17/03/2026 → `doc_id 49/VBHN-VPQH@2026-03-17` (trang ký 66 vẫn cần errata gõ lại Điều 86).
6. 24/2026/TT-BXD: **29-VBHN-BXD (12/06/2026) đã hợp nhất cả 24/2026** — đối chiếu 07/10/2026: header p1 `29-VBHN-BXD.signed.pdf` liệt kê mục 2 "Thông tư số 24/2026/TT-BXD ngày 20/05/2026 … hl 01/06/2026"; nội dung Điều 14 (`"ghi rõ các nội dung không đạt trong biên bản kiểm tra … trong thời hạn 02 ngày làm việc kể từ ngày kết thúc kiểm tra"`, p35–36) và Điều 15 (`"Sở Xây dựng tổ chức kiểm tra các tiêu chí phân loại bến xe…"`, p35+p37) của 24/2026 đều có trong Điều 38 của 29-VBHN. Đã sửa `candidates.md` đơn vị 18 (bỏ 24/2026 khỏi +P); đơn vị 19 giữ 24/2026 (47/2024 chưa có VBHN).
