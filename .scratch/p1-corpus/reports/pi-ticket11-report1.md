# Báo cáo ticket 11 — Registry đầy đủ và corpus cho 16 văn bản HTML

Máy: **Ubuntu** (chỉ parse HTML + hash file nguồn; không PDF, không embedding, không tải tokenizer).
Repo `/home/intern-pttai4/coding/traffic-law-chatbot`, base `ac485ba`. **Không commit, không `git add`, không push** — diff để anh review.
Chi tiết đầy đủ (bằng chứng, bất thường khi đọc markdown, câu hỏi) nằm ở `## Comments` của `.scratch/p1-corpus/issues/11-registry-and-html-corpus.md`; báo cáo này tóm tắt + số liệu.

## Changes

| File | Nội dung |
|---|---|
| `docs/corpus/units.toml` (viết lại, version 2) | 50 văn bản (25 đã nạp: 16 `index=true` + 9 `index=false`; 25 chưa nạp `loaded=false`), 19 đơn vị id `1`..`19`, 53 quan hệ cấp văn bản. `status` máy đọc được + `status_note`; `type` (`luat/nghi-dinh/thong-tu/vbhn`); `filter` theo Điều |
| `src/.../corpus/document_meta.py` (mới) | Trích tiêu đề thật, ngày ban hành ("Hà Nội, ngày…"), ngày hiệu lực (VBHN lấy của văn bản gốc), số Chương chịu dòng dán liền tiêu đề |
| `src/.../corpus/filters.py` (mới) | Bộ lọc theo cấu trúc: `chapters`, `targets_in_corpus` (khớp **số hiệu đầy đủ**); node bỏ theo cây **và theo vị trí Chương**; mọi node bỏ có dòng nhật ký `action="filter"` |
| `src/.../corpus/registry.py` | Thêm `number/type/title/issued/effective/status_note/filter/units`, `Relation`, `load_documents()/load_relations()`; giữ API cũ (`load_registry`, `Document.kind`, `load_registry_cached`) nên test vùng ticket 16 vẫn xanh |
| `src/.../corpus/build.py` | `build_corpus()` → 5 artifact commit; `provisions.jsonl` thêm `title` + cờ `index`; log thêm `title`/`address`; markdown xem (footnote ghi rõ `chú thích → …`) |
| `.gitignore` | `artifacts/` → `/artifacts/`: mẫu cũ **chặn luôn** `docs/corpus/artifacts/` (đúng bài học `.gitignore` trong MEMORY) |
| `docs/corpus/manifest.md` | Mục "Bộ lọc theo Điều và corpus dựng được (ticket 11)": số Điều giữ/tổng của 4 văn bản + số liệu artifact |
| `docs/corpus/artifacts/*` (mới, ~7 MB) | `documents.jsonl` (50), `provisions.jsonl` (8.656), `relations.jsonl` (53), `cleaning_log.jsonl` (1.013), `sources.sha256` (65 file) |
| `tests/test_registry.py` (93 test), `tests/test_corpus_build.py` (17 test) | Đối chiếu registry với `candidates.md` + file nguồn + chính văn bản; cổng corpus |
| `.scratch/p1-corpus/issues/11-…md` | Tick 10/10 ô + `## Comments` |

Không đụng file của opencode: `legal_address.py`, `tests/test_legal_address.py`, `amendments.py`, `tests/test_amendments.py`, ticket 16 (test vùng họ xanh trong 325).

## Assumptions / Blockers

- **Hồi quy PDF chưa chạy — chờ Arch** (`tests/test_vbpl_pdf_parser.py`, `tests/test_pdf_only_units.py`): chỉ `--collect-only` 26 test, không lỗi import. Nhóm 12 văn bản/PDF của ticket 17 đang là `loaded=false` (metadata sẵn để ticket 17 điền `source`/`parser`/ngày).
- **Mã Bản corpus trong artifact = commit trước khi commit ticket này** (`2026-10-07@91366248e592`). Muốn mã trỏ đúng commit chứa artifact thì dựng lại sau khi commit (một lệnh; ADR-0009 chỉ yêu cầu mã có trong artifact).
- **Ba chỗ tự khai để anh khỏi phát hiện sau**:
  1. Phép "văn bản `index=true` phải nằm ở hàng ✅" của `candidates.md` **đã nới** thành "không bị đánh ❌" cho từng văn bản, vì các văn bản +P (105/2026, 62/2026, 74/2026, 24/2026) được anh xác minh qua footnote hoặc qua ô VBHN chứ không có hàng ✅ riêng. **Cấp đơn vị vẫn bắt buộc có ✅** (không nới).
  2. 25 hàng `loaded=false` trong `documents.jsonl` có `issued/effective = null` → checkbox 5 ("có ngày ban hành, ngày hiệu lực") **chỉ đúng trọn cho 25 văn bản đã nạp**. Điền ngay từ `candidates.md`/`manifest.md` (dữ liệu anh đã tra) hay đợi ticket 17 nạp PDF rồi đối chiếu nguồn? — cần anh quyết.
  3. Các `doc_id` VBHN (`41/VBHN-BCA@2025-09-11`, `55/VBHN-VPQH@2026-03-23`, …) xuất hiện trong test là **ghim chủ đích để bắt drift định dạng id** (bài học `49/VBHN-VPQH@2026-03`), nguồn duy nhất vẫn là `units.toml`; không hard-code trong code sản phẩm.
- **Hai dòng đề xuất `MEMORY.md`** (không tự sửa file): (a) mẫu `.gitignore` không có `/` đầu khớp mọi cấp — `artifacts/` đã chặn `docs/corpus/artifacts/`; trước khi chốt thư mục artifact phải `git check-ignore -v`; (b) metadata trích được từ văn bản (tiêu đề, ngày ban hành/hiệu lực) thì test đối chiếu lại 25/25, chỗ không trích được ghi ngoại lệ có lý do (41/VBHN: "T HÔNG TƯ", "b iển") chứ không nới phép so.

## Validation

```
$ uv run python -m traffic_law_chatbot.corpus.build        # 1,5 s cho 25 văn bản + hash 146 MB nguồn
2026-10-07@91366248e592: 8656 provision, 50 văn bản, 53 quan hệ, 1013 dòng nhật ký
$ uv run --extra dev pytest tests/ -q --ignore=tests/test_pdf_only_units.py --ignore=tests/test_vbpl_pdf_parser.py
325 passed in 42.37s          # 110 test mới/đổi của ticket 11 (registry 93, build 17)
$ uv run --extra dev ruff check .
All checks passed!
$ uv run --extra dev pytest tests/test_pdf_only_units.py tests/test_vbpl_pdf_parser.py --collect-only -q
26 tests collected in 0.12s   # chưa chạy — chờ Arch
$ sha256sum -c docs/corpus/artifacts/sources.sha256 | grep -c OK
65
$ git diff --check
(sạch)
```

**Trạng thái từng ô của ticket 11 — 10/10 đã tick:**

| # | Tiêu chí | Bằng chứng |
|---|---|---|
| 1 | `status` máy đọc được + ghi chú riêng | `test_status_is_machine_readable_with_note` (enum 4 giá trị; `status_note` bắt buộc khi ≠ `in-force`; 168 nêu 238/2026 sửa, 336/2025 chỉ bãi bỏ một phần 100/2019 gián tiếp qua Điều 52; **không** còn câu "Hết hiệu lực một phần") |
| 2 | Registry đủ 16 văn bản HTML + văn bản chỉ lưu; test đối chiếu ✅ và file nguồn | `test_registry_declares_every_html_source_once` (25 file HTML khai đúng một lần, `sorted(declared) == on_disk`), `test_indexed_units_have_verified_documents_in_candidates`, `test_loaded_documents_appear_in_candidates` |
| 3 | Bộ lọc theo Điều + số Điều giữ lại vào manifest | `test_article_filter_keeps_only_the_articles_for_the_corpus` (184 → 1/28 Điều 27; 13/2025 → 4/14 Điều 6,10,11,12; 37/2026 → 2/8 Điều 1,2; 24/2026 → 2/26 Điều 8,9) + `manifest.md` mục mới |
| 4 | Đơn vị 13/16/17 từ văn bản gốc + 13/2025; `documents.jsonl` ghi rõ không có VBHN-BCA | `test_units_thirteen_sixteen_seventeen_use_constituent_documents`, `test_documents_artifact_has_required_fields_and_vbhn_notes` (`part_of=14/18/19-VBHN-BCA@2025-04-26`, `part_of_loaded=false`, `status_note` "không lấy được file VBHN") |
| 5 | `documents.jsonl` đủ trường | `test_documents_artifact_has_required_fields_and_vbhn_notes` (xem điểm 2 ở mục Assumptions về 25 hàng `loaded=false`) |
| 6 | `provisions.jsonl` 0 ID trùng + mã Bản corpus + cờ kế thừa | `test_provision_ids_are_unique_across_the_corpus` (6.643 ID, 0 trùng; 2 ngoại lệ `#2` của 09/2025 có mặt), `test_every_row_carries_corpus_code_and_document_index_flag` |
| 7 | Hai lần dựng byte-identical; manifest khớp nguồn | `test_two_corpus_builds_are_byte_identical` (5 file + 25 markdown), `test_sources_manifest_matches_every_source_file` (65/65, `sha256sum -c` OK) |
| 8 | Nhật ký theo văn bản được commit + không mất chữ trên 16 văn bản | `test_filtered_nodes_are_logged_one_to_one` (974 dòng `filter`, 1:1 với node bị bỏ, text **và** tiêu đề Chương/Mục), `test_no_source_block_lost_across_every_document` (**25 văn bản**, dùng lại logic block-accounting của cổng ticket 09) |
| 9 | Markdown sinh cho 16 văn bản + agent đọc mẫu | `test_markdown_views_written_for_every_loaded_document` (25 bản, 16 bản index) + 6 bất thường ghi ở `## Comments` (tóm tắt bên dưới) |
| 10 | Nhẹ trên Ubuntu, pytest xanh, ruff sạch | 1,5 s dựng cả corpus; 325 passed; ruff `All checks passed` |

**Số liệu 16 văn bản index=true** (provision = số hàng `provisions.jsonl`; Điều = số Điều **giữ lại** sau lọc):

| Văn bản | Đơn vị | Điều | Provision |
|---|---|---|---|
| 151/2024/NĐ-CP | 3 | 39 | 382 |
| 184/2025/NĐ-CP (lọc) | 3 | 1 | 30 |
| 236/2026/NĐ-CP | 3 | 19 | 397 |
| 94/2026/NĐ-CP | 5 | 43 | 376 |
| 168/2024/NĐ-CP | 7 | 55 | 1.340 |
| 238/2026/NĐ-CP | 7 | 21 | 208 |
| 336/2025/NĐ-CP | 8 | 28 | 467 |
| 12/2025/TT-BCA | 11 | 39 | 464 |
| 41/VBHN-BCA@2025-09-11 | 15 | 40 | 495 |
| 37/2026/TT-BCA (lọc) | 15 | 2 | 16 |
| 105/2026/TT-BCA | 13 | 7 | 63 |
| 65/2024/TT-BCA | 13 | 11 | 97 |
| 13/2025/TT-BCA (lọc) | 13, 16, 17 | 4 | 77 |
| 72/2024/TT-BCA | 17 | 29 | 298 |
| 73/2024/TT-BCA | 16 | 33 | 307 |
| 24/2026/TT-BXD (lọc) | 18, 19 | 2 | 20 |

9 văn bản `index=false` (chỉ lưu, vẫn parse): 158/2024 (1.014), 72/2025 (685), 79/2024 (470), 36/2024/TT-BGTVT (467), 09/2025 (385), 14/2025 (376), 17/2026 (110), 38/2024 (78), 51/2025 (34). Tổng 5.037 provision thuộc văn bản `index=true`.

**Bất thường khi đọc markdown** (chi tiết ở `## Comments`):
1. Khối "Nơi nhận"/chữ ký còn ở dạng `annex` (không index) ở **236/2026** (giữa văn bản, trước Phụ lục I), **336/2025** ("(đã ký) Trần Hồng Hà"), **72/2024** ("BỘ TRƯỞNG (Đã ký) …") — luật ticket 09 chỉ bắt khối ký **dạng bảng ở block cuối**; đề xuất mở rộng ở ticket 05/17.
2. **41/VBHN-BCA Điều 31**: nguồn viết "1.Các trường hợp…" (thiếu dấu cách) → không nhận ra Khoản 1, các Điểm a–d gắn vào Điều 31; đo toàn corpus **chỉ 1 ca** (hệ quả cho phân giải "khoản 1 Điều 31" — ticket 15).
3. **24/2026**: 60 node `annex` (Phụ lục I–III, `parent=None`) lọt qua bộ lọc Chương ban đầu → đã sửa luật lọc theo **vị trí Chương** (còn 20/237 node).
4. Không còn footer vbpl trong cả 16 văn bản; cảnh báo "Bộ Tư pháp" là dương tính giả ("Cục Kiểm soát TTHC (Bộ Tư pháp)" trong Nơi nhận hợp lệ).
5. Bản xem ghi rõ `chú thích → <địa chỉ>` cho 28 footnote của 41/VBHN.

## Deviations — lệch so với ticket / câu hỏi cần anh quyết

1. **Đường dẫn commit**: `docs/corpus/artifacts/` (tiền lệ `docs/corpus/extracted/`), kèm sửa `.gitignore` `artifacts/` → `/artifacts/`. Muốn chỗ khác thì đổi một hằng số.
2. **Mã Bản corpus** trỏ commit trước khi commit (xem Assumptions).
3. **37/2026 được áp cùng luật `targets_in_corpus` như 13/2025** (Chương II sửa 82/2024, Chương III sửa 02/2018 — ngoài corpus). Ticket không nêu tên văn bản này; đây là quyết định của agent — bỏ một dòng `filter` là giữ nguyên cả văn bản.
4. **Bộ lọc bỏ luôn Điều "hiệu lực thi hành"** của văn bản +P (184/2025 Điều 28, 37/2026 Chương IV, 24/2026 Điều 24–26); ngày hiệu lực đã ở metadata. Muốn giữ nguyên văn thì khai thêm luật.
5. **336/2025 → `repeal` 100/2019/NĐ-CP, không nối vào 168** (đúng `candidates.md` dòng 36 + addendum ADR-0002).
6. **`superseded` chưa dùng**: 94/2026 → 160/2024 đang là `repeal` + ghi chú "văn bản thay thế"; muốn tách `replace` thì thêm một giá trị enum.
7. **25 hàng `loaded=false`** (metadata cho ticket 17): `index` đã chốt sẵn 12 true / 13 false; ngày ban hành/hiệu lực đang null — anh quyết điền ngay hay để ticket 17.
8. **`title` của 41/VBHN-BCA lấy từ văn bản gốc 79/2024** (HTML LibreOffice hỏng "T HÔNG TƯ" và "b iển") — test ghi ngoại lệ có lý do thay vì nới phép so.
