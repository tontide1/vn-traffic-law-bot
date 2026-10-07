# Báo cáo ticket 09 — Parser làm sạch: footer, tiêu đề Chương/Mục, gắn đoạn nối và bảng

Máy: **Ubuntu 24.04** (không chạy workload nặng/parse PDF theo AGENTS.md).
Repo: `/home/intern-pttai4/coding/traffic-law-chatbot`, nhánh `main`, base `3e715d5`.
Không commit, không `git add`, không push — diff để anh review.

## Changes (file đã sửa)

| File | Nội dung |
|---|---|
| `src/traffic_law_chatbot/corpus/provision_parser.py` | Sửa ở gốc `classify_text_blocks`: (1) `_NOISE_LINES` + `_trailing_noise` + nhật ký `log`; (2) `_title_of_chapter` gắn `title` cho node `chapter`/`section`; (3) `_inside_item_run` + `_paragraph_owner` cho đoạn nối, bảng lấy `parent` sâu nhất; out-param `owners`; tách `_apply_errata` ra module-level để cổng "không mất chữ" dùng lại được |
| `src/traffic_law_chatbot/corpus/vbpl_html_parser.py` | `parse_vbpl_html(..., log, owners)`; gắn footnote bằng `owners` thay `zip(blocks, provisions)` |
| `src/traffic_law_chatbot/corpus/vbpl_pdf_parser.py` | `parse_vbhn_pdf(..., log)`; gắn footnote bằng `owners` |
| `tests/test_vbpl_html_parser.py` | +381 dòng test ticket 09 (footer/nhật ký, tiêu đề, đoạn nối, bảng, 2 cổng mới); cập nhật docstring `test_nd168_counts_match_prov_classes` (dòng tên chương không còn "rơi vào preamble") |
| `tests/fixtures/provision_ids_html.json` (mới) | digest tập ID 25 file HTML sinh từ code HEAD `3e715d5` (file, doc_id, count, `ids_sha256`) — cổng chống đổi ID |
| `.scratch/p1-corpus/issues/09-...md` | tick 8/10 ô + `## Comments` có bằng chứng; 2 ô PDF để trống |

Không sửa `vbpl_html_parser`/chunker để vá lỗi; không sửa chữ pháp lý; không dùng LLM hay regex quét text phẳng.

**Phát sinh phải xử lý cùng chỗ (báo rõ vì là thay đổi ngoài 3 luật):** tiêu đề Chương/Mục **gộp block** nên `blocks` và node không còn 1:1, trong khi cả hai parser đang gắn footnote bằng `zip(blocks, provisions)`. Đã thêm out-param `owners` (block → node) và dùng ở `parse_vbpl_html`, `parse_vbhn_pdf`. Nếu không làm, footnote của PDF sẽ lệch chủ từ Chương đầu tiên trở đi (im lặng).

## Assumptions / Blockers

- **Hồi quy PDF chưa chạy — chờ Arch** theo AGENTS.md (máy này Ubuntu). Gồm `tests/test_vbpl_pdf_parser.py` và `tests/test_pdf_only_units.py`; 2 ô #8/#9 của ticket để trống vì nửa PDF chưa kiểm được.
- Kiểm nhẹ (không phải parser, chỉ `pdftotext`) trên 9 PDF chỉ có PDF: các run **chữ hoa** ngay sau Chương/Mục đều là 1–5 dòng tiêu đề (49, 55, 58-p1, 65, 47, 27, 29, 51-p1, 74), không thấy đoạn văn xuôi viết hoa nào có thể bị luật tiêu đề nuốt. Đây là suy luận, **chưa thay thế** hồi quy PDF.
- `test_second_paragraph_belongs_to_open_clause` (55-VBHN Điều 14 Khoản 1) giữ nguyên kỳ vọng: `pdftotext` trang 13 cho thấy Khoản 1 không có Điểm → đoạn "Trên đường có từ hai làn đường …" vẫn thuộc Khoản 1 theo luật mới. Vẫn cần Arch xác nhận.
- Nhật ký làm sạch cho **nhiễu riêng của PDF Công báo** (`_is_noise`) chưa làm — ngoài phạm vi ticket (ticket chỉ nói luật chung áp cho nhánh PDF). Đề nghị một ticket riêng.
- **Worktree dùng chung**: trong phiên, agent khác đang sửa cùng worktree (ticket 14/15: `legal_address.py`, `common_names.py`, `tests/test_legal_address.py`, 2 file ticket trong `.scratch`). Tôi **không đụng** file nào của họ; `tests/test_legal_address.py` (19 test) vẫn xanh sau thay đổi này.
- `HANDOFF.md` đã đọc (AGENTS.md) nhưng **không xoá** vì ngoài phạm vi file của ticket — anh quyết.
- Chưa ghi `MEMORY.md` (ngoài phạm vi file ticket). Đề nghị thêm 2 dòng bài học:
  "Tiêu đề Chương/Mục có thể dán liền vào dòng Chương (158/336) và có thể xuống nhiều dòng (NĐ 168 Chương III = 2 dòng) → gom theo run dòng chữ hoa, dừng ở dòng chữ thường";
  "Mọi thay đổi gộp block ở parser phá tương ứng 1:1 blocks↔node mà parser dùng để gắn footnote → phải truyền map block→node".

## Validation (lệnh đã chạy + kết quả)

```
$ uv run --extra dev pytest tests/test_vbpl_html_parser.py -q
140 passed in 4.29s                     # trước thay đổi: 85 test (đã +55 ca ticket 09)
$ uv run --extra dev pytest tests/test_vbpl_html_parser.py tests/test_bm25.py tests/test_tokenizer.py \
      tests/test_smoke.py tests/test_vision_extract.py tests/test_legal_address.py -q
170 passed in 3.98s                     # 19 test là của ticket 14 (agent khác, không bị ảnh hưởng)
$ uv run --extra dev ruff check .
All checks passed!
$ git diff --check
(không có lỗi whitespace)
```

**Cổng "cắn" thật** (đã chứng minh đỏ trước khi sửa, xanh sau khi sửa):
- Vô hiệu `_NOISE_LINES` → `pytest -k footer`: **12 failed** (đúng 12 file có footer).
- Đổi hậu tố ID (thêm `X`) → `pytest -k snapshot`: **failed** (digest lệch).

### 1. Footer + nhật ký làm sạch (25 file HTML)

- Không node nào có `text` khớp **nguyên dòng** một trong ba dòng footer: đã assert trên cả 25 file (so `==`, không dùng `in` — xem Deviations (e)).
- Nhật ký: **12 file × 3 dòng = 36 mục**, 13 file còn lại **0 mục**; mỗi mục có `doc_id`, `pattern`, `text`, `block_index`, `position`.
  Ví dụ NĐ 168: `('CƠ SỞ DỮ LIỆU QUỐC GIA VỀ PHÁP LUẬT', 1363, 'end_of_document')`, `('Đơn vị chủ quản:', 1364, …)`, `('Bộ Tư pháp', 1365, …)`.
- Điều khoản thật còn nguyên: NĐ 151 Điều 10 Khoản 2 chứa `xây dựng cơ sở dữ liệu quốc gia`; 12/2025/TT-BCA Điều 12 Khoản 4 nguyên văn (test riêng).
- Test phủ định: ba dòng footer ở **giữa** văn bản → giữ nguyên; một dòng đơn lẻ `Bộ Tư pháp` ở cuối → giữ nguyên.

### 2. Tiêu đề Chương/Mục

- NĐ 168: 4 chương + 8 mục, mỗi node có `title` (`Chương I` → `NHỮNG QUY ĐỊNH CHUNG`; `Chương III` gom 2 dòng thành `THẨM QUYỀN, THỦ TỤC XỬ PHẠT, TRỪ ĐIỂM, PHỤC HỒI ĐIỂM GIẤY PHÉP LÁI XE`; `Mục 1` → `VI PHẠM QUY TẮC GIAO THÔNG ĐƯỜNG BỘ`).
- Cả 25 file: mọi node `chapter`/`section` có `title`, và **không node `preamble` nào đứng ngay sau Chương/Mục** (test parametrize 25 file). Preamble còn lại của NĐ 168 đúng 6 dòng thật: tên văn bản, 3 "Căn cứ …", "Theo đề nghị …", "Chính phủ ban hành …".
- Tiêu đề dán liền vẫn trích được mà `text` nguyên văn (`Chương INHỮNG QUY ĐỊNH CHUNG`, `Mục 1\xa0THẨM QUYỀN XỬ PHẠT`).
- Tổng đối chiếu trước/sau: **147 `title` được thêm**, **140 node `preamble` bị bỏ** (đều là dòng tiêu đề Chương/Mục).

### 3. Đoạn nối + bảng (đoạn nối đã kiểm trên file thật)

| Ca trong ticket | Kết quả đo |
|---|---|
| NĐ 158/2024 Điều 38 Khoản 2, đoạn giữa Điểm b và Điểm c | 2 content → `parent = Điều38.Khoản2.Điểmb`, `address = Điểm b` |
| 41-VBHN Điều 37 Khoản 5 sau `e) … gồm:` | 8 content → `parent = Điều37.Khoản5.Điểme` (không còn content nào trực thuộc Khoản 5) |
| NĐ 94/2026 Điều 19 Khoản 1, đoạn sau Điểm cuối (đoạn trước kết thúc `.`) | 1 content → `parent = Điều19.Khoản1`; đoạn giữa Điểm c và Điểm d → `Điều19.Khoản1.Điểmc` |

Test tổng hợp thêm 3 ca: đoạn giữa hai Điểm; đoạn sau Điểm kết thúc `:`; bảng trong Khoản và bảng trong Điểm.

Bảng: **18 node bảng trên đúng 8 văn bản HTML** (`test_table_count_and_docs_match_measured_html`). **16 bảng đổi `parent`** xuống sâu hơn, 2 bảng giữ nguyên (`336-2025/Điều 28` — lúc đó không có Khoản nào mở; bảng bìa `41-VBHN` — chưa có Điều). Phân bố sau thay đổi: 14/2025 (Khoản 1 ×2, Khoản 2, Điểm a–d), 158 (Điểm b), 17/2026 (Khoản 1 ×3), 38/2024 (Khoản 1, Khoản 2, Điểm a), 36/2024 (Điểm e), 72/2024 (Khoản 3), 336/2025 (Điều 28), 41-VBHN (None). Không còn bảng nào gắn vào Điều khi nó nằm trong Khoản/Điểm.

### 4. Tập ID trước/sau — TRÙNG KHỚP

- Test hồi quy: `test_provision_ids_unchanged_vs_snapshot` so từng file với `tests/fixtures/provision_ids_html.json` (sinh từ code HEAD `3e715d5`): **7.041 ID, 0 file lệch count, 0 file lệch digest**.
- Đối chiếu độc lập ngoài test (script `/tmp/diff_full2.py`, căn chuỗi node trước/sau theo `(kind, id, text)`): **mọi node sau đều khớp một node trước ⇒ không chữ nào bị sửa**; 9.806 → 9.630 node (bỏ 140 preamble + 36 content, **không thêm node nào**); 257 `content` + 16 `table` đổi `parent`, `address` đổi theo (257 + 16 + 1 footnote), 147 `title` thêm.

### 5. Bất biến không mất chữ (25 file HTML)

`test_no_source_block_lost` (parametrize 25 file): mỗi block nguồn ở đúng biên seam (`_legal_body` → `_split_footnotes` → `_cut_signature` → `_walk_blocks`, có `_apply_errata`) hoặc bằng `text` của node chứa nó, hoặc nằm trong `title`, hoặc nằm trong nhật ký; và số block không có node = số mục nhật ký.

## Deviations — mọi điều lệch so với ticket

**(a) Bảng chữ ký cuối văn bản giờ bám Điểm/Khoản cuối** — `36-2024/TT-BGTVT` ("KT. BỘ TRƯỞNG … (Đã ký) Nguyễn Duy Lâm") → `Điều47.Khoản2.Điểme`; `72-2024/TT-BCA` ("BỘ TRƯỞNG (Đã ký) Đại tướng Lương Tam Quang") → `Điều29.Khoản3` (trước là Điều). Đúng luật "sâu nhất đang mở" nhưng chất lượng không tốt hơn: đây là khối chữ ký, không phải quy định. Ticket 05 đã có tiền lệ cắt "Nơi nhận" thành `annex`; tôi **không tự thêm luật mới** (vi phạm danh sách cho phép ADR-0017). Đề nghị ticket sau mở rộng nhánh annex của `_cut_signature` (ví dụ mẫu viết tay "(Đã ký)") — anh quyết.

**(b) `address` của `content`/`table` đổi theo `parent`** (trước luôn là địa chỉ Khoản/Điều chứa nó). Kéo theo **1 footnote của `41-VBHN` đổi `parent`** vì số chỉ nằm trong đoạn đã chuyển xuống Điểm. Đúng nghĩa mới của `parent` trong ADR-0017 nhưng là thay đổi dữ liệu, không chỉ `parent`.

**(c) `content` trích nội dung văn bản bị sửa đổi cũng theo luật sâu nhất** (không tách luật riêng): đoạn trích sau `a) Sửa đổi, bổ sung … như sau:` giờ thuộc **Điểm a** thay vì Khoản (09/2025 Điều 2 Khoản 5, 184/2025, 238/2026, 72/2025, 17/2026 …). Đây là hệ quả của "parent = provision sâu nhất chứa nó"; nếu anh muốn đoạn trích luôn thuộc provision của **chỉ thị** (Khoản/Điểm mở chỉ thị) thì nói, tôi tách nhánh.

**(d) Thêm out-param `owners`** vào `classify_text_blocks`/`parse_vbpl_html` (không có trong ticket) — bắt buộc để không làm lệch footnote; cũng là cổng cho test "không mất chữ".

**(e) Ô #1 đọc theo nghĩa NGUYÊN DÒNG**: `24-2026-TT-BXD` và `72-2025-TT-BXD` có node `annex` thật chứa "Bộ Tư pháp" trong danh sách "Nơi nhận: … - Bộ Tư pháp; …". Ba dòng footer (đúng nguyên dòng) đã biến mất; phần "Bộ Tư pháp" nằm trong danh sách Nơi nhận **là chữ thật, không bỏ**. Nếu cổng hiểu là "không được chứa chuỗi con" thì phải xoá chữ pháp lý — trái ADR-0017, nên tôi giữ và báo ở đây.

**(f) Ô #8 (test hiện có cập nhật cho nghĩa mới của `parent`)**: phần HTML xanh, **không phải weaken test nào**; thực tế không assertion HTML nào phải sửa (các test bảng/trích dẫn/ticket 05 cũ vẫn đúng) — chỉ sửa docstring. Phần PDF chưa kiểm được nên để trống.

**(g) Nhật ký làm sạch chưa phủ nhiễu PDF Công báo** (`_is_noise`: header CÔNG BÁO, khối người ký, số trang) — ngoài phạm vi ticket, đề nghị ticket riêng.

## Việc cần làm trên Arch (để đóng 2 ô còn lại)

1. `uv run --extra dev pytest tests/test_vbpl_pdf_parser.py tests/test_pdf_only_units.py -q` (kỳ vọng xanh; nếu đỏ thì gần như chắc là do luật gom tiêu đề chữ hoa hoặc kỳ vọng `parent` của content).
2. Chạy thêm cổng tập ID + không mất chữ cho nhánh PDF (hiện 2 cổng này mới phủ HTML) — đề nghị làm ở ticket 17 (đơn vị PDF + thống kê 19 đơn vị).
