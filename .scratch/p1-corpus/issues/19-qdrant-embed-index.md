# 19: Nhúng chunk và index vào Qdrant

**What to build:** Nhúng toàn bộ chunk bằng `AITeamVN/Vietnamese_Embedding` (fp16, `max_len` 1024 theo ADR-0016 và P0-08) và nạp vào **một collection Qdrant** (cosine, 1024 chiều), để chạy được dòng **B1** (dense) và **B2** (hybrid RRF) của bảng ablation. Cùng các quy tắc áp trạng thái hiệu lực như ticket 18 (provision bị bãi bỏ không index).

- **Điểm id** là `uuid5` sinh từ ID chunk, để nạp lại **idempotent** (không tạo bản trùng).
- **Payload**: `provision_id`, `doc_id`, văn bản chunk, kind, trạng thái, id Khoản cha, `part`, mã Bản corpus.
- Tra tài liệu `qdrant-client` và `sentence-transformers` **bằng `ctx7`** theo phiên bản được pin trước khi viết code; không dựa vào trí nhớ. Thư viện nhúng chỉ nằm trong nhóm tùy chọn cho Arch.
- **Đối chiếu `max_seq_length`**: cấu hình trong repo model ghi 8192, ghi chú P0-08 chép 2048 từ model card; đọc nguồn và ghi lại kết luận kèm nguồn.
- **Đo lại độ trễ rerank** với chunk thật (trung vị khoảng 240 token, p90 khoảng 400); P0-08 chỉ đo câu ngắn (rerank 20 ứng viên mất 5,3 giây, fp16, 1660S). Báo nếu vượt ngân sách và đề xuất giảm ứng viên hoặc điều chỉnh trần.

**Việc nặng: chỉ chạy trên máy Arch** (GPU GTX 1660S, AGENTS.md). Agent trên Ubuntu viết code và test bằng fixture nhỏ (không GPU); bạn chạy bước nhúng đủ một lần trên Arch (hoặc chuyển pane sang Arch).

**Đọc trước:** `.scratch/p1-corpus/spec.md`, ADR-0005, ADR-0016, ADR-0003, `.scratch/p0-bootstrap/issues/08-vram-embedding-reranker.md`, `docker-compose.yml`.

**Blocked by:** 16, 17.

**Status:** done (08/10/2026; đóng theo HANDOFF §3, xem `## Comments`)

- [x] Collection tạo được qua docker compose (`qdrant`), cosine 1024 chiều; số điểm bằng số chunk của các đơn vị `index=true` trừ provision bị bãi bỏ
- [x] Nạp lại lần hai không tạo bản trùng (số điểm không đổi) và không đổi payload khi chunk không đổi
- [x] Payload đủ các trường nêu trên; mã Bản corpus có trong payload
- [ ] Truy vấn thử: ít nhất 10 câu hỏi (cùng bộ với ticket 18) trả về chunk đúng trong top 5, đối chiếu nguồn và ghi vào `## Comments`; so sánh với BM25 trên cùng câu
- [x] Ghi vào `## Comments`: kết luận về `max_seq_length` (kèm nguồn), peak VRAM khi nhúng, thời gian nhúng toàn corpus, độ trễ rerank đo lại với chunk thật
- [x] Test tích hợp chạy được với docker compose, đánh dấu riêng để không chạy trên Ubuntu; `ruff check` sạch

## Comments

### Đồng bộ trạng thái (08/10/2026, Ubuntu)

Ticket đã xong theo HANDOFF §3 (kiến trúc sư kiểm độc lập trên Arch); dòng Status cũ `ready-for-agent` là lỗi thời nên đã đổi. Khi đồng bộ chỉ tích ô mà chính `## Comments` (hoặc tài liệu được dẫn) có bằng chứng; `ruff check .` sạch được kiểm lại ngày 08/10/2026 trên Ubuntu (mã nguồn = HEAD `5b75249`). Đã tích: ô 1, 2, 3, 5 và 6 (test `integration` có đánh dấu; suite Arch ở HANDOFF §5: 635 passed, chỉ 2 test smoke CLI của harness đỏ vì nguyên nhân khác, xem HANDOFF §5). Còn trống: ô 4 (14 truy vấn dense vs BM25 mới ghi so top-1; chưa ghi top-5 từng câu và đối chiếu nguồn).

- **Nghiên cứu model nhúng (08/10/2026; omp tra, tôi tự tải lại model card, `sentence_bert_config.json`, `1_Pooling/config.json`, `modules.json` để kiểm; không tải trọng số):** `AITeamVN/Vietnamese_Embedding` là **BGE-M3 fine-tune** (base XLM-R-large; ~300k triplet tiếng Việt; Apache-2.0). (1) **Không tách từ**: ví dụ duy nhất của model card dùng chữ thô (`model.encode(["Trí tuệ nhân tạo là gì", …])`), tokenizer là XLM-R SentencePiece; chunk đưa **chữ thô** vào model, đừng thêm pyvi/underthesea (dấu `_` lệch phân phối train); số token đo bằng `tokenizer.json` của model (ticket 10) là đúng đầu vào thật. (2) **`max_seq_length`: trần đã train/khuyên dùng là 2048** (model card: "trained with a maximum sequence length of 2048", ví dụ `model.max_seq_length = 2048`; `_name_or_path` ghi `bge_vi_2048`); **8192** ở `sentence_bert_config.json`, `model_max_length` và `max_position_embeddings` 8194 là di sản nguyên từ BGE-M3 gốc, không phải năng lực tác giả đã đo. Khi nạp bằng sentence-transformers phải **đặt tường minh `max_seq_length = 2048`** (mặc định đọc 8192); trần chunk hiện tại 512/768/`max_len` 1024 nằm gọn dưới 2048; nếu sau này nâng trần chunk thì mốc phải kiểm là 2048, không phải 8192. (3) **Không có tiền tố/instruction** cho query hay passage; pooling **CLS**, rồi **Normalize L2** (modules: Transformer → Pooling → Normalize); dot == cosine; **1024 chiều**; chỉ dense (không sparse/ColBERT trong gói sentence-transformers). Qdrant: cosine, 1024 chiều, không cần multi-vector. (4) Số liệu tác giả tự báo trên **Legal Zalo 2021** (không train trên đó): Acc@1 0.7274, MRR@10 0.8181; BGE-M3 gốc 0.5682/0.6822; BKAI bi-encoder 0.7109/0.7951 (VN-MTEB là dịch máy đa domain, không dùng suy ra pháp luật). Chỉ là dữ kiện, chưa phải quyết định chọn model; ablation của dự án vẫn quyết. Báo cáo đầy đủ của omp: `/tmp/omp/embedding-model-research.md` (không commit).

### Đã làm + kiểm độc lập (08/10/2026, pi viết, kiến trúc sư kiểm)

Mô-đun `src/traffic_law_chatbot/retrieval/embed_index.py` (`index`/`search`/`report`/`rerank`) + CLI; **không chép
lại luật trạng thái**: gọi thẳng `chunk_index.apply_status` của ticket 18. Collection `traffic_law_chunks`
(cosine, 1024 chiều) nạp lên `docker compose` service `qdrant` (server v1.19.2) — **3.190 điểm = đúng 3.190 chunk
của ticket 18**; điểm id = `uuid5(NAMESPACE, chunk_id)` nên nạp lại **idempotent** (lần 2: số điểm không đổi,
payload không đổi). Payload: `provision_id`, `doc_id`, `text`, `kind`, `status`, `clause_id`, `part`,
`corpus` = `2026-10-08@bfc575b04422`, `via` (chỉ khi bị sửa đổi).

**Kiểm độc lập của kiến trúc sư** (không dùng script của pi): truy vấn trực tiếp Qdrant → `points_count 3190`,
`size 1024`, `distance Cosine`; tự dựng lại 3.190 chunk từ Bản corpus chốt + `apply_status` rồi **tính lại
`uuid5`** cho 4 chunk (2 ca `bi_sua_doi`, 2 ca sống) → **cả 4 id khớp điểm đã lưu**, `text` khớp tuyệt đối,
`bi_sua_doi` có `via` còn chunk sống thì không (418 chunk có `via`). Test `pytest tests/test_embed_index.py
-m "not integration"` → 3 passed.

**Đo trên máy này (GTX 1660 SUPER, fp16, batch 32):** nhúng 3.190 chunk **830–849 giây** (~3,8 chunk/s),
**peak VRAM 1.714 MB**; rerank 20 ứng viên chunk thật **9,85 giây trung vị** (0,49 s/ứng viên), peak 2.484 MB —
chậm ~1,9× so với 5,3 s của P0-08 (đo bằng câu ngắn), đề xuất giảm số ứng viên khi tune, **không tối ưu sớm**.
`max_seq_length` đặt tường minh **2048** (model card đã train 2048; config 8192 là di sản BGE-M3 — kiểm tại runtime
thấy mặc định đọc 8192 nên việc đặt tường minh là bắt buộc). Pooling CLS + Normalize L2 (norm đo 1.00028, dim 1024).

**14 truy vấn dense vs BM25** (cùng bộ của ticket 18): top-1 **chỉ dense 7 câu**, **chỉ BM25 1 câu**, trùng 6 câu.
Dense thắng rõ ở câu diễn đạt tự nhiên: *"trình tự thủ tục cấp lại giấy phép lái xe bị mất"* → `94/2026 Điều29`
+ `12/2025 Điều21/25`, **0/5 trùng BM25** (BM25 xếp nhầm `47/2024 Điều15` là cấp lại giấy chứng nhận kiểm định);
*"trình tự giải quyết tai nạn giao thông đường bộ"* → 5/5 chunk của 72/2024 + 73/2024, không trùng BM25. BM25 vẫn
hơn ở câu có cụm pháp lý đặc thù (số hiệu, "tốc độ khai thác tối đa trên đường cao tốc").

**Pin + tài liệu:** torch 2.14.1(+cu130), sentence-transformers 6.1.0, transformers 5.18.0, qdrant-client 1.19.1,
**sentencepiece 0.2.2** — gói này *bắt buộc* cho reranker (repo reranker chỉ có `sentencepiece.bpe.model`; thiếu thì
transformers rơi sang TikToken extractor và nổ `Error parsing line b'\x0e'`). Đã tra docs qua ctx7 theo đúng pin.
