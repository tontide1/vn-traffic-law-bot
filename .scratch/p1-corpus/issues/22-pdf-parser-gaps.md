# 22: 5 lỗ parser PDF mà ticket 13 phơi ra (backlog vòng sau)

**What to build:** đóng 5 lỗ nhánh parser PDF (`parser="vbpl_pdf"`) do ticket 13 (đối chiếu HTML↔PDF 11 văn bản)
phơi ra. Sửa ở **parser**, không vá chunker (ADR-0016/0017).

**Nguồn:** `.scratch/p1-corpus/reports/pi-ticket13-crosscheck-report.md` (mục 3a + mục 7),
`/tmp/t13/crosscheck-report.md` (bản gốc của kiến trúc sư), `.scratch/p1-corpus/issues/13-crosscheck-html-vs-pdf.md`.

**Status:** ready-for-agent — nhưng **chưa làm ngay (backlog)** (xem "Quyết định" ở cuối).

## 1. Tái hiện ĐỎ (5/5) trên tệp thật

Chạy qua `corpus.crosscheck.discover_pairs()` + `parse_vbhn_pdf(pdf, doc_id)`:

| # | Văn bản | Tệp nguồn | Triệu chứng |
|---|---|---|---|
| 1 | 184/2025/NĐ-CP | `184-2025-ND-CP.congbao.pdf` | `ValueError: ID trùng: 184/2025/NĐ-CP:Điều20.Khoản2` (lần đầu `'2. Sửa đổi, bổ sung Điều 5 như sau:'`, lần sau `'2. Bộ Y tế'`) |
| 2 | 13/2025/TT-BCA | `13-2025-TT-BCA.congbao-p1.pdf` | `ID trùng: 13/2025/TT-BCA#p1:Điều1.Khoản1` |
| 3 | 13/2025/TT-BCA | `13-2025-TT-BCA.congbao-p2.pdf` | `ID trùng: 13/2025/TT-BCA#p2:Điều1` |
| 4 | 72/2024/TT-BCA | `72-2024-TT-BCA.congbao.pdf` | `ID trùng: 72/2024/TT-BCA:Điều29.Khoản1` (`'1. Ông/bà:…'` — biểu mẫu `Mẫu số 02/TNĐB`) |
| 5 | 72/2025/TT-BXD | `72-2025-TT-BXD.signed.pdf` | `ID trùng: 72/2025/TT-BXD:Điều25.Khoản1` (`'1. Đơn vị khai thác bến xe khách:…'`) |
| 6 | 168/2024/NĐ-CP | `168-2024-ND-CP.bocongan.pdf` | `ValueError: Điểm sai thứ tự: a) sau điểm đ)` |

(5 ca theo phong bì; ca 168 là ca thứ 5 về thứ tự Điểm, 13/2025 tính hai part.)

## 2. Ba ca đã sửa được (bản vá ở `reports/pi-ticket22-parser-fixes.patch`)

Hai luật, cả hai ở parser:

1. `vbpl_pdf_parser._HEAD_ANNEX_RE = ^(?:PHỤ\s+LỤC|Mẫu\s+số\s+\d)` thêm vào `_is_head` — **tách đoạn riêng**
   cho dòng mốc Phụ lục/mẫu biểu (Công báo in ở dòng riêng, có khi căn phải nên không neo theo lề). Không tách
   đoạn thì tiêu đề bị gộp vào đoạn trước và hook annex không bao giờ thấy.
2. `provision_parser._FORM_RE = ^Mẫu\s+số\s+\d` thêm vào `_is_annex` — mốc mở vùng annex.

| Ca | Trước | Sau |
|---|---|---|
| 184/2025 | RAISE | **773 node, 20 Điều, 404 annex** |
| 72/2024 | RAISE | **866 node, 29 Điều, 546 annex** |
| 72/2025 | RAISE | **1.961 node, 25 Điều, 1.776 annex** |

## 3. Cổng sống còn: Bản corpus chốt SẼ ĐỔI (đo tách bạch nguyên nhân)

Dựng hai bản để quy trách nhiệm (các agent khác cũng đang sửa code dùng chung):

| Bản dựng | documents | provisions | relations | cleaning_log |
|---|---|---|---|---|
| **Baseline** = HEAD **không có** bản vá | **GIỐNG bản chốt** | **GIỐNG** | **GIỐNG** | **GIỐNG** |
| **Có bản vá** | KHÁC | KHÁC | KHÁC | GIỐNG |

⇒ Bản chốt `2026-10-08@bfc575b04422` **tái lập được byte-identical ở HEAD**; mọi khác biệt là do bản vá.

**Số đo (có vá vs baseline):**

| Chỉ số | Baseline | Có vá | Chênh |
|---|---|---|---|
| `provisions.jsonl` | 32.040 | 32.358 | **+318** |
| `relations.jsonl` | 4.947 | 4.604 | **−343** |
| ID provision | 11.879 | 10.825 | **−1.054** (0 ID mới) |
| `annex` / `content` | — | — | +2.224 / −836 |
| `item` / `clause` / `article` | — | — | −538 / −403 / −113 |
| `chapter` / `section` | — | — | −10 / −6 |

Theo văn bản (chênh provision): 58/VBHN-BXD **+127**, 218/2026 **+70**, 47/2024 **+43**,
27/VBHN **+28**, 65/2026 **+27**, 51/2024 **+19**, 29/VBHN **+3**, 36/2024-TT-BYT **+1**.

Nặng nhất: **58/VBHN-BXD `articles_total` 78 → 40** — luật ăn cả **thân** văn bản, không chỉ biểu mẫu.

## 4. Vì sao luật hiện quá rộng (đo được)

Trong PDF của corpus, dòng **bắt đầu** bằng `Mẫu số NN` phần lớn là **câu dẫn chiếu trong thân**, không phải
tiêu đề biểu mẫu:

| Văn bản | Số dòng | Dạng |
|---|---|---|
| 58/VBHN-BXD#p1 | 7 | `Mẫu số 01 Phụ lục IX kèm theo Nghị định này;` |
| 218/2026/NĐ-CP | **110** | cùng dạng |
| 47/2024/TT-BGTVT | 31 | cùng dạng, kể cả chữ thường `mẫu số 01 quy định tại Phụ lục VI…` (regex đang `re.I`) |

Vì annex là trạng thái "dính" (một khi mở thì mọi block sau thành `annex`), một dòng dẫn chiếu bị nhận nhầm là
đủ để nuốt phần còn lại của văn bản.

## 5. Hướng luật HẸP cho vòng sau (kiến trúc sư đã chốt)

Chỉ mở annex khi **một trong hai**:

1. dòng có **hậu tố mã**: `Mẫu số \d+/[A-ZĐ]+` (72/2024: `Mẫu số 02/TNĐB`) — câu dẫn chiếu không có dạng này; **hoặc**
2. dòng **ngắn**, **không** kết thúc bằng `;`/`.` và **không** chứa `Phụ lục`/`kèm theo`
   (58/218/47 đều là câu dài có `Phụ lục … kèm theo`, kết thúc `;`/`.`).

Test hai chiều bắt buộc trên tệp thật: 72/2024 **mở** annex **và** 58#p1 (7 dòng) / 218 (110 dòng) **KHÔNG** mở.

## 6. Hai việc còn lại (chưa sửa)

- **13/2025 p1**: chỉ thị `1. Sửa đổi, bổ sung Điều 4 như sau:` bị **gộp cùng đoạn** với phần trích
  (`“Điều 4. Biểu mẫu…` — cùng lề) nên `_AMEND_OPEN_RE` (neo cuối dòng) không khớp ⇒ vùng trích không mở.
  Hướng đúng: thêm luật **tách đoạn khi dòng kết thúc bằng `… như sau:`** (mốc mở vùng trích), không nới
  `_AMEND_OPEN_RE`.
- **13/2025 p2**: part **chỉ có biểu mẫu** và **0 mốc** `PHỤ LỤC`/`Mẫu số` ⇒ parser không có tín hiệu nào để mở
  annex. Hướng: **kế thừa trạng thái annex từ part trước** ở tầng `build.py::_parse` (gộp part) — **đã xác nhận
  hướng đúng**, nhưng làm chung với vòng sau, không làm lẻ.
- **168/2024**: luật "dòng chỉ có số khoản" đã viết trong bản vá
  (`_STANDALONE_CLAUSE_RE` + ngưỡng thụt 20pt / dòng sau sâu hơn 10pt, đo từ 168 tr.9 `3.` = 29,3pt so với
  ô số bảng 58-p1 tr.21 = 10,4pt) nhưng **chưa hết triệu chứng** (`Điểm sai thứ tự` vẫn còn) ⇒ cần chẩn đoán
  thêm chỗ phát sinh thật (chưa xác định được Điều nào).

## Quyết định: backlog vòng sau (kiến trúc sư, 08/10/2026)

**Không mint Bản corpus mới ở thời điểm này.** Lý do:

1. 5 ca thuộc các văn bản mà corpus lấy nguồn **HTML** (184/2025, 13/2025, 72/2024, 72/2025, 168) ⇒ **không**
   làm hỏng dữ liệu đang dùng.
2. Mint bản mới phải chạy lại chunk/BM25/Qdrant/PG + mọi cổng đã kiểm + **gold set 100 câu mà chủ dự án đang
   chuẩn bị duyệt** (gold trỏ ID provision; mất 1.054 ID là gold vỡ) — chi phí lớn hơn lợi ích lúc này.

Hướng kỹ thuật đã chốt (mục 5 + 6) ghi lại để vòng sau không phải chẩn đoán lại. Bản vá tham chiếu:
`.scratch/p1-corpus/reports/pi-ticket22-parser-fixes.patch`.
