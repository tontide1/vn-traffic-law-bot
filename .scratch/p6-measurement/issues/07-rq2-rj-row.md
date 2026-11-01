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
- Chạy dev **hai lần** và báo tỷ lệ câu có thứ tự top-10 trùng nhau (Jev là API đóng).
- Ghi tên/phiên bản Jev mà API trả về + ngày đo; câu hỏi dev và chunk (văn bản luật công khai) được gửi tới TypeSafe khi đo —
  đây là giới hạn tái lập của hàng RJ.

**Đọc trước:** ADR-0026, ADR-0024, P4-14, P4-15, ticket 06.

**Tiêu chí:**

- [ ] Hàng RJ trong bảng lưới pool, cùng đơn vị (Δ, ms, $/1.000 câu, tỷ lệ hạ cấp) → Comments
- [ ] Tỷ lệ hạ cấp < 1% trên dev, hoặc ghi rõ vì sao không đạt
- [ ] Hai lượt dev: tỷ lệ câu có top-10 trùng nhau đã báo
- [ ] Nếu không chạy được: ghi lý do (thiếu key / thiếu code) vào Comments và **đóng** ticket, không để treo im lặng

**Blocked by:** 06; P4-15 (biến thể `rj`). Khoá **không còn** là chặn: Jev đi qua OpenRouter bằng `OPENROUTER_API_KEY`
(ADR-0024/0026 addendum 01/11/2026).

**Chạy trên:** Arch.

**Status:** needs-triage (chờ code P4-15; ước chi phí lưới pool trước khi chạy vì tiền tính vào ngân sách OpenRouter)

## Comments
