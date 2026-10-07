# Vision audit bằng mắt — 6 artifact `annex_extracted` (P1-08 / ADR-0015)

Người kiểm: omp (wA:p4, QA độc lập, chỉ đọc). Ngày: 2026-10-07.
Model xem ảnh: Muse Spark 1.3 Contributor (chính model ADR-0015 yêu cầu). Không viết code trích/sửa bảng; chỉ `pdftoppm` render ảnh, còn lại đọc bằng mắt.

## 1. Phương pháp

- Render đúng trang theo front-matter (`source_pages`, chỉ số trang PDF cho `pdftoppm -f/-l` và `pdftotext`):
  - `74-VBHN-TT-BXD.congbao.pdf` p4–5 → `/tmp/omp/74-4.png`, `74-5.png`; p7–8 → `/tmp/omp/74b-7.png`, `74b-8.png` (`-r 150`, PNG).
  - `58-VBHN-BXD.congbao-p1.pdf` p21 → `/tmp/omp/58-021.png`.
  - `27-VBHN-BXD.congbao.pdf` p4–12 → `/tmp/omp/27-004.png` … `27-012.png`.
- Tổng 14 trang ảnh, xem từng ảnh, đối chiếu từng ô (nhãn hàng/cột, đơn vị, từng con số, ô trống/gạch ngang, gộp ô, chú thích).
- `doc_id` cả 6 artifact khớp `docs/corpus/manifest.md` (27/VBHN-BXD 12/06/2026; 58/VBHN-BXD 02/07/2026; 74/2026/VBHN-TT-BXD 15/09/2026).
- Quy ước trang: front-matter dùng **chỉ số trang PDF** (đúng quy ước render/kiểm `pdftotext -f/-l`). Số trang in trên đầu trang Công báo lệch so với chỉ số PDF: 74 → +2 (PDF p4–5 = trang in 6–7; PDF p7–8 = trang in 9–10), 27 → +1 (PDF p4 = trang in 5 … PDF p12 = trang in 13), 58-p1 → +0 (PDF p21 = trang in 21, khớp tuyệt đối). Render đúng trang bảng trong cả 6 ca — **không có ca nào lệch trang**.
- Không có ô nào không đọc được ở `-r 150`; không cần dùng `[?]`. Không có thuật ngữ nào phải tra thêm (nghĩa số liệu rõ theo ngữ cảnh bảng).

## 2. Bảng tóm tắt

| # | Artifact | Trang PDF (trang in) | Bảng trên ảnh | Kết luận |
|---|---|---|---|---|
| 1 | `74-VBHN-TT-BXD.congbao.dieu6-p4-5.md` | 4–5 (in 6–7) | Bảng 1 (khoản 1, trong dân cư, 1 hàng 60/50) + Bảng 2 (khoản 2, ngoài dân cư, 4 hàng) | **THIẾU — mất toàn bộ Bảng 1** (nghiêm trọng, đổi nghĩa pháp lý) |
| 2 | `74-VBHN-TT-BXD.congbao.dieu11-p7-8.md` | 7–8 (in 9–10) | Bảng 3 (4 hàng khoảng cách) | **ĐÚNG** |
| 3 | `58-VBHN-BXD.congbao-p1.dieu12-p21.md` | 21 (in 21) | Bảng cấu trúc tập huấn (5 hàng + tổng) | **ĐÚNG** |
| 4 | `27-VBHN-BXD.congbao.dieu5-p4-5.md` | 4–5 (in 5–6) | Bảng Điều 5 (3 cột hạng A1/A/B1, 8 hàng) | **ĐÚNG** |
| 5 | `27-VBHN-BXD.congbao.dieu6-p6-7.md` | 6–7 (in 7–8) | Bảng Điều 6 (3 cột B-TĐ/B-sàn/C1, 15 hàng) | **ĐÚNG** |
| 6 | `27-VBHN-BXD.congbao.dieu7-p8-12.md` | 8–12 (in 9–13) | Bảng Điều 7, đủ 4 nhóm cột (5+4+4+6 cột hạng, mỗi nhóm 13 hàng) | **ĐÚNG** |

`auto_check: pass` ở cả 6 file là đúng ở mức "số có mặt trong nguồn", nhưng đúng như cảnh báo ở ticket 08: nó **không phát hiện được ca thiếu Bảng 1** (ca #1) vì các số 60/50 của Bảng 1 trùng với số đã có ở Bảng 2.

## 3. Chi tiết sai lệch

### 3.1. Artifact #1 — `74-VBHN-TT-BXD.congbao.dieu6-p4-5.md`: THIẾU Bảng 1 (nghiêm trọng)

- Tiêu đề file ghi "Bảng 1 + Bảng 2" nhưng thân file **chỉ có Bảng 2** (4 hàng 90/80, 80/70, 70/60, 60/50). Toàn bộ Bảng 1 trên ảnh (trang in 6, PDF p4) bị mất:
  - Vị trí: dưới khoản 1 Điều 6 ("Tốc độ khai thác tối đa … trong khu vực đông dân cư"), nhãn "Bảng 1" phía trên bảng.
  - Cấu trúc ảnh: 2 nhóm cột — "Đường đôi; đường một chiều có từ hai làn xe cơ giới trở lên" | "Đường hai chiều; đường một chiều có một làn xe cơ giới"; 1 hàng dữ liệu: "Các loại xe cơ giới, trừ các xe được quy định tại Điều 7 và Điều 8 Thông tư này" | **60** | **50** (km/h).
- Mức nghiêm trọng: **đổi nghĩa pháp lý (cao nhất)**. Bảng 1 là tốc độ **trong khu vực đông dân cư** (60/50 cho mọi xe cơ giới phổ thông); Bảng 2 là **ngoài khu vực đông dân cư**. Index thiếu Bảng 1 → câu hỏi "tốc độ tối đa trong khu dân cư" hoặc không có đáp án, hoặc suy ra nhầm 90/80 của Bảng 2. Đây đúng là lớp lỗi ADR-0015 Consequences đã cảnh báo (`auto_check` không bắt được thiếu/sai cột).
- Phần Bảng 2 trong file: đối chiếu từng ô **khớp toàn bộ** — 4 nhãn hàng, 4 cặp số (90/80, 80/70, 70/60, 60/50), tiêu đề nhóm "Tốc độ khai thác tối đa (km/h)" và 2 tiêu đề cột con. Dấu ")" thừa cuối hàng 4 ("…rơ moóc xi téc)") có thật trên ảnh (văn bản gốc in thừa) — bản trích giữ nguyên là đúng, không sửa.
- Thiếu phụ thêm (nhẹ, trình bày): file không ghi ngữ cảnh khoản (Bảng 1 = khoản 1 trong dân cư, Bảng 2 = khoản 2 ngoài dân cư). Nên bổ sung khi sửa để retrieval khỏi lẫn hai bảng.

**Khối markdown đề xuất để chủ dự án quyết (chèn trước Bảng 2 hiện có, giữ nguyên Bảng 2):**

```markdown
Bảng 1 (khoản 1 Điều 6 — trong khu vực đông dân cư)
| Loại xe cơ giới đường bộ | Tốc độ khai thác tối đa (km/h) - Đường đôi; đường một chiều có từ hai làn xe cơ giới trở lên | Tốc độ khai thác tối đa (km/h) - Đường hai chiều; đường một chiều có một làn xe cơ giới |
|---|---|---|
| Các loại xe cơ giới, trừ các xe được quy định tại Điều 7 và Điều 8 Thông tư này | 60 | 50 |

Bảng 2 (khoản 2 Điều 6 — ngoài khu vực đông dân cư)
[bảng hiện có giữ nguyên]
```

### 3.2. Artifact #2 — `74-VBHN-TT-BXD.congbao.dieu11-p7-8.md`: ĐÚNG

- Ảnh: tiêu đề cột "Tốc độ lưu hành (V km/h)" | "Khoảng cách an toàn (m)"; hàng 1 (trang in 9) `V = 60 → 35`; 3 hàng còn lại (trang in 10) `60 < V ≤ 80 → 55`, `80 < V ≤ 100 → 70`, `100 < V ≤ 120 → 100`. Bản trích khớp cả 4 hàng, đúng toán tử `=`/`<`/`≤`, đúng đơn vị (km/h, m).
- Ngữ cảnh "Điều 11 khoản 2 điểm a" đúng (điểm a: mặt đường khô ráo, không sương mù…). Dòng tên bảng dài trong file ("Khoảng cách an toàn giữa hai xe…") là tên Điều 11, trên ảnh chỉ in "Bảng 3" — chỉ là diễn đạt thêm, không sai số liệu.
- Bảng vắt trang nhưng header chỉ ở trang đầu là đủ (bảng 2 cột đơn giản, trang sau vẫn rõ 2 cột) — không mất thông tin.

### 3.3. Artifact #3 — `58-VBHN-BXD.congbao-p1.dieu12-p21.md`: ĐÚNG

- Ảnh trang in 21: 3 cột (TT | Nội dung tập huấn | Phân bố thời gian tập huấn), hàng 1–4: Bài 1 → 02 giờ, Bài 2 → 16 giờ, Bài 3 → 02 giờ, Bài 4 → 02 giờ; hàng 5 "Tổ chức kiểm tra" → 02 giờ; "Tổng cộng:" → 24 giờ. Khớp toàn bộ nhãn (kể cả "Bài 1/2/3/4" đứng riêng dòng đầu mỗi ô) và số giờ. Tổng 2+16+2+2+2 = 24 tự nhất quán.
- Khác trình bày duy nhất: ảnh gộp ô hàng "Tổng cộng:" qua 2 cột đầu, bản trích tách thành `| **Tổng cộng:** |  | **24 giờ** |` — không đổi nghĩa.
- Phần chữ dẫn phía trên bảng ("Khối lượng kiến thức tối thiểu: 04 bài…; thời gian tập huấn tối thiểu 24 giờ") nằm ngoài phạm vi bảng, file không trích là đúng phạm vi.

### 3.4. Artifact #4 — `27-VBHN-BXD.congbao.dieu5-p4-5.md`: ĐÚNG

- Ảnh (trang in 5): 6 cột STT | NỘI DUNG | ĐƠN VỊ TÍNH | Hạng A1 | Hạng A | Hạng B1 (nhóm "HẠNG GIẤY PHÉP LÁI XE"); 8 hàng khớp từng ô: I lý thuyết 9/20/36; Pháp luật 7/16/28 (giờ); Cấu tạo "-"/"-"/4; Kỹ thuật 2/4/4; II thực hành 3/12/8; Thời gian TH 3/12/8 (giờ); Quãng đường "-"/"-"/60 (km); Tổng 12/32/44 (giờ).
- Ô trống ĐVT ở hàng I/II, dấu "-" ở A1/A quãng đường, STT trống ở hàng Tổng: bản trích thể hiện đúng. Tổng cộng tự nhất quán (9+3=12, 20+12=32, 36+8=44).
- Chú thích footnote ² dưới bảng (khoản 1 sửa đổi bởi TT 17/2026/TT-BXD, hiệu lực 01/07/2026) nằm ngoài bảng, không trích là đúng phạm vi — nhưng index nên biết Điều 5 khoản 1 là bản đã sửa đổi.

### 3.5. Artifact #5 — `27-VBHN-BXD.congbao.dieu6-p6-7.md`: ĐÚNG

- Ảnh vắt trang in 7–8, header gộp ở trang đầu đầy đủ, trang sau lặp lại header nên không mất cột. 6 cột: STT | NỘI DUNG | ĐVT | B số tự động (gồm cả xe điện) | B số sàn | C1. Cả 15 hàng khớp từng ô, gồm các ô dễ nhầm đã kiểm kỹ: Cấu tạo 8/18/18; Đạo đức 10/16/16; PCCC 4/4/4 (STT trống — đúng ảnh); Kỹ thuật 20/20/20; Mô phỏng 4/4/4; II thực hành 60/76/85 (giờ); sân 34/34/35; đường 24/40/48; cabin 2/2/2; tổng quãng đường 950/1.050/1.050 (km); trong đó sân 240/240/225; trong đó đường 710/810/825; III tổng 196/228/237.
- Mọi tổng cộng tự nhất quán (VD 240+710=950; 225+825=1.050; 152+76=228; 152+85=237). Không có ô gộp/dấu gạch ngoài các ô đã nêu.

### 3.6. Artifact #6 — `27-VBHN-BXD.congbao.dieu7-p8-12.md`: ĐÚNG, đủ 4 nhóm cột

- Đếm nhóm/cột trên ảnh khớp file: nhóm 1 (trang in 9) 5 cột B→C1/C/D1/D2/BE; nhóm 2 (trang in 10) 4 cột C1→C/D1/D2/C1E; nhóm 3 (trang in 11–12) 4 cột C→D1/D2/D và "C, D1, D2 và D lên CE"; nhóm 4 (trang in 12–13) 6 cột D1→D2/D/D1E, D2→D/D2E, D→DE. Mỗi nhóm 13 hàng (I lý thuyết + 5 hàng chi tiết + II thực hành + 3 hàng + 2 hàng "Trong đó" + III tổng).
- Đối chiếu từng ô cả 4 nhóm: khớp toàn bộ, không sai cột nào. Điểm đã kiểm kỹ vì số lặp nhiều giữa các cột: nhóm 1 (I: 20/40/48/48/40; II: 9/17/27/27/17; Tổng quãng đường 120/240/380/380/240; sân 15/30/52/52/30; đường 105/210/328/328/210; III 29/57/75/75/57); nhóm 2 (I: 20/24/40/40; II: 9/14/17/27; quãng đường 120/190/240/380; sân 15/26/30/40; đường 105/164/210/340; III 29/38/57/67); nhóm 3 (I: 20/24/48/40; II: 9/14/27/17; quãng đường 120/190/380/240; sân 15/26/52/30; đường 105/164/328/210; III 29/38/75/57); nhóm 4 (I: 20/40/40/24/40/40; II: 9/27/27/14/27/27; quãng đường 120/380/380/190/380/380; sân 15/40/40/26/40/40; đường 105/340/340/164/340/340; III 29/67/67/38/67/67).
- Mọi tổng hàng/cột tự nhất quán (VD nhóm 2: 26+164=190; 40+340=380; 40+27=67). Lỗi sót 3/4 nhóm cột trong lịch sử ticket 08 đã được khắc phục thật — bản hiện tại đủ 4 nhóm.
- Đặc điểm nguồn được giữ nguyên đúng: STT "3" lặp cho cả 2 hàng Đạo đức và PCCC (văn bản gốc đánh số trùng), rồi tới "4" mô phỏng; hai hàng "Trong đó" đều ghi STT "Trong đó". Không phải lỗi trích.
- Tên nhóm cột thứ 4 của nhóm 3 ("C, D1, D2 và D lên CE") đọc rõ trên ảnh, file ghi đúng.

## 4. Kết luận và khuyến nghị

1. **5/6 artifact ĐÚNG toàn bộ, cho index.** Chỉ artifact #1 (74 Điều 6) **THIẾU Bảng 1 — chưa cho index** cho tới khi bổ sung khối ở §3.1 (bổ sung xong thì Bảng 2 hiện có giữ nguyên, không cần trích lại).
2. Bằng chứng thực nghiệm cho ADR-0015 Consequences: `auto_check: pass` bỏ lọt ca thiếu cả một bảng vì số 60/50 trùng số Bảng 2 — kiểm tự động hiện tại không đủ thay đối chiếu mắt với bảng nhiều bảng/nhóm cột.
3. Lưu ý cho P4 (hiển thị ảnh gốc): trích dẫn từ artifact #1 phải kèm ảnh trang in 6 (Bảng 1) chứ không chỉ trang in 7; front-matter `source_pages` là chỉ số PDF, khi hiển thị cần ánh xạ sang số trang in (74: +2, 27: +1, 58-p1: +0).
4. Không phát hiện thêm lỗi nào ở mức trình bày cần sửa (dấu ")" thừa ở 74-Bảng 2 hàng 4 và STT "3" trùng ở 27-Điều 7 đều là nguyên văn nguồn).
