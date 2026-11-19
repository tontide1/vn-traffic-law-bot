# 01: Đường đo span-aware — hạng mang độ phủ provision (ADR-0029)

**What to build:** mở đường đo của `retrieval/eval.py` để một **mục hạng** mang được nhiều provision cùng độ phủ, thay vì
đúng một `provision_id`. Đây là điều kiện để A1/A2/A3/A3b so được với A0. **Không** đổi `Retriever.search()` của sản phẩm.

**Hợp đồng mới** (ADR-0029, "Đơn vị đo là provision, mỗi mục hạng mang độ phủ"):

- `ranked: Sequence[Sequence[tuple[provision_id, phủ]]]`, `phủ` = tỷ lệ độ dài text của provision nằm trong span của chunk.
- `recall_at_k` cắt `ranked[:k]` theo **chunk** rồi mới hợp các provision được phủ. **Không** bung một cửa sổ thành nhiều mục hạng
  (thổi Recall theo kích thước cửa sổ).
- `reciprocal_rank`/`ndcg_at_k`: hạng = hạng của chunk trúng gold **đầu tiên**; gain nDCG vẫn chỉ tính gold **mới**.
- `dedupe_provisions` khử theo `chunk_id` (hiện khử theo provision bằng `dict.fromkeys` ⇒ với list sẽ văng `TypeError`).
- Trúng khi (a) `phủ ≥ X`, `X = 1,0` metric chính / `0,5` metric phụ (báo cả hai), **hoặc** (b) span của chunk nằm **trọn trong
  nhánh** của provision đó (luật con cháu ADR-0013 — để gold cấp Điều không bị phạt oan khi chunk nằm sâu trong một Khoản).

**Sửa hết các chỗ quyết định mẫu số**, không chỉ `branch_hit`: `hits_of`, `recall_at_k`, `reciprocal_rank`, `ndcg_at_k`,
`evaluate`, `dedupe_provisions` (`retrieval/eval.py`), và trong `scripts/eval_retrieval.py`: `via_retriever` (dựng `rankings`),
`indexed_provisions`, `scored_golds`, `unretrievable_golds` (quyết định **mẫu số**). Ba chỗ ngoài đường eval chỉ cần
**quyết định + ghi lý do**, không sửa nếu không cần: `embed_index.payload_of` (payload Qdrant cần `provision_id`/`status` vô
hướng), `chunk_index.apply_status`, `EvidenceChunk.provision_id: str`.

**Hai chỗ ticket trước đây bỏ sót, phải xử lý trong ticket này:**

- `scripts/eval_answer.py` (`E.hits_of`, `E.branch_hit`) — đường đo **RQ3**. Đổi chữ ký thì số RQ3 đã công bố trong
  `docs/research/chuong-rq3.md` phải tái lập được; kiểm bằng chạy lại một lượt harness trả lời trên gold rồi so với RESULTS.
- Test hợp đồng cũ gọi `branch_hit` bằng chuỗi: `tests/test_eval_retrieval.py`, `tests/test_address_lookup.py`. Cập nhật theo
  chữ ký mới, **không** nới test để nó xanh.

**Nguồn của `phủ`:** eval không có sẵn độ phủ trong `EvidenceChunk` (chỉ có `chunk_id`) và ticket này **cấm** sửa
`retriever.py`. Vì vậy eval đọc bản đồ `chunk_id → [(provision_id, phủ)]` từ `chunks.jsonl` của artifact (bản đồ dựng **lúc
cắt**, ticket 02) rồi tra theo `chunk_id` của mỗi mục hạng. Không thêm trường vào `EvidenceChunk`, không suy phủ bằng so chuỗi.

**Bất biến phải kiểm trước khi tin bất kỳ số mới nào:** chạy đường đo mới trên **A0 + dev set** phải ra **đúng** Recall@5/@10,
MRR, nDCG như đường cũ (mỗi mục một tuple `phủ = 1,0`). Lệch thì sửa luật trúng, **không** sửa số.

**Đọc trước:** ADR-0029 (nhất là Consequences), ADR-0013 (luật con cháu), ADR-0018 (N = 10), ADR-0009 (một lượt gold),
`retrieval/eval.py`, `scripts/eval_retrieval.py`.

**Tiêu chí:**

- [x] `evaluate()` nhận hạng list-of-list; `X` chọn được, mặc định 1,0 và báo thêm 0,5
- [x] Test ở biên `evaluate()`: (a) mục phủ 2 provision với X=1,0 vs 0,5; (b) gold cấp Điều có span nằm trọn trong Khoản vẫn trúng; (c) dạng A0 (một tuple, phủ 1,0) ra đúng số của luật cũ
- [x] Bất biến A0 + dev: số cũ tái lập **từng chữ số** → Comments kèm `config_hash` và ngày chạy
- [x] Đã rà đủ 9 chỗ quyết định mẫu số; 3 chỗ ngoài đường eval có quyết định + lý do trong Comments
- [x] Diff `retriever.py` rỗng (sản phẩm không đổi)

**Chạy trên:** code + test viết được ở cả hai máy; **bất biến A0 cần Arch** (dense thật + Qdrant).

**Status:** done (19/11/2026) — 5/5 ô nghiệm thu `[x]`, bất biến A0 + dev đã chạy lại và tái lập từng chữ số (Comments),
code ở `main` (`1bd0910`), nhánh `p6-01-span-aware` đã xoá cả local và remote.

## Comments

## Comments

### 03/11/2026 — đổi kiểu hạng sang mục mang độ phủ (nhánh `p6-01-span-aware`)

- `eval.py`: thêm `RankedItem = tuple[tuple[provision_id, phủ], ...]`; `hits_of`/`recall_at_k`/`reciprocal_rank`/
  `ndcg_at_k`/`evaluate` nhận hạng list-of-list, tham số `min_coverage` (mặc định 1,0). `_item_hits` = (a) phủ ≥ X **và**
  `branch_hit`, hoặc (b) `_span_in_branch` (mọi provision của mục là gold/hậu duệ). So ngưỡng bằng
  `coverage >= min_coverage - 1e-9` (phủ chia bằng float ở ticket 02 có thể ra 0,9999999999999999). `dedupe_provisions`
  khử theo **vệt phủ** — A0/A1 khử theo provision y như cũ.
- `evaluate(..., coverages=(1.0, 0.5))`: mức 1,0 giữ tên cũ (`recall@5`, `mrr`, `ndcg@10`, `max_recall`) ⇒ số đã công bố
  không đổi tên; mức 0,5 mang hậu tố (`recall@5@0.5`, …). `_print_metrics` chỉ đọc key cũ nên bảng harness không đổi.
- `scripts/eval_retrieval.py`: `rankings[qid] = [((chunk.provision_id, 1.0),) for chunk in evidence.chunks]` (A0/A1 một
  tuple, phủ 1,0). `scripts/eval_answer.py`: `hits_of(cited, …)` → đếm bằng `branch_hit` trên `cited` (cùng ngữ nghĩa,
  `cited` không có span). 7 test `test_eval_answer.py` xanh.
- Test mới ở `tests/test_eval_retrieval.py`: `test_do_phu_chon_nguong_va_span_trong_nhanh_gold`,
  `test_muc_a0_mot_provision_phu_1_tra_dung_luat_cu`, `test_evaluate_bao_ca_hai_muc_phu`. 40 test (2 tệp eval) xanh;
  `ruff check` sạch; `ruff format --diff` không tăng so với HEAD (nợ có sẵn ở `eval.py`/`test_eval_retrieval.py`).
- **9 chỗ quyết định mẫu số:** 6 chỗ trong `eval.py` đã sửa (`hits_of`, `dedupe_provisions`, `recall_at_k`,
  `reciprocal_rank`, `ndcg_at_k`, `evaluate`); `via_retriever` dựng `rankings` đã đổi kiểu; `indexed_provisions` **giữ
  nguyên** — nó trả tập `provision_id` của chunk, đúng nghĩa "có chunk chạm provision"; `scored_golds`/`unretrievable_golds`
  giữ `branch_hit` đơn provision.
- **Lỗ hổng mẫu số — chỗ hỏng thật của phép so A0↔cửa sổ (QA 03/11/2026 bắt, tôi ghi sai phạm vi lần đầu):**
  `indexed_provisions` (và do đó `unretrievable_golds` → `scored_golds`) chỉ thấy `provision_id` của chunk. `missing`
  được tính **một lần cho cả lượt** từ artifact của lượt đó nên nó **không** thiên vị arm nào *trong* lượt; nhưng mỗi arm
  chạy một lượt với artifact riêng ⇒ **hai lượt có mẫu số khác nhau**. Với cửa sổ trượt hợp lý, phần lớn provision không
  bao giờ là token đầu của cửa sổ nên rất nhiều gold bị loại khỏi mẫu số: mô phỏng trên cây provision thật cho 144/247
  gold của dev (cửa sổ ~1.100 ký tự) tới 215/247 (bước nhảy = cửa sổ). Hệ quả: cổng "ΔRecall@10 > 0" đang so hai mẫu số
  khác nhau ⇒ **mất hiệu lực**. Ticket 02 phải: (i) `chunks.jsonl` mang bản đồ phủ; (ii) `indexed_provisions` hợp cả
  provision có phủ ≥ X; (iii) chốt **một** X cho guard mẫu số, nếu không recall ở X = 1,0 và 0,5 có mẫu số khác nhau.
  A0/A1 không bị ảnh hưởng (mỗi chunk một provision).
- **3 chỗ ngoài đường eval (quyết định, không sửa):** (1) `embed_index.payload_of` giữ `provision_id`/`status` vô hướng —
  Qdrant payload chỉ lọc vô hướng, bản đồ phủ thuộc đường đo nên để ở `chunks.jsonl`; (2) `chunk_index.apply_status` giữ
  nguyên — luật cắt text của cửa sổ là việc của ticket 02; (3) `EvidenceChunk.provision_id: str` giữ nguyên — độ phủ
  không thuộc hợp đồng sản phẩm.
- **Bất biến A0 — XANH ĐẦY ĐỦ (04/11/2026, Arch, Qdrant `traffic_law_chunks` 3.190 điểm):** chạy
  `scripts/eval_retrieval.py --gold <6 tệp dev> --variant b2 --k 5,10` bằng code của nhánh này trên **255 câu**:
  `recall@5 0,3725 / recall@10 0,4667 / mrr 0,3149 / ndcg@10 0,3402`, `config_hash da7cd78817744376`. So **từng chữ số**
  với `artifacts/p6-pool/b2-pool20.json` (code cũ, 03/11/2026): 255 câu × 5 key, **lệch 0**; chỉ thêm 5 key `@0.5`.
  Bản trước đó: `test_cli_parity_union_b2_b2s1_tren_devset` chạy **CLI thật** trên
  `devset-v1+devset-v1-llm` (127 câu, Qdrant + dense thật, `b2` và `b2s1`) và so với số đã ghim ở P3-13 — xanh, tức đường
  đo mới ra đúng số cũ. Bản đầy đủ 255 câu + `config_hash` vẫn phải chạy một lượt trên Arch và so với
  `artifacts/p6-pool/b2-pool20.json` (code cũ, 03/11/2026); máy đang chạy lưới P6-06 nên để sau — **không tin số mới của
  RQ4 trước khi lượt đó xanh**.
- **`dedupe_provisions` KHÔNG khử theo `chunk_id`** dù ADR-0029 viết vậy: khử theo chunk_id phá bất biến A0 (MRR
  0,1961 → 0,19599 trên test parity) vì A0 có provision bị cắt nhiều chunk. Đã ghi addendum ADR-0029 03/11/2026. Mục
  hạng rỗng (`()`) **vẫn chiếm** suất hạng vì `recall_at_k` cắt theo chunk ⇒ ticket 02 phải lọc chúng lúc dựng rankings.
- **`no_gold_found`** chỉ có nghĩa ở X = 1,0; `coverages` thiếu 1,0 thì trả danh sách rỗng thay vì gán nhãn "không trúng
  gold nào" cho mọi câu (bug tiềm ẩn do QA bắt, có test).
- **Sự cố khi chạy lại (ghi để không lặp):** worktree mới `uv sync` (không `--all-extras`) thiếu `qdrant_client`, bước
  `dense` **hạ cấp im lặng** (`degraded: True`, `dense candidates 0`) và `b2` cho ra đúng số của `b0` (0,3941/0,4765) —
  dễ tưởng là đường đo mới sai. `--all-extras` rồi chạy lại thì khớp. Khi so số đường đo, luôn kiểm `degraded` và
  `dense candidates > 0` trước khi kết luận.

### 19/11/2026 — đóng vé

Rà lại trước khi đóng: `1bd0910` có trên `main`; `git branch --list p6-01-span-aware` và nhánh remote đều rỗng; bất biến A0
đã ghi trong Comments kèm `config_hash`. Không còn việc nào trong vé.
