# 15: Biến thể rerank RJ — Jev qua API, hàng RQ2 (ADR-0026)

**What to build:** backend `rj` trong tầng truy hồi, dùng chung client Jev với ticket 14 (ADR-0026).

**Hợp đồng giữ nguyên** như bước `rerank` hiện có (`retrieval/retriever.py`, `_step_rerank`): chỉ chấm lại ứng viên **nội
dung** của hybrid; chunk do bước cấu trúc (S1/S3a/S2) chọn **không** bị chấm lại; mỗi Câu hỏi con chấm pool riêng rồi gộp
theo hạn mức; chấm đúng `chunk["text"]`.

**Cách chấm:** mỗi phần gửi Jev state gồm câu của phần đó + các chunk của pool **đánh số**; mỗi chunk một câu hỏi **Noul**
"đoạn i có chứa quy định trả lời trực tiếp câu hỏi không?"; thứ tự mới = xác suất giảm dần, hoà thì giữ thứ tự hybrid.
Context không đủ chỗ ⇒ gửi mỗi chunk một request song song; **cách gửi ghi vào cấu hình biến thể và mã băm cấu hình**.
Câu chữ câu hỏi Noul và ngưỡng (nếu có) **đóng băng + ghi mã băm trước khi chạy gold**.

**Biến thể:** `b2rj` (`bm25 → dense → rrf → rerank`, `rerank="rj"`) để so trực tiếp với `b2r1`/`b2r2`, và `rj` (thêm `s1`)
như `r1`/`r2`. Pool 20 như R1, N = 10 (ADR-0018).

**Hạ cấp:** Jev lỗi/timeout/hết quota ⇒ giữ thứ tự hybrid + ghi `degraded_reason`; lượt đo có câu bị hạ cấp phải báo **số câu
đó** và **không** được tính như số của RJ.

**Đo (đăng ký trước):** trên dev set (ADR-0009), đúng các tầng R1 đã dùng — dev hợp nhất **127 câu** và tầng mới **128 câu**.
Quy tắc bật là **ADR-0019 so với `b2`** (bước liền trước). So **RJ với R1** theo cặp (paired bootstrap, cùng câu, cùng Bản
corpus) được **báo cáo nhưng không phải điều kiện bật**. Ghi p50/p95 của **bước `rerank`** (gồm mạng) và chi phí/câu. Chạy
trên **Arch** (cần dense thật). Chạy lại dev **hai lần** và báo tỷ lệ câu có thứ tự top-10 trùng nhau (Jev là API đóng).
Gold **không** chạy lại ở chế độ answer: hàng RJ trên gold chỉ là **retrieval-only** (mode Evidence, không sinh câu trả
lời), đúng lượt một-lần của ADR-0009 (`.scratch/p4-answer-product/gold-100/RESULTS.md` §6, ticket P6-07); mọi so sánh
chất lượng câu trả lời của RJ chạy trên dev.

**Tiêu chí dùng trong sản phẩm:** RJ thành rerank của bản public khi **qua ADR-0019 trên dev** *và* **p95 bước rerank ≤ 2 s**
*và* **tỷ lệ hạ cấp trên dev < 1%**; khi đó ghi addendum vào ADR-0020, còn cấu hình mặc định của bản tự host vẫn là
`b2s1s3a` không rerank. Không đạt ⇒ RJ chỉ là một hàng của bảng ablation, kể cả kết quả âm.

**Ghi trong báo cáo:** tên/phiên bản Jev mà API trả về (nếu có) + ngày đo; câu hỏi dev/gold và chunk (văn bản luật công khai)
**được gửi tới TypeSafe qua OpenRouter** khi đo (ADR-0026 addendum 01/11/2026); đây là giới hạn tái lập của hàng RJ. Khoá
dùng là `OPENROUTER_API_KEY`, chung ngân sách với LLM sinh văn bản, nên ước chi phí lưới pool trước khi chạy.

**Đọc trước:** **ADR-0026**, ADR-0024, ADR-0018, ADR-0019, ADR-0020, `retrieval/retriever.py`, `scripts/eval_retrieval.py`,
harness P3-18 (`.scratch/p3-retrieval-seam/issues/18-ablation-and-default-config.md`).

**Chạy trên:** Arch (dense thật; Ubuntu chỉ viết code + test với Jev giả).

**Blocked by:** 14 (client Jev dùng chung) — phần biến thể + cấu hình trong harness làm song song được. Khoá **không còn**
là chặn; chặn thật là đóng băng câu hỏi Noul + ngân sách.

**Status:** done (biến thể RJ đã vào code: `retrieval/rerank.py` khoá `rj:<mode>:<noul_sha>`, `b2rj`/`rj` trong
`VARIANTS`; hàng RQ2 đo ở `p6-measurement/07-rq2-rj-row.md` — 4 lượt hợp lệ, hạ cấp 0–0,78 %, p95 **bước** 1 402–1 733 ms,
$0,37/1.000 câu ở pool 20; quyết định bật Jev mặc định ở ADR-0030, và ADR-0020 **đã có** addendum 08/11/2026 ghi đúng việc đó (bản đầu của câu này
 nói "không cần addendum" là sai — sửa 19/11/2026). Hạn chế so với
checklist gốc: **tên model không nằm trong `config_hash`** — ghim bằng `JEV_MODEL` và ghi `model` response vào trace)

## Comments
- **2026-11-01 — ước chi phí hàng RJ (đo thật qua OpenRouter, `typesafe/jev-1.14-20261014`):** $0,00023 (pool 20),
  $0,00056 (pool 50), $0,00107 (pool 100) mỗi câu; 128 câu dev × 3 pool × 2 lượt ≈ **$0,48**, gold 100 câu một lượt ≈
  **$0,19** ⇒ **≈ $0,67** cho cả hàng RJ. Độ trễ đo được p50 0,7–1,0 s, p95 ≤ 1,5 s ở cả ba pool (15 lượt) ⇒ cổng
  p95 ≤ 2 s trông khả thi, nhưng phải đo đủ 128 câu trước khi trích vào báo cáo.

- [ ] `b2rj`/`rj` chạy được với Jev giả; chỉ chấm lại ứng viên nội dung, chunk của S1/S3a/S2 giữ nguyên (test)
- [ ] Mã băm cấu hình gồm cách gửi (một request nhiều chunk / mỗi chunk một request) và tên Jev
- [ ] Hạ cấp: Jev lỗi/timeout ⇒ giữ thứ tự hybrid + `degraded_reason`; báo cáo nêu số câu bị hạ cấp
- [ ] Câu chữ Noul + ngưỡng đóng băng, có mã băm, ghi trước lượt gold
- [ ] Số dev 2 tầng (127 + 128 câu) + paired bootstrap RJ vs R1 + p50/p95 bước rerank + chi phí/câu → Comments
- [ ] Chạy lại dev lần hai: báo tỷ lệ câu trùng thứ tự top-10
- [ ] `uv run ruff check` sạch

## Comments
- **2026-11-02 — shape request của RJ khác lần đo 01/11, phải probe trước khi đóng băng cấu hình:**
  - Lần đo lưới pool 01/11 (Comments ticket 14) đã gửi **pool 20/50/100 chunk trong `state`** và không vỡ context
    (p50 1,04 s ở pool 100, 0/15 lượt > 2 s) ⇒ **batch cả pool vào một request là khả thi**. Nhưng shape đó dùng 4 câu
    Q1–Q4 cố định; RJ cần **một câu Noul cho mỗi chunk** (100 câu hỏi/lượt) — phần này **chưa đo**.
  - Trước khi viết code `rj`: probe 4 lượt (10/25/50/100 câu Noul, state = câu hỏi + đúng pool chunk thật), đo ms và xem
    có lỗi 422/400 vì giới hạn "64k token/request + 32k/câu" (đã ghi ở Comments ticket 14). Chi phí < $0,005.
    Con số thu được đi vào mã băm cấu hình cùng câu chữ Noul.
  - `ask_jev` **không dùng lại được nguyên**: `_questions()` (`answer/jev.py:128`) dựng cứng 4 câu Q1–Q4 và chỉ nhận
    `candidates` cho Q2 (map id → câu hỏi ngắn, không phải text chunk). Ticket này cần shape request riêng, chỉ tái dùng
    phần HTTP + parse `usage.cost`/`model`.
  - Batch **không giảm tiền**: chi phí tuyến tính theo token đầu vào (`_USD_PER_INPUT_TOKEN = 0,042/1M`, `jev.py:126`),
    tổng token pool không đổi. Batch chỉ mua độ trễ — mà p95 bước `rerank` ≤ 2 s là tiêu chí bật RJ (ADR-0026).
    Nếu buộc cắt nhỏ request thì overhead ~760 token/lượt (suy từ lượt đo 2 ứng viên: $3,2e-05 ≈ 760 token) ⇒ **+26%**
    chi phí ở pool 100 khi chia 10 chunk/lượt. Ước $0,48 của hàng RJ giả định **một request mỗi pool**.

### 06/11/2026 — kế hoạch P4-15 (chỉ kế hoạch, chưa code; viết trong lúc chờ lưới K1-2 chạy)

Người viết chỉ **đọc** code; không sửa `src/`/`scripts/` (lưới `--rerank-candidates` đang chạy, ticket 10). Mọi con số dưới
đây là **dẫn lại** số đã đo 01/11/2026, không phải số mới.

**1. Hợp đồng phải giữ nguyên (đọc `_step_rerank`, `retrieval/retriever.py:510-564`)** — 5 điểm, RJ chỉ thay **bộ chấm**:
chỉ chấm ứng viên **nội dung** (`:526-528`); mỗi phần (:528) lấy `group[: rerank_pool]` của **chính phần đó** (`:529`), chấm
`chunk["text"]` (`:540-543`); xếp theo điểm giảm dần, hoà giữ thứ tự vào (`rerank.reranked_order`); gộp theo hạn mức rồi
**ghép sau** chunk cấu trúc (`:558-563`); mọi lỗi ⇒ hạ cấp, không ném (`:547-557`).

**2. Ba điểm nối code (không cần cờ mới)**

- `VARIANTS` (`retriever.py:1359+`): thêm `b2rj` (`bm25,dense,rrf,rerank`, `rerank="rj"`) và `rj` (+`s1`) như `r1`/`r2`.
  `scripts/eval_retrieval.py` không cần cờ: `--variant b2rj` + `--rerank-candidates` đã đủ (`:402-411`, `:521-528`).
- `_rerank_backend` (`:480-507`) **không** dùng lại được: nó cache theo `(model_key, r2_weights)`, nạp model GPU và ném
  `ValueError("model rerank lạ")` cho khoá khác `r1/r2` (`:502`). Nhánh `rj` phải **rẽ trước** chỗ đó và **không** đi qua
  `_GPU_LOCK` (`:540`) — chờ mạng 1 s mà giữ khoá GPU là sai ngữ nghĩa.
- `answer/turn.py:304` gọi `retriever.search` qua `asyncio.to_thread`; harness gọi đồng bộ ở main thread ⇒ **không có event
  loop đang chạy** ở cả hai đường, nên wrapper đồng bộ của RJ được phép `asyncio.run(...)`. Đừng gọi từ trong một coroutine.

**3. Shape request — chưa chốt được bằng đọc code, phải probe (đã ghi ở Comments 02/11)**
`ask_jev` (`answer/jev.py:199`) dựng cứng Q1–Q4 (`_questions`, `:154`) và Q2 là `"choice"` trên câu dựng sẵn ngắn — không
diễn đạt được **một câu Noul cho mỗi chunk**. Kế hoạch: thêm hàm **mới** cùng module (ví dụ `ask_jev_noul(state, questions,
…)`) tái dùng `endpoint()` (`:184`), httpx, parse `answers/usage.cost/model`; **không** sửa `ask_jev` (ticket 14 đang dùng).
Hai mode phải so trước khi đóng băng: `batch` (một request cho cả pool, 100 câu hỏi/lượt ở pool 100) và `per_chunk`
(song song, mỗi chunk một request). Probe 4 lượt (10/25/50/100 câu Noul, state = câu hỏi + đúng pool chunk thật) để biết
mode nào vừa context 64k/request + 32k/câu, **< $0,005**; số đo vào hash cùng câu chữ Noul. Nhắc lại số đã có: batch **không
giảm tiền** (chi phí tuyến tính theo token vào, `_USD_PER_INPUT_TOKEN`), chỉ giảm độ trễ; cắt nhỏ làm tăng ~26 % chi phí ở
pool 100.

**4. Đóng băng câu chữ Noul + mã băm**
Đề xuất file dữ liệu trong repo theo mẫu `docs/corpus/query_normalization.toml` (dòng `status = "đã duyệt"`), ví dụ
`docs/prompts/rj-noul.toml`; sha256 của nội dung đóng băng được ghi vào trace, vào Comments và **vào `config_hash`** để hai
bản Noul khác nhau không đội cùng một hash. Đổi câu chữ sau khi có số = đổi hash = phải đăng ký lại (ADR-0026).

**5. `JEV_MODEL` phải ghim, không dùng alias**
`jev.py:129` mặc định `_MODEL = "jev-latest"` — **alias trượt phiên bản**. Lượt đo phải đặt
`JEV_MODEL=typesafe/jev-1.14-20261014` (id thật quan sát 01/11/2026) và **ghi `model` từ response** vào trace; harness in
model ra log để phân tích kiểm cả lượt dùng một model. Nếu env rỗng thì lượt đo **không được coi là số của RJ** (ghi rõ là
alias), không lặng lẽ dùng `jev-latest`.

**6. Hạ cấp (`degraded_reason`)**
`JevError.reason` ∈ `loi` | `het_quota` | `timeout` (`jev.py:221-226`). RJ bắt các lỗi này **trong nhánh rj** rồi đặt
`degraded_reason = f"rerank tắt (JevError:{reason})"`, giữ nguyên thứ tự hybrid, `steps["rerank"]["candidates"] = 0` — y như
đường `ModelUnavailable` hiện có (`:547-557`). Lượt đo in `rerank: hạ cấp x/y câu` (mẫu dòng `dense: hạ cấp …` của harness)
và số câu hạ cấp **không** được tính là số của RJ.

**7. Mã băm cấu hình — có một cái bẫy phải chốt trước khi code**
`config_hash` băm **mọi** field trừ `name` (`retriever.py:202-212`). Thêm một field mới vào `VariantConfig` (ví dụ
`rj_mode`) sẽ đổi hash của **toàn bộ** biến thể ⇒ vỡ audit trail của các hash đã đăng ký và đã công bố
(`da7cd78817744376`, `8ce2df7b5d3ed317`, `7416d353915ee480`) và mọi bảng đã chép hash đó. Hai lựa chọn:

- **(A) Thêm field** — rõ ràng về kiểu, nhưng phải rebase hash ở ticket 05/06/10 + ADR + `HANDOFF.md`; **không khuyến nghị**.
- **(B) Mã hoá trong `rerank` sẵn có** — `rerank="rj:batch:<noul_sha8>"` / `rj:per_chunk:<noul_sha8>`; `_step_rerank` tách
  tiền tố, `r1`/`r2` giữ nguyên hash từng bit. Nhỏ nhất, không đụng số đã công bố. **Đề xuất (B)**.

**8. Harness phải ghi thêm (chặn chính tiêu chí của ticket này)**
ADR-0026 đòi p50/p95 của **bước `rerank`**, nhưng payload `--out` (`scripts/eval_retrieval.py:567-585`) chỉ có `latency_ms`
**tổng** các bước, không có `steps` ⇒ **không đọc được** p50/p95 bước rerank, cũng không đọc được `steps.rerank.candidates`
(nợ của ticket 10). Đề xuất thêm **một khoá** `steps` (hoặc `steps_ms`) vào payload, additive, theo đúng cách P3-18 đã thêm
`tiers`/`latency_ms`; không đổi khoá cũ. Cần SA chốt vì nó đổi shape tệp `--out`.

**9. Test cần có (tất định, không mạng; seam = monkeypatch `RT._RERANK_BACKEND` + hàm chấm giả như
`tests/test_retriever.py:501-514`)**

1. `rj` xếp theo điểm giảm dần, hoà giữ thứ tự hybrid; Bằng chứng vẫn đúng N.
2. Chỉ chấm lại ứng viên **nội dung**: chunk của S1 giữ vị trí đầu (dùng biến thể `rj` có `s1`).
3. Câu nhiều phần: mỗi phần chấm pool **của phần đó** với **câu của phần đó** (assert chuỗi nhận được).
4. Hạ cấp `timeout`: thứ tự = hybrid, `degraded_reason` chứa `timeout`, `steps.rerank.candidates == 0`.
5. Hạ cấp `het_quota` (429/529): cùng đường, reason khác.
6. Hash: `rj:batch:<h>` ≠ `rj:per_chunk:<h>`; **và** `r1`/`r2` với `rerank_pool=20` giữ đúng hash cũ (test hồi quy chống vỡ
   audit trail — nếu chọn (A) thì test này phải viết lại theo hash mới, có chủ ý).
7. Trace bước rerank ghi `model` thật + `cost_usd` + `ms`; `VARIANTS` có `b2rj`/`rj` và `--variant b2rj` chạy được (import
   harness như `tests/test_rerank.py:26-40` đang làm).

**10. Thứ tự thi công và chi phí**

1. Probe 4 lượt shape request (Arch, < $0,005) → 2. chốt mode + câu chữ Noul + sha256 → 3. code nhánh rj + 2 biến thể +
payload `steps` → 4. 7 test (máy nào cũng được, Jev giả) → 5. chạy dev **hai lượt** trên Arch (dense thật) → 6. bảng +
Comments. Ước tiền: **≈ $0,48** cho 2 lượt × 3 pool × 2 tầng theo đơn giá 01/11/2026 ($0,00023/$0,00056/$0,00107 mỗi câu ở pool
20/50/100), cộng probe; **không** chạy gold ở chế độ answer (ADR-0009). Thời gian chờ mạng: batch ≈ 1 s/câu ⇒ ~5 phút/lượt;
per_chunk (20 request/lượt) ≈ 25 phút/lượt — nên mode ảnh hưởng trực tiếp tới tiêu chí p95 ≤ 2 s.

**11. Cần chủ dự án/SA chốt trước khi code**

- (a) Hash: phương án **(B)** `rerank="rj:<mode>:<noul_sha8>"` hay (A) thêm field + rebase hash?
- (b) Thêm khoá `steps` vào payload `--out` (cần cho p50/p95 bước rerank **và** trả nợ `steps.rerank.candidates` của ticket
  10) — đồng ý additive?
- (c) `JEV_MODEL` ghim `typesafe/jev-1.14-20261014`; env rỗng thì **dừng** lượt đo hay chỉ cảnh báo?
- (d) Trần tiền **$1** cho cả P4-15 (probe + dev 2 lượt); vượt thì dừng và báo.
- (e) Hai tầng dev "127 câu" và "128 câu" trong thân ticket là số cũ — phải phát biểu lại bằng **tên tệp dev hiện có**
  (`docs/gold/devset-v1*.jsonl`, 255 câu tính điểm) trước khi đăng ký trước lượt chạy.
