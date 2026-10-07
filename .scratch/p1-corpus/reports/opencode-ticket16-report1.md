# REPORT ticket 16 — phần trích xuất (opencode, 08/10/2026)

## Tiêu chí ticket: xong / để chờ

- XONG (trích xuất, không chờ 11): module + test + quét toàn bộ 5 VB sửa đổi +
  chấm mẫu 100 (100/100 đúng) + danh sách mẫu chỉ thị (dưới đây).
- ĐỂ CHỜ ticket 11 (tích hợp, không đụng registry/build): sinh `relations.jsonl`
  byte-identical 2 lần; ghi trạng thái vào `provisions.jsonl`; chấm chéo của pi;
  `uv run --extra dev pytest` full (pi đang sửa registry/build, cây có file đỏ
  ngoài vùng tôi — xem "Vùng pi").
- Chưa tick checkbox nào (đợi review/commit theo quy định), chỉ ghi `## Comments`.

## File đổi (mới/sửa, KHÔNG commit, KHÔNG add)

- MỚI `src/traffic_law_chatbot/corpus/amendments.py` (~450 dòng):
  `extract_amendment_relations`, `infer_provision_status`, `AmendmentRelation`.
- MỚI `tests/test_amendments.py` (17 test chuỗi thật).
- MỚI `.scratch/p1-corpus/grading-16-amendment-sample.md` (bảng chấm 100).
- SỬA `src/traffic_law_chatbot/corpus/legal_address.py` (1 regex: `số:` lỗi gõ
  184-Điều5 vẫn là tường minh) + `tests/test_legal_address.py` (+1 test).
- SỬA `.scratch/p1-corpus/issues/16-amendment-relations-and-status.md`
  (chỉ `## Comments`).
- KHÔNG sửa: registry.py, build.py, chunker.py, provision_parser.py,
  vbpl_html_parser.py. Phát hiện lỗi parser: không (ngoài 1 regex ticket-14
  của chính tôi).

## Lệnh đã chạy + kết quả thật

- `pytest tests/test_amendments.py tests/test_legal_address.py tests/test_smoke.py
  tests/test_bm25.py tests/test_tokenizer.py -q` → **51 passed**.
- `ruff check` 4 file của ticket → sạch.
- Trích toàn bộ (provision parser HTML hiện có, known 4 đích + cặp):
  **457 quan hệ**.

## Số quan hệ theo cặp văn bản (loại sua_doi/bo_sung/thay_the/bai_bo; hợp lệ/null)

- 238/2026→168/2024: **96** (35/21/36/4), hợp lệ 96, null **0**.
- 184/2025→các NĐ khác: **288** (186/35/63/4) — hợp lệ 18 (toàn Điều27→151), null 270 ngoài
  corpus (24 NĐ: 05/2003, 16/2006, 92/2015, 105/2015, 121/2017, 19/2018, 49/2019,
  52/2019, 70/2019, 26/2020, 43/2020, 49/2020, 55/2020, 59/2020, 76/2020, 77/2020,
  42/2021, 116/2021, 135/2021, 93/2022, 09/2023, 40/2024, 118/2024, 142/2024).
- 236/2026→151/2024: **54** (32/7/6/9), hợp lệ 47, null 7 (2 nhắm 184/2025
  Điều27.K3–K4; 5 phụ lục I–IV Điều16.Khoản6).
- 105/2026→65/2024: **5** (3/0/1/1), hợp lệ 4, null 1 (phụ lục Điều4.Khoản2).
- 37/2026→79/2024: **14** (4/1/9/0), hợp lệ 9, null 5 (đích không tồn tại — câu hỏi 1).

## Trạng thái suy ra (kiểm trên tập ID đích thật)

- 168/2024: 71 `bi_sua_doi` + 4 `bi_bai_bo` (Điều32.Khoản17.Điểm d/đ/e/g, via
  238-Điều19.Khoản17), còn lại `con_hieu_luc` (1296).
- 151/2024: từ 236: 33 `bi_sua_doi` + 7 `bi_bai_bo`; từ 184-Điều27: 16 + 2;
  hợp nhất 44 + 9 (356).
- 65/2024: 4 `bi_sua_doi` (Điều6, Điều7, Điều8.Khoản4, Điều4.Khoản2).
- 79/2024: 9 `bi_sua_doi`. Neo bổ sung-mới giữ `con_hieu_luc` (quyết định resistive,
  chờ duyệt câu hỏi 2).

## Danh sách mẫu chỉ thị (quét toàn bộ 5 VB, đếm chỉ thị verb-led)

`sửa đổi[,]` (255: "Sửa đổi, bổ sung X", cả "Sửa đổi bổ sung" không phẩy 238-Điều6;
"một số điểm/khoản/điều", "tên Điều", "đoạn thứ hai"); `bổ sung` (33+:
"X vào sau/trước Y" — kể cả thiếu "vào" như 184-Điều8.Khoản4, "khoản 1a/28a/3a",
"cụm từ"); `thay thế` (32+: cụm từ A bằng B, phụ lục, "một số Phụ lục");
`bãi bỏ` (35: điểm/khoản/điều; "Bãi bỏ/Hủy cụm từ" → thay_thế); `bỏ cụm từ` (6);
`ban hành…thay thế` (2: phụ lục 184); `ban hành kèm theo mẫu M04` (1, phát hành
annex, không quan hệ provision — đúng thiết kế). Không phải chỉ thị (bỏ qua
đúng): hiệu lực/chuyển tiếp/phạm vi ("Hiệu lực", "Nghị định/Thông tư này có hiệu
lực", "Điều khoản chuyển tiếp"), nội dung mới không động từ ("Phạt cảnh cáo…",
"Chủ tịch…", "Quy định…" 238-Điều18.Khoản4/236-Điều18.Khoản2), liệt kê giữ hiệu
lực (105-Điều6), "Điều 2…hết hiệu lực" (184-Điều28.Khoản2, hết hiệu lực nội bộ),
Hán Việt đã rõ ("tước/thu hồi/tạm giữ/tịch thu" là nội dung phạt, không phải
động từ sửa đổi — không nhầm).

## Ca ngoại lệ (đều có note trong relation, không bỏ trống)

- Đích annex/phụ lục/biểu mẫu/mẫu (9): 236-Điều16.Khoản6 (+4 items), 105-Điều4.Khoản2,
  184-Điều17.Khoản5/Điều18.Khoản3 (M01b/M03a/M04).
- Neo/khoản mới chưa tồn tại → neo đang tồn tại (bo_sung giữ nguyên văn bản đích).
- Cụm từ trong quote chứa địa chỉ ("điểm e, điểm g khoản 7") bị loại khỏi đích
  (238-Điều19.Khoản12 bắt được).
- 238-Điều19.Khoản8 neo mơ hồ ("vào trước cụm từ…", không ADDR) → 1 null giải thích.
- Trùng đích trong quote ("tên Điều 7…: "Điều 7…"") khử trùng, giữ offset gốc.

## Câu hỏi cần chủ dự án quyết

1. 37/2026 nêu 4 đích không có trong 79 gốc LẪN VBHN-41 (khoản 28 Điều 4 — 79-Điều4
   chỉ 6 khoản; khoản 7 + khoản 3/6 Điều 36 — Điều36 chỉ Khoản1–2 ở cả hai bản;
   khoản 5 Điều 10 — Điều10 chỉ 4 khoản; "khoản 28" 0 hit trong HTML 79): giữ null
   hay đích là văn bản khác (điều khoản do 62/2026/TT-BCA chèn thêm — chưa đọc được
   PDF trên Ubuntu, không đoán)?
2. "Bổ sung khoản/điểm mới" giữ neo `con_hieu_luc` (neo không đổi text) — duyệt?
3. "Bãi bỏ/Hủy cụm từ" xếp `thay_the` (provision còn, bi_sua_doi) thay vì `bai_bo` —
   duyệt? ("Bãi bỏ điểm/khoản/điều" vẫn `bai_bo`.)

## Vùng pi (ghi nhận, không sửa)

- `ruff check src tests`: 1 lỗi duy nhất ở `tests/test_registry.py:23`
  (import thừa `parse_document_id` — file ticket 11 đang làm).
- Full pytest không chạy (tránh test vùng pi đang đỏ + cấm workload nặng).
- Kẽ hở ticket 09 trên 5 VB sửa đổi: mọi content dưới item-":" đều là quote tiếp
  nối đúng (238: 11, 184: 53) — không có ca thật; lookahead qua quote không gây
  gán sai nào trong 457 quan hệ.
