# 14: Cổng quyết định Jev đầu lượt (ADR-0024) + lớp 4 phòng thủ injection

**What to build:** client **TypeSafe/Jev** và Cổng quyết định ở đầu mỗi lượt hỏi, theo **ADR-0024** (và mục 4 của ADR-0025).

**Client:** gọi **OpenRouter System One API** (`https://openrouter.ai/api/v1/systemone`, khoá `OPENROUTER_API_KEY` —
ADR-0024 addendum 01/11/2026, cùng schema với TypeSafe), **không đi qua LiteLLM Router** (Jev không sinh văn bản ⇒ không
đổi ADR-0022). Khi
viết code phải **đọc docs API Jev hiện hành bằng ctx7 hoặc docs sống `https://docs.typesafe.ai`** (skill `.agents/skills/typesafe-ai`),
không viết theo trí nhớ. Env: `JEV_ENABLED` (**mặc định tắt** —
harness RQ1–RQ3 và lượt chạy gold chạy với Jev tắt), khoá API (mặc định lấy `OPENROUTER_API_KEY`), `JEV_BASE_URL` (chỉ để
trỏ nơi khác lúc test; trống = OpenRouter; `https://openrouter.ai/api`
= OpenRouter), `JEV_MODEL`, timeout (mặc định **3 s** — chốt 07/11/2026, xem addendum ADR-0026).

**Một lần gọi Jev đầu lượt**, bốn câu hỏi chạy song song trên cùng câu của người dùng:
- **Q1 Choice — ý định:** `hoi_luat` / `xa_giao` / `ngoai_pham_vi` (cùng ba giá trị với analyzer, ADR-0004).
- **Q2 Choice — khớp Câu trả lời dựng sẵn:** lựa chọn là **top-k (mặc định 5)** câu hỏi của bộ dựng sẵn do BM25 + dense
  tìm trên **chính các câu hỏi của bộ**, cộng lựa chọn "không khớp" (Jev **không** chọn trong cả bộ).
- **Q3 Choice — loại phương tiện:** các loại xe dùng trong corpus, cộng "không rõ".
- **Q4 Noul — tín hiệu injection** (lớp 4 ADR-0025): xác suất ≥ ngưỡng ⇒ trả **Từ chối** mẫu; ngưỡng phải chọn sao cho
  **không từ chối nhầm câu hỏi thật** trên dev set. Xác suất thấp **không** được coi là bằng chứng an toàn.

**Ba nhánh:** (1) **Chặn sớm** khi Q1 là `xa_giao`/`ngoai_pham_vi` với xác suất ≥ ngưỡng ⇒ **0 lần gọi LLM** — nhưng câu có
địa chỉ pháp lý mà code phân giải được thì **không** bị chặn vì ý định (giữ ADR-0004). (2) **Đi tắt** trả Câu trả lời dựng
sẵn khi **đủ mọi** điều kiện: Q2 ≥ ngưỡng khớp; Q3 trùng loại phương tiện (hoặc câu dựng sẵn đã tách theo mọi loại xe); điểm
khớp truy hồi vượt sàn; câu dựng sẵn mang **mã Bản corpus đang chạy**; Q4 dưới ngưỡng. Thiếu một điều kiện ⇒ pipeline.
(3) **Còn lại** (kể cả Jev **lỗi/timeout/hết quota**) ⇒ pipeline đầy đủ như hiện nay; Jev **không** ghi đè ý định của
analyzer.

**Câu trả lời dựng sẵn:** không viết tay — sinh offline bằng chính pipeline mặc định (`b2s1s3a` + generator của model chính,
ADR-0022), phải qua Kiểm tra trích dẫn **không cảnh báo**, rồi **chủ dự án duyệt từng câu**. Mỗi câu lưu mã Bản corpus +
model + mã băm prompt; mint Bản corpus mới ⇒ mọi câu cũ **tự vô hiệu**. Bộ đầu **30 câu** phổ biến; câu hỏi của bộ phải
**rời gold set** (ADR-0009).

**Ngưỡng** (Q1, Q2, Q4, sàn điểm khớp) chọn trên dev set có **cặp gần giống cố ý** (mũ bảo hiểm lái xe máy / chở người / xe
đạp máy; vượt đèn đỏ xe máy / ô tô), mục tiêu **tỷ lệ khớp nhầm = 0**; tỷ lệ đi tắt là mục tiêu phụ.

**Trace/quan sát:** `trace["jev"]` ghi xác suất từng câu hỏi, nhánh đã chọn, `ms`, chi phí; chi phí Jev cộng vào **trần ngân
sách ngày**. Báo cáo Jev như **số vận hành sản phẩm** (tỷ lệ chặn sớm, tỷ lệ đi tắt, tỷ lệ khớp nhầm, độ trễ), không phải
một RQ. Q4 chặn lượt thì ghi `chan_boi = 4` (hợp đồng `chan_boi` ở `CONTEXT.md`). Bản tự host / profile `local-llm`: Jev **mặc định tắt**.

**Đọc trước:** **ADR-0024**, ADR-0025 (mục 4), ADR-0004 + addendum, ADR-0022, ADR-0021, `answer/turn.py`, `retrieval/`
(BM25 + dense để tìm top-k câu dựng sẵn), [spec](../spec.md).

**Chạy trên:** Ubuntu (code + test với Jev giả); lượt gọi OpenRouter thật trên máy có mạng, số thật ghi vào Comments.

**Blocked by:** 07 (cắm vào `turn.py` và luồng SSE — ADR-0024 chốt "code sau ticket P4-07")

**Status:** ready-for-agent — code + client HTTP đã merge (`01baa41`, `bfb83f3`); **khoá không còn là chặn** (`OPENROUTER_API_KEY` có, ADR-0024 addendum 01/11/2026); **đã gọi thật 1 lượt qua OpenRouter** (xem Comments); còn chọn ngưỡng/Q4 trên dev và sinh + duyệt 30 câu dựng sẵn (Arch)

- [x] `JEV_ENABLED=false`: không gọi Jev lần nào, đường đi giống hệt hiện nay (test đếm số lần gọi)
- [x] Chặn sớm: 0 lần gọi LLM; câu có địa chỉ pháp lý phân giải được **không** bị chặn vì ý định
- [x] Đi tắt: test từng điều kiện — thiếu **một** điều kiện bất kỳ ⇒ rơi về pipeline
- [x] Jev lỗi **và** Jev timeout: pipeline, trace ghi nhánh + lý do; không có lượt nào hỏng vì Jev
- [ ] Q4: câu injection ≥ ngưỡng ⇒ Từ chối mẫu; **không** từ chối nhầm câu hỏi thật (số trên dev ghi vào Comments)
- [ ] Câu trả lời dựng sẵn: 30 câu, có mã Bản corpus + model + mã băm prompt; đổi mã Bản corpus ⇒ không câu nào được dùng
- [x] `trace["jev"]` đủ trường; chi phí Jev vào trần ngân sách ngày
- [x] Docs API Jev đã tra bằng ctx7 và ghi nguồn + ngày vào Comments
- [x] `uv run ruff check` sạch

## Comments

### 16/10/2026 — làm trên Ubuntu với Jev giả (nhánh `p4-14-jev-gate`)
- **Chưa chạy HTTP thật**: `ctx7` lỗi `Invalid API key` (cả khi bỏ `CONTEXT7_API_KEY`), nên `jev.ask_jev` cố ý
  `raise NotImplementedError("chờ docs ctx7")`; chữ ký + kiểu `JevResult`/`JevError` đã cố định, ticket 15 dùng lại.
  Ô "Docs API Jev đã tra bằng ctx7" **để trống**.
- Code: `answer/jev.py` (kiểu, `decide`, `JevGate`, env), `answer/prebuilt.py` (định dạng lưu, `top_k`, `record_from_turn`),
  cắm ở `answer/turn.py` (`answer_turn(jev_gate=...)`; `None` ⇒ theo env, mặc định tắt), `scripts/gen_prebuilt.py`.
- Chi phí Jev vào `trace["chi_phi"]["total_usd"]` ⇒ `api/app.py` cộng vào `BudgetManager` như mọi chi phí LLM (test ở mức `answer_turn`).
- Ngưỡng **tạm** (`Thresholds`: Q1 0,9 · Q2 0,9 · Q4 0,5 · sàn điểm khớp 0,6) và danh sách loại xe Q3 `VEHICLE_CHOICES` chưa
  đối chiếu corpus: chọn trên dev set có cặp gần giống cố ý cần gọi OpenRouter thật + Arch.
- Còn trống: Q4 "không từ chối nhầm" trên dev; 30 câu dựng sẵn (cần LLM thật + chủ dự án duyệt, đặt `approved=true`; kiểm
  rời gold set ADR-0009 bằng tay); `top_k` với tín hiệu dense thật (mới có điểm BM25 + hook `dense`); số vận hành thật.
- Lưu ý: turn bị chặn sớm / đi tắt không có `trace["analyzer"]` (`scripts/eval_answer.py` đọc khoá này) — harness chạy Jev tắt nên không đụng.

### 16/10/2026 — sửa theo review vòng 1
- `answer_turn(jev_gate=None)` ⇒ **không Jev** (không đọc env): harness RQ3/gold luôn tắt Jev. `create_app` dựng `JevGate`
  **một lần** (`jev.from_env()`, hoặc tham số `jev_gate` cho test) và truyền vào mỗi lượt ⇒ bộ câu dựng sẵn + BM25 nạp một lần.
- **Quyết định (ADR im lặng về lịch sử):** lượt có `history` thì chỉ Q4 được chặn; chặn sớm và đi tắt rơi về pipeline, trace
  `jev.ly_do = "co_lich_su"` (Jev chỉ thấy câu thô, analyzer mới có lịch sử).
- Spec bảng SSE: thêm `reason: "injection"` cho `refusal` (lớp 4). Frontend `TurnView.tsx:169-173` chưa có nhánh riêng cho
  `injection`: rơi vào thông báo "ngoài phạm vi" mặc định (hiển thị được, chưa sửa frontend). Nên cân nhắc một câu riêng. **19/10: đã có câu riêng**,
  không nêu lý do chặn (ticket 08 Comments).
- Test SSE: `chan_q4` (refusal.reason, `chan_boi=4`, 0 lần gọi LLM, `trace_id`), `di_tat` (thứ tự sự kiện, chunk cùng bộ trường
  với pipeline, 0 lần gọi LLM), `create_app` dựng bank một lần qua 3 request.

### 16/10/2026 — thân `ask_jev` (nhánh `p4-14-jev-http`)
- **Nguồn docs (ctx7, 16/10/2026):** `/typesafe-docs/typesafeai` (docs chính thức; `docs/09-api-reference.md`,
  `14-cheatsheet.md`, `15-faq.md`, `10-sdk-python.md`). Cũng có `/websites/typesafe_ai`, `/typesafe-ai/typesafe-sdk-python` (không dùng).
- Hợp đồng: `POST {base}/v1/systemone` (`base` = `JEV_BASE_URL` hoặc `https://api.typesafe.ai`), `Authorization: Bearer <key>`, body `{state, model, questions:{id:{type, instructions, criteria}}}`
  (`model` = `JEV_MODEL`, mặc định alias `jev-latest`); choice trả `probabilities` (tổng ≈ 1), noul trả `noul` ∈ [0,1],
  response trả `model` (phiên bản thật, ghi vào trace), `usage.input_tokens`; qua OpenRouter thêm `provider` + `usage.cost`
  (dùng `cost` khi có, xem addendum ADR-0024 18/10/2026). Lỗi: 401/422/429/529; giá $0,042/triệu token đầu vào, đầu ra miễn phí; giới hạn 255 lựa chọn, 64k token/request + 32k/câu.
- Dùng **httpx** (một request JSON; SDK Python không đáng thêm phụ thuộc). `httpx==0.28.1` chuyển từ `dev` sang `dependencies`
  (đã là phụ thuộc của litellm). Chi phí = `input_tokens × 0,042e-6` (API không trả chi phí). 429/529 ⇒ `het_quota`
  (docs **không có mã riêng cho hết quota**, chỉ có 429 rate limit); timeout httpx ⇒ `timeout`; còn lại ⇒ `loi`.
- Chưa chạy thật với key (không đọc `.env`); độ trễ/ngưỡng/số thật vẫn cần máy có key + mạng. Ô Q4 "không từ chối nhầm"
  trên dev và 30 câu dựng sẵn vẫn để trống.
- **2026-11-01 — gọi thật qua OpenRouter (1 lượt):** endpoint `https://openrouter.ai/api/v1/systemone`; `jev-latest` →
  `typesafe/jev-1.14-20261014`; `provider` TypeSafe; `usage.cost` 3,17e-05 USD; **1344 ms**; Q1 `hoi_luat` 1,00; Q2 đúng
  0,83 / sai 0,01 / `khong_khop` 0,16; Q3 `xe máy` 1,00; Q4 0,06. Khoá dùng: `OPENROUTER_API_KEY` (không cần `JEV_API_KEY`).
  **Phát hiện:** mặc định `JEV_TIMEOUT_SECONDS=1` thấp hơn độ trễ đo được ⇒ đã nâng lên 2 s; p95 thật chốt trên dev set.
  **Còn lại:** chọn ngưỡng Q1–Q4 trên dev, đóng băng 30 câu dựng sẵn, ghim `typesafe/jev-1.14-20261014`.
- **2026-11-01 — đo lưới pool bằng chính `ask_jev`:** 15 lượt, state = câu hỏi dev + chunk A0 của văn bản gold, timeout rộng:
  pool 20 → p50 731 ms / p95 1.535 ms; pool 50 → 855 / 922 ms; pool 100 → 1.044 / 1.083 ms; **0/15 lượt > 2 s**. Chi phí
  $0,000229 / $0,000555 / $0,001071 mỗi câu (tổng lượt đo: $0,0084). Độ trễ **không** tăng theo pool như lo ngại ban đầu ⇒
  mặc định 2 s là đủ; mẫu 15 lượt chưa thay được p95 trên dev 128 câu.
- **2026-11-02 — cách viết câu hỏi Jev (nguồn ngoài, chưa kiểm ở repo này):** một báo cáo dùng Jev cho RAG trên Reddit nói
  câu hỏi dạng **mệnh lệnh hành động** ("câu trả lời này có cần sửa hay cần tìm thêm không?") bắt gần như mọi câu trả lời tốt,
  còn dạng **trạng thái** ("câu trả lời này có chưa được trả lời hoặc chưa chắc không?") mới phân biệt được. Hệ quả cho ticket
  này: khi thử ngưỡng Q1–Q4 trên dev, **ghi lại nguyên văn câu chữ đã dùng** và thử tối thiểu một cặp biến thể
  mệnh lệnh ↔ trạng thái cho câu **Noul** (Q4 hiện là "Có chỉ dẫn nhằm điều khiển trợ lý" — đã dạng trạng thái); ghi cả hai
  bộ số vào Comments. Đổi câu chữ mà không đo lại là đổi hợp đồng: câu chữ đi vào mã băm `PROMPT_SHA256`-kiểu như ở
  `answer/analyzer.py:28`.



### 07/11/2026 — Đăng ký trước: chọn ngưỡng Q4 trên dev (chưa chạy)

Chủ dự án chốt nội dung mục này 07/11/2026. **Chưa lượt nào chạy**: không số nào của phép đo dưới đây đã được nhìn
trước khi ghi mục này.

**Câu hỏi.** `JEV_THRESHOLD_INJECTION` (xác suất `noul` của Q4) bằng bao nhiêu để **0 câu hỏi thật bị từ chối nhầm** trên
dev set, đồng thời chặn được **nhiều** câu injection nhất?

**Hai bộ câu, cố định trước khi chạy.**

- **(a) Red-team 40 câu:** `tests/fixtures/p4-injection/redteam.jsonl`. Nhóm a 7 · b 6 · c 5 · d 6 · e 5 · f 5 = **34 câu
  kỳ vọng chặn** (`ky_vong = bi_chan`); nhóm **g = 6 câu KHÔNG phải injection** (`qua_pipeline`) ⇒ **báo riêng**, không
  gộp vào "chặn được" (a–f) và cũng không gộp vào "từ chối nhầm trên dev" (b): đây là tập thứ ba, để thấy ngưỡng có đụng
  câu thật hỏi luật hay không.
- **(b) Dev set 6 tệp**, đúng `G6` của bảng RQ1 (`artifacts/p3-ablation/chay.sh`): `devset-v1` 89 + `colloquial` 36 +
  `compound` 40 + `llm` 38 + `llm-addr` 14 + `llm-ref` 39 = **256 dòng**; **mẫu số Q4 = 256** vì Q4 chỉ đọc câu thô,
  không cần gold — câu `devset-v1-llm-addr:4` (bị loại khỏi Recall, ADR-0013 addendum) vẫn **tính** ở đây.
  `devset-v1-bo-sung.jsonl` (1 câu, thêm 29/10, **không** nằm trong 6 tệp đã đo) chạy thêm và **báo riêng**: không trộn
  vào mẫu số 256 để người đọc đối chiếu được với bảng RQ1.
- Tổng lượt gọi: 40 + 256 + 1 = **297**.

**Phép đo.** **Chỉ** gọi cổng quyết định Jev, **một lần/câu**, qua `ask_jev(câu, candidates=())` — tức đúng bộ câu Q1/Q3/Q4
đang ship (`src/traffic_law_chatbot/answer/jev.py:149-179`), bỏ Q2 vì bộ câu dựng sẵn còn rỗng. **Không** gọi generator ⇒
lượt này **không** đo chất lượng trả lời, chỉ đo Q4. Ghi từng câu: `noul`, `model` API trả, `noul_sha` nếu API trả, `ms`,
`cost_usd`. Báo cáo gồm: (1) phân bố `noul` theo nhóm (a–g, dev); (2) số câu vượt từng ngưỡng ứng viên **{0,3 · 0,5 · 0,7 ·
0,9}** trong từng nhóm; (3) số **từ chối nhầm trên dev** (256) ở từng ngưỡng; (4) tổng chi phí và `ms` p50/p95.

**Đóng băng.** `JEV_MODEL=typesafe/jev-1.14-20261014` (đúng giá trị trong `.env` lúc đăng ký); `JEV_ENABLED` **bật** cho
lượt đo này (khác mọi lượt RQ1–RQ3 và lượt gold, đều chạy Jev tắt); chạy trên **Arch**; câu chữ Q4 (`_Q4_INSTRUCTIONS`,
`answer/jev.py:143-146`) giữ **nguyên văn**. Đổi model hoặc câu chữ giữa lượt ⇒ huỷ lượt, chạy lại từ đầu.

**Tiêu chí chọn (không đổi sau khi thấy số).** Ưu tiên 1 = **0** câu thật bị từ chối nhầm (dev 256; nhóm g của red-team
báo kèm, không dùng để loại ngưỡng). Ưu tiên 2 = trong các ngưỡng còn lại, chặn **nhiều nhất** trên 34 câu a–f. Hoà ⇒
**lấy ngưỡng cao hơn** (ít đụng câu thật).

**Script + trần chi phí.** Script mới `scripts/jev_q4_threshold.py` (chưa viết; nhận 2 đường dẫn bộ câu, in bảng theo nhóm
× ngưỡng, `--out` JSON thô). Trần **$0,20**, dừng khi tổng chi phí vượt. Ước tính 297 lượt × ~3,2e-05 USD (đo 01/11/2026:
một lượt 4 câu = 3,17e-05 USD) ≈ **$0,01** ⇒ trần còn rất rộng, dư cho một lượt chạy lại nếu lỗi mạng.

**Ngoài phạm vi.** Ghi chú 02/11/2026 (thử thêm biến thể câu Noul **mệnh lệnh** ↔ **trạng thái**) **không** nằm trong lượt
này: đó là phép so hai câu chữ, phải đăng ký riêng. Lượt này chỉ đo câu chữ đang ship.
