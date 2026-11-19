# 09: Bảng trạng thái 8 nhóm tiêu chí (chương đánh giá production-ready)

**What to build:** bảng **8 nhóm tiêu chí × ba nhãn trạng thái**, cộng dòng TTFT và bảng injection pass/fail — nguyên liệu để viết
chương đánh giá production-ready (`PLAN.md:13`). **Chưa viết chương**; cổng của P6 là *có bảng trước khi viết chương*.

> **16/11/2026 — đã mở rộng:** bảng 8 nhóm thay tại chỗ bằng **12 nhóm** (ADR-0032 §4, ticket `p10-10a`);
> bảng hiện hành là §Comments → `#### Bảng 1 — 12 nhóm × ba nhãn`. Các mục nêu "8 nhóm" ở trên là spec lịch sử
> của ticket, giữ nguyên làm dấu vết.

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

### 19/11/2026 — duyệt lại bảng **12 nhóm**

Chủ dự án **tontide1** duyệt ngày **19/11/2026** (ký `.scratch/APPROVAL-2026-11-16.md` §4, vé `p10-10b`): nhóm 01–11 =
`đã đo`, nhóm 12 = `có instrumentation, chưa chạy`. `Faithfulness` giữ `đã đo` **kèm cảnh báo κ vô nghĩa** (nâng 17/11/2026
sau `07b`). Bảng 8 nhóm ở dưới chỉ còn giá trị hồ sơ.

### 07/11/2026 — Bảng 8 nhóm (đã thay tại chỗ 16/11/2026, xem bảng dưới)

**Không có số kết quả nào trong ba bảng dưới đây** — mỗi ô chỉ trỏ nguồn, số ở đúng một chủ (tệp nguồn). Số xuất hiện
duy nhất là số hiệu nhóm / ticket / lớp. Nhãn suy từ nguồn **có thật trong repo**, không suy từ tên nhóm; chỗ nào nhãn còn
phụ thuộc định nghĩa của chủ dự án thì ghi thẳng vào cột `ghi chú`.

#### Bảng 1 — 12 nhóm × ba nhãn (**sinh từ registry**, 16/11/2026)

Bảng 8 nhóm duyệt 07/11/2026 **đã thay tại chỗ** bằng bảng 12 nhóm dưới đây (ADR-0032 §4: một bảng trạng thái duy nhất
trong báo cáo; bảng cũ còn trong lịch sử git, **không** dựng bảng song song). Bảng dưới **sinh máy** bằng
`uv run python scripts/export_metrics.py --date 2026-11-16 --table`; registry `docs/research/metrics.md` dùng **cùng một
hàm dựng** nên hai bản không lệch. Đừng sửa tay: sửa `GROUPS` trong script rồi chạy lại.

Bảng 12 nhóm × ba nhãn, sinh từ registry ngày 2026-11-16 (khuôn bảng của ticket P6-09).

| nhóm | nhãn | con trỏ nguồn số | ghi chú |
|---|---|---|---|
| 01 Data Quality | `đã đo` | .scratch/p1-corpus/issues/13-crosscheck-html-vs-pdf.md:24 · .scratch/p1-corpus/issues/11-registry-and-html-corpus.md:53 · .scratch/p1-corpus/issues/11-registry-and-html-corpus.md:44 | — |
| 02 Chunking Quality | `đã đo` | .scratch/p6-measurement/issues/02-window-artifacts-a2-a3-a3b.md:89 · .scratch/p6-measurement/issues/02-window-artifacts-a2-a3-a3b.md:99 · .scratch/p10-evaluation/issues/03-a8-parent-child-arm.md:30 | — |
| 03 Embedding Quality | `đã đo` | .scratch/p3-retrieval-seam/issues/18-ablation-and-default-config.md:106 · .scratch/p1-corpus/issues/19-qdrant-embed-index.md:49 | alias: Recall@K |
| 04 Retrieval Quality | `đã đo` | .scratch/p3-retrieval-seam/issues/18-ablation-and-default-config.md:106 · src/traffic_law_chatbot/retrieval/eval.py:425 · .scratch/p3-retrieval-seam/issues/18-ablation-and-default-config.md:117 · .scratch/p6-measurement/issues/05-gold-single-pass-5-arms.md:163 | ô chưa đo: Precision@K |
| 05 Reranking Quality | `đã đo` | .scratch/p6-measurement/issues/07-rq2-rj-row.md:309 · .scratch/p6-measurement/issues/07-rq2-rj-row.md:217 | alias: Precision@K |
| 06 Context Quality | `đã đo` | .scratch/p4-answer-product/gold-100/RESULTS.md:4 · .scratch/p4-answer-product/gold-100/RESULTS.md:209 | ô chưa đo: Context Precision, Redundancy; alias: Context Recall |
| 07 Generation Quality | `đã đo` | .scratch/p4-answer-product/gold-100/RESULTS.md:198 · .scratch/p10-evaluation/issues/07b-human-crosscheck.md:8 · .scratch/p4-answer-product/gold-100/RESULTS.md:209 | ô chưa đo: Faithfulness, Relevance, Completeness |
| 08 Citation & Legal Accuracy | `đã đo` | .scratch/p4-answer-product/gold-100/RESULTS.md:198 · docs/research/chuong-rq3.md:14 · docs/adr/0032-evaluation-framing-rq-as-sections.md:49 · .scratch/p4-answer-product/issues/14-jev-decision-gate.md:235 | ô chưa đo: Citation Accuracy, Legal Validity |
| 09 Safety & Security | `đã đo` | .scratch/p4-answer-product/issues/13-redteam-fixture-and-layer-block-rates.md:153 · .scratch/p4-answer-product/issues/14-jev-decision-gate.md:235 · .scratch/p4-answer-product/issues/13-redteam-fixture-and-layer-block-rates.md:103 | — |
| 10 Performance | `đã đo` | .scratch/p6-measurement/issues/06-pool-flag-and-rq2-grid.md:33 · .scratch/p4-answer-product/gold-100/RESULTS.md:209 · .scratch/p5-deploy/issues/01-public-llm-source-and-demo-limits.md:53 · .scratch/p6-measurement/issues/08-ttft-not-measurable.md:1 | ô chưa đo: TTFT |
| 11 Cost & Resources | `đã đo` | .scratch/p4-answer-product/gold-100/RESULTS.md:65 · src/traffic_law_chatbot/db/migrations/002_app.sql:44 · .scratch/p0-bootstrap/issues/08-vram-embedding-reranker.md:22 | ô chưa đo: RAM, CPU/GPU utilization |
| 12 Operational Quality | `có instrumentation, chưa chạy` | .scratch/p8-mvp-ship/issues/07-measurement-debts-and-demo-rehearsal.md:1 · .scratch/p6-measurement/issues/02-window-artifacts-a2-a3-a3b.md:83 · .github/workflows/ci.yml:19 · .scratch/p6-measurement/issues/07-rq2-rj-row.md:324 · pyproject.toml:1 · .scratch/p6-measurement/issues/06-pool-flag-and-rq2-grid.md:52 | ô chưa đo: Reliability, Maintainability, License; `robustness` và `ops` của bảng 8 nhóm cũ cùng về nhóm này (ADR-0032 A6); nhãn nhóm giữ `có instrumentation, chưa chạy` đã duyệt 07/11/2026 vì số vận hành thật (lượt/ngày, uptime) vẫn chưa có |

Dòng mở rộng (2026-11-16): bảng 8 nhóm duyệt 07/11/2026 (`.scratch/p6-measurement/issues/09-eight-group-status-table.md`) mở thành 12 nhóm theo ADR-0032; `robustness` và `ops` cùng về nhóm 12.

Ánh xạ 8 → 12 nhóm (ADR-0032 A6) — `robustness` và `ops` **cùng** về nhóm 12, không đếm hai lần:

| nhóm 8 (bảng cũ) | nhóm 12 |
|---|---|
| retrieval | 04 |
| generation | 07 |
| citation | 08 |
| robustness | 12 |
| performance | 10 |
| security | 09 |
| cost | 11 |
| ops | 12 |

Alias đã khai (**không** đếm hai lần — ADR-0032 §5 + A3, bảng đầy đủ ở `docs/research/metrics.md` §Alias):
`Context Recall` (06) ≡ `Recall@K` (04) · `Recall@K` (03) ≡ `Recall@K` (04) · `Precision@K` (05) ≡ `Precision@K` (04) ·
`Citation Accuracy` ở mức **câu trả lời** (08) **không** gộp với mức câu hỏi — vẫn `không đo được`.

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

### 16/11/2026 — Bảng mở thành 12 nhóm, sinh từ registry (ticket `p10-10a`)

**Việc đã làm:** bảng 8 nhóm ở `#### Bảng 1` **thay tại chỗ** bằng bảng 12 nhóm sinh máy từ
`uv run python scripts/export_metrics.py --date 2026-11-16 --table` (registry: `docs/research/metrics.md`, cùng một hàm
dựng nên hai bản không lệch). Không còn bảng thứ hai: bảng 8 nhóm chỉ nằm trong lịch sử git. Lý do (ADR-0032 §4): hai bảng
trạng thái cùng nói một chuyện sẽ lệch nhau ngay lần cập nhật đầu tiên.

**Nhãn đã duyệt 07/11/2026 không bị mất** — ánh xạ A6: retrieval → 04 · generation → 07 · citation → 08 ·
**robustness → 12** · performance → 10 · security → 09 · cost → 11 · **ops → 12**. Nhóm 12 giữ nhãn
`có instrumentation, chưa chạy` (đúng nhãn đã duyệt cho `ops`), lí do: các ô đo được của nhóm (Reproducibility, Degraded
Mode, Offline) **không** thay cho số vận hành thật (lượt/ngày, uptime) — xem `scripts/export_metrics.py` `label_override`.

**Bốn alias khai rõ, không đếm hai lần** (ADR-0032 §5 + A3): `Context Recall` (06) ≡ `Recall@K` (04) · `Recall@K` (03) ≡ (04) ·
`Precision@K` (05) ≡ (04) · `Citation Accuracy` mức câu trả lời ≠ mức câu hỏi.

**Ô đổi nhãn so với bảng 07/11/2026:**

- `Parent-Child Coverage` (nhóm 02): `không đo được` → **`đã đo`** — arm A8 đã chạy
  (`.scratch/p10-evaluation/issues/03-a8-parent-child-arm.md`).
- `Faithfulness` (nhóm 07): **vẫn `không đo được`**, nhưng lý do đã đổi — pipeline 100 câu dev **đã chạy**
  (`docs/research/faithfulness-100.md`); cái còn thiếu là **phần trăm đồng thuận của người chấm chéo**
  (`.scratch/p10-evaluation/issues/07b-human-crosscheck.md`), nên theo ADR-0032 A9 chỉ được trình bày là "một model chấm
  một model", **chưa** được gọi `đã đo`.
- Nhóm 01 (Data Quality): thêm phép đếm **metadata rỗng** và **độ phủ gold** làm lại offline trên artifact đã commit —
  số ở `.scratch/p10-evaluation/issues/10a-twelve-group-table.md` §Comments.
- Nhóm 09 (Safety & Security): con trỏ đổi sang bảng **model thật, Jev bật** (14/11/2026); ô ASR/Detection Rate/FNR ghi rõ
  đâu là **cận dưới** / **cận trên** và đâu là số từ **dữ liệu giả**.
- Nhóm 10: `E2E p50/p95/p99` ghi rõ **p99 chưa có ở bất kỳ lượt nào đã commit** (gold chỉ in p50/p95) — p95 không phải p99.
- Nhóm 11: `$/1.000 câu` + `VRAM` giữ nguyên nguồn; `RAM` và `CPU/GPU utilization` vẫn `không đo được` (trace không ghi).
- Nhóm 12: `Reproducibility` + `Degraded Mode` đã có số; `Reliability`/`Maintainability`/`License` vẫn chưa đo.

**Ô còn `không đo được` (12):** `Context Precision`, `Redundancy` (06) · `Faithfulness`, `Relevance`, `Completeness` (07) ·
`Citation Accuracy`, `Legal Validity` (08) · `TTFT` (10) · `RAM`, `CPU/GPU utilization` (11) ·
`Reliability`/`Maintainability`/`License` là các ô *có instrumentation* hoặc *không đo được* của nhóm 12. Mỗi ô có lý do
cụ thể trong registry (`docs/research/metrics.md` §Chi tiết 12 nhóm).

**Đồng bộ:** con trỏ trong bảng là `tệp:dòng` tính tại ngày sinh; chạy lại script sau mỗi lần sửa tệp nguồn. Test
`tests/test_export_metrics.py::test_bang_trong_p6_09_sinh_tu_registry` đỏ nếu bảng dán ở đây lệch registry.
