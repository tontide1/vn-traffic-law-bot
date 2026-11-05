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

- [x] `--pool` có trong `--help` và đi vào `config_hash` (hash phủ mọi field trừ `name`); cờ cũ giữ nguyên hành vi
- [x] Test: `--pool 20` ra đúng `config_hash`/số như trước khi thêm cờ (kiểm ở dev, không đụng gold)
- [x] Bảng 3 cấu hình × 3 pool: Recall@10, Δ, p50/p95 bước truy hồi, $/1.000 câu → Comments kèm ngày + máy
- [x] Có câu mô tả đường cong bằng số (ΔRecall mỗi 100 ms), không chỉ bảng thô
- [x] Không chạy gold trong ticket này

**Chạy trên:** code + test ở cả hai máy; số phải chạy trên Arch (dense/rerank thật).

**Status:** done (03–04/11/2026 — xem Comments)

## Comments

### 04/11/2026 — lưới chạy xong trên Arch (dev 255 câu tính điểm, Bản corpus `2026-10-08@bfc575b04422`)

Code: commit `8fa8d06` (cờ `--pool`, 0 = theo cấu hình). Lưới chạy bằng `nohup bash artifacts/p6-pool/chay.sh` từ
00:50 tới **06:07** (liền mạch trước khi tắt máy), phân tích bằng `artifacts/p6-pool/phan-tich.py`. 9 tệp JSON, mỗi tệp
255 câu. **`config_hash` của pool=20 trùng khít hash đã đăng ký** (`b2 da7cd78817744376`, `b2r1 8ce2df7b5d3ed317`,
`b2r2 7416d353915ee480`) ⇒ thêm cờ không đổi số cũ.

| cấu hình | pool | R@5 | R@10 | MRR | ΔR@10 so pool 20 (CI95, p) | p50 | p95 |
|---|---|---|---|---|---|---|---|
| `b2` | 20 | 0,3725 | 0,4667 | 0,3149 | — | 125 ms | 248 ms |
| `b2` | 50 | 0,3431 | 0,4196 | 0,3056 | **−0,0471 [−0,0765; −0,0216] p=0,000** | 127 ms | 252 ms |
| `b2` | 100 | 0,3529 | 0,4176 | 0,3040 | **−0,0490 [−0,0824; −0,0176] p=0,003** | 129 ms | 251 ms |
| `b2r1` | 20 | 0,4627 | 0,5255 | 0,3987 | — | 11 147 ms | 25 249 ms |
| `b2r1` | 50 | 0,4608 | 0,5059 | 0,3986 | −0,0196 [−0,0451; +0,0039] p=0,126 | 10 981 ms | 21 638 ms |
| `b2r1` | 100 | 0,4490 | 0,5000 | 0,3877 | −0,0255 [−0,0627; +0,0137] p=0,224 | 10 986 ms | 21 672 ms |
| `b2r2` | 20 | 0,4118 | 0,4882 | 0,3529 | — | 10 963 ms | 21 265 ms |
| `b2r2` | 50 | 0,4176 | 0,4882 | 0,3566 | +0,0000 [−0,0216; +0,0216] p=1,000 | 10 996 ms | 21 621 ms |
| `b2r2` | 100 | 0,4020 | 0,4784 | 0,3512 | −0,0098 [−0,0471; +0,0275] p=0,630 | 10 984 ms | 21 639 ms |

**$/1.000 câu = 0** cho cả ba hàng: chỉ BM25 + dense + rerank cục bộ, không gọi LLM.

**Đường cong (câu trả lời cho RQ2):** độ dốc **âm ở `b2`** (−0,047 và −0,049 điểm, cả hai p < 0,01) và **phẳng** ở hai
hàng rerank (CI đều chứa 0). Nghĩa là mở rộng pool hybrid **không mua được Recall@10 nào**: `b2` còn mất ~4,8 điểm, hai
hàng rerank đứng yên trong nhiễu. ΔRecall trên 100 ms không tính được có ý nghĩa vì **thời gian gần như không đổi**
(p50 +1,1 % ở `b2`; hai hàng rerank p50 còn *giảm* 1–2 %) — rerank chấm cố định `--rerank-candidates 20`
(`retriever.py:328`), nên pool hybrid không nằm trên đường chi phí của rerank. Muốn nói "bao nhiêu Recall mỗi 100 ms" thì
biến thời gian phải là `--rerank-candidates`, không phải `pool`.

**Cơ chế (đọc code, không suy đoán):** `_step_bm25`/`_step_dense` lấy `depth = max(budget, pool)` ứng viên **mỗi phần**
(`retriever.py:332`), `_step_rrf` fuse **toàn bộ** các bảng `per_part` rồi mới cắt hạn mức mỗi phần `ceil(N/số phần)`
(`retriever.py:455-470`). Pool lớn nhét thêm ứng viên yếu vào cùng một phép fuse, nên chunk hạng thấp của một nguồn có
thể nhảy lên trước chunk mà cả hai nguồn đều xếp hạng khá — Recall@10 giảm trong khi ứng viên vẫn còn trong pool.

**Giới hạn:** (1) dev set tổng hợp, không phải gold; (2) một lượt mỗi điểm — không lặp lại để tách nhiễu độ trễ (số độ
trễ chỉ dùng để nói "không tăng", không dùng để so chính xác); (3) hàng `b2r2` dùng `checkpoint-4500` qua
`--r2-weights`, đúng cấu hình đã đăng ký; (4) máy chạy liền 5,3 giờ, không chạy việc khác trong lúc đo (một process
Python khác không dùng GPU/Qdrant có chạy — chấp nhận vì độ trễ chỉ là số phụ).

### 06/11/2026 — đính chính p50 (QA ticket 10 bắt)

Câu ở mục *Đường cong* phía trên — "p50 +1,1 % ở `b2`; hai hàng rerank p50 còn *giảm* 1–2 %" — **sai cả hai vế**. Số p50 tính
lại bằng đúng hàm `pct` của `artifacts/p6-pool/phan-tich.py` trên 255 câu (SA tính lại 06/11/2026 từ
`artifacts/p6-pool/*.json`, thuần Python — không chạy lưới, không GPU/Qdrant):

| cấu hình | p50 pool 20 | p50 pool 50 | p50 pool 100 | Δ so pool 20 |
|---|---:|---:|---:|---|
| `b2` | 125,1 ms | 127,1 ms | 129,4 ms | **+1,6 % / +3,5 %** |
| `b2r1` | 11 146,5 ms | 10 981,4 ms | 10 986,4 ms | −1,5 % / −1,4 % |
| `b2r2` | 10 962,7 ms | 10 996,2 ms | 10 983,7 ms | **+0,3 % / +0,2 %** |

Câu đúng: **|Δp50| ≤ 3,5 % ở mọi hàng**; `b2` **tăng** 1,6–3,5 %, `b2r1` giảm ~1,5 %, còn `b2r2` **tăng** nhẹ (±0,3 %) —
không có hàng rerank nào "giảm 1–2 %". **Mean** thì **giảm** nhiều hơn (`b2` −5,1 %, `b2r1` −9,5 %, `b2r2` −0,6 %), nhưng bảng
này đọc theo **p50**; không lẫn p50 với mean.

**Kết luận của ticket không đổi:** độ trễ gần như không đổi theo pool, nên "bao nhiêu Recall mỗi 100 ms" vẫn không tính được
trên trục `--pool`; trục thời gian đúng vẫn là `--rerank-candidates` (ticket 10). Đính chính chỉ sửa một câu chữ ở mục
*Đường cong* (không phải số của bảng kết quả) ⇒ **không mở lại ticket**, không chạy lại lưới, phần cũ ở trên giữ nguyên làm
lịch sử.
