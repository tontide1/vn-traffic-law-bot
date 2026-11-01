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
  `docs/report/chuong-rq3.md` phải tái lập được; kiểm bằng chạy lại một lượt harness trả lời trên gold rồi so với RESULTS.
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

- [ ] `evaluate()` nhận hạng list-of-list; `X` chọn được, mặc định 1,0 và báo thêm 0,5
- [ ] Test ở biên `evaluate()`: (a) mục phủ 2 provision với X=1,0 vs 0,5; (b) gold cấp Điều có span nằm trọn trong Khoản vẫn trúng; (c) dạng A0 (một tuple, phủ 1,0) ra đúng số của luật cũ
- [ ] Bất biến A0 + dev: số cũ tái lập **từng chữ số** → Comments kèm `config_hash` và ngày chạy
- [ ] Đã rà đủ 9 chỗ quyết định mẫu số; 3 chỗ ngoài đường eval có quyết định + lý do trong Comments
- [ ] Diff `retriever.py` rỗng (sản phẩm không đổi)

**Chạy trên:** code + test viết được ở cả hai máy; **bất biến A0 cần Arch** (dense thật + Qdrant).

**Status:** ready-for-agent

## Comments
