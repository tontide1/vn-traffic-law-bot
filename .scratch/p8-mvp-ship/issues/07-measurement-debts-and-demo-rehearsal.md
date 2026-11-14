# 07: Đóng nợ đo + diễn tập demo (chạy trên main, cần key thật)

**Type:** task (HITL: chủ dự án duyệt chi phí) · **Status:** open · **Blocked by:** 03, 05 · **Chạy trên:** Arch/main tree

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

- [ ] `p5/01` đủ 5/5 ô, Comments có bảng số + ngày đo + giá trị hạn mức đã chọn.
- [ ] B2 có bằng chứng trace `model.generator = z-ai/glm-5.3-flash` (chép dòng SQL + output).
- [ ] B3 có bảng: số lượt, status phân bố, `sum(cost_usd)`, p50, p95; không 429, không budget.
- [ ] `p4/13` lớp 4 có số (tỷ lệ chặn + câu đối chứng), chi phí ghi lại.
- [ ] ADR-0008 addendum hạn mức + PLAN cập nhật model; `p6/09` hàng security khớp.

## Cấm

Không đọc `.env`; chỉ `set -a; . ./.env; set +a` rồi in độ dài/giá trị không nhạy cảm. Không chạy `docker compose down -v`.
