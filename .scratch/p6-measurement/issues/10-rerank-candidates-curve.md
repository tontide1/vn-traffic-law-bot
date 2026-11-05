# 10: Đường cong `--rerank-candidates` 10/20/50 cho RQ2 (đăng ký trước)

**What to build:** chạy lưới **`--rerank-candidates` ∈ {10, 20, 50}** cho hai cấu hình rerank **`b2r1`** và **`b2r2`** trên
**dev hợp nhất 6 tệp** (255 câu tính điểm), để RQ2 có **đường cong theo thời gian** thật — trục thời gian đúng là
`--rerank-candidates`, không phải `--pool`.

- **Vì sao không phải `--pool`:** lưới pool đã chạy xong và cho thấy mở pool **không tăng** Recall@10 (bảng ticket 06), còn
  độ trễ **gần như không đổi**. Số p50 **SA tính lại 06/11/2026** từ `artifacts/p6-pool/*.json` bằng đúng hàm `pct` của
  `artifacts/p6-pool/phan-tich.py` trên 255 câu: `b2` 125,1 → 127,1 → 129,4 ms (**+1,6 % / +3,5 %**); `b2r1` 11 146,5 →
  10 981,4 → 10 986,4 ms (−1,5 % / −1,4 %); `b2r2` 10 962,7 → 10 996,2 → 10 983,7 ms (**+0,3 % / +0,2 %**, tức **tăng** nhẹ
  chứ không giảm). Ở **cả ba hàng |Δp50| ≤ 3,5 %** ⇒ ΔRecall/100 ms **không tính được** trên trục `--pool`
  (`.scratch/p6-measurement/issues/06-pool-flag-and-rq2-grid.md`, mục đính chính 06/11/2026). Rerank mới là chỗ có chi phí
  biên. (Mean thì **giảm** nhiều hơn — `b2` −5,1 %, `b2r1` −9,5 %, `b2r2` −0,6 % — nhưng kết luận đọc theo p50, không lẫn
  p50 với mean.)
- **Lưới:** `{b2r1, b2r2} × {10, 20, 50}` = **6 lượt**, mỗi lượt một lần chạy `scripts/eval_retrieval.py`.
- **Dev hợp nhất 6 tệp** (`G6`, đúng biến của lưới pool): `docs/gold/devset-v1.jsonl`, `-colloquial`, `-compound`, `-llm`,
  `-llm-addr`, `-llm-ref` → 256 câu nạp, **255 câu tính điểm** (1 gold không thể trúng bị loại đúng ADR-0013 addendum).
- **`--k 5,10` ⇒ N = 10** (ADR-0018). **Không chạy gold** (ADR-0009).
- **Không thêm cờ, không sửa `src/`, không sửa `scripts/`.** Chỉ dùng cờ đã có: `--rerank-candidates`, `--pool` (không
  truyền), `--out`, `--baseline`, `--bootstrap`, `--r2-weights`, `--variant`.
- **Cơ chế (đọc code, không suy đoán):** `rerank_pool` tách khỏi N; bước chấm lấy `group[: rerank_pool]` ứng viên của từng
  phần rồi gộp lại theo hạn mức (`retriever.py:529`, `:558-563`) ⇒ tăng `rerank_pool` là tăng **số cặp (câu, chunk)** phải
  chấm — chi phí GPU tăng, thứ tự cuối đổi. Ứng viên của mỗi phần là **cả** danh sách đã fuse
  (`retriever.py:472` không cắt về `budget`), nên rerank có nhiều hơn N ứng viên để chấm.

**Đọc trước:** `PLAN.md:10` (phát biểu RQ2), ADR-0018, ADR-0019, ADR-0009, ADR-0013 (addendum 04/11/2026);
`src/traffic_law_chatbot/retrieval/retriever.py:202-210` (`config_hash`), `:332`, `:402`, `:472`, `:510-564`;
`scripts/eval_retrieval.py:204` (chỗ `replace(...)` đổi `rerank_pool`), `:241-247` (`latency_ms`), `:402-411` (cờ), `:521-528`
(chỗ dựng `overrides`), `:567-585` (payload `--out`); ticket 05 (khuôn đăng ký trước) và ticket 06 (mốc pool-20).

## Đăng ký trước — ghi **trước** khi có số, **không sửa sau**

### 1. Sáu điểm của lưới, `config_hash` dự kiến

Tính bằng snippet **không cần GPU/Qdrant** (đúng như đăng ký), rồi đối chiếu với đường đi của cờ `--rerank-candidates`
→ `rerank_pool` mà harness thật dùng (`scripts/eval_retrieval.py:204`):

```bash
uv run python - <<'PY'
import dataclasses
from traffic_law_chatbot.retrieval.retriever import VARIANTS

for name in ("b2r1", "b2r2"):
    for rc in (10, 20, 50):
        print(name, rc, dataclasses.replace(
            VARIANTS[name], budget=10, rerank_pool=rc,
            r2_weights="artifacts/reranker/checkpoint-4500",
        ).config_hash)   # mỗi tệp `--out` phải ghi đúng hash này
PY
```

| cấu hình | `--rerank-candidates` | `rerank_pool` | `r2_weights` | `config_hash` dự kiến | tệp `--out` |
|---|---:|---:|---|---|---|
| `b2r1` | 10 | 10 | `checkpoint-4500` | `6a163fbe7d364237` | `artifacts/p6-curve/b2r1-rc10.json` |
| `b2r1` | 20 | 20 | `checkpoint-4500` | `8ce2df7b5d3ed317` | `artifacts/p6-curve/b2r1-rc20.json` |
| `b2r1` | 50 | 50 | `checkpoint-4500` | `1b098a766f02e1de` | `artifacts/p6-curve/b2r1-rc50.json` |
| `b2r2` | 10 | 10 | `checkpoint-4500` | `7e697e1db00d72ea` | `artifacts/p6-curve/b2r2-rc10.json` |
| `b2r2` | 20 | 20 | `checkpoint-4500` | `7416d353915ee480` | `artifacts/p6-curve/b2r2-rc20.json` |
| `b2r2` | 50 | 50 | `checkpoint-4500` | `bebf982732bc83b7` | `artifacts/p6-curve/b2r2-rc50.json` |

- **Hash có phân biệt 6 điểm** (6 giá trị khác nhau) — không có phát hiện bất thường ở bước này.
- **Mốc kiểm tính đúng của snippet:** hai hash `rc=20` **trùng khít** hash đã đăng ký và đã chạy ở lưới pool-20
  (`8ce2df7b5d3ed317` cho `b2r1`, `7416d353915ee480` cho `b2r2`, ticket 06) ⇒ snippet mô tả đúng cấu hình thật.
- **Ghi chú `--r2-weights`:** với `b2r2` cờ này là **no-op** (mặc định của biến thể đã là `checkpoint-4500`,
  `retriever.py:1372-1378`); với `b2r1` nó **đổi hash** (`8975fe7f9a105796` → `8ce2df7b5d3ed317`) và vẫn phải truyền, vì
  lưới pool đã chạy đúng như vậy — giữ nguyên để hai lưới so được với nhau.

### 2. Metric báo cho mỗi ô

- **Chất lượng:** Recall@5, Recall@10, MRR, nDCG@10 (đơn vị provision, `k` chunk đầu, ADR-0003/ADR-0013 — do harness sẵn có).
- **Độ trễ:** **p50 và p95 của cả lượt truy hồi**, tính trên `latency_ms[<cfg>]` của tệp `--out` = tổng `ms` các bước trong
  vết (`scripts/eval_retrieval.py:241-247`), **không** phải riêng bước `rerank`. Phân vị theo đúng hàm `pct` đã dùng cho
  ticket 06 (`artifacts/p6-pool/phan-tich.py`), để hai bảng cùng cách tính.
- **Chi phí:** **$0** cho cả 6 ô — BM25 + dense + rerank cục bộ, **không gọi LLM/API**. Cột `$/1.000 câu` trong Bảng 1 (mục 4)
  ghi `0` ở cả sáu hàng, không để trống.
- **Khác `TODO.md:34` — ghi rõ để không thành sửa lặng lẽ:** trước 06/11 `TODO.md:34` ghi "p50/p95 **bước rerank**", ticket này đăng ký
  **p50/p95 cả lượt truy hồi**. Lý do: `--out` chỉ có `latency_ms` **cả lượt**, không lưu `steps` (nợ ở mục *Chưa kiểm /
  còn nợ*), nên đây là lựa chọn khả thi duy nhất; và rerank chiếm ~99 % p50 (11 146 ms so 125 ms của `b2` cùng pool) nên
  kết luận không đổi. Chủ dự án đã sửa câu chữ `TODO.md:34` cho khớp — đăng ký ở đây giữ **cả lượt**, **không** đổi lại
  thành "bước rerank".

### 3. Định nghĩa "ΔRecall@10 trên mỗi 100 ms" (chốt trước, không đổi sau)

- **Mốc** = điểm **`rc = 20` cùng cấu hình** (không phải `rc=10`, không phải `b2`).
- **ΔRecall@10** = Δ trung bình **theo từng câu**, paired bootstrap **1.000 mẫu**, CI 95 % — đúng `eval.paired_bootstrap`
  qua `scripts/compare_arms.py`. Kèm `p`.
- **Δ độ trễ** = `p50(rc) − p50(rc=20)`, cả hai là **p50 của cả lượt**, đơn vị ms.
- **Độ dốc:** `ΔRecall@10 mỗi 100 ms = 100 × ΔRecall@10 / Δp50(ms)`, tính **hai lần** cho mỗi cấu hình
  (10 so 20, 50 so 20). Dấu theo đúng dấu của Δ (âm = trả giá thời gian mà mất Recall).
- **Luật đọc (chốt trước, ngưỡng cố định — người viết Comments **không** được tự đặt ngưỡng sau khi thấy số):**
  - `|Δp50| < 100 ms` ⇒ **không in độ dốc**; ô ghi nhãn **`độ trễ không tách được`**.
  - Nếu **đồng thời** là cặp `rc=50` **và** `|Δp50| < 100 ms` ⇒ in thêm nhãn **`trần là pool`** (ứng viên bị chặn bởi pool
    20/nguồn — `retriever.py:332`, `:402`, `:472`); **không** được viết "50 ứng viên không giúp gì".
  - CI 95 % của ΔRecall@10 **chứa 0** ⇒ ô ghi nhãn **`trong nhiễu`**; **ô chỉ ghi nhãn, không ghi số**. Muốn nêu số thì để
    trong ngoặc với chữ "chỉ để tham khảo", không dùng để kết luận.
  - **Thứ tự khi nhiều luật cùng bắn:** in `trần là pool` trước, rồi `độ trễ không tách được`, rồi `trong nhiễu`; chỉ khi
    **không** luật nào bắn mới in số độ dốc.
  - Cấm nội suy giữa hai điểm; đường cong chỉ gồm 3 điểm.

### 4. Cách trình bày 6 ô

- **Bảng 1 (bảng chính, 6 hàng):**
  `cấu hình | rc | R@5 | R@10 | MRR | nDCG@10 | ΔR@10 [CI95] | p | p50 | p95 | Δp50 | ΔR@10/100 ms | $/1.000 câu`.
  Hai hàng `rc=20` là mốc (ô Δ ghi "mốc") và **không** áp luật đọc ở mục 3; cột `$/1.000 câu` = **0** ở cả sáu hàng (mục 2). p50/p95 lấy từ khoá
  `latency_ms[<cfg>]`, **không** phải `per_question`; ghi cạnh bảng `questions` 256 / `questions_scored` 255 /
  `excluded_unretrievable` (1 câu) để chứng minh cùng mẫu số.
- **Bảng 2 (ma trận Δ, 2 cấu hình × 2 phép so):** chỉ Δ + CI + p, để đọc nhanh chỗ nào ngoài nhiễu.
- **3 câu kết luận bằng số**, mỗi cấu hình một câu (đường cong dốc lên / phẳng / dốc xuống, kèm con số + CI), cộng một câu
  trả lời thẳng RQ2: "bao nhiêu Recall@10 mỗi 100 ms" (hoặc "không đọc được vì Δ nằm trong nhiễu").
- **Cổng mốc bắt buộc trước khi đọc bất kỳ số nào:** hàng `rc=20` phải trùng **từng bit** với
  `artifacts/p6-pool/{b2r1,b2r2}-pool20.json` ở `results` + `per_question` (trừ `latency_ms`), vì hash đã trùng. Lệch ⇒
  **dừng**, báo, không đọc số. Mốc tham chiếu: `b2r1` R@5 0,4627 / R@10 0,5255 / MRR 0,3987 / nDCG@10 0,4133;
  `b2r2` 0,4118 / 0,4882 / 0,3529 / 0,3696 (255 câu, Bản corpus `2026-10-08@bfc575b04422`).

### 5. Ước thời gian (ghi trước)

Chi phí biên của rerank đo được từ chính lưới pool-20: `b2` (không rerank) p50 **125 ms**/câu, `b2r1` (chấm 20 ứng viên) p50
**11 147 ms**/câu ⇒ rerank 20 ứng viên ≈ **11 021 ms** ⇒ **≈ 551 ms/ứng viên — là CẬN TRÊN** của chi phí biên thật: `rerank_pool`
cắt theo **từng phần** (`retriever.py:529`), nên số cặp/câu ở câu nhiều phần **≥ 20** ⇒ ms/ứng viên thật **≤ 551**, tức ước
`rc=50` (và tổng) nghiêng về **đắt hơn thực tế**. Đồng thời giả định **tuyến tính theo số ứng viên** (giả định, không phải số
đo — máy chỉ có một điểm đo ở rc=20):

| `--rerank-candidates` | ước s/câu | ước một lượt (255 câu, chỉ thời gian chạy) | ước theo wall-clock của lưới pool |
|---:|---:|---:|---:|
| 10 | ≈ 5,6 s | ≈ 24 phút | ≈ 29 phút |
| 20 | ≈ 11,1 s | ≈ 47 phút | ≈ 57 phút |
| 50 | ≈ 27,7 s | ≈ 118 phút | ≈ 140 phút |

- Con số theo yêu cầu: **6 lượt × 47 phút = 282 phút ≈ 4,7 giờ** — nhưng đó là trường hợp **mọi điểm đều rẻ như `rc=20`**,
  không đúng: `rc=50` chấm gấp ~2,5 lần số cặp.
- **Ước thật: một cấu hình ≈ 3,2 giờ (chỉ thời gian chạy) / ≈ 3,8 giờ wall-clock; cả 6 lượt ≈ 6,3 giờ / ≈ 7,5 giờ.**
  Hệ số wall-clock **1,196** lấy từ lượt `rc=20` thật (`artifacts/p6-pool/run.log`: `00:53:29 → 01:50:08` = 3 399 s so với
  2 842 s thời gian chạy; trung bình 13,3 s/câu) — **đã gồm** nạp model và đọc/ghi, **không** cộng thêm gì. Nếu coi phần dôi
  là **cố định** 9,3 phút/lượt thì tổng 6 lượt là **7,2 giờ**; khoảng hợp lý **7,2–7,5 giờ**, ticket chọn đầu trên.
- **Chênh với ước ban đầu ở `TODO.md` (~5 h GPU, đã sửa thành 6,3 / 7,5 h ở `TODO.md:37`)**: ước này cao hơn vì `rc=50` — xem mục *Đã chốt 06/11/2026*.

### 6. Điều kiện chạy (ghi trước)

Máy **Arch (Omarchy)**, Qdrant healthy, GPU rảnh, **không chạy job GPU nào khác** trong lúc đo; chạy liền một mạch bằng
`nohup`, ghi `artifacts/p6-curve/run.log` (như `artifacts/p6-pool/run.log`). Nếu một lượt bị ngắt (mất điện/tắt máy) thì **chạy
lại đúng lượt đó**, ghi lý do vào Comments; không đổi tham số.

## Lệnh chạy (tái lập được)

```bash
cd /home/tontide1/coding/vn-traffic-law-bot
OUT=artifacts/p6-curve
mkdir -p "$OUT"
G6="docs/gold/devset-v1.jsonl,docs/gold/devset-v1-colloquial.jsonl,docs/gold/devset-v1-compound.jsonl,docs/gold/devset-v1-llm.jsonl,docs/gold/devset-v1-llm-addr.jsonl,docs/gold/devset-v1-llm-ref.jsonl"
for cfg in b2r1 b2r2; do
  for rc in 10 20 50; do
    echo "--- $cfg rc=$rc ($(date +%H:%M:%S))"
    uv run python scripts/eval_retrieval.py --gold "$G6" --variant "$cfg" \
      --k 5,10 --bootstrap 1000 --baseline "$cfg" \
      --r2-weights artifacts/reranker/checkpoint-4500 \
      --rerank-candidates "$rc" --out "$OUT/${cfg}-rc${rc}.json"
  done
done
echo "### XONG ($(date +%H:%M:%S))"
```

`--pool` **không** truyền (giữ mặc định của biến thể = 20/nguồn) — đây là đăng ký, không phải tuỳ chọn. Khối lệnh này phải
nằm trong `artifacts/p6-curve/chay.sh` (như `artifacts/p6-pool/chay.sh`) và chạy `nohup ... > artifacts/p6-curve/run.log`
— xem tiêu chí *giữ log*.

**Δ + CI 95 % giữa hai điểm (paired bootstrap theo từng câu, mốc = `rc=20`):**

```bash
OUT=artifacts/p6-curve
for cfg in b2r1 b2r2; do
  uv run python scripts/compare_arms.py \
    "$cfg-rc10"="$OUT/${cfg}-rc10.json" "$cfg-rc20"="$OUT/${cfg}-rc20.json" \
    "$cfg-rc50"="$OUT/${cfg}-rc50.json" \
    --baseline "$cfg-rc20" \
    --metric recall@5 --metric recall@10 --metric mrr --metric ndcg@10 --samples 1000
done
```

`scripts/compare_arms.py` thoát mã 1 nếu mẫu số hoặc tập câu khác nhau giữa các lượt — đó là cổng kiểm, không phải lỗi.
p50/p95 lấy từ `latency_ms[<cfg>]` của từng tệp bằng hàm `pct` như `artifacts/p6-pool/phan-tich.py` (thuần Python, không
GPU).

## Tiêu chí

- [x] Ticket này **được commit trước** khi chạy lượt nào (kỷ luật `TODO.md:19`, khuôn ticket 05)
- [x] Đủ 6 tệp `artifacts/p6-curve/<cfg>-rc<n>.json`, mỗi tệp `questions_scored = 255`, cùng Bản corpus; `configs` ghi đúng
      6 hash đã đăng ký ở mục 1 (lệch ⇒ dừng)
- [x] Cổng mốc: hai hàng `rc=20` trùng từng bit `artifacts/p6-pool/{b2r1,b2r2}-pool20.json` (trừ `latency_ms`)
- [x] Bảng 1 (6 hàng, đủ metric + p50/p95 + ΔR@10 [CI95] + p + ΔR@10/100 ms + `$/1.000 câu` = 0) và Bảng 2 (ma trận Δ)
      trong Comments, kèm ngày + máy + `config_hash`; ghi cạnh bảng `questions` 256 / `questions_scored` 255 /
      `excluded_unretrievable`
- [x] Giữ `artifacts/p6-curve/chay.sh` **và** `run.log` (như lưới pool) và dán **mốc giờ đầu/cuối từng lượt** vào Comments
      — `/artifacts/` **gitignored** (`.gitignore:22`) nên bảng Comments là bằng chứng **bền duy nhất**; không có log thì
      không kiểm được "chạy liền mạch" và ước wall-clock
- [x] Câu trả lời bằng số cho "bao nhiêu Recall@10 mỗi 100 ms" ở **từng cấu hình**, hoặc nhãn "trong nhiễu"/"độ trễ không
      tách được" theo đúng luật đọc ở mục 3
- [x] Ghi rõ số ứng viên thực chấm ở `rc=50` **nếu** đọc được từ log/trace; nếu không, ghi vào *Chưa kiểm / còn nợ*
- [x] Không chạy gold, không thêm cờ, không sửa `src/`/`scripts/`, không đổi tham số sau khi thấy số
- [x] Dòng kết luận cho RQ2 ghi thẳng cái giá: p50 tăng bao nhiêu ms để đổi lấy bao nhiêu điểm Recall@10
- [x] Ba quyết định ở mục *Đã chốt 06/11/2026 (chủ dự án)* có trong ticket **trước** commit đăng ký (giữ 6 điểm; nhãn
      `rc=50` = "rerank hết ứng viên hiện có"; "không đọc được độ dốc" là câu trả lời hợp lệ)

**Chạy trên:** Arch (dense/rerank thật, Qdrant sống).

**Status:** done (06/11/2026 — 6/6 lượt liền mạch 01:05:52→06:38:57, 6 `config_hash` khớp đăng ký, cổng mốc PASS cả hai hàng
`rc=20`; bảng 1–2 và kết luận ở Comments), chờ SA commit.

## Chưa kiểm / còn nợ

- **Đã chạy xong 6 lượt** (06–07/11/2026, xem Comments): 6 hash khớp đăng ký, cổng mốc PASS, 255 câu/lượt. Hết nợ "chưa
  chạy"; 6 `config_hash` không còn là "dự kiến".
- **Vẫn chưa đọc được số ứng viên thực sự đưa vào rerank ở `rc=50`** (và `rc=10/20`): payload `--out` **không** lưu
  `steps.rerank.candidates` (`scripts/eval_retrieval.py:567-585`, chỉ có `latency_ms` là **tổng** các bước); muốn có số đó
  phải thêm instrumentation ⇒ ngoài phạm vi ticket (không sửa code). Suy ra từ độ trễ: `rc=50` chấm ≈ **35 ứng viên** trung
  bình (Δp50 +8 282 ms ÷ 551 ms/ứng viên ≈ 15 ứng viên thêm so `rc=20`) — **là suy ra, không phải số đo trực tiếp**.
- **Danh sách ứng viên của một phần là hợp** BM25 top-`pool` và dense top-`pool` (`retriever.py:332`, `:402`, `:472`), nên
  nhãn đúng cho điểm cuối là **"rerank hết ứng viên hiện có"**, và trần lý thuyết là ~40/câu một phần. Đo được: p50 `rc=50`
  chỉ gấp **1,75 lần** p50 `rc=20` (không phải 2,5 lần) ⇒ trần có tác dụng, nhưng **không** bão hoà tới mức
  `p50(rc=50) ≈ p50(rc=20)` ⇒ nhãn `trần là pool` không bắn ở lượt nào.
- **Giả định tuyến tính theo số ứng viên** (≈551 ms/ứng viên, và đó là **cận trên**) chỉ dựa trên **một** điểm đo (`rc=20`);
  batch, độ dài chunk và tranh chấp GPU có thể làm `rc=50` rẻ hơn hoặc đắt hơn ước. **Kiểm lại sau khi chạy:** Δp50 của
  `rc=50` (≈8,3 s) khớp mô hình tuyến tính với ≈15 ứng viên thêm, tức mô hình dùng được ở mức ±10 %.
- **Độ trễ một lượt mỗi điểm**, không lặp lại ⇒ chỉ đọc được "tăng/giảm rõ rệt", không đọc được chênh lệch nhỏ (giống hạn
  chế đã ghi ở ticket 06). Độ trễ **không** so được với lưới pool (p50 `rc=20` lệch 1,3 % giữa hai lượt) — chỉ so trong lưới này.
- **Dev set tổng hợp, không phải gold** — kết luận chỉ nói về dev (ADR-0009).

## Đã chốt 06/11/2026 (chủ dự án)

Ba câu trước đây còn treo đã có quyết định — ghi ở đây **trước khi có số** để người viết Comments không phải tự chọn:

1. **Giữ nguyên 6 điểm `{10, 20, 50} × {b2r1, b2r2}`**, **không** cắt `rc=50` (đó là đầu mút bão hoà của đường cong). Ước
   **≈6,3 giờ (chỉ thời gian chạy) / ≈7,2–7,5 giờ wall-clock**, cao hơn ước ban đầu (~5 h GPU, đã sửa ở `TODO.md:37`) — đã chấp nhận.
2. **Nhãn `rc=50` phải viết là "rerank hết ứng viên hiện có" (≤ ~40/câu một phần)**, **không** viết "50 ứng viên". Nếu
   `rc=50` cho cùng p50 như `rc=20` thì dùng nhãn `trần là pool` theo mục 3.
3. **Δ nằm trong nhiễu ở cả hai phía ⇒ "không đọc được độ dốc" là câu trả lời hợp lệ** cho RQ2 (cùng mẫu "không đo được"
   của P6-08 TTFT), kèm **giá p50 bằng số**; **không** chạy thêm lưới để "cứu" kết luận.

Ngoài ra, một lệch có chủ ý so với đầu việc đã duyệt: trước 06/11 `TODO.md:34` ghi "p50/p95 **bước rerank**", ticket này đăng ký
**p50/p95 cả lượt** (lý do ở mục 2) — chủ dự án đã sửa câu chữ `TODO.md:34`, không đổi đăng ký ở đây.

## Comments

### 06–07/11/2026 — lưới chạy xong: 6 lượt trên dev 255 câu (K1-2 + K1-3)

**Máy + điều kiện:** Arch/Omarchy `7.2.15-1-omarchy`, GTX 1660 SUPER (chỉ browser + VSCode giữ ~1,1 GB), Qdrant `healthz`
OK, không job GPU nào khác. Bản corpus `2026-10-08@bfc575b04422`, `questions` 256 / `questions_scored` **255** ở cả 6 lượt;
`excluded_unretrievable`: **1 câu** `devset-v1-llm-addr:4` → `151/2024/NĐ-CP:Điều25.Khoản1`, **giống nhau ở cả 6 lượt**
(cùng cách với bảng RQ4) — nhờ đó cặp `questions` 256 / `questions_scored` 255 mới đủ nghĩa: 255 = 256 − 1 gold không thể trúng.

**Chạy:** `nohup bash artifacts/p6-curve/chay.sh > artifacts/p6-curve/run.log 2>&1 &` — `chay.sh` chép **nguyên văn** khối
*Lệnh chạy* ở trên (đã `diff` lại với bản commit `bb0d912`), không `--pool`, không gold, không cờ thêm. Bắt đầu
**01:05:52**, xong **06:38:57** ⇒ **5 giờ 33 phút** (không bị ngắt lượt nào, chạy liền mạch).

| # | lượt | bắt đầu | kết thúc | thời gian |
|---:|---|---|---|---:|
| 1 | `b2r1` rc=10 | 01:06:12 | 01:32:52 | 26,7 phút |
| 2 | `b2r1` rc=20 | 01:32:52 | 02:24:40 | 51,8 phút |
| 3 | `b2r1` rc=50 | 02:24:40 | 03:53:29 | 88,8 phút |
| 4 | `b2r2` rc=10 | 03:53:29 | 04:18:29 | 25,0 phút |
| 5 | `b2r2` rc=20 | 04:18:29 | 05:10:07 | 51,6 phút |
| 6 | `b2r2` rc=50 | 05:10:07 | 06:38:57 | 88,8 phút |

Tệp: `artifacts/p6-curve/{<cfg>-rc<n>.json,chay.sh,run.log,phan-tich.py,ket-qua.txt}` (`/artifacts/` gitignored).

**`config_hash` thật — khớp 6/6 đăng ký ở mục 1:** `b2r1` rc10 `6a163fbe7d364237`, rc20 `8ce2df7b5d3ed317`, rc50
`1b098a766f02e1de`; `b2r2` rc10 `7e697e1db00d72ea`, rc20 `7416d353915ee480`, rc50 `bebf982732bc83b7`.

**CỔNG MỐC — PASS, định nghĩa SA chốt 06/11/2026, kiểm bằng `artifacts/p6-curve/phan-tich.py` (chạy TRƯỚC khi đọc số):**

> "Trùng từng bit **trên mọi khoá chung** của `results` và `per_question` (bỏ `latency_ms`), cùng tập qid; khoá thêm phải
> **đúng là khối `@0.5`** do Bước 0 sinh ra sau lượt lưới pool, và **mỗi khoá `@0.5` phải bằng đúng bản X=1,0 của nó**."

| hàng | hash | lệch khoá chung `results` | lệch `per_question` | cùng tập qid | khoá thêm | `@0.5` khác X=1,0 |
|---|---|---|---|---|---|---|
| `b2r1` rc=20 | `8ce2df7b5d3ed317` | **0/5** | **0/1275** | có (255) | 5 khoá `@0.5` | **0** |
| `b2r2` rc=20 | `7416d353915ee480` | **0/5** | **0/1275** | có (255) | 5 khoá `@0.5` | **0** |

5 khoá thêm đúng là `recall@5@0.5`, `recall@10@0.5`, `mrr@0.5`, `ndcg@10@0.5`, `max_recall@0.5`. Δ lấy từ
`eval.paired_bootstrap` (1.000 mẫu, seed như `scripts/compare_arms.py`) và **đã đối chiếu lại bằng chính lệnh đã đăng ký**
(`phan-tich.py` gọi `scripts/compare_arms.py` rồi so Δ — khớp).

#### Bảng 1 — 6 điểm (255 câu, N = 10, mốc = `rc=20` cùng cấu hình)

| cấu hình | rc | R@5 | R@10 | MRR | nDCG@10 | ΔR@10 [CI95] | p | p50 | p95 | Δp50 | ΔR@10/100 ms | $/1.000 câu |
|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---|---:|
| `b2r1` | 10 | 0,4333 | 0,4765 | 0,3839 | 0,3931 | **−0,0490 [−0,0882, −0,0157]** | 0,004 | 5 707 ms | 10 920 ms | −5 293 ms | +0,000926 | 0 |
| `b2r1` | 20 | 0,4627 | 0,5255 | 0,3987 | 0,4133 | mốc | — | 11 001 ms | 21 324 ms | 0 ms | mốc | 0 |
| `b2r1` | 50 | 0,4608 | 0,5294 | 0,4028 | 0,4167 | +0,0039 [−0,0176, +0,0294] | 0,772 | 19 283 ms | 36 842 ms | +8 282 ms | trong nhiễu | 0 |
| `b2r2` | 10 | 0,4196 | 0,4804 | 0,3673 | 0,3782 | −0,0078 [−0,0392, +0,0255] | 0,650 | 5 457 ms | 10 329 ms | −5 527 ms | trong nhiễu | 0 |
| `b2r2` | 20 | 0,4118 | 0,4882 | 0,3529 | 0,3696 | mốc | — | 10 984 ms | 21 319 ms | 0 ms | mốc | 0 |
| `b2r2` | 50 | 0,3902 | 0,4549 | 0,3446 | 0,3563 | **−0,0333 [−0,0667, −0,0020]** | 0,046 | 19 293 ms | 36 824 ms | +8 309 ms | −0,000401 | 0 |

Nhãn theo đúng luật đọc mục 3: không hàng nào bắn `trần là pool` (|Δp50| ≈ 5,3–8,3 s, rất xa ngưỡng 100 ms) và không hàng
nào bắn `độ trễ không tách được`. Ô "trong nhiễu" **chỉ ghi nhãn** (số để trong `ket-qua.txt`, không dùng để kết luận).
Ghi chú nhãn `rc=50`: đây là **"rerank hết ứng viên hiện có"** (suy ra ≈ **35 ứng viên** trung bình từ Δp50 + 551 ms/ứng
viên), **không** phải "50 ứng viên" — trần là hợp BM25 top-20 ∪ dense top-20.

#### Bảng 2 — ma trận Δ so mốc `rc=20` (paired bootstrap, 1.000 mẫu, so từng câu)

| cấu hình | cặp | ΔR@5 | ΔR@10 [CI95] | p | ΔMRR | ΔnDCG@10 | Δp50 |
|---|---|---|---|---:|---|---|---:|
| `b2r1` | rc10 vs rc20 | −0,0294 | −0,0490 [−0,0882, −0,0157] | 0,004 | −0,0148 | −0,0203 | −5 293 ms |
| `b2r1` | rc50 vs rc20 | −0,0020 | +0,0039 [−0,0176, +0,0294] | 0,772 | +0,0041 | +0,0034 | +8 282 ms |
| `b2r2` | rc10 vs rc20 | +0,0078 | −0,0078 [−0,0392, +0,0255] | 0,650 | +0,0144 | +0,0086 | −5 527 ms |
| `b2r2` | rc50 vs rc20 | −0,0216 | −0,0333 [−0,0667, −0,0020] | 0,046 | −0,0083 | −0,0133 | +8 309 ms |

#### Kết luận (3 câu, mỗi cấu hình một câu)

- **`b2r1`:** từ 10 lên 20 mua **+4,90 điểm** Recall@10 với giá **+5,3 s** p50 (CI 95 % không chứa 0, p = 0,004); từ 20 lên 50
  chỉ thêm +0,39 điểm (CI 95 % chứa 0, p = 0,772) mà p50 **gần gấp đôi** (11,0 → 19,3 s) ⇒ **điểm gối là 20**.
- **`b2r2`:** 10 so 20 **trong nhiễu** ở Recall@10 (−0,78 điểm, p = 0,650) dù tiết kiệm 5,5 s; 20 lên 50 **mất 3,33 điểm**
  Recall@10 (CI 95 % [−0,0667, −0,0020], p = 0,046) mà vẫn thêm 8,3 s p50 ⇒ thêm ứng viên vừa chậm vừa **hại**. **Đính chính
  cách đọc:** nhãn `trong nhiễu` ở hàng `b2r2 rc=10` **chỉ đúng cho R@10** — **MRR thì ngoài nhiễu theo hướng ngược lại**
  (+0,0144 [+0,0004, +0,0291] p = 0,044 ⇒ `rc=10` xếp hạng tốt hơn **và** rẻ hơn 5,5 s); R@5 (+0,0078) và nDCG@10 (+0,0086)
  vẫn trong nhiễu.
- **Cả hai cấu hình:** không có bằng chứng nào cho việc tăng `--rerank-candidates` quá 20. Câu **"điểm gối là 20" chỉ đúng
  cho Recall@10 của `b2r1`**; với `b2r2` thì **MRR ủng hộ `rc=10`** (ngoài nhiễu, rẻ hơn 5,5 s) ⇒ **không** được trích thành
  "dưới 20 thì không khác gì".

#### Trả lời thẳng RQ2 — "bao nhiêu Recall@10 mỗi 100 ms"

- **`b2r1`: +0,000926 Recall@10 mỗi 100 ms** trên đoạn 10 → 20 (tức ≈ **+0,09 điểm/100 ms**, 0,0490 điểm cho 5 293 ms; CI của
  ΔRecall@10 không chứa 0 nên đọc được). Trên đoạn 20 → 50: **không đọc được độ dốc** (ΔRecall@10 trong nhiễu trong khi p50
  tăng 8,3 s).
- **`b2r2`: không đọc được độ dốc** ở đoạn 10 → 20 (Δ trong nhiễu); đoạn 20 → 50 dốc **âm**: **−0,000401 Recall@10 mỗi 100 ms**
  (mất 3,33 điểm trong khi p50 +8 309 ms, p = 0,046).
- Giá p50 bằng số, để chương RQ2 trích thẳng: p50 **5,7 s / 11,0 s / 19,3 s** ở `b2r1` và **5,5 s / 11,0 s / 19,3 s** ở `b2r2`
  cho rc = 10 / 20 / 50; p95 tương ứng 10,9 / 21,3 / 36,8 s.

#### Ghi chú phương pháp

- p50/p95 lấy từ `latency_ms[<cfg>]` (tổng các bước trong vết), không phải `per_question`; hàm `pct` y hệt
  `artifacts/p6-pool/phan-tich.py`.
- **Làm tròn:** các ô Δ in ra được tính từ **giá trị chưa làm tròn**; nếu lấy hai số **đã in** trong bảng trừ nhau thì 3 ô
  lệch 1 đơn vị cuối (`Δp50` `b2r1` rc10 −5 293 vs −5 294; `ΔR@5` −0,0020 vs −0,0019; `ΔnDCG` −0,0203 vs −0,0202) — **không**
  phải lỗi số.
- **Đầu vào của rerank không đổi giữa 6 lượt (bằng chứng phụ để quy Δ về đúng một tham số):** `run.log` in **cùng một dòng**
  `dense: hạ cấp 0/255 câu, ứng viên {20: 215, 37: 3, …, 40: 19, …}` ở cả 6 lượt ⇒ kết quả dense (và do đó BM25 + RRF) y hệt
  nhau; biến duy nhất giữa sáu ô là **`rerank_pool`**.
- **Độ trễ không tái lập từng bit:** hàng `b2r1 rc=20` ở lưới này p50 **11 001 ms** so lưới pool-20 **11 147 ms** (−1,3 %) —
  bình thường với số đo thời gian; **số metric thì trùng từng bit** (cổng mốc ở trên). Vì vậy độ trễ chỉ so **trong** lưới này.
- **Ước thời gian đã lệch:** thực tế **5,55 giờ** so ước **7,2–7,5 giờ**, vì `rc=50` chỉ chấm ≈35 ứng viên (không phải 50) —
  Δp50 +8,3 s ứng với ≈15 ứng viên thêm, đúng như cảnh báo "trần là pool" ở mục *Chưa kiểm*.
- `mean` (tham chiếu, **không** dùng để kết luận): `b2r1` 6,3 / 12,2 / 20,9 s; `b2r2` 5,9 / 12,1 / 20,9 s cho rc 10/20/50.
- Chi phí **$0** ở cả 6 lượt: BM25 + dense + rerank cục bộ, không gọi LLM/API.
