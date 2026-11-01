# 08: TTFT — chốt định nghĩa trước khi đo (tiền đề của bản ticket trước SAI)

**Vấn đề:** `PLAN.md:38` (hàng P6) yêu cầu "bổ sung TTFT", nhưng hệ thống **không stream token**:

- `src/traffic_law_chatbot/answer/llm.py:148` `complete()` gọi `chat_completion` **không** có `stream=True` ⇒ nhận một
  `Completion` trọn vẹn.
- `src/traffic_law_chatbot/api/app.py` phát các event rời rạc; `answer/turn.py:479-481` phát event `answer` **một lần** với cả
  `text` trong payload.
- Frontend `frontend/src/lib/sse.ts` chỉ biết `analyzing / retrieving / evidence / generating / checking / answer / refusal /
  error / done` — **không có delta**.

⇒ "thời điểm token đầu tiên được ghi ra stream" **không tồn tại** trong kiến trúc hiện tại. Nếu gắn mốc đó cho event `answer`
thì con số ≈ `latency_ms` tổng (đã có) và không nói thêm điều gì.

**Ba lựa chọn — chủ dự án chốt trước, agent không tự chọn:**

1. **Đo ở tầng LLM với stream thật:** bật `stream=True` cho generator, đo tới delta đầu tiên, vẫn gộp thành một event `answer`
   cho frontend (hợp đồng SSE P4-16 không đổi). Đây là **đổi đường gọi model**, mà phạm vi P6 là "chỉ đo, không đổi feature"
   (`PLAN.md:38`) ⇒ cần chủ dự án cho phép; nếu chọn, tách thành ticket riêng và cập nhật lime chặn của P6.
2. **Đo mốc gần nghĩa nhất và gọi đúng tên nó:** "thời gian tới event nội dung đầu tiên", không dán nhãn TTFT. Không cần code
   (đã có mốc trong trace/SSE) nhưng giá trị thấp vì ≈ `latency_ms`.
3. **Gắn nhãn `không đo được (nêu lý do)`** cho dòng TTFT ở bảng 8 nhóm (ticket 09); lý do: kiến trúc chưa stream token, đo
   TTFT thật đòi hỏi đổi đường gọi model ngoài phạm vi P6. Cần sửa câu "bổ sung TTFT" ở `PLAN.md:38` cho khớp.

**Đọc trước:** `PLAN.md:13,38`, P4-07 (SSE), P4-16 (hợp đồng event), `answer/llm.py`, `answer/turn.py`, `api/app.py`,
`db/migrations/002_app.sql` (chỉ có `latency_ms`), `frontend/src/lib/sse.ts`.

**Tiêu chí:**

- [ ] Chủ dự án chốt một trong ba lựa chọn, ghi vào Comments (kèm lý do)
- [ ] Nếu chọn 1: định nghĩa mốc đo ghi rõ (từ lúc nào tới lúc nào), và p50/p95 của **≥ 10 lượt thật** trên Arch
- [ ] Nếu chọn 2 hoặc 3: `PLAN.md` đã sửa để không còn hứa "bổ sung TTFT", bảng 8 nhóm dùng đúng nhãn/đúng tên
- [ ] Không thêm cột vào bảng `traces` mà không có migration đi kèm (nếu chọn 1 và cần lưu)

**Blocked by:** quyết định của chủ dự án (1 / 2 / 3)

**Chạy trên:** code + test ở cả hai máy; số phải chạy trên Arch.

**Status:** needs-info (chờ chủ dự án chốt; bản ticket trước dựa trên tiền đề sai là "SSE đã stream token")

## Comments
