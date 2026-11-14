# MAP — MVP ship 20/11 (container hoá + webadmin + deploy một origin)

**Label:** `wayfinder:map` · **Effort:** `.scratch/p8-mvp-ship/` · **Lập:** 14/11/2026

## Destination

Ship MVP trước freeze **20/11/2026**: API chạy trong **container CUDA**, webadmin đặt được `OPENROUTER_API_KEY` và quản lý người dùng, deploy **một origin qua Cloudflare Tunnel** bằng một lệnh trên máy GPU, và đóng các nợ đo/tài liệu đang chặn cổng P5. Đích là **hệ thống chạy được + số đo được ghi lại**, không phải bản public cam kết uptime.

## Notes

**Effort này mang cả execution vào map** (override mặc định "plan, don't do" của wayfinder, chủ dự án chốt 14/11/2026).

- Máy: **Arch (Omarchy)**, GPU GTX 1660S 6GB ⇒ được chạy workload nặng. `.env` do chủ dự án giữ; agent **không đọc**, worktree **không mang key thật**.
- Trình tự: chốt spec + issues trong phiên này → mỗi vé một **worktree = một PR** → agent pi làm trong Herdr pane, dùng skill `herdr-orch` → integrator merge tuần tự + verify. **Spec:** [spec.md](spec.md) (draft 14/11/2026, chờ chủ dự án duyệt). **Hướng dẫn domain/tunnel/Access:** [docs/note/step-by-step-cf-domain.md](../../docs/note/step-by-step-cf-domain.md).
- Quy ước repo "agent không tự commit" được **override có giới hạn**: agent được commit trên **branch của worktree mình**, không push, không merge `main`, không sửa worktree khác.
- Chia sẻ tài nguyên: một PostgreSQL (mỗi worktree dùng **DB riêng** `traffic_law_wt<NN>`), một Qdrant (worktree đụng index phải dùng **collection riêng**), một GPU (bootstrap/embed chạy **tuần tự**, không song song).
- Merge order: **xong 14/11/2026** — 06 (`81dc530`), 06b (`1d33ebc`), 03 (`01c2acf`), 05 (`4ec1383`), 04 (`08dc031`), 09 (`06f25c8`), 07 đo trên main, 08 tích hợp cuối.
- **Named tunnel bắt buộc nếu muốn demo từ xa** (quick tunnel không hỗ trợ SSE — vé 02). Domain đã mua: `vntrafficlawbot.app` (15/11/2026), **zone Cloudflare Active**; app phải có heartbeat 15 s (vé 09). Tunnel là stretch cổng 17/11, không chặn demo local.
- Cổng cứng: image CUDA xanh **16/11 18:00**; tunnel SSE >120 s xanh **17/11 18:00**; freeze feature **20/11**. Trượt cổng ⇒ dừng, báo chủ dự án, không tự đổi phương án.
- `gh auth` đang hỏng ⇒ PR thật mở sau; trong phiên này "PR" = branch + commit + mô tả thay đổi trong ticket.
- Mọi khẳng định về code trong vé phải kiểm bằng lệnh trước khi ghi (bài học MEMORY.md).

## Decisions so far

<!-- mỗi dòng: vé đã đóng + gist + link -->

- [01: Image CUDA + Python 3.11 + torch](issues/01-docker-cuda-image-and-gpu-runtime.md): dùng `python:3.11-slim` (hoặc image uv cùng tag), **không** base CUDA; lock đã resolve torch 2.14.1 = CUDA **13.0**, máy host driver 615.78.08 chạy được ⇒ không relock; bake weights lúc build; `.dockerignore` bắt buộc.
- [02: Tunnel + nginx SSE + Access](issues/02-tunnel-sse-and-admin-access.md): **named tunnel bắt buộc** (quick tunnel không hỗ trợ SSE); app cần heartbeat 15 s; nginx `proxy_buffering off` + `proxy_read_timeout 300s`; Access chắn theo path được trên gói miễn phí (~15–20 phút).
- [06: ADR-0008 compliance + retention](issues/06-adr-0008-compliance-and-retention.md): job xoá trace 90 ngày (`scripts/purge_traces.py`), đăng ký 5/giờ/IP + đăng nhập 10/phút/IP (429, cửa sổ trượt), copy UI bỏ "ẩn danh", addendum ADR-0008 7 mục — merge `81dc530`, PR #1.
- [06b/10: nâng hạn mức đăng ký](issues/10-register-rate-limit-tune.md): 5 → **20/giờ/IP** + override `REGISTER_HOURLY_LIMIT` (demo NAT), login 10/phút giữ nguyên — merge `1d33ebc`, PR #5.
- [05: Container hoá API + deploy một origin](issues/05-containerise-api-and-one-origin-deploy.md): Dockerfile CUDA (không base CUDA) + compose api/bootstrap/web/tunnel + nginx SSE + `/api/health` + Makefile 5 lệnh; 2 reviewer, 2 vòng sửa (smoke thật canh buffer, tunnel chỉ thấy `TUNNEL_TOKEN`, `WEB_BIND`, bootstrap so mã Bản corpus, health rebind PG) — merge `4ec1383`, PR #4.
- [04: Webadmin quản lý người dùng](issues/04-admin-user-management.md): cấp/thu admin (chặn tự thu + admin cuối, `FOR UPDATE`), xoá account một transaction giữ trace ẩn danh + audit, usage 30 ngày, CSRF router cho mọi lệnh ghi, UI tab Tài khoản — merge `08dc031`, PR #6. Quyết định: chặn tự xoá; audit không lưu email.
- [09: Heartbeat SSE](issues/09-sse-heartbeat.md): `_sse_response` dùng chung cho cả 4 nhánh stream, `: ping` 15 s (env `SSE_HEARTBEAT_SECONDS`), không đổi hợp đồng event — merge `06f25c8`, PR #2; chưa đo lượt thật >120 s qua tunnel (vé 07/08).
- [07: Đo + diễn tập demo](issues/07-measurement-debts-and-demo-rehearsal.md): 150 lượt 150 HTTP 200, 145 answer + 5 refusal lớp 1, không 429/budget, $0,098988, p50 7.505 / p95 17.754 ms; fallback GLM thật; lớp 4 Jev 24/40 chặn ($0,013807); tổng ~$0,113 < $0,3.
- [08: Tích hợp + verify](issues/08-integration-and-docs.md): full suite **1112 passed**, ruff sạch, frontend build/14 test, `make up` + bootstrap lần 2 + smoke thật 17,2 s; tài liệu PLAN/HANDOFF/TODO/README/ADR cập nhật; còn nợ tunnel >120 s + volume sạch.
- [03: Seam settings + khoá trong PG](issues/03-settings-seam-and-openrouter-key.md): resolver DB-thắng-env ở 4 điểm đọc, Fernet `SETTINGS_KEY`, admin GET/PUT có CSRF + audit + mask, gate Jev rebuild theo `version` — merge `01c2acf`, PR #3; 2 reviewer độc lập, 2 vòng sửa, 35 test xanh khi **không** có `SETTINGS_KEY` trong shell.

## Not yet specified

- UX tab **Cấu hình**: mức polish, luồng xác nhận khi thay key, hiển thị trạng thái Jev bật/tắt.
- **Zone Cloudflare** `vntrafficlawbot.app`: **Active 15/11/2026** — NS `brenda.ns.cloudflare.com` + `curt.ns.cloudflare.com`, SOA do Cloudflare trả, apex **chưa có A** (đúng), TXT `_setup=pending` là placeholder. Tunnel `tlc-demo` **Healthy**, route apex → CNAME `a7168f2d-…cfargotunnel.com`; HTTPS trả **530** vì `web:80` chưa chạy. **Access `api/admin*` defer tới sau khi local xong** — trước khi mở cho người ngoài phải có Access hoặc rate limit đăng nhập (vé 06).
- **Ngưỡng heartbeat** (15 s) cần đo thật qua edge; smoke thật 17 s chưa chạm ping (các khoảng lặng <15 s).
- **`make up` từ volume sạch** lần cuối và **một lượt >120 s qua tunnel** chưa chạy lại sau khi ghép main (05 đã đo 841 s; không xoá volume dữ liệu).
- Cách xử lý **key hết hiệu lực giữa chừng**: B2 đã chứng minh 429 chuyển fallback GLM; còn quyết định có tự tắt Jev hay không.
- **Backup / monitoring / uptime**: chưa nằm trong đích, chỉ ghi nhãn chương 8.
- **CI build image**: có thể cắt nếu 16/11 chưa xanh.

## Out of scope

- Domain riêng + HTTPS cam kết uptime, bản public 24/7 (ADR-0008: PC nhà + tunnel, cửa sổ demo).
- Xác minh email, quên mật khẩu qua SMTP (đã hoãn ở ADR-0008).
- RBAC nhiều admin, role `lawyer`, thanh toán/phí giới thiệu.
- Hạn mức riêng từng user + tìm kiếm/phân trang tài khoản (cắt theo council 14/11).
- Di trú cloud GPU, profile `local-llm`, ba profile compose đầy đủ.
