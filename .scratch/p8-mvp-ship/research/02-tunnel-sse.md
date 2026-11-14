# Research: Tunnel + nginx giữ SSE cho lượt dài 180 s; Cloudflare Access cho `/api/admin`

**Vé:** `.scratch/p8-mvp-ship/issues/02-tunnel-sse-and-admin-access.md` · **Ngày:** phiên 13/11/2026 (theo `HANDOFF.md`)
**Phạm vi:** chỉ đọc repo + docs sống. Không sửa code sản phẩm, không đọc `.env`, không tạo tài khoản Cloudflare, **không chạy tunnel thật** ⇒ mọi phép đo nằm ở mục [Cần đo](#cần-đo-chưa-chạy).

## Summary

**Phải dùng named tunnel**, không dùng quick tunnel: docs chính thức của Cloudflare ghi thẳng "Quick Tunnels do not support Server-Sent Events (SSE)". **App cần heartbeat**: event cuối `answer` là một gói duy nhất, nên khoảng lặng giữa `generating` và `answer` đúng bằng độ trễ generator — tối đa 180 s (`REQUEST_TIMEOUT_SECONDS`), vượt `Proxy Read Timeout` **125 s** của edge (trả 524, chỉ Enterprise nâng được). nginx phải `proxy_buffering off` + `proxy_http_version 1.1` + `proxy_read_timeout` ≥ 300 s (mặc định 60 s). Access **chắn theo path được trên gói miễn phí** (50 user), nhưng đòi named tunnel + tên miền trên Cloudflare; nếu defer thì lớp auth trong app gần đủ, thiếu đúng một thứ: rate limit cho `/api/auth/login`.

## Dữ kiện repo (đọc code, dùng cho các kết luận bên dưới)

| Dữ kiện | Nguồn |
|---|---|
| Response SSE đã đặt `Cache-Control: no-cache`, `Connection: keep-alive`, **`X-Accel-Buffering: no`**, `media_type="text/event-stream"` | `src/traffic_law_chatbot/api/app.py` (3 chỗ `StreamingResponse`) |
| Thứ tự event: `analyzing → retrieving → evidence → generating → checking → answer/refusal/error → done` | docstring `src/traffic_law_chatbot/answer/turn.py:1-25` |
| **`answer` chỉ phát một lần ở cuối**, sau khi generator (và lần sinh lại) xong — không stream token | `answer/turn.py`: `emit("answer", {...})` sau khối `generator.generate(...)` + `check_citations` |
| `checking` phát **sau** khi generator trả về ⇒ khoảng lặng dài nhất = **một lần gọi generator** (hoặc hai lần nếu sinh lại) | `answer/turn.py` |
| `REQUEST_TIMEOUT_SECONDS = 180.0` (mặc định), `MAX_CONCURRENT_REQUESTS = 6` | `src/traffic_law_chatbot/api/config.py:39-40` |
| Timeout bọc cả lượt bằng `asyncio.wait_for(...)`; hết giờ ⇒ event `error` (reason `timeout`) rồi `done` | `api/app.py` (`run_turn_task`) |
| Starlette gửi `http.response.start` **trước** chunk đầu tiên ⇒ header 200 ra ngay, byte đầu chờ event đầu (`analyzing`, xảy ra ~ms) | `.venv/lib/python3.11/site-packages/starlette/responses.py` (`stream_response`) |
| `/api/admin` có guard `require_admin` ở cấp router (401/403) | `src/traffic_law_chatbot/api/admin.py` |
| Cookie phiên `httponly`, `secure` (mặc định bật), `samesite="lax"`; mật khẩu `scrypt` | `src/traffic_law_chatbot/api/auth.py` |
| **Không có rate limit cho `/api/auth/login`** (chỉ có rate limit guest theo IP cho `/api/chat`) | `auth.py` không gọi `GuestRateLimiter`; `api/rate_limit.py` chỉ dùng cho chat |
| `CF-Connecting-IP` chỉ được tin khi `BEHIND_CLOUDFLARE=1` | `api/rate_limit.py:get_client_ip` |

## Findings

1. **Claim: quick tunnel không dùng được cho `/api/chat` vì không hỗ trợ SSE (docs chính thức).**
   **Sources:** [Quick Tunnels · Cloudflare Docs](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/) (cập nhật 30/09/2026), [PR cloudflare-docs#22226](https://github.com/cloudflare/cloudflare-docs/pull/22226), [workers-sdk release @cloudflare/vite-plugin@1.34.0](https://github.com/cloudflare/workers-sdk/releases/tag/@cloudflare%2Fvite-plugin%401.34.0) (cảnh báo khi phát hiện SSE qua quick tunnel).
   **Support:** direct evidence (câu chữ trong mục Limitations). **Confidence:** high (cho "không được khuyến nghị / không hỗ trợ"); **thấp hơn** cho câu "POST+SSE cũng hỏng" — docs không phân biệt GET/POST, xem [Missing evidence](#missing-evidence).

2. **Claim: edge Cloudflare cắt request khi origin không gửi dữ liệu trong 125 s (Proxy Read Timeout → 524); không nâng được trừ Enterprise.**
   **Sources:** [Connection limits](https://developers.cloudflare.com/fundamentals/reference/connection-limits/) (bảng: Proxy Read Timeout **125 s** → 524, "Configurable: Yes, for Enterprise zones"; Proxy Write Timeout **30 s** → 524, không cấu hình; Proxy Idle Timeout 900 s → 520; HTTP/2 Connection Idle 900 s), [Error 524](https://developers.cloudflare.com/support/troubleshooting/http-status-codes/cloudflare-5xx-errors/error-524/) (Enterprise nâng tới 6.000 s bằng Cache Rule / zone setting).
   **Support:** direct evidence cho **con số và mức cấu hình**; *interpretation* cho việc "125 s là khoảng lặng giữa hai lần ghi" — docs 524 chỉ nói "origin did not provide an HTTP response before … 125 seconds", không định nghĩa rõ với response đã bắt đầu. **Confidence:** high cho số, medium cho ngữ nghĩa (xem Contradictions).
   **Hệ quả cho repo:** lượt tối đa 180 s > 125 s ⇒ nếu generator im lặng > 125 s thì edge trả 524 **trong khi app vẫn đang chạy và vẫn tính tiền** (`turn_task` không bị huỷ khi client mất — `app.state.background_tasks` giữ tham chiếu).

3. **Claim: app cần heartbeat, và chỗ đặt heartbeat là generator SSE trong `api/app.py`.**
   **Sources:** repo `answer/turn.py` + `api/app.py` (mục Dữ kiện repo); [Proxy & CDN Configuration for SSE](https://www.server-sent-events.com/sse-protocol-fundamentals-architecture/proxy-and-cdn-configuration-for-sse/) (heartbeat phải ngắn hơn timeout ngắn nhất trên đường, khuyến nghị 15–20 s); ObjectGraph (keepalive 15 s sau khi im lặng).
   **Support:** *researcher inference* từ hai dữ kiện đã kiểm (gap = độ trễ generator; edge cắt ở 125 s). Dạng đề xuất: comment SSE `: ping\n\n` mỗi 15 s, phát ngay sau header và lặp lại khi queue im — comment bị mọi client SSE bỏ qua nên không đổi hợp đồng event; **không** dùng event thật để khỏi lọt vào `saved_events`/`_try_save_turn`.
   **Confidence:** medium-high (hướng đúng chắc chắn; con số 15 s cần đo).

4. **Claim: cấu hình nginx tối thiểu để giữ SSE — 5 dòng quyết định, mặc định 60 s của `proxy_read_timeout` là bẫy chết người.**
   **Sources:** [ngx_http_proxy_module](https://nginx.org/en/docs/http/ngx%5Fhttp%5Fproxy%5Fmodule.html) (`proxy_read_timeout` mặc định **60s**, tính "between two successive read operations, not for the transmission of the whole response"; `proxy_buffering on` mặc định; `X-Accel-Buffering` do upstream đặt cũng tắt được buffer trừ khi `proxy_ignore_headers`), [NGINX Reverse Proxy](https://docs.nginx.com/nginx/admin-guide/web-server/reverse-proxy/), [ObjectGraph: Streaming SSE through nginx and Cloudflare](https://objectgraph.com/blog/optimizing-sse-nginx-streaming/).
   **Support:** direct evidence. **Confidence:** high. Xem [đoạn cấu hình dán được](#đoạn-cấu-hình-nginx-dán-được).

5. **Claim: `cloudflared` không phải nút cổ chai với stream đang chạy; các timeout của nó là cho *kết nối*, không phải cho *độ dài stream*.**
   **Sources:** [Origin parameters · Cloudflare Docs](https://developers.cloudflare.com/tunnel/reference/origin-parameters/) (`connectTimeout` 30 s, `tlsTimeout` 10 s, `tcpKeepAlive` 30 s, `keepAliveTimeout` 1m30s = "Idle Connection Expiration Time", `keepAliveConnections` 100), [cloudflared `ingress/config.go`](https://github.com/cloudflare/cloudflared/blob/master/ingress/config.go).
   **Support:** direct evidence cho default; *interpretation*: `keepAliveTimeout=90s` áp cho kết nối **idle trong pool**, không áp cho stream đang có byte chạy — nên **không** cần nâng, nhưng nếu đo thấy stream chết ~90 s thì đây là nghi phạm đầu tiên. **Confidence:** medium.
   Thêm: `originRequest.disableChunkedEncoding` có sẵn (dùng cho WSGI); **đừng** bật cho SSE.

6. **Claim: named tunnel đòi tài khoản Cloudflare **và** một tên miền đã thêm vào Cloudflare; tunnel + egress miễn phí.**
   **Sources:** [Tunnel Get started](https://developers.cloudflare.com/tunnel/get-started/) (Prerequisites: "A domain on Cloudflare (required to publish applications)"), [Quick Tunnels](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/) (Limitations: no uptime guarantee, **200 in-flight requests** → 429, hostname đổi mỗi lần, không cần account/domain).
   **Support:** direct evidence. **Confidence:** high.
   **Hệ quả:** nếu chủ dự án không có tên miền ⇒ quick tunnel không đỡ được SSE ⇒ phải mua/trỏ một tên miền (hoặc đổi sang dịch vụ khác: ngrok free có 1 dev domain **cố định** (`*.ngrok-free.dev`), không đổi khi restart, free endpoint "no timeout" — [ngrok free plan limits](https://ngrok.com/docs/pricing-limits/free-plan-limits)). Đây là **quyết định của chủ dự án**, không phải việc agent tự làm.

7. **Claim: Access chắn được theo path trên gói miễn phí; quy tắc "path cụ thể hơn thắng".**
   **Sources:** [Application paths · Cloudflare One docs](https://developers.cloudflare.com/cloudflare-one/access-controls/policies/app-paths/) (cập nhật 17/04/2026: policy theo path, wildcard, "the more specific rule takes precedence"; **không** hỗ trợ port, query string, `#`; tối đa một wildcard giữa hai dấu `/`), [Zero Trust plans](https://www.cloudflare.com/plans/zero-trust-services/) (Free: **50 user limit**, $0), [Seat management](https://developers.cloudflare.com/cloudflare-one/team-and-resources/users/seat-management/).
   **Support:** direct evidence cho khả năng theo path + hạn mức user. **Confidence:** high.
   **Lưu ý *interpretation*:** Access chỉ can thiệp URL khớp app ⇒ chỉ cần **một** app cho `/api/admin`, các path khác của hostname vẫn công khai, không cần app "bypass" cho `/`. Thời gian cấu hình **15–20 phút** (tạo Zero Trust org + chọn One-time PIN + 1 self-hosted app path + 1 policy email) là **ước lượng của researcher**, không phải số liệu đo.

8. **Claim: nếu defer Access, lớp auth trong app hiện tại chặn được truy cập trái phép nhưng chưa chống được brute-force mật khẩu.**
   **Sources:** repo `api/auth.py` (scrypt + `_DUMMY_HASH` chống dò email + cookie `httponly/secure/samesite=lax`), `api/admin.py` (`require_admin` ở cấp router), `api/rate_limit.py` (limiter chỉ dùng cho chat).
   **Support:** direct evidence từ code. **Confidence:** high cho "chưa có rate limit login"; *inference*: CSRF thực tế đã bị `samesite=lax` chặn cho POST cross-site (mọi mutation của admin đều là POST/PUT), nên thiếu CSRF token **không** phải lỗ hổng cấp bách ở kiến trúc hiện tại — nhưng **không** bảo vệ được `/api/auth/login` khỏi dò mật khẩu, và `/api/auth/register` vẫn mở cho bất kỳ ai.
   Phương án rẻ nhất khi defer: **`auth_basic` của nginx trên `location ^~ /api/admin`** (5 phút, xem config) — nhưng lưu ý UI admin gọi API bằng `fetch` nên sẽ nhận 401 kèm `WWW-Authenticate`, không có form đăng nhập đẹp.

## Đoạn cấu hình nginx dán được

Giả định: `cloudflared` chạy cùng máy, trỏ `http://127.0.0.1:80`; FastAPI ở `127.0.0.1:8765`; static của `frontend/` build ra `/srv/traffic-law/frontend/dist`. nginx ≥ 1.24 (Arch hiện 1.29.x).

```nginx
# /etc/nginx/snippets/tlc-api.conf — phần dùng chung cho mọi location /api
proxy_pass http://127.0.0.1:8765;          # upstream uvicorn; KHÔNG thêm URI ở đây để giữ nguyên path
proxy_http_version 1.1;                    # bắt buộc: với HTTP/1.0 upstream nginx không dùng chunked ⇒ gom cả stream
proxy_set_header Connection "";            # bỏ hop-by-hop header của client để upstream không bị đóng sau 1 request
proxy_set_header Host $host;
proxy_set_header X-Real-IP $remote_addr;
proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
proxy_set_header X-Forwarded-Proto $scheme;

proxy_buffering off;                       # DÒNG QUAN TRỌNG NHẤT: đẩy từng chunk ngay khi nhận, không đợi đầy buffer
proxy_cache off;                           # chống cache kế thừa từ cấp http/server
proxy_request_buffering off;               # body POST nhỏ, không cần gom; tránh chờ body trước khi mở stream
gzip off;                                  # nén gom chunk thành lô ⇒ SSE về muộn từng cụm
proxy_read_timeout 300s;                   # > 180 s (REQUEST_TIMEOUT_SECONDS) + biên; mặc định 60 s sẽ giết stream
proxy_send_timeout 300s;
# proxy_ignore_headers X-Accel-Buffering;  # KHÔNG bật: app đã tự gửi X-Accel-Buffering: no (api/app.py)
```

```nginx
# /etc/nginx/conf.d/traffic-law.conf
server {
    listen 80;
    server_name _;                          # chỉ phục vụ localhost cho cloudflared; không mở 80 ra Internet
    root /srv/traffic-law/frontend/dist;
    index index.html;

    # 1. Static của SPA
    location /assets/ {
        try_files $uri =404;
        expires 1y;
        add_header Cache-Control "public, immutable";
    }
    location / {
        try_files $uri $uri/ /index.html;   # SPA fallback
    }

    # 2. Toàn bộ API: SSE của POST /api/chat + auth + documents
    location /api/ {
        include snippets/tlc-api.conf;
    }

    # 3. Trang admin: dùng khi CHƯA có Cloudflare Access (nếu đã có Access thì bỏ 2 dòng auth_basic)
    location ^~ /api/admin {                # '^~' + KHÔNG có '/' cuối: khớp cả '/api/admin' lẫn '/api/admin/...'
        auth_basic "admin";
        auth_basic_user_file /etc/nginx/.htpasswd-admin;   # htpasswd -B -c /etc/nginx/.htpasswd-admin <user>
        include snippets/tlc-api.conf;
    }
}
```

Vì sao từng dòng (tóm tắt): `proxy_buffering off` là dòng duy nhất mà thiếu nó thì stream *vẫn chạy nhưng về một cục*; `proxy_http_version 1.1` + `Connection ""` là cặp điều kiện để upstream được trả chunked; `proxy_read_timeout` bảo vệ phía **trước** Cloudflare (nếu nginx cắt trước thì edge thấy 502 chứ không phải 524 — dễ chẩn đoán sai); `gzip off` vì bất kỳ tầng nén nào cũng biến stream thành batch.

Không cần `add_header X-Accel-Buffering no` ở nginx: app đã gửi. Nhưng **nên** thêm `add_header Cache-Control "no-transform"` (ở app) để CDN không nén/biến đổi — hiện app chỉ gửi `no-cache`.

## Cần đo (chưa chạy)

Không chạy tunnel thật trong phiên này (ràng buộc vé). Dưới đây là phép đo **bắt buộc** trước khi chốt, chạy trên Arch:

**Chuẩn bị — server giả, KHÔNG thuộc sản phẩm** (`/tmp/sse_probe.py`):

```python
# uv run --extra dev uvicorn --app-dir /tmp sse_probe:app --port 8799
import asyncio
from fastapi import FastAPI
from fastapi.responses import StreamingResponse

app = FastAPI()

@app.post("/probe")
async def probe(gap: int = 20, n: int = 12, open_ping: int = 1):
    async def gen():
        if open_ping:
            yield ": open\n\n"                      # bật/tắt để đo vai trò "byte đầu tiên"
        for i in range(n):
            await asyncio.sleep(gap)
            yield f"event: tick\ndata: {i}\n\n"     # mỗi gap giây một chunk
        yield "event: done\ndata: {}\n\n"
    return StreamingResponse(
        gen(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no"},
    )
```

Đo bằng cách in mốc thời gian **từng dòng nhận được** (không dùng `--max-time` để không tự cắt):

```bash
curl -N -sS -X POST "https://<tunnel-host>/probe?gap=20&n=12" \
  | while IFS= read -r l; do printf '%s %s\n' "$(date +%s.%N)" "$l"; done | tee /tmp/m-tunnel.log
# kiểm mã HTTP ở một nhánh riêng:
curl -sS -o /dev/null -D - -X POST "https://<tunnel-host>/probe?gap=20&n=12" | head -20
```

| # | Phép đo | Cần ghi | Kỳ vọng / câu hỏi phải trả lời |
|---|---|---|---|
| M1 | Trực tiếp `127.0.0.1:8799`, `gap=20,n=12` (240 s) | mốc thời gian từng chunk | chunk đều 20 s ⇒ mốc so sánh (không tunnel) |
| M2 | Qua nginx (không tunnel), cùng tham số | như M1 | xác nhận `proxy_buffering off` có hiệu lực; thử **bỏ** `proxy_read_timeout` để thấy stream chết ở 60 s |
| M3 | Qua named tunnel, `gap=20,n=12`, **có** `: open` | mã HTTP, `cf-ray`, mốc chunk | nếu đều 20 s ⇒ stream sống qua 240 s; nếu cắt ở ~125 s ⇒ 125 s là **tổng** chứ không phải khe |
| M4 | Qua tunnel, `gap=0` rồi `gap=140,n=2` (một khe 140 s) | mã HTTP/thời điểm | trả lời dứt điểm Contradiction #1: edge cắt khi **khe** > 125 s hay khi **tổng** > 125 s. Đây là phép đo quyết định con số heartbeat |
| M5 | Qua tunnel, `gap=15,n=12` | như M3 | chọn heartbeat 15 s có an toàn không (180 s thật = 12 nhịp) |
| M6 | Quick tunnel, cùng M3 | mã HTTP, buffering | xác nhận "quick tunnel không hỗ trợ SSE" áp cả với **POST** (docs không phân biệt) |
| M7 | Lượt thật qua tunnel, `REQUEST_TIMEOUT_SECONDS=180`, câu hỏi chậm (đo lại bằng `curl -N` + mốc `generating`/`answer` trong trace) | khoảng lặng thực tế lớn nhất giữa hai event | khoảng lặng kỳ vọng 5–30 s; nếu > 125 s xảy ra thật thì heartbeat là **bắt buộc**, không phải phòng xa |
| M8 | Access: `curl -sS -o /dev/null -w '%{http_code}' https://<host>/api/admin/accounts` (không cookie) và `https://<host>/api/chat` | mã + `location:` | 302 → `*.cloudflareaccess.com` cho admin, 200/405 cho chat; **thử thêm** `/api/admin/` và `/api/admin` để biết path policy có phủ subpath (xem Missing evidence) |
| M9 | Đo độ trễ edge→nginx khi header đã ra (`time_starttransfer` từ ngoài) | `< 1 s` | nếu chậm ⇒ thêm `: open` ngay đầu stream |

**Điều kiện dừng:** M4 + M7 trả lời được "125 s là khe hay tổng" và "khoảng lặng thật lớn nhất là bao nhiêu"; có hai số đó là chốt được chu kỳ heartbeat (đề xuất 15 s, trần an toàn ≤ 60 s vì nginx mặc định 60 s).

## Contradictions

1. **125 s là "khe im lặng" hay "tổng thời gian chờ"?** Docs chính thức ([Error 524](https://developers.cloudflare.com/support/troubleshooting/http-status-codes/cloudflare-5xx-errors/error-524/)) viết "origin did not provide an HTTP response before the default 125 seconds"; [Connection limits](https://developers.cloudflare.com/fundamentals/reference/connection-limits/) đặt nó ở tầng CDN **giữa client và Cloudflare**. Nhưng phản hồi của **Cloudflare support** trong [thread community](https://community.cloudflare.com/t/are-server-sent-events-sse-supported-or-will-they-trigger-http-524-timeouts/499621) nói stream sống 30+ phút khi cứ 2 s gửi một event, và "524 chỉ xảy ra nếu không có gì từ server trong 100 s". Chưa có docs chính thức nào định nghĩa hành vi với khe im lặng **sau khi header đã ra** ⇒ không tự chốt, để M4 quyết.
2. **`chunked_transfer_encoding off` cho SSE: có nên hay không.** [ObjectGraph](https://objectgraph.com/blog/optimizing-sse-nginx-streaming/) tắt nó và viện dẫn HTML spec ("chunking can have unexpected negative effects on the reliability" của event stream); các hướng dẫn khác giữ mặc định `on`. Với app này stream **có điểm kết thúc** (`done`) nên rủi ro thấp ⇒ giữ mặc định, chỉ đổi nếu M2/M3 thấy bất thường.
3. **"Cloudflare tunnel buffer SSE của GET tới khi đóng kết nối"** được nêu trong blog kỹ thuật ([tianpan.co](https://tianpan.co/blog/2026/04/10/streaming-real-time-agent-uis-sse-backpressure-reconnection)); app này dùng **POST** nên không bị. Không tìm được nguồn chính thức cho hành vi đó ⇒ ghi nhận, không dùng làm căn cứ.
4. **Một số hướng dẫn nói `proxy_read_timeout 86400s` / `24h`.** Không cần và có hại: stream của app bị chặn bởi `REQUEST_TIMEOUT_SECONDS=180` và bởi edge 125 s ⇒ 300 s là đủ, số vô cực chỉ che mất lỗi.

## Missing evidence

- **Path policy của Access có phủ subpath không?** Trang [Application paths](https://developers.cloudflare.com/cloudflare-one/access-controls/policies/app-paths/) nói `example.com/alpha/*` **không** phủ `example.com/alpha`, nhưng **không** nói `example.com/alpha` có phủ `example.com/alpha/one` hay không. Đây là lỗ hổng có thể làm `/api/admin/traces` lọt ⇒ **M8 phải thử cả 3 URL**; phương án an toàn: tạo **2 app** (`/api/admin` và `/api/admin/*`) hoặc bật luôn `auth_basic` ở nginx làm lớp hai.
- **Quick tunnel + POST SSE**: docs chỉ nói "do not support SSE", không nói cơ chế (buffer? đóng? 502?) và không nói POST có khác GET. M6 để trả lời.
- **Thời gian cấu hình Access**: 15–20 phút là **ước lượng**, chưa ai bấm đồng hồ.
- **Chưa kiểm**: frontend parse SSE bằng `EventSource` hay `fetch` + reader; nếu là reader tự viết thì **phải bỏ qua dòng bắt đầu bằng `:`**, nếu không heartbeat sẽ làm vỡ parser. Cần đọc `frontend/` trước khi thêm heartbeat.
- **Chưa kiểm**: `MAX_CONCURRENT_REQUESTS=6` + edge giữ 6 stream 180 s ⇒ hàng đợi 429 `he_thong_ban` khi demo đông; không thuộc vé này nhưng cùng đường.
- **Chưa kiểm**: hành vi `HTTP/2 Connection Idle 900 s` giữa cloudflared và edge (QUIC) với stream 180 s — lý thuyết là không cắt, chưa đo.

## Sources

- **Kept:** [Quick Tunnels · Cloudflare Docs](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/) — nguồn gốc của kết luận "quick tunnel không hỗ trợ SSE", 200 in-flight, hostname đổi.
- **Kept:** [Connection limits · Cloudflare Fundamentals](https://developers.cloudflare.com/fundamentals/reference/connection-limits/) (13/11/2026) — bảng timeout chuẩn, gồm 2 tầng timeout khi dùng Tunnel.
- **Kept:** [Error 524](https://developers.cloudflare.com/support/troubleshooting/http-status-codes/cloudflare-5xx-errors/error-524/) — 125 s/30 s, Enterprise mới nâng được.
- **Kept:** [Origin parameters](https://developers.cloudflare.com/tunnel/reference/origin-parameters/) + [`ingress/config.go`](https://github.com/cloudflare/cloudflared/blob/master/ingress/config.go) — default `cloudflared` (30 s / 90 s / 100 conn), `disableChunkedEncoding`.
- **Kept:** [Tunnel Get started](https://developers.cloudflare.com/tunnel/get-started/) — điều kiện "a domain on Cloudflare".
- **Kept:** [Application paths](https://developers.cloudflare.com/cloudflare-one/access-controls/policies/app-paths/) — path policy, precedence, giới hạn.
- **Kept:** [Zero Trust plans](https://www.cloudflare.com/plans/zero-trust-services/) + [Seat management](https://developers.cloudflare.com/cloudflare-one/team-and-resources/users/seat-management/) — Free = 50 user.
- **Kept:** [ngx_http_proxy_module](https://nginx.org/en/docs/http/ngx%5Fhttp%5Fproxy%5Fmodule.html), [NGINX Reverse Proxy](https://docs.nginx.com/nginx/admin-guide/web-server/reverse-proxy/) — ngữ nghĩa `proxy_buffering`, `proxy_read_timeout` (60 s mặc định).
- **Kept (phụ):** [ObjectGraph](https://objectgraph.com/blog/optimizing-sse-nginx-streaming/), [server-sent-events.com](https://www.server-sent-events.com/sse-protocol-fundamentals-architecture/proxy-and-cdn-configuration-for-sse/) — kinh nghiệm vận hành cho config + chu kỳ heartbeat.
- **Kept (phụ):** [thread community 499621](https://community.cloudflare.com/t/are-server-sent-events-sse-supported-or-will-they-trigger-http-524-timeouts/499621) — chỉ dùng làm **giả thuyết** cho Contradiction #1, không phải bằng chứng.
- **Kept (phụ):** [ngrok free plan limits](https://ngrok.com/docs/pricing-limits/free-plan-limits) — phương án B khi không có tên miền.
- **Rejected:** [oneuptime.com SSE-nginx](https://oneuptime.com/blog/post/2025-12-16-server-sent-events-nginx/view) — dạy `proxy_read_timeout 86400s`, không có thông tin mới.
- **Rejected:** [stackharbor.com "100-second rule"](https://stackharbor.com/en/knowledge-base/cffix-websockets-sse-behind-cloudflare/) — nội dung đúng hướng nhưng là blog tổng hợp, trùng docs; đã thay bằng Connection limits.
- **Rejected:** [tianpan.co](https://tianpan.co/blog/2026/04/10/streaming-real-time-agent-uis-sse-backpressure-reconnection) — claim "tunnel buffer GET SSE" không kiểm chứng được, giữ ở Contradictions.
- **Rejected:** [marios.istos.dev](https://marios.istos.dev/blog/10-cloudflare-tunnel-access-zero-ports/) — dùng được cho ý tưởng per-path, nhưng số "free 50 users" lấy thẳng từ trang plans.

## Next steps

1. Chủ dự án chốt: **có tên miền trên Cloudflare chưa** (điều kiện của named tunnel + Access). Nếu chưa: mua một tên miền rẻ, hoặc đổi phương án (ngrok free dev domain) — quyết định này chặn mọi việc sau.
2. Chạy **M4 + M7** trước (quyết định con số heartbeat), rồi M3/M5/M6.
3. Mở vé code nhỏ cho heartbeat (`asyncio.wait_for(queue.get(), 15)` → `yield ": ping\n\n"`) — sau khi đọc `frontend/` xem parser có bỏ qua dòng `:`.
4. Mở vé nhỏ thêm **rate limit cho `/api/auth/login`** (`GuestRateLimiter` tái dùng được, hoặc đếm theo email) — cần bất kể có Access hay không.
