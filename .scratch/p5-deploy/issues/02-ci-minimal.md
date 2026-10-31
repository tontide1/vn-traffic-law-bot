# 02: CI tối thiểu trên GitHub Actions

**What to build:** một workflow chạy mỗi push lên `main` và mỗi PR: `ruff check .`, `pytest -m "not integration"` (kèm
service Postgres 16 cho marker `pg`), frontend `npm run build` (gồm `tsc --noEmit`) + `vitest`. Chạy bộ test sẵn có, không
viết test riêng cho CI (AGENTS.md). Không làm CD: deploy PC nhà vẫn bằng tay qua `docker compose` (ADR-0008).

**Phần còn lại của hạng mục CI ở PLAN P5** (retrieval regression trên fixture nhỏ, build image) làm khi có Dockerfile.

**Chạy trên:** GitHub Actions (repo private: tính vào phút Actions miễn phí của tài khoản).

**Status:** done

- [x] `.github/workflows/ci.yml`: 2 job `python`, `frontend`; action ghim SHA; `permissions: contents: read`
- [x] Lần chạy đầu xanh trên GitHub; ghi thời gian job `python` và 15 test chậm nhất (`--durations=15`) vào Comments
- [x] Test nào đỏ chỉ vì thiếu dữ liệu/tệp cục bộ (không phải lỗi code): sửa test tự skip hoặc gắn marker, ghi lý do — không có test nào đỏ

## Comments

### 31/10/2026 — Tạm tắt trigger tự động (chủ dự án quyết, sau lần xanh đầu)

`on:` chỉ còn `workflow_dispatch` (commit `chore(ci): tạm tắt trigger tự động`): mỗi lần push tốn 21m38s, kể cả push
chỉ sửa tài liệu/`.scratch`. Vẫn chạy được bằng `gh workflow run ci`. Phân bổ thời gian đo được ở run `41170555885`:
pytest **20m39s** / job `python` **21m34s** (phần còn lại: uv sync + apt poppler + ruff); `frontend` 36s.
Nguyên nhân chính là 3 fixture dựng corpus ở scope `module` (~6 phút) + `test_two_corpus_builds_are_byte_identical`
(4m08s) + verify devset (1m37s) ⇒ bật lại trigger nên đi kèm refactor C2 (`tests/conftest.py`, fixture `scope="session"`).

### 31/10/2026 — Lần chạy đầu xanh (Arch, sau khi push 4 commit)

Run `41170555885`, commit `4a04547`, kết luận **success**, tổng **21m38s** (04:56:18 → 05:17:56Z).

| Job | Thời gian |
|---|---|
| `python` | **21m34s** (pytest `1239.75s`, ruff sạch) |
| `frontend` | **36s** |

`1007 passed, 5 deselected in 1239.75s` — cùng con số với lần chạy local 29/10.

**15 test chậm nhất:**

```
247.62s call     tests/test_corpus_build.py::test_two_corpus_builds_are_byte_identical
124.22s setup    tests/test_corpus_build.py::test_corpus_covers_every_loaded_document
117.20s setup    tests/test_chunk_invariants.py::test_every_index_document_passes_every_invariant
116.10s setup    tests/test_chunk_index.py::test_index_size_equals_chunks_of_indexed_documents
 97.38s call     tests/test_make_devset.py::test_verify_compound_subset_matches_committed_files
 60.30s call     tests/test_corpus_build_pdf.py::test_58_two_parts_share_root_doc_id
 35.02s call     tests/test_pdf_only_units.py::test_58p1_table_cell_numbers_do_not_steal_clause_ids
 30.67s call     tests/test_corpus_build_pdf.py::test_58_provisions_file_keeps_root_doc_id
 27.22s call     tests/test_pdf_only_units.py::test_58p2_errata_skips_english_forms_and_blank_pages
 25.30s call     tests/test_pdf_only_units.py::test_29_congbao_and_signed_agree
 24.91s call     tests/test_pdf_only_units.py::test_27_parses_with_annex_cut
 19.93s call     tests/test_corpus_build_pdf.py::test_51_four_parts_parse_in_source_order
 18.11s call     tests/test_pdf_only_units.py::test_65_errata_skips_blank_page_109
 15.29s call     tests/test_pdf_only_units.py::test_51_parts_p2_p3_p4_are_annex_only
 14.58s call     tests/test_corpus_build.py::test_no_source_block_lost_across_every_document
```

3 fixture setup corpus (130/130/141 s ở máy Arch) chiếm ~6 phút; gộp vào `tests/conftest.py` `scope="session"`
(refactor C2) là cách rút ngắn rẻ nhất, làm sau freeze.

### 21/10/2026 — Viết workflow trên Ubuntu

- Postgres trong CI dùng mặc định `db/dsn.py` (`traffic`/`traffic`/`traffic_law`) nên không cần secret nào. `test_db_corpus`
  tự nạp Bản corpus đã commit vào DB trống.
- Action: `actions/checkout` v7.0.1, `astral-sh/setup-uv` v10.3.0, `actions/setup-node` v7.1.0 (Node 24), ghim SHA tra bằng
  `gh api` ngày 21/10/2026.
- Kiểm cục bộ: YAML parse được; `uv lock --check` khớp; `npm run build` xanh. Chưa có lần chạy GitHub thật (chưa push).
- Chưa đo: thời gian `pytest -m "not integration"` trên runner (bộ đầy đủ ~17 phút trên Arch), nên `timeout-minutes: 60`.
