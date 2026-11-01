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

- [ ] Artifact A1 dựng lại được bằng một lệnh; `provisions.jsonl` **byte-identical** (sha256 trùng) và `chunks.jsonl` mang cùng mã `2026-10-08@bfc575b04422`
- [ ] sha256 `provisions.jsonl` trùng bản cũ (guard đỏ đã chứng minh)
- [ ] Bảng: số chunk sau trạng thái, trung vị/p90/p99/max token, tổng token index, so với A0 → Comments kèm ngày đo
- [ ] Mọi số của A1 trong ticket/ADR ghi kèm mã corpus + ngày dựng chunk
- [ ] Đã chứng minh `_corpus_code` **không** nổ khi ghi `chunks.jsonl` (chạy thật, không suy luận)

**Blocked by:** Không — addendum ADR-0029 ngày 01/11/2026 đã bỏ câu "mint Bản corpus mới"

**Chạy trên:** dựng được ở cả hai máy; không cần Qdrant.

**Status:** ready-for-agent

## Comments
