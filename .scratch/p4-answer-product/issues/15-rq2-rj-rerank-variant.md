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
Gold chạy **một lần** cùng mọi biến thể khác.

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

**Status:** ready-for-agent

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
