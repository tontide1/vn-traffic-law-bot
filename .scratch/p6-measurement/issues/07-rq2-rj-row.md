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

**Status:** ready-for-human (chờ SA commit đăng ký trước rồi mới được chạy).
