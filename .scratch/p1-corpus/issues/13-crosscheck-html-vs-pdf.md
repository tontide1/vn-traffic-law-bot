# 13: Đối chiếu HTML với PDF cho 11 văn bản (cổng làm sạch)

**What to build:** Với 11 văn bản có đủ hai nguồn độc lập (HTML vbpl và PDF Công báo): 168, 336, 184, 236, 238, 94/2026, 105/2026, 12/2025 (PDF 2 phần), 13/2025 (PDF 2 phần), 65/2024, 72/2024, parse cả hai nguồn bằng cùng parser đã làm sạch (ADR-0017), rồi so **từng provision theo ID**. Đây là cách phát hiện lỗi parser và lỗi làm sạch đáng tin nhất mà không cần ai đọc tay.

Phân loại mọi khác biệt: lỗi parser, lỗi HTML của vbpl (như "đ)" thay "d)" ở NĐ 168, manifest mục 7), lỗi lớp text PDF, khác biệt hợp lệ giữa hai bản. **Mọi khác biệt về con số pháp lý** (tiền, điểm trừ, thời hạn, số hiệu) phải được giải thích trong manifest; khác biệt chữ còn lại được ghi lại. Nếu parser PDF không hợp PDF của văn bản sửa đổi hoặc Thông tư thường thì **hạ cổng** xuống so sánh cấp Điều/Khoản/Điểm (số lượng, số hiệu, con số), không dừng ticket; ghi rõ lý do hạ.

**Việc nặng: chỉ chạy trên máy Arch** (AGENTS.md). Agent trên Ubuntu viết công cụ và test bằng fixture nhỏ; bạn chạy lệnh đủ một lần trên Arch (hoặc chuyển pane sang Arch).

**Đọc trước:** `.scratch/p1-corpus/spec.md`, ADR-0017 (mục "Cổng kiểm chứng"), `docs/corpus/manifest.md` (errata), `MEMORY.md`.

**Blocked by:** 11.

**Status:** done (08/10/2026; 6/6 ô đã tích, báo cáo ở `## Comments`)

- [x] Công cụ đối chiếu chạy được trên từng văn bản và xuất báo cáo: provision chỉ có ở một nguồn, provision khác nội dung (sau chuẩn hoá khoảng trắng và dấu câu), kèm đoạn khác
- [x] Báo cáo chạy trên Arch cho cả 11 văn bản được đính vào `## Comments` (chạy 12 — thêm 72/2025/TT-BXD)
- [x] Mọi khác biệt về con số pháp lý được giải thích trong manifest (kèm tham chiếu ảnh trang PDF nếu cần); không còn khác biệt số chưa giải thích
- [x] Mỗi lỗi parser phát hiện được mở thành ticket mới hoặc sửa ngay nếu nhỏ; mỗi lỗi nguồn (vbpl) được ghi errata có đối chiếu
- [x] Nếu cổng bị hạ cho văn bản nào, ghi văn bản và lý do
- [x] Công cụ tái chạy được cho Bản corpus sau này; test của công cụ chạy được trên Ubuntu bằng fixture nhỏ; `ruff check` sạch

## Comments

### Báo cáo (08/10/2026, máy Arch/Omarchy)

Báo cáo đầy đủ: `.scratch/p1-corpus/reports/pi-ticket13-crosscheck-report.md`;
bản công cụ sinh (2.070 dòng): `…/pi-ticket13-crosscheck-full.md`. Chạy lại:
`uv run python scripts/crosscheck_html_pdf.py [--full] [--doc …]`.

**Công cụ.** `crosscheck.py` + `scripts/crosscheck_html_pdf.py` + 13 test fixture nhỏ
(`tests/test_crosscheck.py`). Nguồn lấy từ registry + quét `sources/` (không hardcode);
PDF trùng nội dung giữ một; **so HTML với từng part** (p1 thân, p2 Phụ lục) — gộp part
làm ID biểu mẫu trùng ID thân (bắt đúng ở 12/2025: p1 khớp 0/0, p2 có 15 ID biểu mẫu).

**12 văn bản (11 của ticket + 72/2025/TT-BXD, có cả hai nguồn nên đưa vào).**

| Văn bản | Cổng | Chỉ HTML (hợp) | Chỉ PDF (hợp) | Phân loại lại | Khác chữ | Khác số | Con số HTML thiếu ở PDF |
|---|---|---|---|---|---|---|---|
| 336/2025/NĐ-CP | provision | 0 | 0 | 0 | 9 | 0 | 0 |
| 12/2025/TT-BCA | provision (p1) | 0 | 0 | 0 | 5 | 0 | 0 |
| 105/2026/TT-BCA | provision | 0 | 0 | 19 | 0 | 0 | 0 |
| 65/2024/TT-BCA | provision | 0 | 0 | 0 | 4 | 0 | 0 |
| 184/2025/NĐ-CP | hạ | — | — | — | — | — | 0 |
| 13/2025/TT-BCA | hạ | — | — | — | — | — | 0 |
| 72/2024/TT-BCA | hạ | — | — | — | — | — | 0 |
| 72/2025/TT-BXD | hạ | — | — | — | — | — | 0 |
| 168/2024/NĐ-CP | hạ | — | — | — | — | — | 8 (đã giải thích hết) |
| 236/2026, 238/2026, 94/2026 | hạ (PDF scan) | — | — | — | — | — | không đối chiếu được |

**Phân loại khác biệt.** (a) *Lỗi parser PDF* → hạ cổng 5 văn bản: 184 `Điều20.Khoản2`,
13/2025 `Điều1.Khoản1` + p2 `Điều1`, 72/2024 `Điều29.Khoản1`, 72/2025 `Điều25.Khoản1`
(vùng trích nội dung sửa đổi và biểu mẫu chưa thành `content`/`annex`); 168 "Điểm sai
thứ tự" vì dòng chỉ có số khoản ("3.") đứng riêng không được nhận (PDF tr.9, x0=101,3
so với lề 72). (b) *Lỗi nguồn vbpl*: 336/2025 "56/202**" thiếu chữ số "4", "không dùng"
→ "không dừng", "điểm а" bằng **ký tự Kirin U+0430** (duy nhất trong cả 25 file HTML) →
3 errata đề xuất, đã ghi manifest lưu ý 15, **chờ chủ dự án chốt**. (c) *Lỗi lớp text
PDF Công báo*: 336 tr.28 "hoàn hoàn trả", tr.30 "giấy phép trong thì", tr.32 "đ đ";
168 OCR tách ký tự 34 dòng ("đ iề u 3 0"), cắt số tiền ("4.000. 000"), sai dấu, mất nhãn
"Điều 45". (d) *Khác biệt hợp lệ*: "hóa/hoá", "khoẻ/khỏe", "huỷ/hủy", "trung ương/Trung
ương"; 19 ID của 105/2026 là vùng trích `prov-content` (HTML không sinh ID, PDF sinh ID,
chữ khớp từng chữ); biểu mẫu Phụ lục chỉ có ở PDF.

**Con số pháp lý.** 4 văn bản qua cổng provision: **0 provision khác số**. **8/9 văn bản
đối chiếu được: 0 con số HTML thiếu ở PDF** (3 văn bản PDF scan không đối chiếu được);
168 có 8 con số "thiếu" nhưng 7 chứng minh là lớp OCR tách
ký tự (công cụ ghi `spaced_digits`), 1 ("10." → OCR "iọ.") giải thích bằng khối lệch
difflib; gỡ khoảng trắng ký tự trong lớp text rồi đếm lại thì chênh lệch về 1. Toàn bộ
con số "PDF thừa" nằm ở trang bìa/số hiệu, khối ký, Phụ lục biểu mẫu — không con số nào
của bản HTML bị sửa. Ca 72/2024 `Điều 6`: HTML "260,261,262,263,264" / PDF vắt dòng
"260,261" + "262,263,264" — cùng tập số.

**Sửa nhỏ kèm test đỏ-trước-xanh-sau.** (1) PDF không có lớp text → `ValueError` rõ nghĩa
thay `IndexError` (94/236/238); (2) `_PAGE_ERRATA` thêm 2 trang trắng cuối part
(`13/2025/TT-BCA#p1` tr.95, `12/2025/TT-BCA#p1` tr.78) — nhờ đó p1 của 12/2025 parse
1.911 node, 39 Điều liên tục, và lên được cổng provision.

**Việc còn lại (đề xuất ticket mới).** (1) hook `prov-content` cho PDF (184, 13/2025);
(2) hook `annex` cho biểu mẫu PDF (72/2024, 72/2025, 13/2025 p2); (3) luật nhận dòng chỉ
có số khoản đứng riêng, có test hai chiều với ô số của bảng (58-p1 tr.21); (4) OCR/vision
cho 94/236/238; (5) tuỳ chọn: gộp khoảng trắng ký tự khi đếm số trên PDF OCR.

**Câu hỏi cho chủ dự án.** (1) chốt 3 errata 336/2025? (2) có cần OCR 3 PDF scan?
(3) đưa 72/2025/TT-BXD vào danh sách chính thức (12 thay vì 11 văn bản)?

**File đã đổi:** mới `src/traffic_law_chatbot/corpus/crosscheck.py`,
`scripts/crosscheck_html_pdf.py`, `tests/test_crosscheck.py`, hai file báo cáo trong
`reports/`; sửa `src/traffic_law_chatbot/corpus/vbpl_pdf_parser.py`,
`tests/test_vbpl_pdf_parser.py`, `docs/corpus/manifest.md` (lưu ý 15), ticket này.
`uv run --extra dev ruff check .` sạch; `pytest tests/test_crosscheck.py
tests/test_vbpl_pdf_parser.py` = 23 passed; toàn bộ suite = **562 passed** (781 s).
