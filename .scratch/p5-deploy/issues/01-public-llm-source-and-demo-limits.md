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

- [ ] Bảng p50/p95 + chi phí mỗi lượt của từng model ứng viên → Comments (kèm ngày đo, model + phiên bản provider trả về)
- [ ] `LLM_FALLBACK_MODELS` đã kiểm tay: model chính lỗi ⇒ vẫn có đáp án, `trace.model` là model dự phòng
- [ ] Số IP egress của phòng demo + giá trị `GUEST_HOURLY_LIMIT`/`DAILY_BUDGET_USD` đã chọn → Comments
- [ ] Buổi demo mô phỏng ~150 lượt: không 429, không `het_ngan_sach`
- [ ] Lựa chọn model chính/dự phòng cho bản public ghi vào PLAN kèm lý do chi phí

**Chạy trên:** Arch (đo thật cần mạng + key); `.env` do chủ dự án điền, agent không đọc.

**Status:** ready-for-human (cần key thật và buổi demo thật của chủ dự án)

## Comments
