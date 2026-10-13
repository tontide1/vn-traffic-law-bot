# 02: Tệp chunk sẵn sàng index thành artifact của Bản corpus

**What to build:** Chunk hiện luôn bị chunk hoá lại lúc chạy (cần tokenizer 17 MB), nên đổi mã chunker hoặc tokenizer sẽ làm ranh giới chunk lệch khỏi snapshot Qdrant đã nạp. Thêm vào bộ artifact của Bản corpus một tệp **chunk sẵn sàng index**: mỗi dòng một chunk đã áp trạng thái hiệu lực (bỏ chunk của provision bị bãi bỏ, cắt dòng bãi bỏ một phần), mang mã Bản corpus và đủ các trường mà payload Qdrant hiện có (ID provision, văn bản, loại, trạng thái, Khoản cha, phần, `via`). Dựng BM25, nạp Qdrant và (sau này) dựng bộ truy hồi đều đọc từ tệp này, không chunk hoá lại. Theo ADR-0008 (addendum 08/10/2026): không còn thư mục chỉ mục BM25, BM25 dựng lại lúc khởi động từ tệp chunk; tokenizer của model nhúng không nằm trong artifact mà tải cùng model.

**Đọc trước:** [spec](../spec.md) (mục Dữ liệu lúc chạy), ADR-0008 (addendum artifact), ADR-0014, ADR-0016.

**Chạy trên:** Ubuntu (dựng tệp và BM25 là việc nhẹ, khoảng 5,6 s và 524 MB RAM); Arch chỉ để đối chiếu chỉ-đọc với collection Qdrant đang có.

**Blocked by:** None (can start immediately).

**Status:** done (08/10/2026: code, test và số đo xong trên Ubuntu; 14/10/2026: đóng ô chờ Arch — đối chiếu Qdrant chỉ-đọc ĐẠT `3190 3190 True True`, 2 test ghim trên Qdrant thật xanh `2 passed in 37.03s`)

- [x] Bước dựng artifact sinh tệp chunk; dựng hai lần cho tệp byte-identical (như `provisions.jsonl` ở P1).
- [x] Số lượng khớp Bản corpus chốt: 3.199 chunk thô → 3.190 chunk sau áp trạng thái, trong đó 418 chunk `bi_sua_doi`; mọi dòng mang mã `2026-10-08@bfc575b04422`.
- [x] Tương đương với đường cũ (chunk hoá lại rồi áp trạng thái): cùng tập ID chunk, cùng văn bản, cùng trạng thái và `via` (test trên Bản corpus chốt).
- [x] BM25 dựng từ tệp chunk, không chunk hoá lại và không cần tokenizer của model nhúng; b0 cho số **y hệt** trước: union dev R@5 .3150 / R@10 .4173 / MRR .2142 / nDCG@10 .2621 (lệnh ở ticket 01). Thời gian dựng và RAM đỉnh được đo và ghi lại (ADR-0008 ước tính khoảng 2 s).
- [x] Bộ nạp Qdrant đọc từ tệp chunk. Đối chiếu chỉ-đọc trên Arch với collection `traffic_law_chunks`: 3.190 điểm, cùng tập ID điểm (uuid5 theo ID chunk), cùng payload ⇒ **không phải nhúng lại** (14/10/2026: `3190 3190 True True`, 0,98 s — opencode `w6:pE` chạy và pi `w6:p3` chạy lại, khớp nhau).
- [x] Tệp chunk nằm trong danh sách artifact của Bản corpus, cạnh `provisions.jsonl`; `ruff check` sạch, test nhắm đích xanh.

## Comments

### Đã làm (08/10/2026, Ubuntu)

- Mô-đun mới `retrieval/chunk_file.py`: `prepare_chunks` (chuyển từ `embed_index`, vẫn re-export), `write_chunks`, `read_chunks`, `build_chunk_file` và CLI `uv run python -m traffic_law_chatbot.retrieval.chunk_file`. Mỗi dòng của `chunks.jsonl` là chunk đã áp trạng thái kèm `corpus` ở đầu; đọc về trả `(chunk, mã Bản corpus)` và báo to khi thiếu tệp, tệp rỗng hoặc lẫn hai mã.
- `build.main()` dựng tệp chunk ngay sau `build_corpus()` (cùng bước dựng artifact); `docs/corpus/artifacts/chunks.jsonl` đã dựng và nằm cạnh `provisions.jsonl` (không bị `.gitignore`).
- `embed_index.index_chunks` đọc `chunks.jsonl` (bỏ tham số `rows` và khoá `status_stats` của kết quả); harness: b0 (`bm25_rankings`) và phép kiểm "gold không thể trúng" (`indexed_provisions`) đọc từ tệp; hàm `load_chunks` của script thành mã chết nên đã xoá.
- Test mới `tests/test_chunk_file.py` (5 test): dựng từ artifact giả cho chunk đúng trạng thái, đúng mã và byte-identical hai lần; từ chối khi `documents.jsonl` và provision lệch mã; đọc báo lỗi cho tệp thiếu, rỗng, lẫn mã; **tệp đã commit bằng đúng kết quả chunk hoá lại Bản corpus đã commit** (chunker hay luật trạng thái đổi mà quên dựng lại thì test đỏ).

### Bằng chứng

```
$ uv run python -m traffic_law_chatbot.retrieval.chunk_file       # 6,4 s, RAM đỉnh 477 MB
2026-10-08@bfc575b04422: 3190 chunk -> docs/corpus/artifacts/chunks.jsonl   (8,6 MB)
sha256 lần 1 = lần 2 = 612e86a1dcb7428a870f204f00bde7ff2a901e2a0b43d02c755c7b6fcbab4a06
3190 chunk, 3190 ID duy nhất; status: con_hieu_luc 2772, bi_sua_doi 418; một mã Bản corpus
```

**Parity b0** (cùng lệnh trước và sau khi đổi harness sang đọc tệp; JSON `--out` trùng nhau từng ký tự, kể cả `questions`, `corpus` và mọi số):

| bộ câu | R@5 | R@10 | MRR | nDCG@10 |
|---|---|---|---|---|
| dev hợp nhất (127 câu) | .3150 | .4173 | .2142 | .2621 |
| gold nháp (100 câu, chỉ đối chiếu) | .3750 | .4650 | .2630 | .2989 |

**Số b0 cũ trong HANDOFF §4 (.2992 / .1994 / .2430, "b0 = b2") là số của b2, không phải của b0**; gold nháp tái hiện đúng số cũ nên code khớp các lần đo trước. Đã sửa HANDOFF và ticket 01, 08.

**Dựng BM25 từ tệp** (3 lần đo): đọc tệp 0,10 s + dựng BM25 0,68 s = **0,78 s**, RAM đỉnh **156 MB** (trước đó 5,6 s và 524 MB vì chunk hoá lại; ADR-0008 ước tính 2 s); `count_tokens` (tokenizer model nhúng) được gọi **0 lần**. Cả lệnh harness b0: 18,3 s / 538 MB → 8,7 s / 267 MB.

`ruff check src tests scripts` sạch. Test nhắm đích (chưa chạy full suite): `test_chunk_file`, `test_embed_index` (không `integration`), `test_eval_retrieval`, `test_rerank`, `test_address_lookup` trừ smoke `s1` (ticket 01) → 54 passed.

### Ô chờ Arch (đã đóng 14/10/2026)

Bộ nạp đã đọc từ tệp; chưa đối chiếu với collection thật. Chạy trên Arch, kỳ vọng `3190 3190 True True`:

```python
uv run --extra embed python - <<'PY'
from traffic_law_chatbot.corpus import build
from traffic_law_chatbot.retrieval import chunk_file as CF, embed_index as E

chunks, code = CF.read_chunks(build.COMMITTED / CF.CHUNKS_FILENAME)
live = E.scroll_payloads(E._client("http://127.0.0.1:6333"))
want = {E.point_id(c["chunk_id"]): E.payload_of(c, code) for c in chunks}
print(len(live), len(want), live.keys() == want.keys(), live == want)
PY
```

**Kết quả (Arch, 14/10/2026):** `3190 3190 True True` — cùng tập ID điểm (uuid5 theo ID chunk) và payload bằng nhau từng phần tử ⇒ collection hiện có đúng là kết quả nhúng từ `chunks.jsonl`, **không phải nhúng lại**. Hai test ghim cũng chạy lại trên Qdrant thật: `uv run --extra embed pytest tests/test_address_lookup.py::test_cli_variant_s1_chay_tren_corpus_chot tests/test_eval_retrieval.py::test_cli_parity_union_b2_b2s1_tren_devset` → `2 passed` (37–43 s); dev set có 0 gold "không thể trúng" nên số ghim giữ nguyên như dự đoán ở HANDOFF §5.
