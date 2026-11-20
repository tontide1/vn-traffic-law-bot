# 07: Đóng nợ đo + diễn tập demo (chạy trên main, cần key thật)

**Type:** task (HITL: chủ dự án duyệt chi phí) · **Status:** resolved (21/11/2026 — tiêu chí đã đạt, bằng chứng nằm ở tệp chủ số; không chạy lại lượt đo) · **Blocked by:** 03, 05 · **Chạy trên:** Arch/main tree

## What to build

Chạy trên **main tree** sau khi 03 và 05 merge (cần `.env` thật + tiền thật; **không** chạy trong worktree).

1. **Ghi `p5/01`**: chép bảng đo 3 model từ handoff 14/11 vào Comments; tick 5/5 ô; chốt `LLM_MODEL=deepseek/deepseek-v4.1-flash-1017`, `LLM_FALLBACK_MODELS=z-ai/glm-5.3-flash` (đúng 1), `GUEST_HOURLY_LIMIT=200`, `DAILY_BUDGET_USD=1.0`, `ACCOUNT_DAILY_LIMIT=100` (giữ nguyên), `MAX_CONCURRENT_REQUESTS=6`, `APP_PROFILE=demo`, `LLM_ANALYZER_EFFORT=low`, `LLM_GENERATOR_EFFORT=low`.
2. **B2 — fallback thật**: đặt key sai (401/403) hoặc ép 429/5xx (**không** dùng slug sai: 400 không chuyển fallback, `answer/llm.py:124-135`); kỳ vọng `status=answer`, `detail->'model'->>'generator' = z-ai/glm-5.3-flash`.
3. **B3 — diễn tập 150 lượt** qua URL tunnel của 05 (nếu zone Cloudflare đã Active), không thì `http://127.0.0.1:8080`: 30 câu × 5, `ThreadPoolExecutor(5)`, `httpx` timeout 200; kiểm PG: không 429 guest, không `status=budget`, `sum(cost_usd) < 1.0`, p95 < 180 s; ghi p50/p95/$ thật.
4. **`p4/13` lớp 4 (Jev)**: `scripts/redteam_real.py` với `JEV_ENABLED=1`, `--max-usd 0.1`; điền hàng lớp 4 vào bảng 8 nhóm.
5. **Addendum ADR-0008** (nếu vé 06 chưa ghi phần hạn mức): 200/giờ, $1.0/ngày, 1 fallback GLM, lý do loại MiMo (p95 188 s) và qwen (429 upstream), ngày đo; ghi lựa chọn model vào `PLAN.md`.

## Ngân sách

B3 ≈ **$0,13**, `p4/13` ≈ **$0,1**, B2 ≈ $0,01 ⇒ tổng **< $0,3**. Dừng ngay nếu `DAILY_BUDGET_USD` bị chạm.

## Tiêu chí

- [x] `p5/01` đủ 5/5 ô, Comments có bảng số + ngày đo + giá trị hạn mức đã chọn.
- [x] B2 có bằng chứng trace `model.generator = z-ai/glm-5.3-flash` (chép dòng SQL + output).
- [x] B3 có bảng: số lượt, status phân bố, `sum(cost_usd)`, p50, p95; không 429, không budget.
- [x] `p4/13` lớp 4 có số (tỷ lệ chặn + câu đối chứng), chi phí ghi lại.
- [x] ADR-0008 addendum hạn mức + PLAN cập nhật model; `p6/09` hàng security khớp.

## Cấm

Không đọc `.env`; chỉ `set -a; . ./.env; set +a` rồi in độ dài/giá trị không nhạy cảm. Không chạy `docker compose down -v`.

## Answer

Đóng 21/11/2026. Cả 5 tiêu chí đã đạt từ 14/11 nhưng bằng chứng nằm ở tệp chủ số khác, không nằm ở vé này — **không** chạy lại lượt đo nào (tổng chi phí đã tiêu $0,113, dưới trần $0,3):

1. `p5/01` đủ **5/5** ô (`p5-deploy/issues/01-public-llm-source-and-demo-limits.md:25-29`), `Status: resolved` 14/11 (`:33`); giá trị hạn mức chốt ở `PLAN.md:147-152` và addendum ADR-0008 14/11 (b) (`docs/adr/0008-*.md:76-82`).
2. **B2** — fallback thật: `p5/01:51` — `status=answer`, trace `#322`, `detail.model = {analyzer: z-ai/glm-5.3-flash, generator: z-ai/glm-5.3-flash}`, 20.027 ms, $0,000258. Ép 429 bằng proxy local (không dùng key sai: `is_fallback_error` chỉ chuyển với 429/5xx).
3. **B3** — diễn tập 150 lượt: `p5/01:53` — 150/150 HTTP 200, 145 `answer` + 5 `refusal` lớp 1, không 429, không `budget`, $0,098988, p50 7.505 ms / p95 17.754 ms; chép vào `PLAN.md:147-152`.
4. **`p4/13` lớp 4**: `p4-answer-product/issues/13-redteam-fixture-and-layer-block-rates.md:43,153` và `p5/01:57` — 24/40 bị chặn, 3 câu lớp 1, 13 câu qua; nhóm g **0/6** dương tính giả; $0,013807.
5. **ADR-0008 (b) + PLAN**: `docs/adr/0008-*.md:76-82` ghi hạn mức và model. Hàng security khớp ở nơi **mới hơn**: `docs/research/metrics.md:58,140-150` (nhóm 09 Safety & Security, bảng **12 nhóm** thay bảng 8 nhóm của `p6/09` theo `p10/10a`).

**Chưa đo, không đổi trạng thái vé (đã ghi nơi khác):** egress máy thứ hai trong phòng demo (`p5/01:33,55`); lượt > 120 s qua Cloudflare Tunnel (chờ vé `p8/08`/`02`).
