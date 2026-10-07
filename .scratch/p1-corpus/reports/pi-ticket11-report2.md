# Báo cáo ticket 11 — vòng 2 (hai bản sửa theo review)

Base `4788ac0` (HEAD đổi giữa chừng do opencode commit). **Không commit, không `git add`, không push.**
Chi tiết ghi thêm ở `## Comments` ticket 11 (mục "Vòng 2") và `## Comments` ticket 17 (mục "Nhận từ ticket 11").

## SỬA 1 — phạm vi của `targets_in_corpus`

Mốc lọc cũ là "mọi văn bản đã nạp", nên 13/2025 giữ cả Điều 12 (sửa 79/2024/TT-BCA) — trái
ADR-0002 vì 79/2024 **chỉ lưu** (`index=false`) và nội dung của nó đã nằm trong
41/VBHN-BCA được index (đơn vị 15), còn 13/2025 thuộc đơn vị 13/16/17. Mốc mới:
`build.article_scope_numbers(document)` = số hiệu của những văn bản thuộc **chính các đơn
vị của văn bản sửa đổi** (kể cả thành phần mà VBHN của đơn vị đó hợp nhất), khớp số hiệu
đầy đủ.

| Văn bản | Vòng 1 | Vòng 2 (hiện hành) | Lý do |
|---|---|---|---|
| 184/2025/NĐ-CP | 1/28 · Điều 27 | **1/28** · Điều 27 | không đổi — đơn vị 3 chỉ có 151/2024, 184/2025, 236/2026 |
| 13/2025/TT-BCA | 4/14 · 6, 10, 11, **12** | **3/14** · Điều 6 (65/2024), 10 (72/2024), 11 (73/2024) | Điều 12 sửa 79/2024 (đơn vị 15) bị bỏ; node 77/232 → **53/232** |
| 37/2026/TT-BCA | 2/8 · Điều 1, 2 | **2/8** · Điều 1, 2 | không đổi — 37/2026 thuộc đơn vị 15 nên 79/2024 nằm trong phạm vi của nó |
| 24/2026/TT-BXD | 2/26 · Điều 8, 9 | **2/26** · Điều 8, 9 | không đổi — luật `chapters = ["III"]` |

Số liệu artifact trước → sau: provision **8.656 → 8.632**, `index = true` **5.037 → 5.013**,
ID **6.643 → 6.631** (0 trùng), nhật ký **1.013 → 1.037** dòng = 36 `drop` + 3 `annex` +
**974 → 998** `filter` (13/2025: 155 → 179 dòng). Hai lần dựng liên tiếp byte-identical
(5 file artifact + 25 markdown), `sha256sum -c` khớp cả 5 file. Mã Bản corpus hiện hành
`2026-10-07@4788ac081b25`.

Test: `test_filter_scope_is_the_documents_own_units` (mới: phạm vi của 13/2025 có
65/2024, 72/2024, 73/2024 và **không** có 79/2024; 79/2024 vẫn `index = false`; phạm vi
của 37/2026 có 79/2024) và `test_article_filter_keeps_only_the_articles_for_the_corpus`
cập nhật danh sách Điều kỳ vọng. `manifest.md` ghi rõ quy tắc phạm vi + thêm câu: bộ lọc
bỏ luôn **điều khoản thi hành/chuyển tiếp** của văn bản có bộ lọc (184/2025 Điều 28,
37/2026 Chương IV, 24/2026 Điều 24–26) vì ngày ban hành và ngày hiệu lực đã ở metadata.

## SỬA 2 — errata `41/VBHN-BCA` Điều 31 (1 ca, không đổi luật nhận dạng)

HTML do LibreOffice chuyển viết `"1.Các trường hợp đóng lại số máy, số khung để đăng ký
xe"` (thiếu dấu cách) nên Khoản 1 không được nhận ra và các Điểm bị gắn nhầm vào Điều 31.
**Đối chiếu nguồn**: `79-2024-TT-BCA.vbpl.html` — văn bản gốc mà VBHN hợp nhất, đã nạp
trong corpus — viết đúng `"1. Các trường hợp đóng lại số máy, số khung để đăng ký xe"` với
ID `79/2024/TT-BCA:Điều31.Khoản1` (đọc trực tiếp trong test, không chép tay). Cơ chế
`_ERRATA_SUBSTR` trong `provision_parser` (thay chuỗi con; chỉ **thêm một dấu cách**,
không đổi chữ luật), file HTML giữ nguyên; ghi ở `docs/corpus/manifest.md` **lưu ý 14**.

ID thay đổi — **đúng một văn bản** (41/VBHN-BCA), 24 văn bản còn lại không đổi:

| ID | Trước | Sau | Vì sao |
|---|---|---|---|
| `41/VBHN-BCA@2025-09-11:Điều31.Khoản1` | không có | **+1 (thêm)** | số khoản "1." được nhận ra sau errata |
| `…:Điều31.Khoản1.Điểm{a,b,c,d,đ}` | `…:Điều31.Điểm{a,b,c,d,đ}` | **+5 (thêm)** | Điểm chuyển về đúng Khoản 1 (chạy thật có **5** Điểm: a, b, c, d, **đ** — anh ghi "a–d" trong task, em giữ đủ cả 5 để không mất Điểm đ) |
| `…:Điều31.Điểm{a,b,c,d,đ}` | có | **−5 (bớt)** | Điểm không còn gắn thẳng vào Điều |

Fixture `tests/fixtures/provision_ids_html.json` **chỉ đổi một dòng** (đúng hàng
`41-VBHN-BCA.bocongan.html`): `count` 400 → **401**, `ids_sha256`
`d8e522bf3ee08a3961fd7fadd784bd3fae66a9245d77b8c6e074eb3e7b36ba7f` →
`54d60375eabcb50a9eafab4f159667d67d179f1d4bbbc2431ec9d0a7f5eb609f`; `git diff --stat`
của fixture = **2 insertions(+), 2 deletions(-)** (24 dòng kia giữ nguyên từng byte).

Test hồi quy `test_41_dieu31_missing_space_errata_restores_khoan1` (thêm 23 dòng vào
`tests/test_vbpl_html_parser.py`, **không sửa test cũ**) so trực tiếp text + ID + `parent`
với 79/2024 và khẳng định không còn ID nào dạng `…:Điều31.Điểm*`.

## Lệnh đã chạy + kết quả thật

```
$ uv run python -m traffic_law_chatbot.corpus.build      # chạy 2 lần
2026-10-07@4788ac081b25: 8632 provision, 50 văn bản, 53 quan hệ, 1037 dòng nhật ký
$ sha256sum -c /tmp/r2.sha
cleaning_log.jsonl: OK · documents.jsonl: OK · provisions.jsonl: OK · relations.jsonl: OK · sources.sha256: OK
$ uv run --extra dev pytest tests/ -q --ignore=tests/test_pdf_only_units.py --ignore=tests/test_vbpl_pdf_parser.py --ignore=tests/test_amendments.py
310 passed in 41.02s
$ uv run --extra dev pytest tests/test_vbpl_html_parser.py tests/test_registry.py tests/test_corpus_build.py tests/test_chunker.py tests/test_chunk_invariants.py tests/test_chunk_search.py -q
270 passed in 44.19s        # riêng tests/test_vbpl_html_parser.py: 143 passed
$ uv run --extra dev ruff check .
All checks passed!
$ git diff --check
(sạch)
$ uv run --extra dev pytest tests/test_pdf_only_units.py tests/test_vbpl_pdf_parser.py --collect-only -q
26 tests collected           # chưa chạy — chờ Arch
```

Cổng liên quan (nằm trong 270 passed trên): `test_provision_ids_unchanged_vs_snapshot`
(25 file; 24 file khớp digest cũ, riêng 41/VBHN khớp digest/`count` mới),
`test_no_source_block_lost` (25 file, block nguồn `"1.Các trường hợp…"` khớp node **sau**
errata vì cổng áp cùng `_apply_errata`), `test_no_source_block_lost_across_every_document`
(mức corpus, cả 25 văn bản), `test_filter_scope_is_the_documents_own_units`,
`test_filtered_nodes_are_logged_one_to_one`, `test_two_corpus_builds_are_byte_identical`.

## Ghi chú / bất thường

1. **`tests/test_amendments.py` (vùng opencode, ticket 16) đang đỏ 25 test** —
   `TypeError: _extract_title_only() takes 9 positional arguments but 10 were given`
   tại `src/.../corpus/amendments.py:209`, tức file của họ đang sửa dở (mtime
   `amendments.py` 15:26 > `tests/test_amendments.py` 15:23 > `build.py` 15:17). Em
   **không sửa** và **không** đọc/đụng vào hai file đó; đã loại `test_amendments.py`
   khỏi con số 310 passed ở trên và chạy riêng vùng của mình (270 passed). Anh xác nhận
   với wA:p3 nếu con số này khác lúc họ chốt.
2. `--collect-only` 26 test PDF: chưa chạy (Ubuntu) — **chưa nghiệm thu nhánh PDF**.
3. Artifact đã dựng lại sau cả hai sửa; mã Bản corpus `2026-10-07@4788ac081b25` (HEAD
   hiện tại, không phải commit chứa artifact — theo anh đã duyệt).
4. Đã append mục "Nhận từ ticket 11 (vòng 2)" vào `## Comments` của ticket 17 (25 hàng
   `loaded=false`: điền `issued`/`effective` bằng `document_meta.py` từ chính văn bản,
   VBHN dùng `consolidated=True`, tiêu đề hỏng thì lấy của bản gốc kèm ngoại lệ có lý do,
   cờ `index` đã chốt 12/13) — theo đúng yêu cầu "ghi rõ vào ticket 17 phần Comments".
5. Các mục đã chốt ở vòng 1 **không làm lại**: thư mục `docs/corpus/artifacts/` +
   `/artifacts/` trong `.gitignore`; mã Bản corpus trỏ commit trước; 37/2026 áp bộ lọc;
   bỏ điều khoản hiệu lực/chuyển tiếp; 25 hàng `loaded=false` chờ ticket 17; title
   41/VBHN lấy từ 79/2024; khối chữ ký annex (236/2026, 336/2025, 72/2024) và
   `94/2026 → repeal` chờ ticket 17; hai dòng MEMORY.md anh tự thêm (em không sửa).
