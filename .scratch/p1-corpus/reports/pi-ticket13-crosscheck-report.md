# Ticket 13 — Đối chiếu HTML vbpl ↔ PDF cho 12 văn bản (cổng làm sạch)

Trạng thái: **xong phần công cụ + chạy đủ trên máy Arch (Omarchy) 08/10/2026**.
Không commit/add/push (theo yêu cầu); chỉ sửa file trong worktree `.worktrees/t13`.

Báo cáo đầy đủ do công cụ sinh: `pi-ticket13-crosscheck-full.md` (2.070 dòng, cùng thư mục).
Cách chạy lại:

```
uv run python scripts/crosscheck_html_pdf.py                 # bảng tổng + chi tiết
uv run python scripts/crosscheck_html_pdf.py --full --json-out /tmp/t13/cc.json
uv run python scripts/crosscheck_html_pdf.py --doc 168/2024/NĐ-CP
```

## 1. Công cụ

- `src/traffic_law_chatbot/corpus/crosscheck.py` — logic: tìm cặp nguồn, chuẩn hoá,
  so provision theo ID, cổng hạ (số Điều + đa tập con số), **không hardcode đường dẫn**:
  HTML lấy từ registry (`units.toml`), PDF quét `docs/corpus/sources/` theo tiền tố
  `slug(số hiệu)` (`168-2024-ND-CP.*.pdf`); PDF trùng nội dung (Công báo = ký số, hai
  bản 336 giống hệt sha256) chỉ giữ một; nhiều part giữ theo thứ tự `-pN`.
- `scripts/crosscheck_html_pdf.py` — CLI xuất markdown/JSON.
- `tests/test_crosscheck.py` — 13 test, **fixture nhỏ** (node tổng hợp + `tmp_path`),
  chạy 0,12 s trên Ubuntu; không cần PDF lớn.
- **So HTML với TỪNG part PDF**, không gộp: PDF Công báo nhiều part thường p1 = thân,
  p2 = Phụ lục/biểu mẫu; gộp part thì ID biểu mẫu trùng ID thân (đã bắt được đúng ca
  này ở 12/2025/TT-BCA: p1 khớp 0/0 ID, p2 có 15 ID biểu mẫu không có ở HTML).
- Chuẩn hoá so sánh: gộp khoảng trắng/`\xa0`, thống nhất dấu câu; **không bỏ dấu tiếng
  Việt** (để "khoẻ"/"khỏe" hiện ra là khác biệt chữ, không bị che).
- Con số: `\d+(?:[.,]\d+)*`, có gỡ khoảng trắng giữa nhóm nghìn của lớp text PDF
  (`"4.000. 000"` → một số; nhưng **không** dính số cuối dòng với số đầu dòng sau, vì
  bảng nhiều cột cho mỗi ô một dòng — ca 72/2025/TT-BXD "0,25" + "0,110").
- Chẩn đoán thêm: `spaced_digits` ghi lại dạng tách ký tự của lớp OCR ("4 5" thay "45"),
  `contexts` in tối đa 3 lần xuất hiện đầu mỗi con số lệch **kèm số trang PDF**.

## 2. Nguồn đã đối chiếu (12 văn bản, nhiều hơn 11 của ticket)

| Văn bản | Nguồn PDF | Cổng chạy được |
|---|---|---|
| 336/2025/NĐ-CP | congbao.pdf 32 tr (bản ký số giống hệt) | provision |
| 12/2025/TT-BCA | congbao-p1 (78 tr) + p2 (86 tr) | provision (p1) |
| 105/2026/TT-BCA | congbao.pdf 8 tr | provision |
| 65/2024/TT-BCA | congbao.pdf 10 tr | provision |
| 184/2025/NĐ-CP | congbao.pdf 73 tr | hạ (parser PDF raise) |
| 13/2025/TT-BCA | congbao-p1 (95 tr) + p2 | hạ (parser PDF raise) |
| 72/2024/TT-BCA | congbao.pdf 82 tr | hạ (parser PDF raise) |
| 168/2024/NĐ-CP | bocongan.pdf 111 tr (OCR ABBYY) | hạ (parser PDF raise) |
| 72/2025/TT-BXD | signed.pdf 100 tr | hạ (parser PDF raise) — **+P ngoài danh sách 11, có cả hai nguồn nên đưa vào** |
| 236/2026/NĐ-CP | vanban.pdf 36 tr | hạ (không có lớp text) |
| 238/2026/NĐ-CP | signed.pdf 14 tr | hạ (không có lớp text) |
| 94/2026/NĐ-CP | vanban.pdf 79 tr | hạ (không có lớp text) |

## 3. Kết quả từng văn bản

### 3.1 Bốn văn bản qua được cổng provision

| Văn bản | part thân | ID chỉ HTML | ID chỉ PDF | phân loại lại | khác chữ | **khác số** |
|---|---|---|---|---|---|---|
| 336/2025/NĐ-CP | cả file (477 node) | 0 | 0 | 0 | 9 | **0** |
| 12/2025/TT-BCA | `#p1` (1.911 node) | 0 | 0 | 0 | 5 | **0** |
| 105/2026/TT-BCA | cả file (76 node) | 0 | 0 | 19 | 0 | **0** |
| 65/2024/TT-BCA | cả file (165 node) | 0 | 0 | 0 | 4 | **0** |

Phân loại từng khác biệt:

- **336/2025 — 9 khác chữ, chia 3 nhóm:**
  1. *Lỗi nguồn vbpl (đề xuất errata, mục 5)*: `Điều10.Khoản5.Điểmh` HTML "điện tử
     không **dùng**" / Công báo tr.14 "không **dừng**"; `Điều9.Khoản5.Điểmb` HTML viết
     "điểm **а**" bằng ký tự **Kirin U+0430** (Công báo tr.12 dùng "a" Latin).
  2. *Chính tả hợp lệ giữa hai bản*: "hàng hóa"/"hàng hoá" (4 chỗ: Điều12.Khoản2.Điểmd,
     Điều12.Khoản6.Điểmc, Điều14.Khoản2.Điểmd và .Điểmđ).
  3. *Lỗi lớp text PDF Công báo (không sửa)*: tr.28 "hoàn **hoàn** trả", tr.30 "giấy
     phép **trong** thì", tr.32 "điểm a, b, **đ đ**, e" — HTML đúng ở cả ba.
- **12/2025 — 5 khác chữ, đều là chính tả/viết hoa**: "sức khoẻ"/"sức khỏe" (2),
  "tiêu huỷ"/"tiêu hủy", "khoá đào tạo"/"khóa đào tạo" (2). p2 (Phụ lục VIII biểu mẫu)
  có 15 ID không có ở HTML — biểu mẫu không nằm trong bản HTML vbpl.
- **105/2026 — 19 "phân loại lại"**: Điều 1–2 của Thông tư là *chỉ thị sửa đổi* kèm
  vùng trích nội dung bị sửa đổi; HTML đánh `class="prov-content"` nên không sinh ID,
  PDF không có class nên sinh ID. **Chữ khớp từng chữ** (không có khác chữ/khác số).
  Đây là khác biệt *cách phân loại*, không phải lỗi nguồn.
- **65/2024 — 4 khác chữ**: "khoẻ"/"khỏe", "trung ương"/"Trung ương" (3 chỗ, viết hoa
  sau "tỉnh, thành phố trực thuộc").

### 3.2 Năm văn bản bị hạ cổng vì parser PDF raise

| Văn bản | Lỗi parser (lý do hạ) | Điều lệch | Con số HTML thiếu ở PDF | Con số PDF thừa |
|---|---|---|---|---|
| 184/2025/NĐ-CP | `ID trùng Điều20.Khoản2` — vùng trích nội dung sửa đổi không được nhận (`prov-content` chỉ có ở HTML) | 0 | **0** | 84 |
| 13/2025/TT-BCA | p1 `ID trùng Điều1.Khoản1` (vùng trích "Điều 4. Biểu mẫu…"); p2 `ID trùng Điều1` (biểu mẫu trùng số Điều) | PDF có thêm `16a` (tham chiếu **trong biểu mẫu**, tr.44) | **0** | 59 |
| 72/2024/TT-BCA | `ID trùng Điều29.Khoản1` — biểu mẫu Mẫu số 02/TNĐB ("1. Ông/bà: …") gắn vào Điều 29 | 0 | **0** | 39 |
| 72/2025/TT-BXD | `ID trùng Điều25.Khoản1` — biểu mẫu ("1. Đơn vị khai thác bến xe khách") | 0 | **0** | 16 |
| 168/2024/NĐ-CP | `Điểm sai thứ tự: a) sau điểm đ)` — dòng chỉ có số khoản ("3.", "19.") đứng riêng không được nhận là đầu khoản (PDF tr.9, x0=101,3 so với lề 72; dòng sau x0=145,9) | HTML có Điều 45 mà PDF OCR **mất hẳn nhãn** "Điều 45." | **8** — xem 3.3 | 11 |

Ở **mọi** văn bản hạ cổng, con số của nguồn HTML **không** thiếu ở PDF (trừ 168). Các con
số "PDF thừa" nằm ở phần PDF không có trong HTML — trang bìa/số hiệu ("Số: 65/2024/TT-BCA",
"Hà Nội, ngày …"), khối "Người ký/Cơ quan/Thời gian ký", và **Phụ lục/biểu mẫu** của Công
báo (184: Phụ lục ví dụ tính khối lượng + mẫu M03b/M04; 13/2025: mẫu ĐKXxx; 72/2024: mẫu
số 01..17/TNĐB; 72/2025: Mẫu số 1.. và bảng quy trình; 12/2025: Phụ lục VIII). Ví dụ ngữ
cảnh trong báo cáo đầy đủ: `0,6% (900 gam so với 150 kilôgam)` tr.57, `Mẫu số 01/TNĐS`
tr.2, `16:2016/TCĐBVN` (72/2025), `(16) Người đứng đầu cơ quan…` (chú thích biểu mẫu).
Một ca đáng chú ý 72/2024 `Điều 6`: HTML `260,261,262,263,264` (một dòng) / PDF
`260,261` + `262,263,264` (vắt dòng) — **cùng tập số**, khác cách ngắt dòng.

### 3.3 NĐ 168 — 8 con số "HTML thiếu ở PDF" đã giải thích hết

Lớp text OCR (ABBYY) của `168-2024-ND-CP.bocongan.pdf` tách rời từng ký tự ở 34 dòng
tiêu đề, nên "Điều 30" thành "đ iề u 3 0" và chữ số bị đọc thành hai token:

| Con số | Dạng trong lớp OCR | Cách kiểm |
|---|---|---|
| 01, 27, 30, 31, 32, 33, 45 | "0 1", "2 7", "3 0", "3 1", "3 2", "3 3", "4 5" | công cụ ghi `spaced_digits` |
| 10 | "iọ." (OCR đọc số 10 thành chữ) | khối lệch difflib: HTML "10." ↔ PDF "iọ." |

Kiểm độc lập: gỡ khoảng trắng giữa các ký tự đơn trong lớp text PDF rồi đếm lại →
chênh lệch còn **1** con số (chính là "10" ở trên). Ngoài ra lớp OCR còn (a) cắt số tiền
giữa dòng ("4.000. 000 đồng" — công cụ đã gộp lại khi đếm), (b) sai dấu ("thúng" ←
"thông", "thảng" ← "tháng", "phưong" ← "phương"), (c) mất hẳn nhãn "Điều 45." (thay bằng
"1. Nguyên tắc xác định thẩm quyền…") — tức **không** mất nội dung Điều 45, chỉ mất nhãn.
Vì vậy cổng hạ cho 168 là mức đúng cho tệp OCR này; cổng provision không nên chạy.

### 3.4 Ba văn bản PDF scan — không đối chiếu được ở mức chữ

`94/2026/NĐ-CP`, `236/2026/NĐ-CP`, `238/2026/NĐ-CP`: cả file chỉ có **150 ký tự** là khối
"Người ký: CỔNG THÔNG TIN ĐIỆN TỬ CHÍNH PHỦ / Email… / Cơ quan… / Thời gian ký…", thân là
ảnh. Công cụ ghi `empty_side="pdf"`. Muốn có nguồn thứ hai cho ba văn bản này phải OCR
(vision) — mở việc mới, xem mục 7.

## 4. Khác biệt con số pháp lý — kết luận

1. **Không provision nào có hai bản khác con số**: ở 4 văn bản chạy được cổng provision,
   `number_differs = 0/0/0/0`. Đây là bằng chứng mạnh nhất mà ticket yêu cầu.
2. **Không con số nào của nguồn HTML bị thiếu ở nguồn PDF** ở **8/9 văn bản đối chiếu
   được** (`numbers_only_html = 0`); văn bản thứ 9 là 168 với 8 con số đã giải thích hết
   ở 3.3. Ba văn bản PDF scan (94/236/238) không có lớp text nên không đối chiếu được.
3. Toàn bộ con số "PDF thừa" (84/174/59/39/16/21/11/11/1) là thừa theo nghĩa PDF có
   nhiều lần xuất hiện hơn, nằm ở trang bìa/khối ký/Phụ lục biểu mẫu — **không** sửa
   con số nào của bản HTML đang index.
4. Ca số hiệu: chỉ 336/2025 lệch (`56/202` thiếu chữ số "4", mục 5) — đã liệt vào errata.

## 5. Errata nguồn vbpl — CHỜ CHỦ DỰ ÁN CHỐT (chưa áp vào `_ERRATA`)

ADR-0017: chỉ sửa chữ pháp lý qua errata đã đối chiếu nguồn chính thống và có chủ dự án
chốt (như lưu ý 7/9/14 của manifest). Đã ghi 3 ứng viên vào `docs/corpus/manifest.md`
(lưu ý 15) với tham chiếu trang Công báo:

| Văn bản | Chỗ | HTML vbpl | Công báo (đối chiếu) |
|---|---|---|---|
| 336/2025/NĐ-CP | dòng căn cứ | "Luật số **56/202**/QH15" | tr.1 "56/2024/QH15" |
| 336/2025/NĐ-CP | Điều 10 khoản 5 điểm h | "điện tử không **dùng**" | tr.14 "không **dừng**" |
| 336/2025/NĐ-CP | Điều 9 khoản 5 điểm b | "điểm **а**" (Kirin U+0430) | tr.12 "a" Latin |

Ký tự Kirin này là **duy nhất** trong toàn bộ 25 file HTML nguồn (quét
`[\u0400-\u04FF\u0370-\u03FF]`), nên nếu giữ nguyên thì token "а" không khớp "a" khi
truy vấn/tìm kiếm. Ba lỗi lớp text của chính Công báo 336 (mục 3.1) đã ghi lại nhưng
không đề xuất sửa (corpus index bản HTML).

## 6. Sửa đã làm trong ticket này (nhỏ, có test)

1. `vbpl_pdf_parser.parse_vbhn_pdf`: PDF không có lớp text nào → raise **`ValueError`
   rõ nghĩa** ("PDF không có lớp text nào (bản scan?)") thay vì `IndexError` khó hiểu.
   Đỏ-trước: `94/2026` cho `IndexError: list index out of range`; xanh-sau:
   `ValueError: PDF không có lớp text nào…` (test `test_pdf_without_text_layer_raises_clear_error`,
   monkeypatch `_pages`).
2. `_PAGE_ERRATA`: thêm hai trang trắng cuối part — `13/2025/TT-BCA#p1` tr.95 và
   `12/2025/TT-BCA#p1` tr.78 (đúng quy ước lưu ý 10; `pdftotext` trả 0 dòng). Đỏ-trước:
   parse p1 của 12/2025 raise "Trang trống hoặc lớp text hỏng: [78]"; xanh-sau: 1.911 node,
   **39 Điều liên tục** (test `test_blank_last_page_errata_recorded_for_12_2025`), và nhờ
   đó 12/2025 lên được cổng provision (p1 khớp HTML 0/0 ID).

Không sửa `build.py`, `amendments.py`, `cross_references.py`, `legal_address.py`,
`provision_parser.py`. File đã đổi: xem mục 9.

## 7. Việc còn lại (đề xuất ticket mới)

1. **Vùng trích nội dung sửa đổi trong PDF** chưa nhận ra → ID trùng: 184/2025
   `Điều20.Khoản2`, 13/2025 `Điều1.Khoản1`. Cần hook phía 05 (ticket 05 đã có mốc
   "PHỤ LỤC"/QCVN, đây là mốc "… như sau:" + đoạn trích).
2. **Biểu mẫu/Phụ lục trong PDF chưa thành `annex`** → ID trùng: 72/2024 `Điều29.Khoản1`
   (Mẫu số 02/TNĐB), 72/2025 `Điều25.Khoản1`, 13/2025 p2 `Điều1`. Cùng hook 05.
3. **Dòng chỉ có số khoản đứng riêng** ("3.", "19." — PDF OCR 168, và cả 55/29 PDF thường)
   không được nhận là đầu khoản → `Điểm sai thứ tự` giả. Cần luật phân biệt với ô số của
   bảng (58-p1 tr.21: ô "1." x0−margin = 10,4; 168 tr.9: "3." = 29,3; dòng nối tiếp 73,9) —
   **không** nên chỉnh `_INDENT` toàn cục, phải có luật có test cho cả hai ca.
4. **OCR/vision cho 3 PDF scan** (94/2026, 236/2026, 238/2026) để có nguồn thứ hai.
5. (nhỏ) Nếu muốn cổng hạ của 168 sạch hơn: gộp khoảng trắng giữa ký tự đơn khi đếm số
   (hiện chỉ là chẩn đoán `spaced_digits`, chưa sửa text).

## 8. Không làm / không đổi

- Không sửa chữ pháp lý nào (ADR-0017). Errata chỉ đề xuất.
- Không sửa nguồn PDF/lớp text (gồm 3 lỗi in của Công báo 336).
- Không đổi `_INDENT`/parser dùng chung (rủi ro cho 58/55/29) — để ticket riêng có test hai chiều.
- Không commit/add/push; không chạm cây chính hay `.worktrees/verify`.

## 9. File đã đổi trong worktree này

Mới:
- `src/traffic_law_chatbot/corpus/crosscheck.py`
- `scripts/crosscheck_html_pdf.py`
- `tests/test_crosscheck.py` (13 test, fixture nhỏ)
- `.scratch/p1-corpus/reports/pi-ticket13-crosscheck-full.md` (báo cáo công cụ sinh)
- `.scratch/p1-corpus/reports/pi-ticket13-crosscheck-report.md` (file này)

Sửa:
- `src/traffic_law_chatbot/corpus/vbpl_pdf_parser.py` (thông báo lỗi scan + 2 trang trắng errata)
- `tests/test_vbpl_pdf_parser.py` (2 test mới)
- `docs/corpus/manifest.md` (lưu ý 15: errata đề xuất, lỗi lớp text PDF, kết quả cổng, hạ cổng)
- `.scratch/p1-corpus/issues/13-crosscheck-html-vs-pdf.md` (`## Comments`)

**Lưu ý cho kiến trúc sư:** ticket 13 chạm `vbpl_pdf_parser.py` (file mà ba agent kia đang
giữ các file khác); nếu merge theo pathspec thì nhớ lấy cả hai file test + manifest.

## 10. Câu hỏi cho chủ dự án

1. Chốt 3 errata của 336/2025 (số hiệu "56/202", "không dùng", ký tự Kirin "а")? Nếu chốt,
   tôi/agent sau thêm vào `_ERRATA`/`_ERRATA_SUBSTR` kèm test (tập ID đổi: 0, chỉ đổi chữ).
2. Ba PDF scan (94, 236, 238) có cần OCR không, hay chấp nhận chỉ có HTML cho ba văn bản này
   (chúng là bản sửa đổi/thay thế, nội dung đích đã có trong corpus)?
3. Có muốn đưa `72/2025/TT-BXD` vào danh sách chính thức (đang là +P) để lần sau cổng chạy
   12 văn bản thay vì 11?
