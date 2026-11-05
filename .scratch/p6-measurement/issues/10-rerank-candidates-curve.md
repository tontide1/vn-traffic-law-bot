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

- [ ] Ticket này **được commit trước** khi chạy lượt nào (kỷ luật `TODO.md:19`, khuôn ticket 05)
- [ ] Đủ 6 tệp `artifacts/p6-curve/<cfg>-rc<n>.json`, mỗi tệp `questions_scored = 255`, cùng Bản corpus; `configs` ghi đúng
      6 hash đã đăng ký ở mục 1 (lệch ⇒ dừng)
- [ ] Cổng mốc: hai hàng `rc=20` trùng từng bit `artifacts/p6-pool/{b2r1,b2r2}-pool20.json` (trừ `latency_ms`)
- [ ] Bảng 1 (6 hàng, đủ metric + p50/p95 + ΔR@10 [CI95] + p + ΔR@10/100 ms + `$/1.000 câu` = 0) và Bảng 2 (ma trận Δ)
      trong Comments, kèm ngày + máy + `config_hash`; ghi cạnh bảng `questions` 256 / `questions_scored` 255 /
      `excluded_unretrievable`
- [ ] Giữ `artifacts/p6-curve/chay.sh` **và** `run.log` (như lưới pool) và dán **mốc giờ đầu/cuối từng lượt** vào Comments
      — `/artifacts/` **gitignored** (`.gitignore:22`) nên bảng Comments là bằng chứng **bền duy nhất**; không có log thì
      không kiểm được "chạy liền mạch" và ước wall-clock
- [ ] Câu trả lời bằng số cho "bao nhiêu Recall@10 mỗi 100 ms" ở **từng cấu hình**, hoặc nhãn "trong nhiễu"/"độ trễ không
      tách được" theo đúng luật đọc ở mục 3
- [ ] Ghi rõ số ứng viên thực chấm ở `rc=50` **nếu** đọc được từ log/trace; nếu không, ghi vào *Chưa kiểm / còn nợ*
- [ ] Không chạy gold, không thêm cờ, không sửa `src/`/`scripts/`, không đổi tham số sau khi thấy số
- [ ] Dòng kết luận cho RQ2 ghi thẳng cái giá: p50 tăng bao nhiêu ms để đổi lấy bao nhiêu điểm Recall@10
- [ ] Ba quyết định ở mục *Đã chốt 06/11/2026 (chủ dự án)* có trong ticket **trước** commit đăng ký (giữ 6 điểm; nhãn
      `rc=50` = "rerank hết ứng viên hiện có"; "không đọc được độ dốc" là câu trả lời hợp lệ)

**Chạy trên:** Arch (dense/rerank thật, Qdrant sống).

**Status:** ready-for-human — **chờ SA commit đăng ký trước rồi mới được chạy** (kỷ luật ADR-0019 + `TODO.md:19`).

## Chưa kiểm / còn nợ

- **Chưa có lượt nào chạy.** Ticket này chỉ là đăng ký trước; 6 `config_hash` ở mục 1 là **dự kiến**, tính bằng snippet
  thuần Python (không GPU, không Qdrant), chưa đối chiếu với tệp `--out` thật.
- **Chưa biết số ứng viên thực sự đưa vào rerank ở `rc=50`.** Danh sách ứng viên của một phần là **hợp** BM25 top-`pool` và
  dense top-`pool` (`retriever.py:332`, `:402`, `:472`), nên với câu một phần, `rc=50` chỉ chấm được tối đa ~40 chunk chứ
  không phải 50. Hệ quả phải đọc đúng khi có số: nếu `p50(rc=50) ≈ p50(rc=20)` thì **trần là pool**, và kết luận phải là
  "không thêm được ứng viên", **không** được nói "50 ứng viên không giúp gì". `--out` **không** lưu
  `steps.rerank.candidates` (payload `scripts/eval_retrieval.py:567-585`, chỉ có `latency_ms` là **tổng** các bước); muốn có số
  đó phải thêm instrumentation ⇒ ngoài phạm vi ticket này (không sửa code), ghi là nợ.
- **Giả định tuyến tính theo số ứng viên** (≈551 ms/ứng viên, và đó là **cận trên**) chỉ dựa trên **một** điểm đo (`rc=20`);
  batch, độ dài chunk và tranh chấp GPU có thể làm `rc=50` rẻ hơn hoặc đắt hơn ước.
- **Độ trễ một lượt mỗi điểm**, không lặp lại ⇒ chỉ đọc được "tăng/giảm rõ rệt", không đọc được chênh lệch nhỏ (giống hạn
  chế đã ghi ở ticket 06).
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
