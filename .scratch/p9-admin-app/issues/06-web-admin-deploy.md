# 06: Service `web-admin` + nginx `/admin/` + `make up`

**Status:** ready-for-agent
**Blocked by:** 02
**Chạy trên:** Arch/host có docker. **Chạy bằng compose project riêng** (`compose.p9wt.yml`, `WEB_PORT=58081`, PG/Qdrant cổng riêng) —
không `down` project chính đang phục vụ demo.

**What to build:** đóng gói ứng dụng quản trị thành service riêng (image từ cùng frontend, entry `dist-admin`), nối vào đường khởi
động chuẩn và định tuyến ở nginx ngoài: `location = /admin` ⇒ 301 sang `/admin/`; `location /admin/` ⇒ proxy sang service, **bỏ tiền
tố**; fallback SPA của chat không nuốt `/admin/`. Ticket này **sở hữu** `docker-compose.yml`/`compose.*.yml`, `deploy/nginx*.conf`,
`frontend/Dockerfile*`, `Makefile`, `deploy/README.md`.

**Tiêu chí:**

- [ ] `docker compose config -q` hợp lệ; service quản trị có healthcheck; không publish cổng ra host.
- [ ] **`make up` dựng cả service quản trị** (thêm vào target `up`); sau `make up` không cần lệnh phụ.
- [ ] `curl -sI .../admin` ⇒ 301 tới `/admin/`; `curl -sI .../admin/` ⇒ 200 `text/html` của app quản trị.
- [ ] Asset quản trị tải được dưới `/admin/assets/...`; asset chat dưới `/assets/...` vẫn 200; SSE chat không bị ảnh hưởng.
- [ ] `deploy/README.md` ghi service mới + biến cổng/project name.
- [ ] Ghi lệnh + output vào Comments.

## Comments
