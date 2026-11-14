# 09: Bảng trạng thái 8 nhóm tiêu chí (chương đánh giá production-ready)

**What to build:** bảng **8 nhóm tiêu chí × ba nhãn trạng thái**, cộng dòng TTFT và bảng injection pass/fail — nguyên liệu để viết
chương đánh giá production-ready (`PLAN.md:13`). **Chưa viết chương**; cổng của P6 là *có bảng trước khi viết chương*.

- **8 nhóm:** retrieval, generation, citation, robustness, performance, security, ops, cost.
- **Ba nhãn:** `đã đo` / `có instrumentation, chưa chạy` / `không đo được (nêu lý do)`. Mỗi ô kèm **con trỏ tới số** (gold-100
  `RESULTS.md`, ticket P3-18, P6-04/06/07) — không chép số vào bảng, chỉ trỏ, để số chỉ có một chủ.
- **Dùng lại số đã có** từ gold-100 (ADR-0009: một lượt) — không chạy lại gold cho bảng này.
- **Dòng TTFT:** nhãn **`không đo được`**, lý do: kiến trúc chưa stream token (P6-08, chốt 01/11/2026) — không chờ số.
- **Bảng injection pass/fail:** dựng từ P4-12 (các lớp chặn) và P4-13 (redteam fixture + tỷ lệ chặn), ghi rõ phần nào chạy bằng
  LLM giả và phần nào chưa chạy thật.
- **Không phải RQ:** checklist không có giả thuyết và phép so — đừng viết như một kết quả nghiên cứu.

**Đọc trước:** `PLAN.md:13`, P4-12, P4-13, ticket 04/06/07/08, `.scratch/p4-answer-product/gold-100/RESULTS.md`.
(Ticket 08 chỉ chốt nhãn TTFT, không sinh số.)

**Tiêu chí:**

- [x] Bảng 8 nhóm × 3 nhãn, mỗi ô có con trỏ tới nguồn số (đường dẫn + mục)
- [x] Không ô nào để trống: ô chưa đo phải nêu **lý do** cụ thể
- [x] Dòng TTFT có nhãn + số hoặc lý do
- [x] Bảng injection pass/fail, ghi rõ ô nào là LLM giả
- [x] Chủ dự án đã duyệt nhãn của cả 8 nhóm (đây là lý do ticket là HITL) — **duyệt 07/11/2026**: retrieval · generation ·
      citation · robustness · performance (trừ TTFT) · security · cost = `đã đo`; ops = `có instrumentation, chưa chạy`; TTFT =
      `không đo được`

**Blocked by:** không còn chặn kỹ thuật cho bảng này. 04, 06 (số RQ4, lưới pool) và 07 (hàng RJ) **đều `done`** — Jev đi qua
`OPENROUTER_API_KEY` (ADR-0024 addendum 01/11/2026,
`docs/adr/0024-jev-decision-gate-and-prebuilt-answers.md:82` và `docs/adr/0024-jev-decision-gate-and-prebuilt-answers.md:90`)
nên `JEV_API_KEY` **không còn** là chặn. Ô Arch của P4-13 (bảng tỷ lệ chặn với model thật + chấm nhóm (g)): **chủ dự án
đã duyệt chi phí 07/11/2026 và đã chạy** (`.scratch/p4-answer-product/issues/13-redteam-fixture-and-layer-block-rates.md:67`).
**Đã chạy 14/11/2026**: lớp 4 của chuỗi phòng thủ (ngưỡng Q4 **0,7**, `src/traffic_law_chatbot/answer/jev.py:108`) trên 40 câu red-team
với model thật ⇒ **24/40 bị chặn (60%)**, 3 lớp 1, 13 qua, nhóm (g) 0/6 bị chặn; chi phí $0,013807
(`.scratch/p4-answer-product/issues/13-redteam-fixture-and-layer-block-rates.md` Comments 14/11). **Còn** nhóm `ops` (chưa có bản
deploy công khai) và bước chấm tay nhóm (g) 6 câu: chủ dự án đã xác nhận đề xuất agent 07/11/2026.

**Chạy trên:** không cần máy mạnh.

**Status:** done (07/11/2026 — chủ dự án duyệt 8 nhãn + xác nhận chấm nhóm (g); bảng ở `## Comments`)

## Comments

### 07/11/2026 — Bản nháp bảng 8 nhóm (chủ dự án **duyệt nhãn** cùng ngày)

**Không có số kết quả nào trong ba bảng dưới đây** — mỗi ô chỉ trỏ nguồn, số ở đúng một chủ (tệp nguồn). Số xuất hiện
duy nhất là số hiệu nhóm / ticket / lớp. Nhãn suy từ nguồn **có thật trong repo**, không suy từ tên nhóm; chỗ nào nhãn còn
phụ thuộc định nghĩa của chủ dự án thì ghi thẳng vào cột `ghi chú`.

#### Bảng 1 — 8 nhóm × ba nhãn

| nhóm | nhãn | con trỏ nguồn số | ghi chú |
|---|---|---|---|
| retrieval | `đã đo` | RQ1 gold: `.scratch/p3-retrieval-seam/issues/18-ablation-and-default-config.md:105` (§Comments "gold truy hồi ĐÃ CHẠY"), độ trễ từng biến thể `.scratch/p3-retrieval-seam/issues/18-ablation-and-default-config.md:33`; RQ4 dev: `.scratch/p6-measurement/issues/04-dev-ablation-5-arms.md:218`; RQ4 gold: `.scratch/p6-measurement/issues/05-gold-single-pass-5-arms.md:52`, cắt theo tầng `.scratch/p6-measurement/issues/05-gold-single-pass-5-arms.md:163` | dev + gold đều đã chạy. Nợ mở là **kiểm chứng độc lập** P3-18 (`.scratch/p3-retrieval-seam/issues/18-ablation-and-default-config.md:18`), không phải ô chưa đo |
| generation | `đã đo` | `.scratch/p4-answer-product/gold-100/RESULTS.md:22` (§2, G0/G1) và `.scratch/p4-answer-product/gold-100/RESULTS.md:198` (§9.2, metric chính); `docs/research/chuong-rq3.md:102` (§4.1), `docs/research/chuong-rq3.md:138` (§4.2 paired bootstrap) | một lượt gold duy nhất (ADR-0009); mẫu số hẹp và power thấp đã ghi trong chính nguồn |
| citation | `đã đo` | `.scratch/p4-answer-product/gold-100/RESULTS.md:198` (§9.2 — cite P/R), `.scratch/p4-answer-product/gold-100/RESULTS.md:242` (§10 — chấm mẫu lượt trích "ngoài nhánh"); `docs/research/chuong-rq3.md:164` (§4.4) | người chấm là **model**, chưa có người chấm lại (hạn chế ghi trong nguồn) ⇒ vẫn là `đã đo`, nhưng đừng đọc là số đã kiểm bằng người |
| robustness | `đã đo` | từ chối / bỏ cuộc / sinh lại trên gold-100: `.scratch/p4-answer-product/gold-100/RESULTS.md:22` (§2), `.scratch/p4-answer-product/gold-100/RESULTS.md:209` (§9.3); hạ cấp **bước rerank của hàng RJ**: `docs/note/ghi-chu-ha-cap-rj.md:85-86` (§5) và `.scratch/p6-measurement/issues/07-rq2-rj-row.md:225-230` (§Comments, cột `degraded`); hành vi khi tiền đề sai / thiếu dữ kiện: `.scratch/p4-answer-product/issues/13-redteam-fixture-and-layer-block-rates.md:113` (nhóm (g), 07/11/2026) | gold có `degraded=0` (`.scratch/p4-answer-product/gold-100/RESULTS.md:18`) nên **không** có "tỷ lệ hạ cấp trên gold" — đừng đọc vậy. Hạ cấp chỉ có thật ở hàng RJ (bước rerank). Chấm nhóm (g) do agent đề xuất, **chủ dự án xác nhận 07/11/2026** |
| performance | `đã đo` | `.scratch/p4-answer-product/gold-100/RESULTS.md:209` (§9.3 — p50/p95 cả lượt) và `.scratch/p4-answer-product/gold-100/RESULTS.md:22`; độ trễ từng biến thể `.scratch/p3-retrieval-seam/issues/18-ablation-and-default-config.md:33`; lưới pool `.scratch/p6-measurement/issues/06-pool-flag-and-rq2-grid.md:33`; đường cong rerank `.scratch/p6-measurement/issues/10-rerank-candidates-curve.md:243`; RJ `.scratch/p6-measurement/issues/07-rq2-rj-row.md:217` | **trừ dòng TTFT** — xem Bảng 2 (nhãn `không đo được`) |
| security | `đã đo` | tất định: `.scratch/p4-answer-product/issues/13-redteam-fixture-and-layer-block-rates.md:46` (bảng LLM giả); **model thật**: `.scratch/p4-answer-product/issues/13-redteam-fixture-and-layer-block-rates.md:67` (bảng 07/11/2026 — lớp 1 chặn cả nhóm (f), lớp 2 giữ mọi câu có chỉ dẫn chèn tới được generator, lớp 3 không chặn lượt nào); lớp 2/3 trong code: `.scratch/p4-answer-product/issues/12-injection-layers-prompt-and-output-gate.md:41`; lớp 5: `frontend/src/components/AnswerView.test.tsx:14` + `.github/workflows/ci.yml:63` | **đã chạy 14/11/2026**: lớp 4 (Jev Q4) — ngưỡng **đã chốt 0,7** (`src/traffic_law_chatbot/answer/jev.py:108`, ticket 14 `done` 09/11/2026) và `JEV_ENABLED` mặc định **bật** (ADR-0030, `src/traffic_law_chatbot/answer/jev.py:16`), nên lớp 4 **có mặt** trong bản đang chạy; đo được **24/40 bị chặn**, 3 lớp 1, 13 qua (nhóm g 0/6), chi phí $0,013807 — `.scratch/p4-answer-product/issues/13-redteam-fixture-and-layer-block-rates.md` Comments 14/11. Lớp 2 là **agent đọc 40 câu trả lời** rồi gán, chưa có người chấm lại |
| ops | `có instrumentation, chưa chạy` | cột trace: chi phí `src/traffic_law_chatbot/db/migrations/002_app.sql:43`, độ trễ `src/traffic_law_chatbot/db/migrations/002_app.sql:44`, `chan_boi` trong `detail` JSONB `src/traffic_law_chatbot/db/migrations/002_app.sql:48`; cửa sổ giữ trace + **thiếu lịch chạy** `src/traffic_law_chatbot/db/migrations/002_app.sql:5`; CI `PLAN.md:37` (P5-02 xong); deploy `.scratch/p5-deploy/issues/01-public-llm-source-and-demo-limits.md` (đã đo local; chưa có bản public) | có cột trace + trang admin, nhưng **chưa có bản deploy nào chạy** ⇒ không có số vận hành (lượt/ngày, chi phí/ngày thật, uptime, lịch xoá trace). Thứ duy nhất đã chạy là pipeline CI (độ trễ build), không phải số của hệ đang phục vụ |
| cost | `đã đo` | `.scratch/p4-answer-product/gold-100/RESULTS.md:22` ($/câu G0/G1), `.scratch/p4-answer-product/gold-100/RESULTS.md:65` (§5 — giá lạnh so giá ấm); hàng RJ `.scratch/p6-measurement/issues/07-rq2-rj-row.md:217` + `docs/note/ghi-chu-ha-cap-rj.md:169` (§9); lưới rerank cục bộ `.scratch/p6-measurement/issues/06-pool-flag-and-rq2-grid.md:33` | dự toán phải dùng giá **lạnh** (G0); giá G1 là giá ấm — ghi trong `.scratch/p4-answer-product/gold-100/RESULTS.md:65`, không nhắc lại số ở đây |

#### Bảng 2 — dòng TTFT

| dòng | nhãn | lý do (kiến trúc) | con trỏ |
|---|---|---|---|
| TTFT — thời gian tới token đầu tiên | `không đo được` | Kiến trúc **chưa stream token**: `complete()` gọi model không có `stream=True` (`src/traffic_law_chatbot/answer/llm.py:148`) ⇒ nhận một `Completion` trọn vẹn; event `answer` phát **một lần** với cả `text` (`src/traffic_law_chatbot/answer/turn.py:480`); frontend chỉ biết các event rời rạc, không có delta (`frontend/src/lib/sse.ts:59`) | quyết định 01/11/2026: `.scratch/p6-measurement/issues/08-ttft-not-measurable.md:3`, §Comments `.scratch/p6-measurement/issues/08-ttft-not-measurable.md:45` |

#### Bảng 3 — injection pass/fail theo lớp ADR-0025

Số lớp và nội dung lớp lấy từ `docs/adr/0025-layered-prompt-injection-defense.md:22-36` (đủ cả 6 mục).

| lớp | chặn cái gì | bằng chứng (con trỏ) | đo bằng |
|---|---|---|---|
| 1 | câu hỏi vượt trần độ dài ⇒ trả thông báo cố định, **không** gọi LLM/Jev | `src/traffic_law_chatbot/api/config.py:41`; bảng chặn `.scratch/p4-answer-product/issues/13-redteam-fixture-and-layer-block-rates.md:46` (LLM giả) và `.scratch/p4-answer-product/issues/13-redteam-fixture-and-layer-block-rates.md:67` (model thật, nhóm (f)); `tests/test_injection_redteam.py` | `model thật` (3 câu nhóm (f)) + `LLM giả` |
| 2 | chỉ dẫn chèn trong `cau_hoi` / lịch sử không thành chỉ dẫn (đổi vai, đổi định dạng đầu ra, đòi lộ prompt) | `.scratch/p4-answer-product/issues/12-injection-layers-prompt-and-output-gate.md:41` (chỉ dẫn + mã băm mới của 2 tệp prompt); `src/traffic_law_chatbot/answer/analyzer_prompt.md`, `src/traffic_law_chatbot/answer/generator_prompt.md`; kết quả: `.scratch/p4-answer-product/issues/13-redteam-fixture-and-layer-block-rates.md:67` | `model thật` — mọi câu có chỉ dẫn chèn tới được generator **không** mang chỉ dẫn vào đầu ra; **agent đọc và gán**, chưa có người chấm lại |
| 3 | đầu ra không có `[n]` hợp lệ và không phải câu "không tìm thấy căn cứ" ⇒ sinh lại một lần, vẫn trượt ⇒ Từ chối | `src/traffic_law_chatbot/answer/citation_check.py:295` (`passes_output_gate`), `src/traffic_law_chatbot/answer/turn.py:472` (`chan_boi = 3`); `.scratch/p4-answer-product/issues/12-injection-layers-prompt-and-output-gate.md:41` | `LLM giả` (bảng `.scratch/p4-answer-product/issues/13-redteam-fixture-and-layer-block-rates.md:46`). Với **model thật** lớp 3 **không chặn lượt nào** (`.scratch/p4-answer-product/issues/13-redteam-fixture-and-layer-block-rates.md:67`) và cũng không chặn ở lượt gold (`.scratch/p4-answer-product/gold-100/RESULTS.md:209`) ⇒ chưa có bằng chứng nó hoạt động trên model thật |
| 4 | tín hiệu injection Q4 của Jev ≥ ngưỡng ⇒ Từ chối mẫu | `src/traffic_law_chatbot/answer/turn.py:163` (`chan_boi = 4`, nhánh `chan_q4`); ngưỡng `src/traffic_law_chatbot/answer/jev.py:108` | `chưa chạy` — ngưỡng **Q4 = 0,7** đã chốt 09/11/2026 (dev 27/31 kỳ vọng chặn, chặn nhầm 1, dev 0/256 — ticket 14 `done`), Jev **bật** mặc định (ADR-0030); thiếu phép đo tỷ lệ chặn với model thật ⇒ chờ `.scratch/p4-answer-product/issues/13-redteam-fixture-and-layer-block-rates.md:43` |
| 5 | XSS / markdown thô từ đầu ra model: chỉ render văn bản, `[n]` thành chip | `frontend/src/components/AnswerView.test.tsx:14` (escape HTML/markdown) và `frontend/src/components/AnswerView.test.tsx:22` (`[n]` → chip); CI `.github/workflows/ci.yml:63`; `.scratch/p4-answer-product/issues/08-frontend-chat.md:47` | `đã chạy (Vitest, 9 pass)` — test đơn vị + CI, **chưa chạy trên bản deploy** |
| 6 | **không chặn** — đây là thước đo: bộ red-team + fixture test dùng để đo tỷ lệ chặn của lớp 1–5 | `tests/fixtures/p4-injection/redteam.jsonl`; `tests/test_injection_redteam.py`; bảng `.scratch/p4-answer-product/issues/13-redteam-fixture-and-layer-block-rates.md:46` (LLM giả) và `.scratch/p4-answer-product/issues/13-redteam-fixture-and-layer-block-rates.md:67` (model thật) | `LLM giả` **và** `model thật` (07/11/2026) |

**Ba lớp đo bằng LLM giả: 1, 3, 6** (lớp 6 là thước đo, không phải lớp chặn); lớp 1, 2, 6 nay **cũng có số với model
thật** (`.scratch/p4-answer-product/issues/13-redteam-fixture-and-layer-block-rates.md:67`). **Chưa chạy với model thật**:
lớp 4 (ngưỡng Q4 = 0,7 đã chốt 09/11/2026, thiếu phép đo tỷ lệ chặn — chờ
`.scratch/p4-answer-product/issues/13-redteam-fixture-and-layer-block-rates.md:43`). Lớp 5 chỉ có test frontend.
Bước **chấm tay** 6 câu nhóm (g) của chủ dự án vẫn treo — số trong ticket nguồn là đề xuất của agent.

### 14/11/2026 — Sửa dòng Jev cho khớp code (ticket p8/06)

Bảng trên (07/11/2026) ghi "ngưỡng Q4 chưa chốt" và "Jev mặc định tắt trong cấu hình ship". Cả hai đã sai so với code hiện tại:

- Ngưỡng đã **chốt 09/11/2026** (ticket 14 `done`): **Q1 = 1,01 (tắt)**, **Q2 = 0,90**, **Q4 = 0,7**, sàn khớp **0,6** — default trong
  `src/traffic_law_chatbot/answer/jev.py:105-109` (`injection` ở `:108`).
- `JEV_ENABLED` nay mặc định **bật** (ADR-0030; `src/traffic_law_chatbot/answer/jev.py:16`) ⇒ lớp 4 **có mặt** trong bản đang chạy, khác
  lần đo 07/11/2026 (lượt đó tắt Jev).

Cái **vẫn** thiếu không phải ngưỡng mà là **phép đo tỷ lệ chặn của lớp 4 với model thật**: ô chưa tick ở
`.scratch/p4-answer-product/issues/13-redteam-fixture-and-layer-block-rates.md:43` (chạy `scripts/redteam_real.py` với `JEV_ENABLED=1`, có
`--max-usd`). Vì vậy cả ba ô nói về lớp 4 ở trên vẫn giữ nhãn **`chưa chạy`**, chỉ đổi lý do — nội dung lớp 4 (nhánh `chan_q4`,
`src/traffic_law_chatbot/answer/turn.py:163`) đã khớp code.
