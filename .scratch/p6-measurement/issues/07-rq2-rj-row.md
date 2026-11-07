# 07: Hàng RJ trong lưới pool RQ2 (ADR-0026)

**What to build:** chạy hàng **RJ** (Jev qua API) trong cùng lưới pool của ticket 06, để bảng RQ2 đủ **bốn** cấu hình: `b2`
(không rerank), `b2r1`, `b2r2`, `rj` — đúng danh sách "không rerank/R1/R2 (+RJ)" ở `PLAN.md:38`. **R3 (fine-tune) không tính**: là
điều kiện "nếu kịp" (`PLAN.md:10`) và đứng đầu thứ tự cắt (`PLAN.md:35`, ADR-0020:28). `PLAN.md:19` vẽ cả chuỗi 5 bước nên
không được đọc là "5 cấu hình phải chạy".

**Chặn thật:** biến thể `rj`/`b2rj` **chưa có trong code** — `VARIANTS` (`retriever.py:1359`) không có khoá nào cho Jev. Đó là code
của ticket **P4-15**, không phải chỉ chạy lệnh. Khoá **đã có** (`OPENROUTER_API_KEY`, ADR-0024 addendum 01/11/2026) ⇒ thứ tự chặn
là: code P4-15 → đóng băng câu hỏi Noul + `JEV_MODEL` → ước chi phí → chạy.

- Lưới giống ticket 06: pool ∈ {20, 50, 100}, cùng dev set, cùng Bản corpus.
- Báo thêm cho RJ: p50/p95 của **bước `rerank`** (gồm mạng), chi phí/câu, và **tỷ lệ hạ cấp** (Jev lỗi/timeout/hết quota ⇒ giữ
  thứ tự hybrid + `degraded_reason`). Lượt đo có câu bị hạ cấp phải báo **số câu đó** và **không** được tính như số của RJ.
- Chạy dev **hai lần** và báo tỷ lệ câu có **tập** top-10 trùng nhau (Jev là API đóng).
- Ghi tên/phiên bản Jev mà API trả về + ngày đo; câu hỏi dev và chunk (văn bản luật công khai) được gửi tới TypeSafe khi đo —
  đây là giới hạn tái lập của hàng RJ.

**Đọc trước:** ADR-0026, ADR-0024, P4-14, P4-15, ticket 06.

**Tiêu chí:**

- [ ] Hàng RJ trong bảng lưới pool, cùng đơn vị (Δ, ms, $/1.000 câu, tỷ lệ hạ cấp) → Comments
- [ ] Tỷ lệ hạ cấp < 1% trên dev, hoặc ghi rõ vì sao không đạt
- [ ] Hai lượt dev: trùng top-10 đã báo (`mean_overlap` + phân bố 10/10 · 8–9 · ≤7, đọc từ `top10.<biến thể>`
      của hai tệp rc=20 — mục 3)
- [ ] Nếu không chạy được: ghi lý do (thiếu key / thiếu code) vào Comments và **đóng** ticket, không để treo im lặng

**Blocked by:** 06; P4-15 (biến thể `rj`). Khoá **không còn** là chặn: Jev đi qua OpenRouter bằng `OPENROUTER_API_KEY`
(ADR-0024/0026 addendum 01/11/2026).

**Chạy trên:** Arch.

**Status (bản 31/10, đã thay):** xem mục "06/11/2026 — đăng ký trước lượt RJ" ở cuối tệp

## Comments

### 06/11/2026 — đăng ký trước lượt RJ (mode + lưới) và thay đổi so với bản 31/10

Ghi **trước** khi chạy lượt nào; sửa sau khi có số là vô hiệu. Ba quyết định dưới đây đổi so với bản 31/10 ở đầu tệp — lý do ghi
kèm, không phải nới tay.

**1. Mode `batch` (một request cho cả pool), không phải `per_chunk`.** Code đã chốt `RJ_DEFAULT_MODE = "batch"`
(`retrieval/rerank.py`); `per_chunk` giữ trong `RJ_MODES` nhưng **không** dùng ở lượt này. Lý do **bằng số** từ probe 4 shape
(`artifacts/p6-rj-probe/`, 06/11/2026, 10 câu = 6 devset-v1 + 4 compound, `JEV_MODEL=typesafe/jev-1.14-20261014`, noul_sha
`d8e253de`):

| shape (pool 20) | $/câu | request/câu | `jev_ms` p95 | hạ cấp |
|---|---:|---:|---:|---|
| `batch` | **0,000430** | **1,4** | **800 ms** | 0/10 |
| `per_chunk` | 0,000770 | 28,0 | 1 274 ms | 0/10 |

Batch rẻ 44 %, ít hơn 20× số request (nên rủi ro 429 gần như không còn), p95 bước rerank thấp hơn, và đã chạy được cả pool 35
(14 request, không lỗi) ⇒ **trần 64k token/request không phải vấn đề** của shape này.

**Bắt buộc ghi:** chọn mode **không trung tính**. Cùng pool 20, top-10 overlap giữa `per_chunk` và `batch` chỉ **0,720**
(≈ **2,8/10 chunk khác nhau**; 10/10 câu đổi thứ tự, 0/10 câu trùng khít). Vì vậy lượt đo dùng **một** mode duy nhất và
**không** trộn số hai mode trong bất kỳ bảng nào.

**2. Đổi lưới: `--rerank-candidates` ∈ {10, 20, 35} cho `b2rj`, KHÔNG phải hybrid pool 20/50/100.** Lý do (đo trước, không
phải suy đoán): ticket 06 đã chứng minh mở **hybrid pool** không mua Recall@10 (`b2` còn −4,9 điểm) và độ trễ gần như không đổi
(`|Δp50| ≤ 3,5 %`, mọi hàng); ticket 10 (K1) đã chứng minh trục chi phí thật là **`--rerank-candidates`**. Chạy lại lưới hybrid
cho RJ chỉ là trả tiền để xác nhận điều đã biết. `35` = **trần thật** của pool 20/nguồn (K1 đo được ~35–36 ứng viên/câu một
phần). Hệ quả: hàng RJ **không** dùng lưới hybrid pool của bản 31/10; cả bốn cấu hình RQ2 nằm trên **cùng** trục
`--rerank-candidates` (cách trình bày ở mục 6) — **không** gộp ô với lưới pool của ticket 06.

Lệnh: **không** truyền `--pool` (giữ mặc định 20/nguồn) và **không** truyền `--r2-weights` (cờ vô nghĩa với RJ nhưng vẫn vào
`config_hash` — hash sạch đã đăng ký là `6641849036d6118e`).

**3. Số lượt + hash đăng ký (chạy `--variant b2rj`, dev 255 câu như K1, `G6`, KHÔNG gold):**

| điểm | `--rerank-candidates` | `config_hash` | số lượt |
|---|---:|---|---:|
| `b2rj` | 10 | `ca5515e15050d952` | 1 |
| `b2rj` | 20 | `6641849036d6118e` | **2** (báo độ ổn định của API đóng: % câu có top-10 trùng nhau giữa 2 lượt) |
| `b2rj` | 35 | `d0dd6a4395d55423` | 1 |

⇒ **4 lượt, 3 mã băm phân biệt** (rc=20 chạy hai lượt cùng hash). **Mốc so Δ = `b2rj` rc=20 (`6641849036d6118e`)**, đúng luật
"mốc = `--rerank-candidates 20` cùng cấu hình" của ticket 10 — không dùng tệp `b2r1`/`b2r2` của K1 làm mốc Δ; ba tệp đó chỉ là
**hàng** của bảng bậc thang ở mục 6 và **không** chạy lại.

**`rj` (thêm `s1`) — CHƯA ĐO, không chạy ở lượt này.** Lý do: (i) ba hàng còn lại của bảng RQ2 (`b2`, `b2r1`, `b2r2`) đều
**không** có `s1` ⇒ `rj` không so được với hàng nào; (ii) S1 đã được **RQ1** quyết và **có giá** (gold: `b2s1s3a` MRR 0,3797 so
`b2` 0,5362). Hash `rj` pool 20 là `8dd7d48034967167` — ghi để sau này chạy thì đăng ký lại, **không** dùng ở lượt này. Bỏ điều
kiện "< $0,45" đã ghi ở bản nháp trước.

Lệnh chạy (dán đủ, tái lập được; **không** `--pool`, **không** `--r2-weights`, không gold):

```bash
cd /home/tontide1/coding/vn-traffic-law-bot
set -a; . ./.env; set +a
export JEV_MODEL=typesafe/jev-1.14-20261014   # ghim, KHÔNG dùng alias jev-latest
OUT=artifacts/p6-rj
mkdir -p "$OUT"
G6="docs/gold/devset-v1.jsonl,docs/gold/devset-v1-colloquial.jsonl,docs/gold/devset-v1-compound.jsonl,docs/gold/devset-v1-llm.jsonl,docs/gold/devset-v1-llm-addr.jsonl,docs/gold/devset-v1-llm-ref.jsonl"
# rc=20 chạy HAI lượt (rc20 rồi rc20b) để báo độ ổn định của API đóng
for spec in 10:rc10 20:rc20 20:rc20b 35:rc35; do
  rc=${spec%%:*}; tag=${spec##*:}
  uv run python scripts/eval_retrieval.py --gold "$G6" --variant b2rj \
    --k 5,10 --bootstrap 1000 --baseline b2rj --rerank-candidates "$rc" \
    --out "$OUT/b2rj-${tag}.json"
done
```

(`b2r1`/`b2r2` ở {10, 20, 50} **không** chạy lại — dùng tệp `artifacts/p6-curve/{b2r1,b2r2}-rc{10,20,50}.json` của K1.)

Δ + CI 95 % (mốc = `b2rj` rc20; paired bootstrap theo từng câu, đúng lệnh đã dùng ở ticket 10 — tên cờ kiểm bằng `--help`):

```bash
cd /home/tontide1/coding/vn-traffic-law-bot
OUT=artifacts/p6-rj
for pair in "10:rc10" "35:rc35" "20:rc20b"; do
  tag=${pair##*:}
  uv run python scripts/compare_arms.py \
    b2rj-rc20="$OUT/b2rj-rc20.json" "b2rj-${tag}=$OUT/b2rj-${tag}.json" \
    --baseline b2rj-rc20 \
    --metric recall@5 --metric recall@10 --metric mrr --metric ndcg@10 --samples 1000
done
```

- `rc10 vs rc20` và `rc35 vs rc20`: Δ của đường cong (áp luật nhãn mục 5d).
- `rc20b vs rc20`: **độ ổn định** của API đóng — in Δ (kỳ vọng ≈ 0 trong nhiễu) và tính thêm **trùng top-10** (xem dưới).

**Trùng top-10 giữa hai lượt rc=20** (số thứ ba của RQ2, cạnh Δ và tiền) — đọc từ khoá `top10.<biến thể>` của **hai** tệp
`b2rj-rc20.json` và `b2rj-rc20b.json` (`per_question` **không** có chunk id nên không tính được từ đó):

```python
a = json.load(open("artifacts/p6-rj/b2rj-rc20.json"))["top10"]["b2rj"]
b = json.load(open("artifacts/p6-rj/b2rj-rc20b.json"))["top10"]["b2rj"]
both = sorted(set(a) & set(b))                      # câu có mặt ở cả hai lượt
ov = [len(set(a[q]) & set(b[q])) / 10 for q in both] # mỗi câu: |giao| / 10
mean_overlap = sum(ov) / len(ov)                     # trung bình trên số câu có mặt
# phân bố: 10/10, 8–9, ≤7
exact = [int(a[q] == b[q]) for q in both]            # khớp NGUYÊN THỨ TỰ từng vị trí
exact_order = sum(exact) / len(exact)
```

Báo: `mean_overlap` (**tập** top-10, không phân biệt thứ tự; kỳ vọng < 1 vì Jev là API đóng), `exact_order` (tỷ lệ câu
có list trùng **khít từng vị trí** — cùng hai tệp, không cần chạy thêm), **phân bố** số câu trùng **10/10 · 8–9 · ≤7**, và số câu có mặt ở cả
hai lượt (mẫu số của phép chia). Khoá `top10` là **additive** (chỉ có ở lượt RJ); mỗi câu là list chunk id **theo đúng thứ
hạng** top-N của Bằng chứng.

**4. Bảng giá (đơn giá đo thật của `batch`) và trần cứng**

| điểm | $/câu | 255 câu |
|---|---:|---:|
| pool 10 | 0,000215 | $0,055 |
| pool 20 | 0,000430 | $0,110 |
| pool 35 | 0,000706 | $0,180 |

Tổng dự kiến: 255 × (2 × 0,000430 + 0,000215 + 0,000706) = **≈ $0,454** (đã bỏ `rj`, nên kỳ vọng là 0,454 chứ không phải 0,564).

**TRẦN CỨNG $0,65** (ngân sách chủ dự án duyệt cho hàng RJ là $0,67), giữ bằng **hai lớp**:

- **(a) Theo cấu trúc — bảo đảm không phụ thuộc máy đo:** tối đa **5 lượt** (4 lượt đăng ký + **1** lượt chạy lại) ⇒ tổng xấu nhất
  255 × (2×0,000430 + 0,000215 + 0,000706 + 0,000430) = **$0,564 < $0,65**. Đã chạy lại **một** lần mà vẫn không qua cổng ⇒
  **dừng và báo SA**, không tự chạy lần thứ ba.
- **(b) Theo số — để báo và để dừng sớm:** sau **mỗi** lượt đọc `jev.cost_usd` trong tệp `--out` (khoá mới thêm, xem dưới) rồi
  cộng dồn; chạm $0,65 là **dừng**, ghi đã tiêu bao nhiêu và dừng ở điểm nào — không chạy nốt cho đẹp lưới.

Khoá `jev` trong `--out` (thêm 06/11/2026, **additive** — lượt không có RJ thì tệp y hệt bản cũ; mọi so sánh cũ chỉ dùng khoá
chung): `{"<biến thể>": {"cost_usd", "retries", "degraded", "questions", "model", "provider", "mode", "noul_sha", "ms_p50",
"ms_p95"}}` — `cost_usd`/`retries`/`degraded` cộng dồn theo câu, `model`/`provider` là giá trị **API trả về** đầu tiên khác
`None`, `ms_p50`/`ms_p95` là của **bước `rerank`**. Nhờ khoá này mà `$/1.000 câu` và cổng p95 đọc được **từ tệp**, không cần
instrumentation thêm.

**4b. Ba luật vận hành ghi trước khi chạy (P3–P5, không phải nợ)**

- **P3 — `--out` ghi đè, không atomic.** Phải chạy lại một điểm thì dùng **tag mới** (`rc20c`) hoặc `cp` tệp cũ trước; **không**
  chạy lại đè lên `rc20`/`rc20b` (sẽ mất cặp so độ ổn định và mất bản ghi cũ của trần tiền).
- **P4 — dạng đầy đủ của khoá là `jev.<biến thể>.cost_usd`.** Nếu **mọi** câu hạ cấp thì `cost_usd = None`; khi cộng trần tiền,
  `None` tính là **0** — và trần vẫn được bảo đảm bằng **số lượt** (mục 4a), không bằng phép cộng này.
- **P5 — `ms_p50`/`ms_p95` gồm cả câu hạ cấp**, mà câu hạ cấp có sleep retry 0,3 + 0,9 s ⇒ 1–2 câu hạ cấp có thể đẩy p95 qua 2 s
  và làm trượt cổng p95 **oan** trong khi tỷ lệ hạ cấp vẫn < 1 %. Luật đọc: `degraded > 1 %` ⇒ lượt **không hợp lệ** (đã có ở
  cổng (b)); `degraded ≤ 1 %` mà p95 > 2 s thì **báo cả hai số** (p95 và số câu hạ cấp) rồi để **SA quyết** — không tự kết luận
  RJ trượt cổng.

**5. Cổng kiểm và luật đọc (ghi trước, áp nguyên tinh thần ticket 10)**

- (a) Mỗi tệp `--out`: `questions_scored = 255`, `configs` ghi **đúng** hash ở mục 3. Lệch ⇒ dừng, không đọc số.
- (b) **Hạ cấp đếm riêng bước `rerank`** bằng `_print_step_gates` (dòng `rerank: hạ cấp x/255 câu`). Nếu **> 1 % số câu**
  (> 2 câu) ⇒ **không** được đọc là số của RJ, phải chạy lại lượt đó (ADR-0026).
- (c) Cổng **p95 bước `rerank` ≤ 2 s** (ADR-0026), đọc từ **`jev.<biến thể>.ms_p95`** trong tệp `--out` (không phải độ trễ cả
  lượt); `ms_p50` báo kèm.
- (d) Δ so mốc **`rerank-candidates 20` cùng cấu hình** (paired bootstrap 1.000 mẫu, `eval.paired_bootstrap`), và **mọi luật
  nhãn của ticket 10** áp nguyên: `trần là pool` → `độ trễ không tách được` → `trong nhiễu` → mới in số; ΔR@10/100 ms chỉ đọc khi
  CI 95 % không chứa 0 và `|Δp50| ≥ 100 ms`.
- Bảng phải có `$/1.000 câu` (giá thật, không phải `0` như R1/R2), `retries`, `model` **API trả về** (không chỉ `JEV_MODEL`), và
  `provider`.

**6. Cách trình bày bảng RQ2 trong chương: MỘT bảng, MỘT trục**

Ticket 10 (K1) đã chạy `b2r1`/`b2r2` trên **cùng trục `--rerank-candidates`** {10, 20, 50}. Vì vậy chương RQ2 có **một** bảng 4 cấu
hình trên cùng trục:

| cấu hình | điểm trên trục `--rerank-candidates` |
|---|---|
| `b2` (không rerank) | một điểm (không có trục) |
| `b2r1` / `b2r2` | 10, 20, 50 (tệp của K1) |
| `b2rj` | 10, 20, 35 (lượt này) |

`b2rj` **trùng** hai hàng kia ở 10 và 20; riêng **35 phải ghi "≈ bão hoà, tương đương 50 ở hai hàng kia"** (K1 đo được ~35–36 ứng
viên/câu một phần ⇒ 35 = rerank hết). **Không** gộp ô của lưới hybrid pool (ticket 06) vào bảng này, và **không** được viết "RJ ở
trục khác" — cùng trục, khác điểm cuối.

**7. Nợ phải ghi trong Comments**

- `retries` ở `per_chunk` chỉ là số thử lại của **request hỏng đầu tiên** (gather dừng ở lỗi đầu) — không áp dụng cho `batch`
  nhưng ghi để không ai đọc sai; lượt này chạy `batch` nên `retries` = tổng thật của các lượt gọi.
- `--out` **không** lưu số request thật ⇒ con số "request/câu" trong báo cáo là của **probe**, không phải của lượt đo.
- Jev là API đóng: số của lượt này không tái lập từng bit; vì vậy có lượt 2 ở pool 20 và báo **trùng top-10** (mục 3,
  đọc từ `top10.<biến thể>` của hai tệp rc=20).

**Status:** done (06/11/2026 — 4 lượt hợp lệ + 1 lượt thay thế bị loại vì `degraded = 7/255`; bảng + Δ + độ ổn định ở
Comments), chờ SA commit.

### 06/11/2026 — KẾT QUẢ hàng RJ (4 lượt hợp lệ + 1 lượt thay thế bị loại)

Chạy đúng khối lệnh mục 3 (commit `a735b80`), máy Omarchy (Arch), Qdrant `traffic_law_chunks`, GPU GTX 1660 SUPER; **không**
`--pool`, **không** `--r2-weights`, không gold, không `--variant rj`. Mẫu số **255 câu** (256 dòng gold, 1 provision không thể
trúng: `devset-v1-llm-addr:4` → `151/2024/NĐ-CP:Điều25.Khoản1`), corpus **`2026-10-08@bfc575b04422`**. 5 lượt / **3 hash**: `ca5515e15050d952` (rc10), `6641849036d6118e` (rc20, rc20b, rc20c), `d0dd6a4395d55423` (rc35). `model` = `typesafe/jev-1.14-20261014` (API trả về), `provider` = TypeSafe, `mode` = `batch`, `noul_sha` = `d8e253de` ở **cả 5** lượt.

**1. Bảng chính — 4 lượt hợp lệ** (`per_question` trung bình 255 câu; `$`/`ms` lấy từ khoá `jev.<biến thể>` của tệp `--out`)

| điểm | R@5 | R@10 | MRR | nDCG@10 | `cost_usd` | **$/1.000 câu (đo thật)** | `retries` | `degraded` | `ms_p50` (bước) | `ms_p95` (bước) | p50 cả lượt | bắt đầu → kết thúc | hash |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| `rc10` | 0,4471 | 0,4765 | 0,4189 | 0,4180 | 0,04859161 | **0,19** | 0 | 0 | 696,6 | 1 402,2 | 841,4 | 12:37:34 → 12:41:58 | `ca5515e15050d952` |
| `rc20` | 0,5000 | 0,5353 | 0,4569 | 0,4585 | 0,09543517 | **0,37** | 0 | 0 | 758,6 | 1 542,1 | 904,3 | 12:41:59 → 12:46:59 | `6641849036d6118e` |
| `rc20c` | 0,5078 | 0,5471 | 0,4600 | 0,4649 | 0,09450151 | **0,37** | 0 | 2 | 758,1 | 1 555,8 | 901,7 | 12:57:20 → 13:02:34 | `6641849036d6118e` |
| `rc35` | 0,4863 | 0,5373 | 0,4623 | 0,4622 | 0,15456693 | **0,61** | 0 | 1 | 848,8 | 1 732,6 | 1 000,7 | 12:52:06 → 12:57:19 | `d0dd6a4395d55423` |

Cả 4 hàng: `model` = `typesafe/jev-1.14-20261014` (giá trị **API trả về**), `provider` = `TypeSafe`, `mode` = `batch`,
`noul_sha` = `d8e253de`.

`$/1.000 câu` là **số đo của chính lượt chạy** (`cost_usd / 255 × 1000`), **rẻ hơn 11–14 %** so ngoại suy từ probe 10 câu
(0,000191 vs 0,000215; 0,000374 vs 0,000430; 0,000606 vs 0,000706 $/câu — probe có 4/10 câu compound nên cơ cấu khác). Chương RQ2
dùng **số đo**, không dùng ngoại suy probe.

**2. Δ và luật nhãn** (paired bootstrap 1 000 mẫu qua `scripts/compare_arms.py`, mốc `rc20`)

| cặp | ΔR@5 | ΔR@10 | ΔMRR | ΔnDCG@10 | nhãn |
|---|---|---|---|---|---|
| `rc10` vs `rc20` | −0,0529 [−0,0843; −0,0216] p=0,002 | −0,0588 [−0,0941; −0,0235] p=0,002 | −0,0380 [−0,0692; −0,0059] p=0,018 | −0,0405 [−0,0716; −0,0100] p=0,006 | **độ trễ không tách được** (Δp50 −62 ms < 100) — Δ ngoài nhiễu ⇒ 20 hơn 10 rõ mà gần như không thêm độ trễ |
| `rc35` vs `rc20` | −0,0137 [−0,0353; +0,0078] p=0,254 | +0,0020 [−0,0137; +0,0176] p=0,908 | +0,0053 [−0,0078; +0,0188] p=0,478 | +0,0036 [−0,0077; +0,0161] p=0,612 | **trần là pool**, **độ trễ không tách được** (Δp50 +90 ms < 100), **trong nhiễu** |
| `rc20c` vs `rc20` | — | +0,0118 [+0,0000; +0,0275] p=0,098 | +0,0031 [−0,0072; +0,0134] p=0,600 | +0,0064 [−0,0020; +0,0146] p=0,142 | **độ trễ không tách được** (Δp50 −0,5 ms), **trong nhiễu** |

**Định nghĩa Δp50 (tuyên bố rõ để không trộn thước đo trong bảng RQ2):** các số **−62 / +90 / −0,5 ms** là Δ của
`jev.ms_p50` = p50 **bước `rerank`**, không phải p50 **cả lượt**. Cả lượt: 841,4 / 904,3 / 901,7 / 1 000,7 ms ⇒ Δ **−62,9 /
+96,5 / −2,6 ms**. Nhãn không đổi vì **cả hai** định nghĩa đều < 100 ms; nhưng hai hàng `b2r1`/`b2r2` của ticket 10 đăng ký Δ độ
trễ = p50 **cả lượt** ⇒ hàng RJ dùng "bước" **vì** đó là chi phí API thật, và phải đọc kèm cột định nghĩa.

**3. `rc35` = hai nhãn đã đăng ký, đúng thứ tự ưu tiên:** **`trần là pool`**, **`độ trễ không tách được`** — kèm chứng cứ đo được,
không còn suy đoán. `turn-rc35.log`: `rerank: hạ cấp 1/255 câu, ứng viên {35: 115, 34: 24, 30: 10, …, 0: 1}` ⇒ **215** câu một phần,
**214/214 câu có ứng viên đều ≤ 35** (115 câu chấm đúng 35, 99 câu 24–34, 1 câu hạ cấp = 0 ứng viên); 40 câu nhiều phần mỗi phần
≤ 35 ⇒ `rc=35` = rerank **hết** ứng viên hiện có, **không** phải "chừa 15 ứng viên chưa chấm".

**4. `rc20c` vs `rc20`:** cận dưới CI **đúng bằng 0** (lo = 0,0000; hi = +0,0275; p = 0,098) ⇒ nhãn `trong nhiễu` **đúng chữ**,
nhưng đếm theo câu thì **1 câu tệ đi / 4 câu tốt lên / 250 câu y hệt** ở `recall@10` (MRR: 8 tệ / 16 tốt / 231 y hệt) ⇒ lệch **một
phía**, không phải nhiễu hai phía; cận dưới bằng 0 vì resample rơi vào nhóm chênh lệch 0.

**5. Cặp độ ổn định `rc20` ↔ `rc20c`** (đọc từ `top10.b2rj` của hai tệp, 255 câu × 10 chunk id theo thứ hạng): mẫu số **255**;
`mean_overlap` (tập) **0,9204**; `exact_order` **3,9 %** (10/255); phân bố tập **10/10: 105 · 8–9: 141 · ≤7: 9**
(105+141+9 = 255). ⇒ API đóng làm ~**0,8/10** chunk khác nhau giữa hai lượt **cùng cấu hình**, và chỉ **3,9 %** câu giữ nguyên thứ
tự — đây là **giới hạn tái lập** phải ghi vào chương RQ2.

*Mục tư liệu (KHÔNG dùng làm số):* `rc20b` (12:47:00 → 12:52:05, `6641849036d6118e`, $0,09258736) có `degraded = 7/255` (2,7 %)
⇒ **vượt cổng > 1 %** ⇒ **không hợp lệ**, số của nó (R@10 0,5412 · MRR 0,4546 · nDCG 0,4599) không đưa vào bảng. Cặp
`rc20`↔`rc20b` cho `mean_overlap` **0,9239** · `exact_order` **2,4 %** — **khác thật** với cặp hợp lệ ⇒ việc loại `rc20b` **có hệ
quả đo được**, không phải hình thức, và **không** được trộn hai cặp.

**6. Nợ quan sát (không sửa được từ dữ liệu đã có):** `--out` **không** lưu lý do hạ cấp của từng câu — payload có 16 khoá, chỉ có
**một con số đếm** `jev.degraded`; `per_question` chỉ có 10 khoá điểm, không có cờ hạ cấp, không có `degraded_reason`. ⇒ **Không
biết** vì sao 2 câu của `rc20c` và 7 câu của `rc20b` hạ cấp. Điều **suy ra được** từ dữ liệu: `retries = 0` ở cả hai lượt ⇒ **loại**
429/529, vì nhánh `het_quota` **luôn** thử lại trước khi hạ cấp (sẽ ghi `retries ≥ 1`). **Không** được viết "chắc là timeout" — chỉ
có thể nói *chưa xác định được* giữa `timeout` (> `JEV_TIMEOUT_SECONDS`) và `loi`. Đã chạy **một** chẩn đoán nhỏ
(`artifacts/p6-rj/chan-doan.py`, không phải lượt đo) nhưng **output không được lưu** ⇒ **không dùng làm bằng chứng** ở đây. Muốn có
lý do thật thì phải thêm khoá `degraded_reason` từng câu vào `--out` (cùng họ nợ với `steps.rerank.candidates` của ticket 10) rồi
đo lại — ngoài phạm vi lượt này.

**7. Cổng p95 đọc từ `jev.<biến thể>.ms_p95`** = **1 402,2 / 1 542,1 / 1 555,8 / 1 732,6 ms** ⇒ **PASS ≤ 2 000 ms cả 4 lượt**.
Ghi rõ để không đọc nhầm: p95 **cả lượt** của `rc35` là **2 035,9 ms > 2 000**; cổng ADR-0026 áp cho **bước `rerank`**, không phải cả
lượt — lấy cột cả lượt rồi kết luận rc35 trượt cổng là sai khoá.

**8. `rc=10` — bất biến là của TẬP, và chỉ với câu một phần.** `rc=10` **không đổi tập** N ứng viên so với hybrid **khi câu có một
phần** (215 câu, log `turn-rc10.log`: `ứng viên {10: 215, 20: 40}`; mỗi câu lấy đúng `group[:10]` = 10 ứng viên đầu của danh sách
hybrid ⇒ R@10 không đổi) — **giữa các reranker** thì gần như trùng tập: `b2rj` rc10 R@10 **0,4765** = `b2r1` rc10 **0,4765**
(mrr khác ở 59/255 câu, tức chỉ đổi **thứ tự**). Câu **nhiều phần** vẫn **đổi tập** vì `quota = ceil(N/n_parts) = 5`/phần ⇒ so với
`b2` (hybrid, pool 20) thì **9/255 câu lệch `recall@10` và cả 9 đều là compound**. Bất biến là của **tập** (⇒ R@10), **không** của
thứ tự: so `b2` thì `recall@5` khác **34/255**, MRR **80/255**, nDCG@10 **87/255** — trong đó **30 câu một phần** cũng khác. Vì vậy
ΔRecall ở `rc=10` đọc được nhưng là hiệu ứng **tập ứng viên**, không phải chất lượng xếp hạng; và khi so 10 với 20 phải nói "20 mở
rộng tập ứng viên", không nói "rerank ở 10 kém hiệu quả".

**9. Tiền:** probe 4 shape **$0,02499** + 5 lượt **$0,48568** = **≈ $0,511 / trần $0,65** (ngân sách duyệt $0,67). Trong đó 4 lượt
hợp lệ **$0,39310**; `rc20b` là lượt **thay thế** (chạy lại lượt trượt cổng) chứ **không** cộng thêm vào lưới. Không chạm trần; số
lượt đã dùng = **5** = trần cấu trúc (4 lượt đăng ký + 1 lượt chạy lại).

**Kết luận RQ2 (bằng số).** (a) **RJ vs không rerank** (`b2`, rc=20, cùng 255 câu): R@10 **+0,0686** [+0,0314; +0,1078] p=0,002;
MRR **+0,1420** p=0,000. (b) **RJ vs R1** (rc=20): R@5 **+0,0373** [+0,0059; +0,0725] p=0,022 · MRR **+0,0582**
[+0,0212; +0,0979] p=0,000 · nDCG@10 **+0,0452** [+0,0181; +0,0760] p=0,000 · R@10 +0,0098 **trong nhiễu** (p=0,420). (c) Đổi lại:
p50 **bước rerank** **759 ms** vs **11 147 ms** (R1 cục bộ) và giá **$0,37/1.000 câu** (R1: $0 nhưng chậm ~15×). Đường cong trên
trục `--rerank-candidates`: `rc10` kém `rc20` rõ rệt (R@10 −0,0588, độ trễ không tách được), `rc35` = **trần là pool + độ trễ
không tách được + trong nhiễu** ⇒ **điểm gối là 20**, thêm ứng viên không mua được gì mà đắt hơn 62 %.

**Đạt/không đạt tiêu chí:** **#1** (hàng RJ trong bảng cùng đơn vị: Δ, ms, $/1.000 câu, tỷ lệ hạ cấp) → **đạt**, mục 1–3. **#2**
(tỷ lệ hạ cấp < 1 %) → **đạt ở cả 4 lượt hợp lệ**: 0/255 · 0/255 · 2/255 = **0,78 %** · 1/255 = 0,39 %; **không đạt** ở `rc20b`
(7/255 = **2,7 %**) nên lượt đó bị loại — hàng rc=20 dùng `rc20` (degraded 0), `rc20c` chỉ dùng làm cặp độ ổn định. **#3** (hai lượt
dev + trùng top-10) → **đạt**, mục 5. **#4** (lý do không chạy được) → không áp dụng.

### 06/11/2026 — bổ sung của SA: `b2rj` vs `b2r2` (so cặp, mốc là RJ)

Trước đó SA trình bày trong trao đổi một bảng "RJ vs R2" với Δ lấy bằng **trừ số tổng hợp** và **p lấy nhầm của phép so khác** (p của R2 so
R1). Sai. Số đúng dưới đây chạy `scripts/compare_arms.py` với **mốc = `b2rj` rc=20**, paired bootstrap 1 000 mẫu, cùng 255 câu:

| metric | `b2rj` rc=20 | `b2r2` rc=20 | Δ (RJ − R2) | CI 95 % | p |
|---|---:|---:|---|---|---:|
| Recall@5 | 0,5000 | 0,4118 | **+0,0882** | [+0,0471; +0,1275] | 0,000 |
| Recall@10 | 0,5353 | 0,4882 | **+0,0471** | [+0,0176; +0,0765] | **0,002** |
| MRR | 0,4569 | 0,3529 | **+0,1041** | [+0,0638; +0,1507] | 0,000 |
| nDCG@10 | 0,4585 | 0,3696 | **+0,0890** | [+0,0587; +0,1242] | 0,000 |

Δ thoạt nhìn gần giống bản sai (vì Δ từng câu ổn định) nhưng **p đúng là 0,002 cho Recall@10**, không phải 0,010. Đây vẫn là **so sánh hậu
định** (không có trong đăng ký trước) — mọi bảng trích số này phải ghi nhãn đó.

### 06/11/2026 — chủ dự án duyệt đo lại để lấy `degraded_reason` (lượt `rc20d`)

**Quyết định của chủ dự án:** câu hỏi mở "vì sao phải thêm `degraded_reason`, đo lại luôn (tốn tiền vẫn chấp nhận)" ⇒ duyệt
**một** lượt `b2rj` rc=20 nữa. Không phải điểm đo mới: **hash không đổi** `6641849036d6118e`, mode `batch`, cùng 255 câu, cùng
Bản corpus — chỉ thêm một khoá **additive** trong tệp `--out`.

**Vì sao cần:** cổng "< 1 %" của ADR-0026 hiện **không hành động được**. Hàng rc=20 chạy hợp lệ có 0/255 hạ cấp, nhưng `rc20c`
2/255 = 0,78 % (sát ngưỡng) và `rc20b` **7/255 = 2,7 %** bị loại — lý do thì **không đọc lại được**: vết chỉ giữ **một** ô
`degraded_reason` cho cả lượt, `--out` không lưu nó, và lượt chẩn đoán 15 request riêng (`chan-doan.py`) **không tái hiện** được lỗi
nào. Không biết là `timeout` thì sửa `JEV_TIMEOUT_SECONDS`, là `het_quota` thì sửa semaphore/retry, là schema thì sửa request — ba
hướng sửa khác nhau, nên đoán là vô nghĩa.

**Thay đổi code (additive, không đổi số):** `scripts/eval_retrieval.py::_jev_summary` thêm
`degraded_reasons = {qid: lý do}` cho đúng những câu mà **bước rerank** bị hạ cấp; tệp của biến thể không RJ vẫn **không có** khoá
`jev` nên mọi tệp cũ y hệt. Test `tests/test_eval_retrieval.py::test_jev_summary_cong_don_va_tra_none_khi_khong_phai_rj` cập nhật
theo hợp đồng mới.

**Lượt chạy:** `artifacts/p6-rj/one.sh 20 rc20d` → `artifacts/p6-rj/b2rj-rc20d.json`, log `turn-rc20d.log`. Không dùng làm hàng
số chính thức (hàng rc=20 vẫn là `rc20`); đây là **lượt chẩn đoán** có cùng hash. Trần tiền: $0,5107 đã tiêu + ≈ $0,095 ⇒ ≈ $0,606,
vẫn dưới trần cứng $0,65 đã đăng ký. Hết trần ⇒ **không** chạy thêm lượt nào nữa nếu chưa xin chủ dự án.

**Kết quả lượt `rc20d` (23:20:28 → 23:25:21 ngày 06/11/2026, 4 ph 53 s):**

| | `rc20` (chính thức) | `rc20c` (cặp ổn định) | **`rc20d` (chẩn đoán)** |
|---|---:|---:|---:|
| Recall@5 | 0,5000 | 0,5078 | 0,5000 |
| Recall@10 | 0,5353 | 0,5471 | 0,5431 |
| MRR | 0,4569 | 0,4600 | 0,4547 |
| nDCG@10 | 0,4585 | 0,4649 | 0,4590 |
| hạ cấp bước rerank | 0/255 | 2/255 | **1/255 = 0,39 %** |
| tiền | $0,09544 | $0,09450 | **$0,09514** |
| retries (429/529) | 0 | 0 | **0** |
| `ms_p50` / `ms_p95` bước rerank | 758,6 / 1 542,1 ms | 758,1 / 1 555,8 ms | 773,7 / 1 537,2 ms |

**Lý do hạ cấp, đo được (lần đầu):** `{"devset-v1:35": "rerank tắt (timeout): giữ thứ tự cũ"}` — **1 câu, lý do `timeout`**.
`retries = 0` loại trừ 429/529 (`het_quota` luôn thử lại trước khi hạ cấp), schema cũng loại luôn (schema hỏng thì mọi câu trong lượt
hỏng, không phải 1). Tức cơ chế là **đuôi độ trễ vượt `JEV_TIMEOUT_SECONDS` = 2 s** (mặc định trong code, `.env` để trống) — khớp
với p95 bước rerank 1 537 ms của chính lượt này.

**Ba số R@10 của ba lượt cùng hash:** 0,5353 · 0,5471 · 0,5431 (biên độ 1,2 điểm) ⇒ lượt chẩn đoán nằm gọn trong phân bố đã biết,
không phải điểm đo mới và **không** thay hàng chính thức.

**Trạng thái cổng ADR-0026:** 1/255 = 0,39 % **< 1 %** ⇒ đạt. Không cần sửa code để ship. Nhưng biên an toàn mỏng (p95 1,5 s so trần
2 s) ⇒ nếu muốn chắc, nâng `JEV_TIMEOUT_SECONDS` lên 3 trong `.env` rồi đo lại **một** lượt để xác nhận hạ cấp về 0; lượt đó tốn
≈ $0,095 và **vượt trần $0,65** (đã tiêu $0,60581) nên phải xin chủ dự án trước.

Bản gom để viết chương RQ2 (cổng ADR-0026 + 5 lượt + lượt `rc20d` + cách trích): `docs/report/ghi-chu-ha-cap-rj.md`.

### 06/11/2026 — chủ dự án duyệt **vượt trần** để xác nhận timeout 3 s (lượt `rc20e`)

**Quyết định:** chủ dự án nâng `JEV_TIMEOUT_SECONDS=3` trong `.env` (biến mặc định 2 s, dùng chung cho cả cổng quyết
định Jev — `src/traffic_law_chatbot/answer/jev.py:556`) và **duyệt chạy thêm một lượt vượt trần $0,65** để xác nhận cơ chế.

**Lượt chạy:** `artifacts/p6-rj/one.sh 20 rc20e` → `b2rj-rc20e.json`. Cùng `config_hash` `6641849036d6118e` (timeout là
biến môi trường, **không** vào hash cấu hình), cùng 255 câu, mode `batch`, `noul_sha d8e253de`.

**Kỳ vọng ghi trước:** nếu đúng cơ chế `timeout`, lượt này phải có `degraded = 0/255` (p95 bước rerank đo được
1 537 ms < 3 s) và các ô số phải nằm trong biên độ giữa các lượt cùng hash (R@10 0,5353 · 0,5471 · 0,5431).
**Nếu vẫn > 0** thì lý do mới là phát hiện: phải đọc `degraded_reasons` chứ không được suy tiếp.

**Tiền:** $0,60581 đã tiêu + ≈ $0,095 ⇒ ≈ **$0,7008**, tức **vượt** trần đăng ký $0,65 — chủ dự án duyệt 06/11/2026.
Lượt này là **chẩn đoán**, không phải điểm đo mới; hàng chính thức rc=20 vẫn là `rc20`.

**Kết quả `rc20e` (23:39:14 → 23:43:56, 4 ph 42 s, `JEV_TIMEOUT_SECONDS=3`):**

| | `rc20` | `rc20c` | `rc20d` | **`rc20e` (3 s)** |
|---|---:|---:|---:|---:|
| hạ cấp bước rerank | 0/255 | 2/255 | 1/255 | **0/255** |
| lý do | — | không lưu | `timeout` | **rỗng** |
| `ms_p50` / `ms_p95` | 758,6 / 1 542,1 ms | 758,1 / 1 555,8 ms | 773,7 / 1 537,2 ms | 758,0 / 1 530,3 ms |
| R@5 / R@10 | 0,5000 / 0,5353 | 0,5078 / 0,5471 | 0,5000 / 0,5431 | 0,5039 / 0,5353 |
| MRR / nDCG@10 | 0,4569 / 0,4585 | 0,4600 / 0,4649 | 0,4547 / 0,4590 | 0,4626 / 0,4634 |
| tiền | $0,09544 | $0,09450 | $0,09514 | $0,09544 |

**Khớp kỳ vọng ghi trước** (hạ cấp 0/255, số trong biên độ các lượt cùng hash). Cơ chế **xác nhận**: trần 3 s > p95 1 530 ms
⇒ hết hạ cấp. Tổng chi hàng RJ: probe $0,02499 + 7 lượt $0,67625 = **$0,7012** (chủ dự án duyệt vượt trần cho 2 lượt chẩn đoán).

**Còn treo (sổ sách, không phải số):** `.env.example:88` vẫn ghi mặc định 2 s trong khi `.env` chạy 3 s; biến này dùng chung
cho cổng quyết định Jev (`answer/jev.py:556`) nên nếu muốn ship 3 s thì phải ghi addendum ADR-0026 + sửa `.env.example`, và
mọi số RQ3 đo ở trần 2 s phải ghi rõ cấu hình.

**Đã đóng 07/11/2026:** mặc định **3 s** đã vào code + `.env.example` + addendum ADR-0026 (đăng ký ở ticket P4-14).
Vế cuối câu trên là **SAI** và đã sửa ở báo cáo: RQ3 **không** phụ thuộc trần này vì lượt gold-100 chạy **không** Jev
(`scripts/eval_answer.py:259-267`, `answer/turn.py:233-235`).
