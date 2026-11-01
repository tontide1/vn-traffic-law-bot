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

**Bản corpus:** A1 mint **Bản corpus mới** (mã khác, ngày build khác) ⇒ mọi số của arm ghi kèm mã đó. Trước khi tin phép so
A0↔A1 phải kiểm sha256(`provisions.jsonl`) trùng bản `2026-10-08@bfc575b04422`; khác thì phép so **vô hiệu** (ADR-0009).

**Đọc trước:** ADR-0029, ADR-0016 (bảng ba hàng trần), ADR-0009; `corpus/chunker.py`, `retrieval/chunk_index.py`,
`retrieval/chunk_file.py`.

**Tiêu chí:**

- [ ] Artifact A1 dựng lại được bằng một lệnh, ghi mã Bản corpus mới vào metadata
- [ ] sha256 `provisions.jsonl` trùng bản cũ (guard đỏ đã chứng minh)
- [ ] Bảng: số chunk sau trạng thái, trung vị/p90/p99/max token, tổng token index, so với A0 → Comments kèm ngày đo
- [ ] Mọi số của A1 trong ticket/ADR ghi kèm mã Bản corpus

**Chạy trên:** dựng được ở cả hai máy; không cần Qdrant.

**Status:** ready-for-agent

## Comments
