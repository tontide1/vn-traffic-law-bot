# 09: Parser làm sạch: footer, tiêu đề Chương/Mục, gắn đúng đoạn nối và bảng

**What to build:** Parser (HTML và phần dùng chung với PDF) cho ra provision **sạch** theo ADR-0017, để chunker và mọi bước sau không còn thừa hưởng nhiễu và gắn sai. Ba lỗi cần sửa ở gốc `classify_text_blocks` (không vá ở chunker), ID provision **không đổi** (ADR-0012):

1. **Footer vbpl** ("CƠ SỞ DỮ LIỆU QUỐC GIA VỀ PHÁP LUẬT" / "Đơn vị chủ quản:" / "Bộ Tư pháp") dính vào provision cuối của 12 file HTML (ví dụ Điều 55 NĐ 168). Chỉ bỏ khi **khớp nguyên dòng và đứng ở cuối văn bản**; mỗi lần bỏ ghi vào nhật ký làm sạch.
2. **Tiêu đề Chương/Mục** hiện bị xếp thành node `preamble` ngay sau node Chương/Mục (ví dụ `Chương II` → preamble "HÀNH VI VI PHẠM, HÌNH THỨC, MỨC XỬ PHẠT, MỨC TRỪ ĐIỂM GIẤY PHÉP LÁI XE"). Gắn tiêu đề vào node Chương/Mục tương ứng. Preamble thật ("Căn cứ …", tiêu đề văn bản) giữ nguyên.
3. **Đoạn không đánh số và bảng** hiện gắn vào Khoản (hoặc Điều, với bảng) thay vì provision chứa chúng. Quy tắc nhìn trước: đoạn nằm **giữa các Điểm** thì thuộc Điểm đứng trước; đoạn **sau Điểm cuối** thì thuộc Điểm nếu đoạn trước kết thúc bằng ":", nếu không thì là đoạn kết của Khoản; bảng thuộc provision sâu nhất đang mở. Trường `parent` của node `content` và `table` đổi nghĩa thành provision sâu nhất chứa nó.

Chỉ bỏ nhiễu, **không sửa chữ pháp lý** (ngoài errata đã đối chiếu nguồn chính thống). Không làm sạch bằng LLM, không bằng regex quét text phẳng (đã đo: regex quét khớp nhầm điều khoản thật như Điều 10 Khoản 2 NĐ 151 và Điều 12 Khoản 4 12/2025/TT-BCA).

**Đọc trước:** `.scratch/p1-corpus/spec.md`, ADR-0017, ADR-0012, `CONTEXT.md`, mục "Lessons" của `MEMORY.md`. Dùng `/tdd`, tuân theo `/test-audit` khi sửa test.

**Blocked by:** None (can start immediately).

**Status:** done (08/10/2026 — hai ô PDF còn mở đã xanh trên máy Arch, xem `## Comments`)

- [x] Trên cả 25 file HTML (24 vbpl + 41-VBHN-BCA) không node nào còn chứa ba dòng footer; chỉ dòng khớp nguyên văn ở cuối văn bản bị bỏ, và mọi dòng bị bỏ nằm trong nhật ký làm sạch (mẫu, vị trí, số lượng theo văn bản)
- [x] Test hồi quy: điều khoản thật có cụm "cơ sở dữ liệu quốc gia" (NĐ 151 Điều 10 Khoản 2; 12/2025/TT-BCA Điều 12 Khoản 4) vẫn còn nguyên
- [x] Mọi node Chương/Mục có tiêu đề (đối chiếu tay trên NĐ 168: Chương I "NHỮNG QUY ĐỊNH CHUNG", Chương II và Mục 1 "VI PHẠM QUY TẮC GIAO THÔNG ĐƯỜNG BỘ"); không còn node `preamble` nào là tiêu đề Chương/Mục
- [x] Đoạn nối gắn đúng theo quy tắc nhìn trước. Kiểm trên file thật: đoạn "Trường hợp …" giữa điểm b và điểm c của Điều 38 Khoản 2 NĐ 158/2024 thuộc Điểm b; đoạn "Biển số xe có seri …" sau "e) Một số trường hợp có seri riêng, gồm:" (41-VBHN Điều 37 Khoản 5) thuộc Điểm e; đoạn "Trường hợp giấy tờ quy định tại điểm b, điểm c và điểm d khoản này …" sau Điểm cuối (NĐ 94/2026 Điều 19 Khoản 1, đoạn trước kết thúc bằng ".") thuộc Khoản
- [x] Bảng gắn vào provision sâu nhất đang mở: đọc nguồn và xác nhận trên các văn bản có bảng (14/2025/TT-BXD, 17/2026/TT-BXD, 38/2024/TT-BGTVT, 158, 336, 36/2024/TT-BGTVT, 72/2024, 41-VBHN: 18 node bảng trong HTML) và không còn bảng nào gắn vào Điều khi nó nằm trong Khoản/Điểm
- [x] Tập ID provision của mọi văn bản trước và sau thay đổi **trùng khớp** (test hồi quy so sánh tập ID trên 25 HTML)
- [x] Bất biến không mất chữ: mọi đoạn nguồn hoặc nằm trong một provision, hoặc nằm trong nhật ký làm sạch
- [x] Các test hiện có (`tests/test_vbpl_html_parser.py`, `tests/test_vbpl_pdf_parser.py`) được cập nhật cho nghĩa mới của `parent` và vẫn xanh; không weaken test để cho qua
- [x] Luật chung cũng áp dụng cho nhánh PDF. Hồi quy PDF (`tests/test_pdf_only_units.py` và `tests/test_vbpl_pdf_parser.py`) **chỉ chạy trên máy Arch** (AGENTS.md); báo kết quả vào `## Comments`
- [x] `uv run --extra dev ruff check .` sạch

## Comments

### Hai ô PDF còn mở — đã chạy trên máy Arch 08/10/2026 (kiến trúc sư)

```
uv run --extra dev pytest tests/test_vbpl_pdf_parser.py tests/test_pdf_only_units.py tests/test_seam_gate.py -q
→ 58 passed in 185.35s
uv run --extra dev pytest tests/ -q          → 500 passed in 209.88s
uv run --extra dev ruff check .              → All checks passed!
```

- `tests/test_vbpl_html_parser.py` và `tests/test_vbpl_pdf_parser.py` đều nằm trong 500 ca xanh.
  Kiểm thêm "không weaken test": trong commit `7f468a3` (`git show 7f468a3 -- tests/`) **không dòng
  assertion nào bị xoá** (`grep -c '^-.*assert'` = 0); diff test chỉ thêm ca (fixture `provision_ids_html.json`
  + 525 dòng trong `test_vbpl_html_parser.py`).
- Hồi quy nhánh PDF lần đầu chạy trên bản hiện tại ⇒ nhánh PDF hết trạng thái "chưa kiểm"; ba commit
  `7f468a3`, `6ee3571`, `41fc692` coi như đã được kiểm trên PDF thật.
- **Chưa làm trong lượt này** (thuộc ticket 17): audit tiêu đề Chương/Mục trên **12 đơn vị PDF thật**,
  cổng không mất chữ cho PDF lớn, số chunk của 12 đơn vị PDF.

## Phụ lục — nhật ký chi tiết (nhánh HTML, máy Ubuntu)

### Đã làm (nhánh HTML, máy Ubuntu)

Sửa ở gốc `classify_text_blocks` (dùng chung HTML/PDF), không vá ở chunker:

1. **Footer vbpl** — `_NOISE_LINES` + `_trailing_noise`: chỉ bỏ khi chuỗi cuối văn bản
   khớp **nguyên dòng, đúng thứ tự** ba dòng footer. Mỗi dòng bỏ ghi một mục nhật ký
   `{"doc_id", "pattern", "text", "block_index", "position": "end_of_document"}`;
   `classify_text_blocks` / `parse_vbpl_html` / `parse_vbhn_pdf` nhận out-param `log`.
   Không dùng regex quét text phẳng; một dòng đơn lẻ trùng mẫu ở cuối văn bản KHÔNG bị
   bỏ (test riêng).
2. **Tiêu đề Chương/Mục** — node `chapter`/`section` thêm trường `title`; `text` giữ
   nguyên dòng nguồn. Tiêu đề dán liền ("Chương INHỮNG QUY ĐỊNH CHUNG", 158/336) được
   trích từ phần sau head regex; tiêu đề xuống nhiều dòng (NĐ 168 Chương III = 2 dòng)
   được gom từ các dòng **chữ hoa** ngay sau Chương/Mục. Preamble thật ("Căn cứ …",
   tên văn bản) giữ nguyên — test tổng hợp chứng minh dòng chữ thường không bị nuốt.
3. **Đoạn nối và bảng** — đoạn không đánh số (kể cả đoạn trích văn bản bị sửa đổi) và
   bảng lấy `parent` = provision sâu nhất đang mở: đoạn giữa các Điểm thuộc Điểm đứng
   trước (nhìn trước qua bảng/đoạn khác tới Điểm kế tiếp), đoạn sau Điểm cuối thuộc
   Điểm nếu Điểm đó kết thúc bằng ":", còn lại là đoạn kết của Khoản; bảng thuộc
   Điểm › Khoản › Điều sâu nhất.

Phát sinh phải xử lý cùng chỗ: tiêu đề Chương/Mục **gộp block** nên `blocks` và node
không còn tương ứng 1:1, trong khi cả hai parser đang gắn footnote bằng `zip` 1:1 —
thêm out-param `owners` (block → node) và dùng nó ở `parse_vbpl_html`,
`parse_vbhn_pdf`; nếu không, footnote của PDF sẽ lệch chủ sau Chương đầu tiên.

### Bằng chứng

```
$ uv run --extra dev pytest tests/test_vbpl_html_parser.py -q
140 passed in 5.39s
$ uv run --extra dev pytest tests/test_vbpl_html_parser.py tests/test_bm25.py tests/test_tokenizer.py \
    tests/test_smoke.py tests/test_vision_extract.py tests/test_legal_address.py -q
170 passed in 3.98s
$ uv run --extra dev ruff check .
All checks passed!
```

Cổng ID + không mất chữ (test mới, chạy trên 25 file HTML):

```
$ uv run --extra dev pytest tests/test_vbpl_html_parser.py -q -k "snapshot or no_source_block_lost"
26 passed
```

- `test_provision_ids_unchanged_vs_snapshot`: fixture `tests/fixtures/provision_ids_html.json`
  sinh từ code HEAD 3e715d5 (25 dòng: file, doc_id, count, `ids_sha256`). Tổng 7041 ID,
  0 file lệch. Đã kiểm cổng này thật sự đỏ khi cố tình đổi hậu tố ID.
- `test_no_source_block_lost`: mỗi block nguồn (sau biên seam: `_legal_body` →
  `_split_footnotes` → `_cut_signature` → `_walk_blocks`) hoặc bằng `text` của node chứa
  nó, hoặc nằm trong `title`, hoặc nằm trong nhật ký; số block không có node = số mục
  nhật ký.

Đối chiếu trước/sau trên 25 file HTML (script ngoài repo, căn chuỗi node theo
`(kind, id, text)`; mọi node sau đều khớp một node trước ⇒ **không chữ nào bị sửa**):

```
nodes_before=9806  nodes_after=9630
xoá: 140 preamble (dòng tiêu đề Chương/Mục) + 36 content (footer 3×12)
thêm node: 0
kind đổi: 3 (table → annex: bảng chữ ký cuối văn bản 36/2024, 72/2024, 336/2025); 15 bảng còn lại giữ kind="table"
parent đổi: 257 content + 14 table (luật sâu nhất) + 3 bảng chữ ký (parent=None); address đổi theo + 1 footnote
title thêm: 147
nhóm parent đổi lớn nhất: Khoản→Điểm (40 Khoản2→Điểmb, 31 Khoản1→Điểmb, 29 Khoản2→Điểma, …)
assert trên cả 9630 node: text sau == text trước (không chữ nào bị sửa)
```

- Nhật ký làm sạch: đúng 12/25 file có 3 mục (3×12 = 36 dòng), 13 file còn lại 0 mục;
  test so `text == "Bộ Tư pháp"` (không dùng `in`) vì `24-2026-TT-BXD` và
  `72-2025-TT-BXD` có node annex thật chứa "Bộ Tư pháp" trong danh sách "Nơi nhận: …"
  — cổng không được đòi xoá chữ pháp lý đó.
- Bảng: 18 node bảng trải trên 8 văn bản HTML; sau hai vòng bổ sung còn **15 bảng** giữ `kind="table"`
  (5 văn bản) + **3 bảng chữ ký cuối văn bản thành annex**
  (`test_table_count_and_docs_match_measured_html`). 15 bảng giữ nguyên `kind`/`text`/`parent` như
  trước hai vòng bổ sung; cả 15 bảng đều theo luật "sâu nhất đang mở", riêng bảng bìa `41-VBHN`
  có `parent = None` vì lúc đó chưa Điều nào mở.
- Tiêu đề Chương/Mục: 147 node (25 file) đều có `title`; trên NĐ 168 đúng 4 chương +
  8 mục (Chương III và Mục 3 gom 2 dòng).

### Bổ sung theo review (khối chữ ký cuối văn bản — quyết định (a) của anh)

Bảng ở **block cuối cùng** của văn bản (sau khi đã bỏ nhiễu) có dòng nguyên văn `(Đã ký)` hoặc
`(đã ký)` (danh sách cho phép 2 mẫu, chủ dự án duyệt) → node `annex` cùng nhánh với bảng
"Nơi nhận" (ticket 05), `parent = None`, không sinh/gắn provision; chữ giữ nguyên trong node
annex. Mỗi lần cắt ghi nhật ký làm sạch với `action = "annex"` và `pattern` = mẫu khớp
(mục nhật ký footer cũ giờ ghi `action = "drop"`).

```
$ uv run --extra dev pytest tests/test_vbpl_html_parser.py -q
141 passed in 3.93s
$ uv run --extra dev pytest tests/test_vbpl_html_parser.py tests/test_bm25.py tests/test_tokenizer.py \
    tests/test_smoke.py tests/test_vision_extract.py tests/test_legal_address.py -q
177 passed in 4.23s
$ uv run --extra dev ruff check .
All checks passed!

nhật ký annex toàn corpus: [('336-2025-ND-CP', '(đã ký)', block 468),
                            ('36-2024-TT-BGTVT', '(Đã ký)', block 477),
                            ('72-2024-TT-BCA', '(Đã ký)', block 304)]
336-2025: annex 'TM. CHÍNH PHỦKT. THỦ TƯỚNGPHÓ THỦ TƯỚNG(đã ký)Trần Hồng Hà' | parent None (trước: Điều 28)
36-2024: annex 'KT. BỘ TRƯỞNG THỨ TRƯỞNG (Đã ký) Nguyễn Duy Lâm' | parent None (trước: Điểm e)
72-2024: annex 'BỘ TRƯỞNG   (Đã ký)   Đại tướng Lương Tam Quang' | parent None (trước: Khoản 3)
bảng còn kind="table": 15 (14-2025: 7, 158: 1 Điểmb, 17-2026: 3 Khoản1,
                            38-2024: 3 (Khoản1, Khoản2, Điểma), 41-VBHN: 1 None) — y như trước hai vòng bổ sung
nhật ký toàn corpus: 36 mục 'drop' + 3 mục 'annex'
```

- Cổng giữ nguyên: `test_provision_ids_unchanged_vs_snapshot` xanh (7.041 ID, 0 file lệch);
  `test_no_source_block_lost` xanh trên 25 file (chữ bảng chữ ký nằm trong node `annex` → có owner,
  không tính là mất chữ); đối chiếu trước/sau assert `text sau == text trước` trên cả 9630 node;
  `kind` chỉ đổi đúng 3 node `table → annex`.
- Guard: bảng có mẫu chữ ký (`(Đã ký)` hay `(đã ký)`) nhưng **còn block sau** → vẫn là node `table`;
  bảng cuối không có mẫu chữ ký → vẫn là `table` (test tổng hợp, có ca chữ thường).

### Lượt chốt (theo cross-review của opencode)

1. `_title_of_chapter`: chỉ gom dòng **có chữ cái viết hoa** (`line.isupper()`) thay vì "không có
   chữ thường", nên dòng chỉ gồm số/ký hiệu ("123", "---") dừng vùng tiêu đề và rơi về
   `preamble` như trước. Test mới `test_chapter_title_run_stops_at_lines_without_uppercase_letters`
   (viết trước: đỏ với code cũ → `['chapter', 'article']`; xanh sau →
   `['chapter', 'preamble', 'preamble', 'article']`).
2. Docstring schema: `title` **không có key** khi văn bản không có dòng tiêu đề (khớp code
   `if title:`) — chỉ sửa docstring, không đổi hành vi.

```
$ uv run --extra dev pytest tests/test_vbpl_html_parser.py -q
142 passed in 3.86s
$ uv run --extra dev pytest tests/test_vbpl_html_parser.py tests/test_bm25.py tests/test_tokenizer.py \
    tests/test_smoke.py tests/test_vision_extract.py tests/test_legal_address.py -q
178 passed in 4.22s
$ uv run --extra dev ruff check .
All checks passed!
titles toàn corpus: 147 | chapter/section không có title: []
```

- Cổng không đổi: `xoa_preamble = 140` (dòng tiêu đề bị gộp), tập ID digest xanh (7.041 ID,
  0 file lệch), không mất chữ trên 25 file, `text sau == text trước` trên cả 9630 node.
- Không thêm biến thể mẫu chữ ký nào khác (giữ đúng 2 chuỗi `(Đã ký)`, `(đã ký)`).

### Lệch so với ticket / cần anh quyết

1. **Bảng chữ ký cuối văn bản — ĐÃ LÀM** theo quyết định review: `36-2024/TT-BGTVT`,
   `72-2024/TT-BCA` và `336-2025/NĐ-CP` giờ là node `annex` (trước là bảng gắn
   `Điều47.Khoản2.Điểme` / `Điều29.Khoản3` / `Điều 28`).
2. `address` của node `content`/`table` cũng đổi theo `parent` (trước đây luôn là địa chỉ của
   Khoản/Điều chứa nó). Một footnote của `41-VBHN` đổi `parent` vì số chỉ nằm trong đoạn đã
   chuyển xuống Điểm.
3. **Nhật ký làm sạch cho PDF Công báo chưa làm**: nhiễu PDF hiện bỏ trong `_is_noise`
   (header CÔNG BÁO, khối người ký, số trang) chưa ghi nhật ký. Ticket này chỉ áp danh sách
   cho phép cho nhánh dùng chung (`classify_text_blocks`), đúng phạm vi ticket; còn lại đề nghị
   một ticket riêng cho PDF.
4. **Hai ô chưa tick** (#8, #9) đều phụ thuộc hồi quy PDF chỉ chạy trên Arch: phần HTML đã
   xanh, phần PDF **chưa chạy, chờ Arch**. Lý do phần PDF có rủi ro: luật gom tiêu đề dựa vào
   dòng chữ hoa nên cần chạy trên Arch kèm hai cổng (tập ID + bất biến không mất chữ) cho PDF.
   Kiểm nhẹ bằng `pdftotext` (không phải parser) trên 9 PDF chỉ có PDF: các run chữ hoa sau
   Chương/Mục đều là 1–5 dòng **tiêu đề**, không thấy đoạn văn xuôi viết hoa nào bị nuốt.
5. `test_second_paragraph_belongs_to_open_clause` (55-VBHN) giữ nguyên kỳ vọng: đã đối chiếu
   `pdftotext` trang 13 — Điều 14 Khoản 1 không có Điểm, nên đoạn "Trên đường có từ hai làn
   đường …" vẫn thuộc Khoản 1 theo luật mới.
6. **Worktree dùng chung**: trong lúc làm, agent khác đang sửa cùng worktree
   (`.scratch/p1-corpus/issues/14-legal-address-parser.md`, `src/.../legal_address.py`,
   `common_names.py`, `tests/test_legal_address.py`). Không file nào của ticket 14 bị tôi sửa;
   `tests/test_legal_address.py` (19 test) vẫn xanh sau thay đổi này.
7. Chưa thêm bài học vào `MEMORY.md` (ngoài phạm vi file của ticket) — đề nghị thêm:
   "Tiêu đề Chương/Mục có thể dán liền vào dòng Chương và có thể xuống nhiều dòng (NĐ 168
   Chương III); mọi thay đổi gộp block ở parser phá tương ứng 1:1 blocks↔node mà parser dùng
   để gắn footnote, phải truyền map block→node."
