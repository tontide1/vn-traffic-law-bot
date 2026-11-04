# 01: `cross_refs` + `ref_text` trong record chunk

**What to build:** mỗi record của `chunks.jsonl` mang thêm hai khoá `cross_refs` (danh sách `provision_id` đích) và
`ref_text` (khối tóm tắt để nhồi vào input embed ở ticket 04). **Không** sửa `text`, `chunk_id`, `header`, `body` — bất biến
`text` byte-identical với artifact hiện tại là điều kiện của mọi phép so sau này.

Nền của ticket 02 và 04 (spec §4 D1–D3).

**Chỗ đụng — đúng một seam:** `retrieval/chunk_file.py:93` `build_chunk_file` đã có `directory` (đọc được
`relations.jsonl`) và `labels` đi qua `prepare_chunks` (`:32`). Thêm hàm thuần `attach_cross_refs(chunks, rows,
relations, labels) -> list[dict]`, gọi giữa `prepare_chunks` và `write_chunks` (`:47`). Không đụng `corpus/chunker.py`
(chunker cố ý độc lập `relations.jsonl`).

**Luật chọn tham chiếu** (mỗi chunk, theo `chunk["provision_id"]`):

- Chỉ `level == "provision"`, `kind == "tham_chieu"`, `source_id == chunk["provision_id"]`.
- Bỏ nếu `target_id` null (ngoài corpus), nếu target không có dòng provision, nếu `target["index"] == false`, hoặc
  `provision_status(target) == STATUS_REPEALED` (`retrieval/chunk_index.py:52,56`).
- Khử trùng theo `target_id`, **giữ thứ tự xuất hiện trong `relations.jsonl`** rồi cắt `[:3]` — không `sorted()`, để
  "3 cái đầu" là 3 cái đầu thật của văn bản.
- Chunk `part ∈ {"split", "tail"}` dùng `provision_id` của gốc (đã đúng: `chunker.record` gán `node["id"]`), nên nhận
  cùng `ref_text`.

**Định dạng `ref_text`** (tất định, một dòng mỗi tham chiếu):

```
Viện dẫn: <label văn bản> <target.address>: <target.text[:200]>
```

`label` lấy từ `registry.load_documents()` như `prepare_chunks` đang làm; `address` là khoá có sẵn trong
`provisions.jsonl` (vd `"Điều 1"`), không tự dựng lại từ `legal_address`.

**Ngân sách:** bỏ dần tham chiếu cuối cho tới khi `count_tokens(text) + count_tokens(ref_text) <= 2.048` (trần train của
`AITeamVN/Vietnamese_Embedding`); không bao giờ cắt cụt `text` hay `ref_text` giữa dòng. **SA 04/11/2026:** guard 2.048
này **rỗng** — `text` đã bị chặn cứng ≤ 1.024 token ở `chunker.py:344` và 3 ref ≈ 150–180 token ⇒ tổng ≤ ~1.204. Khi viết
lại thì đổi sang ngân sách thật (trần A1 = 1.280 token) hoặc bỏ hẳn. `ref_text` rỗng ⇒ không ghi khoá
(hoặc ghi `""`, chọn một kiểu và giữ nhất quán — tiêu chí kiểm cả hai).

**Quyết định kèm lý do (ghi vào Comments):** `embed_index.payload_of` (`:127`) **không** thêm `ref_text` — payload `text`
là chữ hiện trong panel nguyên văn (`retriever.py:1331`), nhồi text của Điều khác vào đó là hiển thị sai và bơm số hiệu
lạ vào `citation_check.extract_legal_numbers` (ADR-0021). Nếu sau này muốn UI hiện "văn bản viện dẫn" thì là ticket sản
phẩm riêng.

**Đọc trước:** spec P7 §4, ADR-0021, `retrieval/chunk_file.py`, `retrieval/chunk_index.py:40-70`,
`corpus/invariants.py:349` `check_chunks`.

**Tiêu chí:**

- [ ] Thêm `cross_refs`/`ref_text`; `text`/`chunk_id`/`header`/`body` của **mọi** chunk byte-identical với
      `docs/corpus/artifacts/chunks.jsonl` hiện tại (so sau khi bỏ khoá mới) — dán số vào Comments
- [ ] Dựng lại `chunks.jsonl` hai lần ra **cùng bytes**; `_corpus_code` vẫn `2026-10-08@bfc575b04422`;
      `invariants.check_chunks` xanh
- [ ] Test hợp đồng ở biên `build_chunk_file` (fixture nhỏ): (a) chunk có tham chiếu resolve được ⇒ `cross_refs` +
      `ref_text` đúng dạng; (b) tham chiếu tới provision bãi bỏ / `index = false` / ngoài corpus bị loại; (c) quá 3
      tham chiếu ⇒ đúng 3 cái đầu theo thứ tự `relations.jsonl`; (d) `text` của mọi chunk không đổi
- [ ] Trên artifact thật: số chunk có `cross_refs` khác rỗng ≈ **624/3.190 (19,6%)**; lệch nhiều ⇒ giải thích trong Comments
- [ ] `ruff check` sạch

**Chạy trên:** cả hai máy, không GPU, không Qdrant.

**Status:** wontfix — A4 đóng 04/11/2026 (spec §9.14): `ref_text` không còn consumer nào. Giữ ticket làm hồ sơ, **không làm**.
