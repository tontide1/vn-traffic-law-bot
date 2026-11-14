# 09: Heartbeat SSE mỗi 15 s (server-only)

**Type:** task · **Status:** resolved (14/11/2026, merge `06f25c8`, PR #2) · **Blocked by:** — · **Chạy trên:** Arch · **PR:** `p8/09-sse-heartbeat`

## What to build

Edge Cloudflare cắt stream nếu origin im lặng > 125 s; lượt generator có thể im tới 180 s (`answer` chỉ phát một lần ở cuối). Thêm keep-alive **comment SSE** `": ping\n\n"` mỗi 15 s trong generator stream của `/api/chat`.

- Chỉ sửa **server**: `api/app.py` hàm stream (đang `await queue.get()`); dùng `asyncio.wait_for(..., timeout=15)` → timeout thì `yield ": ping\n\n"` và lặp.
- **Không** dùng event thật: comment bị client bỏ qua (đã kiểm `frontend/src/lib/sse.ts`: `if (l.startsWith(":")) return;`) nên không đổi hợp đồng SSE, không lọt `saved_events`/`_try_save_turn`.
- Áp cho **mọi** nhánh stream: lượt thường, `stream_blocked`, `stream_budget_exceeded`.
- Ngưỡng đọc từ env `SSE_HEARTBEAT_SECONDS` (mặc định 15), có test.

## Vùng file sở hữu

`api/app.py` (chỉ phần streaming), `api/config.py` (getter mới), `tests/test_api_sse.py`.

## Tiêu chí

- [ ] Test với fake turn chậm 1 s và heartbeat 0,05 s: client nhận ≥ 3 dòng `: ping` **trước** event `answer`, sau đó `done`.
- [ ] Không có `: ping` chen vào `saved_events`; lượt tài khoản phát lại từ `payload` vẫn đúng.
- [ ] Ba nhánh stream đều có heartbeat (test cho nhánh blocked/budget ít nhất một nhánh).
- [ ] Một lượt thật qua nginx (vé 05) > 120 s không bị 524; ghi mốc thời gian nhận chunk.
- [ ] `pytest tests/test_api_sse.py -q` + `ruff check .` xanh.


## Answer

Đã merge `06f25c8` (PR #2, rebase, 14/11/2026). Nội dung: `_sse_response(queue)` dùng chung cho **cả 4 nhánh** stream (lượt thường, blocked, budget, thiếu khoá); `asyncio.wait_for(queue.get(), heartbeat)` timeout ⇒ `yield ": ping\n\n"`; `done` vẫn là event cuối; headers giữ `X-Accel-Buffering: no`; `SSE_HEARTBEAT_SECONDS` parse an toàn (≤0/hỏng ⇒ 15 s). Comment `: ping` không vào `saved_events`, frontend `sse.ts` bỏ qua dòng `:`.

Supervisor kiểm lại sau rebase trên main `4ec1383`: `tests/test_api_sse.py tests/test_api_health.py` ⇒ **25 passed**; `tests/test_settings.py tests/test_auth.py` ⇒ **26 passed**; ruff sạch. PR head `f984257` MERGEABLE/CLEAN; rebase tự động, không conflict; 05/03 giữ nguyên.

Chưa đo: một lượt thật qua nginx >120 s (cần generator chậm + stack thật; vé 07/08). `deploy/smoke.sh` đã có `SMOKE_REQUIRE_PING=1`; trên stack local hiện chưa có lượt đủ dài để thấy ping.
