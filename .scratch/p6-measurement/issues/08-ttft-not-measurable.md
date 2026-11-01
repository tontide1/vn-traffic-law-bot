# 08: TTFT — gắn nhãn "không đo được" (quyết định 01/11/2026)

**Quyết định:** **không đo TTFT** trong P6. Bảng 8 nhóm tiêu chí (ticket 09) ghi nhãn **`không đo được`** cho dòng TTFT, kèm lý
do: kiến trúc chưa stream token.

**Vì sao (kiểm trong code, 01/11/2026):**

- `src/traffic_law_chatbot/answer/llm.py:148` `complete()` gọi `chat_completion` **không** có `stream=True` ⇒ nhận một
  `Completion` trọn vẹn.
- `answer/turn.py:479-481` phát event `answer` **một lần** với cả `text`; `api/app.py` chỉ có `latency_ms` tổng ở trace
  (`db/migrations/002_app.sql`).
- Frontend `frontend/src/lib/sse.ts` chỉ biết `analyzing / retrieving / evidence / generating / checking / answer / refusal /
  error / done` — **không có delta**.

⇒ "thời điểm token đầu tiên" không tồn tại trong kiến trúc hiện tại; gắn mốc đó cho event `answer` thì con số ≈ `latency_ms`
và không nói thêm gì.

**Hai lựa chọn đã cân nhắc và loại:**

1. **Bật `stream=True` cho generator để đo delta đầu tiên** — đúng nghĩa TTFT, nhưng là **đổi đường gọi model**, mà phạm vi P6
   là "chỉ đo, không đổi feature" (`PLAN.md:38`). Nếu sau này cần TTFT thật (ví dụ để chứng minh UX streaming), mở ticket riêng
   với ngân sách của nó — không nhét vào P6.
2. **Đo "thời gian tới event nội dung đầu tiên" rồi gọi đúng tên đó, không dán nhãn TTFT** — không cần code nhưng ≈ `latency_ms`
   tổng, tức thêm một cột không thêm thông tin.

**Đã làm trong ticket này:**

- `PLAN.md:38`: bỏ vế "bổ sung TTFT", thay bằng "TTFT gắn nhãn `không đo được` (kiến trúc chưa stream token, P6-08)".
- Ticket 09: dòng TTFT chốt nhãn `không đo được` + lý do, không chờ số.

**Tiêu chí:**

- [x] `PLAN.md` không còn hứa "bổ sung TTFT"
- [x] Ticket 09 ghi nhãn `không đo được` cho dòng TTFT kèm lý do
- [x] Lý do ghi kèm bằng chứng `answer/llm.py`, `answer/turn.py`, `api/app.py`, `frontend/src/lib/sse.ts`

**Ghi chú cho chương "performance":** ba nhóm số còn lại của performance — p50/p95 `latency_ms` tổng, độ trễ từng bước trong
`Evidence.trace`, và p50/p95 bước `rerank` (ticket 07) — vẫn đủ để mô tả hiệu năng. TTFT chỉ thiếu vì chưa có streaming, và
thiếu đó **phải nêu như một hạn chế của sản phẩm**, không phải một ô bị bỏ quên.

**Blocked by:** Không

**Status:** done (01/11/2026 — chủ dự án chốt phương án "gắn nhãn không đo được")

## Comments
