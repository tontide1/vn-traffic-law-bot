# 03: Artifact A1 — cây provision trần 1024 (ADR-0029)

**What to build:** dựng artifact A1 = cùng cây provision A0 nhưng trần mở `ChunkConfig(max_tokens=1024, leaf_max_tokens=768,
max_len=1024)`, rồi **đo lại** thống kê chunk của chính artifact đó.

Chủ dự án đã hoãn A1 ngày 31/10; nay mở lại để đủ **bốn arm đã đăng ký trước** ở ADR-0029.

**Không sửa `src/`:** `corpus/chunker.py` `chunk_document(rows, label, *, config=...)` đã nhận `ChunkConfig`, còn
`retrieval/chunk_file.py` `prepare_chunks` thì không — nên script gọi thẳng
`chunk_document(..., config=ChunkConfig(1024, 768, 1024))` → `apply_status` → `write_chunks`, giữ nguyên `provisions.jsonl`.

**Số phải đo lại, không được trích:** 1.680 là số **thô trước** `apply_status`; probe 31/10 ghi 1.676 sau trạng thái (bỏ 4 chunk
bãi bỏ, cắt 12 chunk / 22 dòng, `amended` 275), trung vị 253, p90 659, p99 990, max 1.015, tổng token index 536.627 so 628.228
của A0 (−14,6%). Báo cáo phải dùng số đo của artifact này.

**Bản corpus — bản đăng ký trước mâu thuẫn, đã sửa bằng addendum 01/11/2026:** ADR-0029 nói A1 "mint Bản corpus mới", nhưng
mã corpus nằm trong **từng dòng** `provisions.jsonl` (kiểm: 32.040/32.040 dòng có `corpus`, giá trị `2026-10-08@bfc575b04422`)
và `retrieval/chunk_file.py:79-88` `_corpus_code` buộc `documents.jsonl` + provisions **cùng một mã**. Mint mã mới ⇒ phải ghi lại
`provisions.jsonl` ⇒ sha256 đổi ⇒ chính điều kiện "sha256 trùng bản cũ" của ticket này (và của ADR-0029) vô hiệu hoá phép so.

- **Cách đúng:** giữ `provisions.jsonl` **byte-identical** (như probe 31/10 đã làm) ⇒ `chunks.jsonl` của A1 mang **cùng** mã
  `2026-10-08@bfc575b04422`; ghi kèm ngày dựng chunk để phân biệt. Mã corpus định danh *văn bản + provision*, không định danh
  cách chunk — nên đây là cách đọc đúng ý định ADR-0029.
- **Trạng thái đăng ký trước:** addendum ADR-0029 ngày 01/11/2026 đã bỏ câu "mint Bản corpus mới"; đọc addendum trước khi
  viết script. Từ lượt đo đầu tiên trở đi thì đóng băng.

**Đọc trước:** ADR-0029, ADR-0016 (bảng ba hàng trần), ADR-0009; `corpus/chunker.py`, `retrieval/chunk_index.py`,
`retrieval/chunk_file.py`.

**Tiêu chí:**

- [x] Artifact A1 dựng lại được bằng một lệnh; `provisions.jsonl` **byte-identical** (sha256 trùng) và `chunks.jsonl` mang cùng mã `2026-10-08@bfc575b04422`
- [x] sha256 `provisions.jsonl` trùng bản cũ (guard đỏ đã chứng minh)
- [x] Bảng: số chunk sau trạng thái, trung vị/p90/p99/max token, tổng token index, so với A0 → Comments kèm ngày đo
- [x] Mọi số của A1 trong ticket/ADR ghi kèm mã corpus + ngày dựng chunk
- [x] Đã chứng minh `_corpus_code` **không** nổ khi ghi `chunks.jsonl` (chạy thật, không suy luận)

**Blocked by:** Không — addendum ADR-0029 ngày 01/11/2026 đã bỏ câu "mint Bản corpus mới"

**Chạy trên:** dựng được ở cả hai máy; không cần Qdrant.

**Status:** done

## Comments

### 04/11/2026 — Dựng + đo A1 (opencode w5:p3; review độc lập pi w5:p2; kiểm lại pi w5:p1), artifact `artifacts/p6-a1/`

**Artifact:** `uv run python scripts/build_a1_artifact.py` (4 s) ghi `artifacts/p6-a1/` (gitignore).
Chạy lại ra `chunks.jsonl` **byte-identical** (sha256 `a55d23856b48…5ece4`). Script chỉ thêm
`scripts/build_a1_artifact.py` + `tests/test_a1_artifact.py`; **không sửa `src/`, không sửa
`scripts/build_window_artifacts.py`** (import lại `verify_provisions`, `_copy_shared`,
`_write_meta`, `CORPUS_CODE`, `PROVISIONS_SHA256`, `WindowBuildError`).

**Bảng đo trên chính artifact vừa dựng** — mã corpus `2026-10-08@bfc575b04422`, ngày dựng chunk
**2026-11-04**, `config_hash` **dfa294cf4d68412e**, `ChunkConfig(max_tokens=1024,
leaf_max_tokens=768, max_len=1024)`:

| Đại lượng (sau `apply_status`) | A1 | A0 (artifact đã commit) | Chênh | % |
|---|---:|---:|---:|---:|
| Số chunk | **1.676** | 3.190 | −1.514 | −47,46% |
| Trung vị token/chunk | **253** | 164 | +89 | +54,27% |
| p90 token/chunk | **659** | 375 | +284 | +75,73% |
| p99 token/chunk | **983** | 496 | +487 | +98,19% |
| Max token/chunk | **1.015** | 763 | +252 | +33,03% |
| Tổng token index | **536.627** | 628.228 | −91.601 | −14,58% |

Trạng thái: `chunks_in=1680` → `chunks_out=1676`, bỏ **4** chunk bãi bỏ, cắt **12** chunk / **22**
dòng, `amended=275`, `live=1401`, `over_max_len=0` (không chunk nào > 1.024).

**5 tiêu chí:**

1. Dựng lại bằng một lệnh (lệnh trên), `provisions.jsonl` của A1 `cmp` + sha256 trùng
   `ce1e0f433f75c4700e9da480e786176f98dad7526f0c40fb3800756a7d31d494`; `chunks.jsonl` đọc lại
   bằng `read_chunks` ra `2026-10-08@bfc575b04422` (1.676 chunk, 1.676 `chunk_id` duy nhất).
2. Guard đỏ chạy thật: copy `provisions.jsonl` sang `/tmp/p6-a1-bad2/`, đổi 1 byte đầu `{`→`[`
   ⇒ `ABORT: sha256(...) = f5f735ee…af3370 != ce1e0f43…d494`, **exit 1**, `OUT_EXISTS=no`
   (thư mục ra không được tạo). Test `test_guard_sha256_do_va_khong_tao_output` ghim hợp đồng này.
3. Bảng ở trên, đo ngày **04/11/2026** trên artifact vừa dựng.
4. Mọi số ở bảng mang mã corpus + ngày dựng chunk ngay trong tiêu đề bảng; `artifacts/p6-a1/corpus.json`
   và `report.json` ghi `corpus`, `built_at`, `config_hash`, `chunk_config`, sha256.
5. `_corpus_code` chạy **thật** trên artifact vừa ghi (trong `main`, không suy luận): in
   `_corpus_code ok: 2026-10-08@bfc575b04422; read_chunks ok: 1676 chunk`; test cũng gọi lại
   `_corpus_code(out, rows)` và so mã.

**Lệnh đã chạy:**

```bash
uv run python scripts/build_a1_artifact.py                 # exit 0, in bảng + mã
uv run python scripts/build_a1_artifact.py --out /tmp/p6-a1-rerun  # cmp chunks.jsonl: giống từng byte
uv run pytest tests/test_a1_artifact.py -q                 # 3 passed in 7.94s
uv run ruff check scripts/build_a1_artifact.py tests/test_a1_artifact.py  # All checks passed!
uv run ruff format --check scripts/build_a1_artifact.py tests/test_a1_artifact.py  # 2 files already formatted
```

**Chỗ lệch spec / lưu ý cho người review:**

- **p99 = 983**, không phải 990 như probe 31/10 ghi ở ADR-0029. Cùng artifact/số chunk/tổng token;
  khác **quy ước index percentile**: probe cũ lấy `sorted[round(0,99·n)] = sorted[1659] = 990`, còn
  `corpus.chunker.chunk_stats` lấy `sorted[round(0,99·(n−1))] = sorted[1658] = 983` (nội suy tuyến tính
  sẽ ra 984,75 — không phải 990). Báo cáo dùng hàm của repo, không sửa số; ADR-0016:35 mang 990 theo
  quy ước cũ, ADR đóng băng nên chỉ ghi nhận.
- **94/1.676 chunk vượt 768 token nhưng ≤ 1.024** (0 chunk > 1.024): `leaf_max_tokens=768` chỉ là trần
  của **lá không tách được**; Điều/Khoản gom các con vẫn được tới `max_tokens=1024`, đúng ngữ nghĩa
  `ChunkConfig` (ADR-0016), không phải lá vượt trần.
- **Ngày dựng chunk nằm ở metadata** (`corpus.json`, `report.json`), không thêm trường vào từng
  dòng `chunks.jsonl` — giữ nguyên schema dòng của A0; mỗi dòng vẫn mang `corpus`.
- Không chạy lại full pytest suite (chỉ file test mới); không chạy gold, không đụng Qdrant/PG.
- Working tree còn thay đổi ngoài phạm vi ticket: `.scratch/p4-answer-product/issues/15-rq2-rj-rerank-variant.md`
  (đã có trước) và `.scratch/p7-crossref-augment/` (untracked) — không phải việc của P6-03, không đụng.

