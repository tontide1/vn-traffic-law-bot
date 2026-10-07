# Ticket 14 — Bộ phân tích địa chỉ pháp lý: báo cáo hoàn thành

Trạng thái: **xong, sẵn sàng review**. KHÔNG commit, KHÔNG add, KHÔNG push (đúng yêu cầu).

## Changes (chỉ file thuộc ticket)

Mới (untracked):
- `src/traffic_law_chatbot/corpus/legal_address.py` — seam
  `parse_legal_references(text, current, known_docs) -> list[AtomicTarget]`
  (+ `CurrentPosition`, `AtomicTarget`); tất định, stdlib+regex, không LLM;
  chỉ import đọc `common_names` và `_ITEM_ORDER` của `provision_parser`
  (không sửa parser nào).
- `src/traffic_law_chatbot/corpus/common_names.py` — bảng viết tay + `lookup`.
- `tests/test_legal_address.py` — 19 test.

Sửa: `.scratch/p1-corpus/issues/14-legal-address-parser.md` — tick 7/7 checkbox,
ghi đầy đủ số liệu + lệch ở `## Comments`.

KHÔNG động vào: `provision_parser.py`, `vbpl_*_parser.py`,
`test_vbpl_html_parser.py` (diff của các file này + `tests/fixtures/provision_ids_html.json`
là của pi ticket 09, đang làm song song, chưa commit).

## Assumptions / Blockers

- Không blocker. Giả định chính (đã ghi hết ở ticket `## Comments` §"Lệch"):
  phạm vi đứng cuối áp cho cả câu; nhóm ngoặc thuộc Điều trước `(`; `này`
  thắng neo văn bản đứng sau; số hiệu tường minh không remap gốc→VBHN;
  `@2026-03` cho 49/VBHN-VPQH (giả định); tham chiếu trong văn bản sửa đổi
  (336 Điều25 → 100/2019) để ticket 15+16 phân giải lại theo provision bị sửa.

## Validation (lệnh đã chạy + kết quả)

- `uv run --extra dev pytest tests/test_legal_address.py -q` → **19 passed**
  (16 chuỗi thật 168/151/336 đối chiếu nguồn + 2 tổng hợp tối thiểu cho dạng
  không có mẫu thật + 1 full-run). 2 test hồi quy đã đỏ-trước/xanh-sau
  (`test_nay_scope_beats_later_doc_anchor`, `test_paren_group_belongs_to_preceding_article`).
- `uv run ruff check src tests` → **All checks passed**.
- Subset nhẹ: smoke+bm25+tokenizer và 103 test `test_vbpl_html_parser.py`
  (deselect nhóm 41/amendment/duplicate) → xanh. Full suite KHÔNG chạy
  (Ubuntu cấm việc nặng; nhóm vision/pdf cần model/service).
- Toàn văn (`known_docs` = 3 NĐ): 168: 1296 prov / 372 khớp / **1571 đích** /
  20 null; 151: 356 / 54 / **131** / 23; 336: 442 / 114 / **422** / 3.
  Tổng: 2094 prov, 540 khớp, **2124 đích**, 46 null. Phân giải:
  168 `{cung_van_ban: 919, tuong_doi: 632, ten_thuong_goi: 20}`;
  151 `{cung_van_ban: 101, tuong_minh: 14, ten_thuong_goi: 9, tuong_doi: 7}`;
  336 `{tuong_doi: 304, cung_van_ban: 115, ten_thuong_goi: 2, tuong_minh: 1}`;
  `khong_phan_giai` = 0 (có test tổng hợp giữ nhánh).
- Điều6.Khoản16 NĐ168 đối chiếu từng chữ: Điểma **19** (3:h,i; 4:a,b,c,d,đ,g;
  5:a,b,c,d,đ,e,g,i,k,n,o), Điểmb 6, Điểmc 4, Điểmd 3.
  Ca 25 đích 336 Điều22.Khoản4 đúng hết (gồm chữ trần, `và`).
- Null mẫu: Luật XLVPHC→`15/2012/QH13` (168 Điều4.K2, Điều48; 336 Điều3.K5),
  Luật TTATGTĐB→`55/VBHN-VPQH@2026-03-23` (168 Điều20.K6.Điểmd; 151 Điều26.K1),
  NĐ 10/2020 (151 Điều38.K2.Điểmb/c: 8+6 đích), NĐ 189/2025 (336 Điều20.K1).
- Mẫu "tại điều/khoản…" không sinh đích (mơ hồ, không số — đúng ra null):
  "một số điều…" (336 Điều25, 168 Điều52), "văn bản quy phạm pháp luật về…"
  (151 Điều11.K9.Điểmc), "các điểm, khoản, điều của Nghị định này như sau:"
  (168 Điều41, 336 Điều16), "theo quy định của pháp luật về…".

## Lệch so với ticket

Xem ticket `## Comments` §"Lệch so với ticket" (5 điểm, đã liệt kê ở
Assumptions). Không weaken test nào để cho qua.
