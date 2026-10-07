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

**Status:** ready-for-agent

- [ ] Collection tạo được qua docker compose (`qdrant`), cosine 1024 chiều; số điểm bằng số chunk của các đơn vị `index=true` trừ provision bị bãi bỏ
- [ ] Nạp lại lần hai không tạo bản trùng (số điểm không đổi) và không đổi payload khi chunk không đổi
- [ ] Payload đủ các trường nêu trên; mã Bản corpus có trong payload
- [ ] Truy vấn thử: ít nhất 10 câu hỏi (cùng bộ với ticket 18) trả về chunk đúng trong top 5, đối chiếu nguồn và ghi vào `## Comments`; so sánh với BM25 trên cùng câu
- [ ] Ghi vào `## Comments`: kết luận về `max_seq_length` (kèm nguồn), peak VRAM khi nhúng, thời gian nhúng toàn corpus, độ trễ rerank đo lại với chunk thật
- [ ] Test tích hợp chạy được với docker compose, đánh dấu riêng để không chạy trên Ubuntu; `ruff check` sạch

## Comments
