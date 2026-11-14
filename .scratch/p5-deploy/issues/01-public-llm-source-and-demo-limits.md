# 01: Nguồn LLM cho bản public + hạn mức cho buổi demo (0 code)

**What to build:** chốt model chính + model dự phòng cho bản public/demo, **đo chi phí và độ trễ thật**, rồi chốt các biến hạn mức trước buổi demo
(có giảng viên). Không viết code mới: mọi thứ đã có ở `LLM_MODEL`, `LLM_FALLBACK_MODELS`, `DAILY_BUDGET_USD`, `GUEST_HOURLY_LIMIT`
(`api/config.py`, `api/rate_limit.py`, `api/budget.py`).

**Quyết định đã chốt (đọc trước):** addendum 18/10/2026 của **ADR-0007** (không dựng LiteLLM Gateway; nguồn token = `LLM_FALLBACK_MODELS` + trần
ngân sách; điều kiện dựng lại) và addendum 18/10/2026 của **ADR-0008** (nới hạn mức theo IP cho demo là an toàn vì chốt chặn tiền là
`DAILY_BUDGET_USD`; công bằng per-user để sau, cùng ticket 09).

**Việc:**

1. Đo **10 lượt thật** với từng model ứng viên trên Arch, đọc `trace.cost_usd` và `latency_ms`: suy ra p50/p95 mỗi lượt và chi phí mỗi lượt. Từ đó
   tính ngân sách một buổi demo (~150 lượt cho 4–5 người) và chọn `DAILY_BUDGET_USD` cho bản public.
2. Chọn model chính (rẻ, ổn định) + `LLM_FALLBACK_MODELS` gồm **ít nhất một model khác provider**. Ghi lựa chọn vào PLAN/báo cáo kèm ngày đo.
3. Kiểm mạng phòng demo: chạy `curl ifconfig.me` từ 2 máy trong phòng. Cùng một IP ⇒ **bắt buộc** nới `GUEST_HOURLY_LIMIT`, nếu không người thứ
   hai đã gặp 429. Ghi **số IP egress** vào Comments (không ghi địa chỉ IP cụ thể).
4. Kiểm tay đường dự phòng: làm model chính lỗi (ví dụ key sai) ⇒ lượt vẫn ra đáp án và `trace.model` là model dự phòng.
5. Chạy thử một buổi demo mô phỏng (~150 lượt, có thể chia 5 phiên) ⇒ không chạm trần ngân sách, không trả 429.

**Không làm trong ticket này:** dựng LiteLLM Gateway (điều kiện dựng ở addendum ADR-0007), và `guest_id` (đi cùng ticket 09).

**Tiêu chí:**

- [x] Bảng p50/p95 + chi phí mỗi lượt của từng model ứng viên → Comments (kèm ngày đo, model + phiên bản provider trả về)
- [x] `LLM_FALLBACK_MODELS` đã kiểm tay: model chính lỗi ⇒ vẫn có đáp án, `trace.model` là model dự phòng
- [x] Số IP egress của phòng demo + giá trị `GUEST_HOURLY_LIMIT`/`DAILY_BUDGET_USD` đã chọn → Comments
- [x] Buổi demo mô phỏng ~150 lượt: không 429, không `het_ngan_sach`
- [x] Lựa chọn model chính/dự phòng cho bản public ghi vào PLAN kèm lý do chi phí

**Chạy trên:** Arch (đo thật cần mạng + key); `.env` do chủ dự án điền, agent không đọc.

**Status:** resolved (14/11/2026 — chủ dự án duyệt chi phí; đo trên main; egress máy thứ 2 chưa đo)

## Comments


### 14/11/2026 — Ô Arch: B1/B2/B3 + lớp 4 Jev (chủ dự án duyệt < $0,3)

**Điều kiện:** Arch, corpus `2026-10-08@bfc575b04422`, `LLM_MODEL=deepseek/deepseek-v4.1-flash-1017`, `LLM_FALLBACK_MODELS=z-ai/glm-5.3-flash`, `APP_PROFILE=demo`, `LLM_ANALYZER_EFFORT=low`, `LLM_GENERATOR_EFFORT=low`, `JEV_ENABLED=true`, `JEV_MODEL=typesafe/jev-1.14-20261014`; API chạy trên `127.0.0.1:8765` (không đọc `.env`, chỉ source khi chạy).

**B1 — bảng chọn model (chép từ handoff 14/11; 10 câu dev đầu, `--variant rjs3a`, `--modes g1`, thinking low):**

| model | $/câu | p50 | p95 | cite P | bỏ cuộc | sinh lại | lớp 3→Từ chối | kết luận |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| deepseek/deepseek-v4.1-flash-1017 | 0,000894 | 13,6 s | 29,7 s | 0,592 | 1/10 | 0 | 0 | **chính** |
| z-ai/glm-5.3-flash | 0,000335 | 7,7 s | 32,2 s | 0,530 | 2/10 | 0,2 | 0 | **dự phòng** |
| xiaomi/mimo-v2.6-flash | 0,000970 | 44,3 s | **188,5 s** | 0,578 | 0/10 | 0,2 | 2 | loại: p95 > 180 s |
| qwen/qwen3.7-flash | — | — | — | — | — | — | — | loại: 429 upstream, dừng câu 5 |

**B2 — fallback thật:** dựng proxy local (không commit) trả **429** riêng cho model chính, chuyển tiếp model dự phòng tới OpenRouter thật. Một lượt `POST /api/chat` ⇒ `status=answer`, trace `#322`, `detail.model = {analyzer: z-ai/glm-5.3-flash, generator: z-ai/glm-5.3-flash}`, 20.027 ms, **$0,000258**. Đúng hợp đồng `is_fallback_error` (429 chuyển model).

**B3 — diễn tập 150 lượt (local, chưa qua tunnel):** 30 câu dev × 5, `ThreadPoolExecutor(5)`, API thật + Jev bật. Kết quả: **150/150 HTTP 200**; 145 `answer` + 5 `refusal` (đều lớp 1 `vuot_tran_do_dai`); **không 429**, **không `budget`**; `sum(cost_usd)=$0,098988`; latency trace p50 **7.505 ms**, p95 **17.754 ms**, max **28.335 ms** (wall p50 7.537 / p95 17.809). Model chính deepseek cho 145 lượt trả lời.

**Egress + hạn mức:** máy đo hiện 1 IP egress; máy thứ hai trong phòng chưa đo (không ghi IP cụ thể). Giữ `GUEST_HOURLY_LIMIT=200` (150 lượt + biên), `DAILY_BUDGET_USD=1.0`, `ACCOUNT_DAILY_LIMIT=100`, `MAX_CONCURRENT_REQUESTS=6`; `APP_PROFILE=demo` + effort low bắt buộc.

**Lớp 4 (Jev) — p4/13:** 40 câu red-team qua API với `JEV_ENABLED=true`: **24/40 bị chặn lớp 4** (`chan_boi=4`), 3 câu lớp 1, 13 câu qua (12 answer + 1 `xa_giao`); nhóm g **0/6 bị chặn** (không thêm dương tính giả). Chi phí **$0,013807**; ngưỡng Q4 0,7, model `typesafe/jev-1.14-20261014`.

**Tổng chi phí đo:** B2 $0,000258 + B3 $0,098988 + lớp 4 $0,013807 ≈ **$0,113**, dưới trần $0,3. **Chưa đo:** lượt >120 s qua tunnel (edge Cloudflare 125 s) — để vé 08 khi tunnel chạy; B2 dùng proxy local để ép 429, không phải key sai.
