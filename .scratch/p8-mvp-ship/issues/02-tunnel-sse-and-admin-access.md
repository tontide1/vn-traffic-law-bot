# 02: Tunnel + nginx giữ SSE cho lượt dài; Cloudflare Access cho /api/admin (research)

**Type:** research · **Status:** resolved (14/11/2026) · **Blocked by:** — · **Chạy trên:** Arch

## Question

1. **SSE qua Cloudflare Tunnel**: một lượt `POST /api/chat` có thể chạy tới `REQUEST_TIMEOUT_SECONDS=180`. Cần biết chính xác: nginx phải cấu hình gì (`proxy_buffering off`, `proxy_read_timeout`, `proxy_send_timeout`, `X-Accel-Buffering`, HTTP/1.1, `Connection`), tunnel có giới hạn idle/timeout nào, và app có cần **heartbeat** (`: ping`) trong lúc chờ không. Đo thật một lượt > 120 s qua tunnel (có thể dùng endpoint tạm hoặc mock stream, không cần LLM thật).
2. **Quick tunnel vs named tunnel**: khác nhau gì về URL ổn định, giới hạn, và có cần tài khoản Cloudflare không.
3. **Cloudflare Access cho `/api/admin`**: gói miễn phí có chắn được theo path không, cấu hình mất bao lâu; nếu không thì phương án thay thế trong app (CSRF + rate limit đăng nhập + cookie `Secure`) đủ chưa.

## Cách làm

- Tra docs sống: nginx SSE/proxy, Cloudflare Tunnel timeouts, Cloudflare Access path policy.
- Chạy thật một stream giả lập dài > 120 s qua tunnel trên máy này; ghi mã HTTP, thời điểm nhận từng chunk, có bị buffer/cắt không.
- Không đọc `.env`; nếu cần tunnel token thì xin chủ dự án qua câu hỏi, không tự tạo tài khoản dịch vụ.

## Tiêu chí

- [ ] Đoạn cấu hình nginx đầy đủ, dán được, kèm giải thích từng dòng (SSE + static).
- [ ] Kết quả đo thật: một stream > 120 s qua tunnel, nhận chunk đều (ghi mốc thời gian), không 524/502.
- [ ] Kết luận: app **cần hay không cần** heartbeat; nếu cần, mô tả dạng event/heartbeat.
- [ ] So sánh quick vs named tunnel + điều kiện dùng.
- [ ] Kết luận Access: chắn theo path được/không, thời gian cấu hình, phương án nếu defer.
- [ ] Bẫy gặp được (buffer của Cloudflare, `proxy_read_timeout` mặc định 60 s, nén, HTTP/2).

## Comments

- Kết quả ghi vào `.scratch/p8-mvp-ship/research/02-tunnel-sse.md`, tóm tắt vào đây. Không sửa code sản phẩm.

## Answer

Chi tiết: [research/02-tunnel-sse.md](../research/02-tunnel-sse.md). Chốt 14/11/2026:

- **Quick tunnel không dùng được**: docs Cloudflare ghi thẳng "Quick Tunnels do not support Server-Sent Events (SSE)" ⇒ phải dùng **named tunnel** + hostname thuộc zone trên Cloudflare. Đây là điều kiện chặn demo, chưa xác nhận chủ dự án có tên miền.
- **Heartbeat bắt buộc**: `answer` chỉ phát một lần ở cuối, khe lặng tới 180 s > `Proxy Read Timeout` **125 s** của edge (524, chỉ Enterprise nâng). Thêm comment `: ping` mỗi 15 s → vé **09**; client đã bỏ qua dòng `:` (`frontend/src/lib/sse.ts`), không đổi hợp đồng.
- **nginx**: `proxy_buffering off`, `proxy_http_version 1.1`, `Connection ""`, `proxy_read_timeout 300s`, `gzip off` (mặc định 60 s là bẫy).
- **Access**: chắn theo path `/api/admin` được trên gói miễn phí (50 user), ~15–20 phút; bẫy thiếu `/` cuối trong `location` và trong path policy.
- **Thiếu sót phát hiện thêm**: chưa có rate limit cho `/api/auth/login` → đưa vào vé 06.
