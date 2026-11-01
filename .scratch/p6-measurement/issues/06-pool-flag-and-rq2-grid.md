# 06: Cờ `--pool` và lưới pool 20/50/100 cho RQ2

**What to build:** thêm cờ `--pool` vào `scripts/eval_retrieval.py` rồi chạy lưới pool cho ba cấu hình, để RQ2 ra **đường cong**
chứ không phải một điểm (`PLAN.md:10`).

- **Code:** `VariantConfig.pool` đã có (mặc định 20, `retriever.py:163,175`) nhưng chưa có cờ CLI. Thêm `--pool` (truyền vào
  `VariantConfig`); `--rerank-candidates` đã có sẵn (P0 đã đo 12/20/50) nên **không** thêm cờ mới cho nó. (PLAN.md:48 gọi lớp
  này là `RetrievalConfig` — sai, lớp thật tên `VariantConfig`.)
- **Lưới:** pool ∈ **{20, 50, 100}** cho: không rerank (`b2`), `b2r1` (AITeamVN gốc), `b2r2` (checkpoint-4500).
- **Báo mỗi điểm:** Recall@10, Δ so điểm pool-20 cùng cấu hình, p50/p95 độ trễ **bước truy hồi** (không phải cả lượt), và
  **$/1.000 câu** — ba cấu hình này **không gọi LLM** nên chi phí là **0 USD**; ghi rõ chứ không bỏ trống ô, để hàng RJ sau này so
  được cùng đơn vị.
- **Đường cong:** đọc ΔRecall theo mỗi 100 ms tăng thêm, không chỉ so hai đầu.
- **Hàng RJ** là ticket 07, không làm ở đây.

**Đọc trước:** `PLAN.md:10` (phát biểu RQ2 + lưới 20/50/100), ADR-0018 (pool mặc định, RRF k=60), ADR-0019, ADR-0020,
ADR-0026; `retrieval/retriever.py`, `scripts/eval_retrieval.py`.

**Tiêu chí:**

- [ ] `--pool` có trong `--help` và đi vào `config_hash` (hash phủ mọi field trừ `name`); cờ cũ giữ nguyên hành vi
- [ ] Test: `--pool 20` ra đúng `config_hash`/số như trước khi thêm cờ (kiểm ở dev, không đụng gold)
- [ ] Bảng 3 cấu hình × 3 pool: Recall@10, Δ, p50/p95 bước truy hồi, $/1.000 câu → Comments kèm ngày + máy
- [ ] Có câu mô tả đường cong bằng số (ΔRecall mỗi 100 ms), không chỉ bảng thô
- [ ] Không chạy gold trong ticket này

**Chạy trên:** code + test ở cả hai máy; số phải chạy trên Arch (dense/rerank thật).

**Status:** ready-for-agent

## Comments
