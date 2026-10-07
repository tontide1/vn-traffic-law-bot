# Báo cáo ticket 17 phần Ubuntu (việc 1 → 2 → 5 → 3 → 4)

Máy: **Ubuntu** — chỉ HTML + `pdftotext`/`pdfinfo` vài trang, không parse PDF nặng, không
embedding. **Không commit, không `git add -A`, không push.**
File đã sửa: `docs/corpus/units.toml`, `corpus/registry.py`, `corpus/document_meta.py`,
`corpus/vbpl_pdf_parser.py`, `corpus/seam_gate.py` (mới), `tests/test_registry.py`,
`tests/test_corpus_build.py`, `tests/test_seam_gate.py` (mới), `## Comments` ticket 17.
Không đụng file của opencode (`common_names.py`, `legal_address.py`, `cross_references.py`,
`amendments.py`, `build.py`) và không sửa `chunk_index.py` (omp đang review).

**Nguyên tắc đã giữ:** mọi thay đổi ở nhánh PDF chỉ kiểm bằng fixture nhỏ / `pdftotext` vài
trang, **không** coi là "đã hồi quy" nhánh PDF; 26 test PDF hiện có **chưa chạy**. Danh sách
test phải chạy trên Arch đã ghi vào `## Comments` ticket 17 (6 mục) để anh chép vào HANDOFF.

## Việc 1 — Registry 13 văn bản PDF

Đã khai trong `units.toml`: 12 văn bản trong danh sách + `218/2026/NĐ-CP` (cũng có file
nguồn; em thêm vì nó là thành phần của VBHN 58 và giúp việc 2 phủ ngày) — mỗi hàng có
`source`/`sources` + `parser = "vbpl_pdf"` + `loaded = false`. Vì `loaded` trước đây là
**suy diễn** từ `source`+`parser`, em đổi `registry.Document.loaded` thành **cờ khai tường
minh** (không khai thì vẫn suy diễn như cũ cho nhóm HTML) — nhờ vậy `documents.jsonl` không
gọi parse PDF khi dựng artifact. PDF nhiều part dùng `sources` theo thứ tự (58/VBHN p1+p2;
51/2024 p1..p4) và `doc_id` từng part sẽ thêm `#pN` khi parse (manifest lưu ý 10); 27/29-VBHN
giữ bản Công báo (`.signed.pdf` cùng nội dung, đã ghi trong `status_note`). **Không tự bịa số
hiệu/ngày**: tên file + số trang lấy từ `manifest.md`, nhãn/số hiệu giữ nguyên như trước.

Kiểm bằng: `test_pdf_documents_declare_sources_and_stay_unloaded` (parser/loaded/file tồn tại/
cùng thư mục nguồn + `status_note` nhắc ticket 17), `test_pdf_sources_are_named_in_manifest`.

## Việc 2 — Ngày ban hành/hiệu lực cho 25 hàng `loaded = false`

`document_meta.py` thêm bản dùng trên **text** (`issued_date_in_text`,
`effective_candidates_in_text`, `effective_date_in_text`) và `issued_date` cũ gọi lại bản
text; cửa sổ đọc là **trang đầu**: `pdftotext -f 1 -l 1 -layout` (việc nhẹ). Đã **đổi cách
ghép dòng** cho bản text: chuẩn hoá cả text về một dòng (câu "có hiệu lực … ngày 01 tháng
01 năm 2025" hay bị ngắt dòng trong text layer) — nhờ đó 5 VBHN lấy được ngày hiệu lực của
văn bản gốc.

| Kết quả | Văn bản |
|---|---|
| `issued` trích được từ trang 1 | 65/2026/VBHN-BXD (2026-08-27), 74/2026 (2026-09-15), 51/2024 (2024-11-15), 62/2026 (2026-05-18), 47/2024 (2024-11-15), 71/2025 (2025-12-31), 218/2026 (2026-06-19) |
| `effective` (= ngày hiệu lực **văn bản gốc** cho VBHN) | 49/VBHN-VPQH (2025-01-01), 55/VBHN-VPQH (2025-01-01), 65/2026 (2025-01-01), 74/2026 (2025-01-01), 51/2024 (2025-01-01) |
| Để trống + lý do trong `status_note` | 49, 55, 58, 27, 29, 36-BYT (thiếu cả hai: ngày ký ở ảnh trang ký / trang 1 là bìa Công báo / Điều hiệu lực ở trang sau); 62/2026, 47/2024, 71/2025, 218 (chỉ thiếu `effective`) |

Điểm cần anh biết: với **29/VBHN-BXD** trang 1 chỉ nhắc 72/2025 (31/12/2025) và 24/2026
(01/06/2026) — giá trị suy ra sẽ **sai** (không phải ngày hiệu lực của văn bản gốc
36/2024/TT-BGTVT), nên em **để trống** và ghi lý do thay vì ghi một con số sai. 12 hàng
không có file nguồn (14/18/19-VBHN-BCA, 35/36-QH15, 118/2025, 160/2024, 100/2019, 82/2024,
165/2024, 243/2025, 241/2026) để trống cả hai ngày + lý do.

Kiểm bằng: `test_pdf_dates_come_from_the_document_page_one` (11 tham số; so lại với chính
trang 1 hoặc phải nằm trong danh sách ngoại lệ có lý do),
`test_pdf_dates_do_not_contradict_candidates_md` (đối chiếu cột "Ban hành / hiệu lực" của
`candidates.md` cho 51/2024, 36-BYT, 62/2026, 47/2024, 71/2025),
`test_unloaded_documents_have_no_dates_without_extraction`.

## Việc 5 — Cổng "không mất chữ" cho phần cắt trước seam

Module mới `corpus/seam_gate.py` (hàm thuần, kiểm được trên Ubuntu):

- `html_tail_cut_violations(full_blocks, kept_blocks)`: phần `_cut_signature` bỏ phải là
  **đuôi liền mạch** của luồng block và **không** chứa dòng mở đầu provision
  (Điều/Khoản/Điểm/Chương/Mục/"1. "/"a) ") — cắt lố vào thân là lỗi;
- `pdf_page_violations(pages_with_text, logged_pages, errata_pages)`: "trang đọc được =
  trang có chữ + nhật ký/errata" (manifest lưu ý 10), kèm cảnh báo **errata thừa** khi text
  layer vẫn tốt và errata ngoài phạm vi trang.

Kiểm bằng `tests/test_seam_gate.py` — **32 test**: (a) cổng thật trên **cả 25 file HTML**
(`test_html_signature_cut_is_a_clean_tail`, tham số hoá), (b) test "cổng phải cắn" khi cắt
lố, (c) đếm lại số file thật sự bị cắt (≥10) để không bỏ sót, (d) fixture cho nhánh PDF
(trang thiếu nhật ký/errata, errata thừa, errata ngoài phạm vi), (e) **phép đọc thật**
`pdfinfo` + `pdftotext` **từng trang** cho 2 PDF nhỏ (74/2026 9 trang, 36-BYT 14 trang) rồi
đối chiếu `_PAGE_ERRATA` → 0 vi phạm (không trang nào vừa không có chữ vừa không có errata).

## Việc 3 — Nhật ký nhiễu PDF (ADR-0017)

Tách `_noise_pattern(page_no, height, y0, y1, text)` khỏi `_is_noise` (cùng luật, chỉ khác
là trả **tên mẫu**): `pdf:so-trang`, `pdf:tieu-de-trang`, `pdf:header-cong-bao`,
`pdf:nguoi-ky-cong-bao`. Trong `parse_vbhn_pdf`, mỗi dòng bị bỏ ghi một mục nhật ký
`{doc_id, pattern, text, block_index: None, position: "page N margin|body", action: "drop"}`
vào `log` sẵn có (chính `log` mà `classify_text_blocks` dùng, nên chảy vào
`cleaning_log.jsonl`); trang bị thay bằng `_PAGE_ERRATA` ghi `action="errata"`. Không dùng
regex quét chữ phẳng: luật vẫn là vị trí (mép trang) + mẫu nguyên dòng.

Kiểm bằng: `test_pdf_noise_pattern_names_the_rule` (tổng hợp: dòng luật ở mép **không** bị
coi là nhiễu, số trang ở mép thì có, tiêu đề trang chỉ bị bỏ khi ở mép và trang > 1).
**Chưa kiểm trên PDF thật** — nằm trong danh sách Arch (mục 3).

## Việc 4 — Audit tiêu đề Chương/Mục nhánh PDF

Luật gom tiêu đề là **dùng chung** (`provision_parser._title_of_chapter`), nên việc A (số
Chương dán liền giải theo dãy liên tục + tiền tố La Mã hợp lệ) và luật ticket 09 (dòng chỉ
gồm số/ký hiệu không thành tiêu đề vì `"123".isupper()` là False) đã áp cho cả nhánh PDF.
Thêm test tổng hợp `test_chapter_title_rule_rejects_number_and_symbol_lines`:
`Chương IINHỮNG QUY ĐỊNH CHUNG` → `Chương II` + tiêu đề `NHỮNG QUY ĐỊNH CHUNG`, còn `123`
và `---` **không** lọt vào tiêu đề. Audit trên PDF thật (mọi `title` phải là tiêu đề thật,
không phải số trang/ký hiệu) vẫn chờ Arch (mục 4).

## Chỗ dừng lại / cần anh quyết

1. **12 văn bản PDF vẫn `loaded = false`** — đúng yêu cầu; chỉ bật sau khi Arch parse được
   và kiểm ID/không mất chữ (mục 5 của danh sách test).
2. **Không dựng lại `docs/corpus/artifacts/`** trong lượt này: em đã thử dựng và thấy nó đổi
   **mọi** dòng `provisions.jsonl` vì `build.py` đang được opencode tích hợp ticket 16 (thêm
   trường trạng thái) + mã Bản corpus mới, không phải do thay đổi của em → em **khôi phục
   artifact về đúng HEAD** (bằng `git show HEAD:… > …`, không dùng checkout) và để anh dựng
   lại sau khi ticket 16 xong. Hệ quả: `documents.jsonl` hiện chưa có `source` của nhóm PDF
   (chỉ là dữ liệu, không test nào phụ thuộc bản đã commit).
3. **`218/2026/NĐ-CP` được khai thêm** ngoài 12 văn bản trong danh sách (nó là thành phần
   của VBHN 58, có file nguồn, giúp việc 2 phủ ngày) — nếu anh không muốn thì bỏ một khối
   trong `units.toml`.
4. **29/VBHN-BXD để trống `effective`** dù suy ra được một giá trị: giá trị đó là ngày hiệu
   lực của 72/2025/24/2026 chứ không phải của văn bản gốc — em chọn trống + lý do.
5. Vùng opencode: `tests/test_cross_references.py::test_lead_in_scope_resolves_to_named_doc`
   đang đỏ và `tests/test_amendments.py` có dòng trống cuối file làm `git diff --check` báo
   — không phải file của em, em không đụng.

## Trạng thái bàn giao (chuyển sang máy Arch)

**Trong working tree, CHƯA commit** (anh commit giúp, đường dẫn tường minh):

| File | Nội dung |
|---|---|
| `docs/corpus/units.toml` | 13 khối PDF dựng lại: `source`/`sources`, `parser = "vbpl_pdf"`, `loaded = false`, `issued`/`effective` trích từ trang 1, `status_note` có lý do cho chỗ để trống |
| `src/.../corpus/registry.py` | `Document.loaded` thành **cờ khai tường minh** + trường `sources` |
| `src/.../corpus/document_meta.py` | Bản dùng trên **text**: `issued_date_in_text`, `effective_candidates_in_text`, `effective_date_in_text` (chuẩn hoá dòng để câu hiệu lực bị ngắt dòng vẫn khớp) |
| `src/.../corpus/vbpl_pdf_parser.py` | `_noise_pattern` + ghi nhật ký nhiễu/errata vào `log` (ADR-0017) |
| `src/.../corpus/seam_gate.py` (mới) | Cổng cho phần cắt trước seam (HTML + PDF) |
| `tests/test_registry.py`, `test_corpus_build.py`, `test_seam_gate.py` (mới) | 110 + 18 + 32 test |
| `.scratch/p1-corpus/issues/17-pdf-units-and-full-stats.md` | Comments: việc đã làm + **danh sách 6 mục test phải chạy trên Arch** |

**Việc Arch làm tiếp, theo thứ tự** (chi tiết ở `## Comments` ticket 17):

1. `pytest tests/test_vbpl_pdf_parser.py tests/test_pdf_only_units.py -q` — 26 test PDF, **chưa
   chạy lần nào** trên bản này.
2. `pytest tests/test_seam_gate.py -q` — cổng seam cho PDF thật (phần HTML đã xanh trên Ubuntu).
3. Kiểm nhật ký nhiễu PDF trên vài trang thật; xác nhận không dòng luật nào bị ghi là nhiễu.
4. Audit tiêu đề Chương/Mục trên 12 đơn vị PDF.
5. Bật `loaded = true` cho 12 văn bản PDF → dựng lại `docs/corpus/artifacts/` đủ 19 đơn vị →
   chạy `tests/test_registry.py tests/test_corpus_build.py tests/test_chunk_invariants.py tests/test_chunk_index.py`.
6. Kiểm `doc_id` part: `58/VBHN-BXD@2026-07-02#p1..#p2`, `51/2024/TT-BGTVT#p1..#p4`.

**Hai điều cần biết trước khi commit:** (a) `docs/corpus/artifacts/` **đã được khôi phục về
đúng HEAD** — em không dựng lại vì bản dựng hiện tại (với `build.py` đang tích hợp ticket 16)
đổi mọi dòng `provisions.jsonl`; sau khi ticket 16 xong thì dựng lại và `documents.jsonl` sẽ
có thêm `source` của nhóm PDF. (b) `218/2026/NĐ-CP` được khai thêm ngoài 12 văn bản (thành
phần VBHN 58, có file nguồn) — bỏ một khối trong `units.toml` nếu anh không muốn.

## Validation (đo cuối, sau khi vùng opencode ngừng sửa)

```
$ uv run --extra dev pytest tests/ -q --ignore=tests/test_pdf_only_units.py --ignore=tests/test_vbpl_pdf_parser.py
474 passed in 64.68s
$ uv run --extra dev pytest tests/test_registry.py tests/test_corpus_build.py tests/test_seam_gate.py tests/test_vbpl_html_parser.py -q
332 passed
$ uv run --extra dev ruff check .
All checks passed!
$ uv run --extra dev pytest tests/test_pdf_only_units.py tests/test_vbpl_pdf_parser.py --collect-only -q
26 tests collected      # CHƯA CHẠY — chờ Arch
$ uv run python -m traffic_law_chatbot.corpus.build   # smoke test trong thư mục tạm
8.632 provision, 50 văn bản, 53 quan hệ
```

Lưu ý trung thực: trong lúc opencode đang sửa `amendments.py`/`build.py`/`cross_references.py`,
có lúc `tests/test_chunk_index.py` và `tests/test_cross_references.py` đỏ (33–37 test) rồi tự
xanh lại khi họ dừng sửa; con số 474 ở trên là đo sau cùng. `git diff --check` chỉ còn báo
`tests/test_amendments.py` (dòng trống cuối file, file của opencode) — không phải file của em.
