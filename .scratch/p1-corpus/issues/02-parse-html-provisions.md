# 02: Parser HTML vbpl → provision

**What to build:** Parser đọc HTML toàn văn từ `docs/corpus/sources/*.vbpl.html` và tách văn bản thành provision theo cây cấu trúc Chương › Mục › Điều › Khoản › Điểm (`CONTEXT.md`). Output là danh sách provision với ID suy ra tất định từ địa chỉ pháp lý theo ADR-0012: số hiệu văn bản (VBHN kèm ngày, theo ADR-0002) + đường dẫn Điều › Khoản › Điểm (giữ nguyên ký hiệu gốc như "Điều 5a", "điểm đ"); Chương và Mục không vào ID vì số Điều duy nhất trong một văn bản.

**Blocked by:** None (can start immediately)

**Status:** done

- [x] Parser chạy regex trên dòng text lấy theo thứ tự DOM; class `prov-*` trong HTML chỉ dùng để đối chiếu, không làm nguồn chính. Tệ nhất đã đo: `79-2024-TT-BCA.vbpl.html` có 40 dòng tiêu đề "Điều N." trong text nhưng chỉ 2 `prov-article` / 3 `prov-clause` / 2 `prov-item`; `37-2026-TT-BCA.vbpl.html` không có `prov-*` nào
- [x] Mẫu để test (cổng qua thứ nhất của P1, `PLAN.md`): NĐ 168/2024 (`168-2024-ND-CP.vbpl.html`). File này có class `prov-*` đầy đủ (10 chapter / 25 section / 55 article / 332 clause / 909 item) nên dùng làm đối chứng: số Chương/Mục/Điều/Khoản/Điểm parser tách ra phải khớp, hoặc chênh lệch được giải thích trong test
- [x] Bảng giữ dạng text (không parse thành cấu trúc); 236-2026: sau khi cắt template portal (gồm modal cookie) còn 32 node `table` (gồm Phụ lục xe ưu tiên); 38 `<table>` đo trên toàn file gồm cả modal cookie
- [x] 3 PDF scan 236/238/94 KHÔNG OCR — parser dùng HTML toàn văn vbpl tương ứng (manifest lưu ý 2)
- [x] Test regression theo ADR-0012: chèn dòng nhiễu không phải heading → ID giữ nguyên
- [x] Test phát hiện provision bị gán nhầm cha (Khoản/Điểm dính sang Điều kề bên → sai ID theo ADR-0012)

## Quyết định

- 06/10/2026: chủ dự án chốt đơn vị 15 dùng 41/VBHN-BCA (.doc) theo ADR-0002 + ADR-0012 (ID theo số hiệu VBHN kèm ngày, tránh đổi ID khi gold set đã gắn); văn bản thành phần 79/2024 + 13/2025 + 51/2025 chỉ dùng đối chứng. Chuyển đổi ở ticket 04.

## Comments

- Số liệu bằng chứng đo trên file nguồn ngày 06/10/2026 (grep): 79-2024 40 tiêu đề "Điều N." (216 lần chữ "Điều" kể cả tham chiếu) / 2 prov-article; 37-2026 0 `prov-*`; 236 38 `<table>`; `pdftotext` báo `Bad block header in flate stream` trên 55-VBHN (đưa vào ticket 03).
- 06/10/2026 (pi): đã implement `src/traffic_law_chatbot/corpus/vbpl_html_parser.py` + `tests/test_vbpl_html_parser.py` (11 test). Stdlib `re`, không thêm dependency. `uv run pytest` 20 passed; `uv run ruff check src tests` sạch.
- Chênh lệch so với prov-* (giải thích trong test `test_nd168_counts_match_prov_classes`): chapter 4 (prov 10 = 4 tiêu đề + 6 dòng tên chương); section 8 (prov 25 = 8 + 17 tên mục); article 55 khớp; clause 332 khớp; item 910 vs 909 (+1 là đoạn "b)" trong text trích dẫn ở khoản 3 Điều 52 — Điều này sửa đổi văn bản khác; vbpl xếp prov-content, parser nhận nhầm là điểm; ticket 05 xử lý).
- Schema output: `{id, kind, address, parent, text}` — kind ∈ chapter/section/article/clause/item/table/content/preamble; id chỉ với article/clause/item, dạng `"168/2024/NĐ-CP:Điều2.Khoản2.Điểmđ"` (giữ ký hiệu gốc); chapter/section không vào ID (ADR-0012).
- Ghi chú kỹ thuật: `_legal_body()` cắt template portal — thân văn bản bắt đầu từ header "CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM"; modal cookie/nav của vbpl ra trước dòng này nên bị loại.
- Item nhận chữ đơn (a–đ…); chưa hỗ trợ điểm ghép "aa)" / "a.1)" — nếu gặp ở bước quét toàn bộ corpus P1 sẽ phải bổ sung.

### Errata (đối chiếu bản gốc — manifest mục 7)

| Vị trí | HTML vbpl | Bản chính thống | Nguồn |
|---|---|---|---|
| Điều 16 khoản 2 "Điều khiển xe gắn biển số không đúng…" | đ) | d) | 168-2024-ND-CP.bocongan.pdf, trang 41 |
| Điều 40 khoản 3 "Sử dụng thiết bị, dụng cụ…" | đ) | d) | cùng file, trang 86 |
| Điều 40 khoản 3 "Lưu trữ hồ sơ, tài liệu, dữ liệu chứng nhận…" | c) | e) | cùng file, trang 86 |

- Errata nằm trong `_ERRATA` của parser (khoá theo số hiệu, tự áp khi parse); test `test_nd168_with_errata_all_ids_unique` chứng minh ID duy nhất sau errata, `test_amendment_doc_raises_on_duplicates` chứng minh raise khi ID trùng (ADR-0012: không âm thầm sinh ID trùng). Review của claude (06/10/2026) chuyển errata từ test sang parser để pipeline parse được NĐ 168.
- Vòng sửa 06/10/2026 (review của claude): bỏ bộ lọc "Kính/Căn cứ" (dòng content bị mất node cha ở 158/236/24-2026); `_strip_tags` dùng `html.unescape` (stdlib); kiểm thứ tự điểm (a,b,c,d,đ…) raise khi sai; ruff format sạch.
- Ticket 05 đã tạo cho văn bản sửa đổi + ranh giới Phụ lục (184=59 ID trùng, 09=29, 72/2025=26, 236=7, 24/2026=5, 13/2025=2).
