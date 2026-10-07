# Báo cáo ticket 12 (gồm Việc A) — chunker đầy đủ + bộ bất biến

Máy: **Ubuntu** (chỉ parse HTML + tokenizer thật; không PDF, không embedding).
Base khi bắt đầu Việc B: `4728a61` (Việc A đã được anh commit ở `6ee3571`; opencode commit `61b1113`).
**Không commit, không `git add -A`, không push.**
Chi tiết đầy đủ: `## Comments` của `.scratch/p1-corpus/issues/12-chunker-full-and-invariants.md` (9/9 ô đã tick).

## VIỆC A — address/`chapter`/`section` của Chương/Mục dán liền tiêu đề

**Cách sửa** (`provision_parser`): `address` của Chương/Mục giờ là địa chỉ sạch
(`Chương I`, `Mục 1`) — dòng nguồn (`text`) giữ nguyên từng ký tự. Số Chương dán liền
tiêu đề giải theo **dãy liên tục** (số kế tiếp = số trước + 1, Chương đầu I) với tiền tố
La Mã **dài nhất còn hợp lệ** ("IIICÁC…" → III + CÁC, "ICÁC…" → I + CÁC vì "IC" không
phải số La Mã); dãy không phân định được thì `raise` (có test tổng hợp). Mục là số Ả Rập
nên chỉ tách + chuẩn hoá NBSP. `build._annotate` dùng `address` làm metadata
`chapter`/`section`.

**Số thay đổi trên artifact** (so bản trước khi sửa, `provisions.jsonl`):

| Văn bản | hàng đổi `address` | hàng đổi metadata `chapter`/`section` | trong đó |
|---|---|---|---|
| 336/2025/NĐ-CP | 7 | 339 | `chapter` 210 (đúng như anh đo), `section` 280 |
| 158/2024/NĐ-CP | 17 | 996 | `chapter` 996, `section` 877 (đúng như anh đo) |
| 12/2025/TT-BCA | 2 | 113 | `CHƯƠNG V/VI` → `Chương V/VI` |
| 24/2026/TT-BXD | 1 | 11 | Chương III còn lại sau bộ lọc |

**0 hàng đổi `text`, 0 hàng đổi `id`**; fixture `tests/fixtures/provision_ids_html.json`
**giữ nguyên digest** (không đổi dòng nào) — Chương/Mục không vào ID (ADR-0012). Cổng
"không mất chữ" 25 file xanh; cổng mới: mọi `address` Chương/Mục của 25 văn bản khớp
`^(Chương|Mục) ([IVXLC]+|\d+)$` và không còn NBSP. Artifact dựng lại, hai lần
byte-identical. Test hồi quy bằng chuỗi thật: `test_336_glued_chapter_and_section_addresses_are_clean`,
`test_158_glued_chapter_and_section_addresses_are_clean`, cộng 2 test tổng hợp
(`raise` khi lệch dãy; tiền tố La Mã hợp lệ dài nhất).

## VIỆC B — chunker đầy đủ + bộ bất biến (ticket 12)

**Đã làm** (chi tiết ở Comments):

- **Lá quá cỡ** → tách `<id>~n` (`part="split"`), `provision_id` vẫn là provision sửa
  đổi; thân tách theo **ranh giới khoản được trích dẫn** ("N. …"), đơn vị vừa trần gom
  tham lam, đơn vị quá lớn cắt theo câu rồi theo từ (không cắt giữa từ).
- **`annex_extracted`** (ADR-0015): chunk riêng, `provision_id` = provision cha, thêm
  `attached_chunk_id`, header nhãn "Bảng trích bằng model" + số trang, giữ
  `extracted_by`/`source_pages`/`auto_check`; `needs-review` không index; bảng text layer
  (`table`) vẫn đi theo chunk provision chứa nó.
- **Footnote** vào metadata `footnotes`; **`annex` thô** bỏ; **chỉ nhận provision
  `index = true`** (văn bản chỉ lưu không sinh chunk nào).
- **`chunk_stats`** + bất biến mở rộng cho nhóm `~n`, chunk trích, đoạn không ID.
- 16 test mới (11 ở `tests/test_chunker.py`, 5 ở `tests/test_chunk_invariants.py`).

**Hai lá quá cỡ thật** (đo lại bằng chunker hiện tại; ca cũ "184/2025 Điều 20 Khoản 27"
không còn sau bộ lọc ticket 11):

| Lá | token | phần `~n` | token từng phần |
|---|---|---|---|
| `105/2026/TT-BCA:Điều2` | 1.429 | 4 | 126 · 431 · 477 · 461 |
| `236/2026/NĐ-CP:Điều13` | 1.289 | 4 | 494 · 290 · 274 · 315 |

**Thống kê 16 văn bản index=true** (bảng đầy đủ theo từng văn bản ở Comments):
**1.512 chunk** | min 34 · trung vị **186** · p90 **381** · p99 498 · max **748** ≤ 1.024 |
header > 2× thân **15,2%** | thân rỗng **0** | lá tách `~n`: **2** (8 phần) |
`#tail`: **7** (94/2026 Điều12.Khoản2; 168 Điều3.Khoản4; 12/2025 Điều4.Khoản2; 73/2024
Điều7.Khoản3, Điều17.Khoản2, Điều24.Khoản1, Điều30.Khoản2) | `annex_extracted`: 0 (chỉ
có ở đơn vị PDF — ticket 17).

**So với ADR-0016** (đo 07/10 trên 15 văn bản HTML, *trước* bộ lọc ticket 11): trung vị
**240 → 186**, p90 **400 → 381**; tỷ lệ header > 2× thân 17% → **15,2%**; số Khoản bị
tách thành nhiều chunk **64 Khoản, trung vị 6, tối đa 19 — y như ADR-0016**. Chênh lệch
trung vị/p90 do corpus đã đổi (bộ lọc bỏ phần lớn 184/2025, 13/2025, 24/2026; address
Chương/Mục sạch hơn). **Chưa đóng băng tham số** — còn chờ số đo PDF ở ticket 17.

## Validation

```
$ uv run --extra dev pytest tests/ -q --ignore=tests/test_pdf_only_units.py --ignore=tests/test_vbpl_pdf_parser.py
383 passed, 1 failed   # 1 test đỏ thuộc vùng opencode (xem Lệch/ghi chú 4)
$ uv run --extra dev pytest tests/test_chunker.py tests/test_chunk_invariants.py tests/test_chunk_search.py -q
25 passed
$ uv run --extra dev pytest tests/test_vbpl_html_parser.py -q
172 passed             # gồm cổng tập ID 25 file + không mất chữ 25 file
$ uv run --extra dev ruff check src/ tests/test_chunker.py tests/test_chunk_invariants.py tests/test_chunk_search.py tests/test_registry.py tests/test_corpus_build.py tests/test_vbpl_html_parser.py
All checks passed!
$ uv run --extra dev pytest tests/test_pdf_only_units.py tests/test_vbpl_pdf_parser.py --collect-only -q
26 tests collected      # chưa chạy — chờ Arch
$ uv run python -m traffic_law_chatbot.corpus.build   # Việc A: chạy 2 lần, sha256sum -c khớp 5 file
```

Cổng bất biến (a)–(f) trên **cả 16 văn bản index=true**: `violations(...) == []` cho
từng văn bản; không chunk > 1.024; `chunk_id` duy nhất; mọi `provision_id` có trong
`docs/corpus/artifacts/provisions.jsonl`; không chunk nào chứa dòng footer; 0 thân rỗng.

## Lệch so với ticket / ghi chú

1. **`attached_chunk_id`** thêm cho chunk `annex_extracted` (`provision_id` vẫn là
   provision cha theo ADR-0015) để P3 gom bằng chứng được khi cha chưa bị tách.
2. **"Lá không tách được" = Điều/Khoản/Điểm không còn con cấu trúc** (không chỉ
   Điểm/Khoản): 236/2026 Điều 8 (727 token) là Điều chỉ có node `content` nên giữ nguyên
   ≤ 768 như ADR-0016 mô tả.
3. **Cổng cho đoạn không ID** (`content`/`table` gắn thẳng Điều): kiểm "không mất chữ" và
   con số trong **phạm vi Điều** thay vì theo ID provision (đoạn không có ID, Điều có thể
   đã bị tách) — có ghi lý do trong `invariants.py`.
4. **Vùng opencode đang có 1 test đỏ + 1 lỗi ruff**: `tests/test_cross_references.py::test_common_name_resolves_to_indexed_vbhn`
   và `tests/test_cross_references.py:74` (E501) — `common_names.py`/`legal_address.py`
   đang được họ sửa (mtime mới nhất); em không đụng, đã loại khỏi số liệu của mình.
   `tests/test_amendments.py` xanh lại.
5. Không thêm tham số cấu hình nào ngoài 7 trường ADR-0016 (có test ghim).
6. Baseline ghim trong test (1.512 chunk cho 16 văn bản, 565 cho 168) để bắt hồi quy; đổi
   tham số chunker thì cập nhật kèm giải thích.
7. Chưa có câu hỏi nào cần anh quyết cho ticket 12; `annex_extracted` chỉ kiểm được bằng
   node tổng hợp + artifact thật của ticket 08 vì 16 văn bản HTML chưa có node này (đến
   ticket 17 mới có chunk trích thật trên corpus).
