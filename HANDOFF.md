# HANDOFF — 01/11/2026 (phiên 2) — Jev sang OpenRouter, P6 thành 9 ticket

Phiên trước: `git show e8397a5:HANDOFF.md`. Mọi commit trước tệp này đã push (`origin/main` = `9c3786e`).

## 0. Trạng thái git

`main` = `origin/main` = `9c3786e`, tree sạch. Sáu commit của phiên này:

| sha | nội dung |
|---|---|
| `268f925` | `docs(p6)`: tách P6 thành 9 ticket ở `.scratch/p6-measurement/issues/` |
| `f816c18` | `fix(p6)`: sửa 9 ticket theo review độc lập (tập dòng cắt, mã corpus A1, tên lớp, TTFT) |
| `594b84e` | `docs(adr,p6)`: addendum ADR-0029 + TTFT gắn nhãn `không đo được` |
| `d14d769` | `feat(jev)`: chuyển Jev sang OpenRouter, một khoá `OPENROUTER_API_KEY` |
| `c078e4e` | `fix(jev)`: nâng `JEV_TIMEOUT_SECONDS` mặc định 1 → 2 s theo độ trễ đo thật |
| `9c3786e` | `docs(jev)`: ghi số đo lưới pool 20/50/100 (độ trễ, chi phí) |

## 1. Đã xong trong phiên này (đừng làm lại)

- **P6 → 9 ticket** (`.scratch/p6-measurement/issues/`), rồi **review độc lập** bằng agent `pi/opencode-go/glm-5.3-flash`
  thinking `max`: 7 phát hiện, tự kiểm lại bằng lệnh → sửa 6, bác 1. Báo cáo review: `/tmp/p6-ticket-review-2026-11-01.md`
  (không commit; nếu cần thì xin lại từ phiên trước).
- **ADR-0029 addendum 01/11/2026** — hai lỗi đặc tả của bản đăng ký trước:
  - tập dòng cắt A2/A3/A3b phải là **`index = true` VÀ `kind ∈ _NODE_KINDS`** (gồm cả `content`/`table`; **1.939/2.462** dòng có
    text trong `chunks.jsonl` của A0). Câu "annex không index" sai: **13.637/15.573** dòng `annex` vẫn `index = true`, bị loại
    **theo `kind`** ở `chunker.py:200`.
  - **A1 không mint Bản corpus mới**: mã corpus nằm trong từng dòng `provisions.jsonl` và `_corpus_code` buộc documents +
    provisions cùng mã ⇒ mint mã mới là phá chính bất biến sha256. Giữ `provisions.jsonl` byte-identical.
  - Hệ quả: mọi arm dùng chung một mã corpus ⇒ **không cần** `TRAFFIC_LAW_ALLOW_CORPUS_MISMATCH=1`.
- **TTFT: chốt `không đo được`** (P6-08 `done`). Kiến trúc **không stream token**: `llm.py:148` không có `stream=True`,
  `turn.py:479-481` phát `answer` một lần, `sse.ts` chỉ có 9 event rời rạc. `PLAN.md:38` đã bỏ vế "bổ sung TTFT".
- **Jev chuyển sang OpenRouter là nguồn duy nhất** (ADR-0024 + ADR-0026 addendum 01/11/2026): `_BASE` =
  `https://openrouter.ai/api`, khoá `JEV_API_KEY` **hoặc** `OPENROUTER_API_KEY`, `JEV_BASE_URL` chỉ còn để test.
- **Đo thật qua OpenRouter (16 lượt, $0,0084)**: `jev-latest` → `typesafe/jev-1.14-20261014`, `provider` TypeSafe,
  `usage.cost` ≈ 3,2e-05 USD/lượt. Lưới pool: **20 → p50 731 / p95 1.535 ms; 50 → 855 / 922; 100 → 1.044 / 1.083; 0/15 lượt > 2 s**;
  $/câu 0,000229 / 0,000555 / 0,001071. Độ trễ **không** tăng theo pool.
- **`JEV_TIMEOUT_SECONDS` 1 → 2 s**: mặc định cũ thấp hơn p50 đo được ⇒ mọi lượt sẽ hết hạn và hạ cấp im lặng.
- `PLAN.md`: tick khoá Jev (không cần `JEV_API_KEY`), thay rủi ro "thiếu key" bằng rủi ro **ngân sách**, bỏ câu "mint Bản corpus
  mới" ở trục 1024, bỏ cờ mismatch, cập nhật trạng thái P4/P6.

## 2. Việc tiếp, theo thứ tự

1. **P6-01** (đường đo span-aware), **P6-02** (artifact cửa sổ A2/A3/A3b), **P6-03** (artifact A1), **P6-06** (`--pool` + lưới
   RQ2) — cả bốn đang `ready-for-agent`, không phụ thuộc gì. 01 là điều kiện của 04.
2. **P4-14**: chọn ngưỡng Q1–Q4 trên dev 128 câu (**~$0,03**) + sinh/duyệt 30 câu dựng sẵn; ghim
   `typesafe/jev-1.14-20261014` trước khi đo.
3. **P4-15**: code biến thể `rj`/`r` trong harness (chưa có trong `VARIANTS`), đóng băng câu hỏi Noul, chạy dev **hai lượt**
   cho cả lưới pool. Chi phí ước **≈ $0,67** cho cả hàng RJ (128 câu × 3 pool × 2 lượt ≈ $0,48 + gold ≈ $0,19) — **xin ý
   trước khi chạy**.
4. **P6-04 → P6-05** (dev rồi gold một lượt cho A0–A3 + A3b) — cần 01/02/03 xong.
5. **P6-09** (bảng 8 nhóm tiêu chí) — HITL, cần số của 04/06 và ô Arch của P4-13.
6. **Chương RQ1/RQ2**: chưa viết; phải **grill câu chữ với chủ dự án** trước (số ở ticket P3-18: rerank +0,1181 trên dev
   nhưng −0.0000 trên gold, p=0,952; `b1` ≈ `b2` +0.0298 p=0.370). Chương RQ4 viết sau khi có số P6.
7. **Treo**: P5-01 (hạn mức demo), ticket P4-08 (chụp banner), `docs/explainer.html` lệch nội dung.
8. **3 chỗ LiteLLM còn sót trong ADR** (ngoài phạm vi đã chốt, chờ chủ dự án): `0011:17`, `0022:6` và `:12`, `0024:56,71`.

## 3. Chặn / cần chủ dự án

- **Ngân sách OpenRouter còn ≈ $2,95** (đã tiêu $0,0084). Hàng RJ ≈ $0,67 ⇒ phải đồng ý trước khi chạy; nếu cạn thì cắt lượt
  thứ hai của dev trước, rồi mới cắt hàng RJ.
- **Mục treo nhóm (a)/(b)** vẫn cần chủ dự án chốt: ADR-0004/0011 thân bị addendum đảo, ADR-0008 hứa reranker ngược ADR-0020.
- **Full suite 1009 test vẫn chưa chạy xong** (>600 s). Phiên này chỉ chạy hẹp: `test_jev_http`, `test_jev_gate`,
  `test_adr_metadata` → **54 passed**; `ruff check src/ tests/` sạch.
- **Nợ có sẵn, đừng sửa lẫn**: `ruff format --check tests/test_jev_gate.py` đỏ từ HEAD (lambda ở `~:415`), không phải do phiên này.

## 4. Quy ước phiên sau

- `.env` **không đọc**; cần biến thì `set -a; . ./.env; set +a` và in masked.
- Máy này là **Arch (Omarchy)** ⇒ được chạy workload nặng.
- `/artifacts/` không commit ⇒ số nào cần sống thì ghi vào ticket/ADR.
- Không tạo agent Paseo `full-access` cho việc chỉ đọc; agent review độc lập là tốt, nhưng **phải kiểm lại từng phát hiện bằng
  lệnh của mình** — phiên này 6/7 phát hiện đúng, 1 phát hiện đúng nhưng phóng đại mức.
- Mọi khẳng định phải có lệnh đã chạy.
- `rg -rn` là `--replace n`, không phải đệ quy — xem `MEMORY.md`.

## 5. Tệp quan trọng (đừng đọc lại toàn bộ repo)

- `.scratch/p6-measurement/issues/` — 9 ticket; 01/02/03/06 `ready-for-agent`, 04/05/07/09 `needs-triage`, 08 `done`
- `docs/adr/0029-chunking-arm-rq4-registration.md` — addendum 01/11/2026 (đọc trước khi viết script chunking)
- `docs/adr/0024-jev-decision-gate-and-prebuilt-answers.md` — addendum 01/11/2026 + bảng đo Jev
- `docs/adr/0026-jev-as-reranker-rq2-variant.md` — addendum 01/11/2026 (chi phí, tái lập)
- `src/traffic_law_chatbot/answer/jev.py` — nguồn gọi, khoá, timeout
- `PLAN.md` — dòng 10 (RQ2 + lưới pool), 13 (8 nhóm tiêu chí), 38 (hàng P6), 42–49 (ràng buộc kỹ thuật)
- `.scratch/p3-retrieval-seam/issues/18-ablation-and-default-config.md` — số RQ1/RQ2 trên dev và gold
- `.scratch/p4-answer-product/gold-100/{RESULTS.md,grill-rq3-31-10.md,raw.json}` — số RQ3

## 6. Skill nên gọi

| Việc | Skill |
|---|---|
| Review độc lập bằng agent khác | `paseo-committee` (model `muse-spark-1.3` cao nhất là `xhigh`, không có `max`) |
| Điều phối agent/terminal khác | `paseo`, `herdr-orch`, `herdr-app-orch` |
| Grill câu chữ RQ1/RQ2 | `grilling` |
| Viết code/ticket xong | `implement`, rồi `code-review` |
| Đụng test | `test-audit` trước khi viết/sửa test |
| Chuyển phiên lần nữa | `handoff` |
