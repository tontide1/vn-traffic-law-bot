# 06: Service `web-admin` + nginx `/admin/` + `make up`

**Status:** done
**Blocked by:** 02
**Chạy trên:** Arch/host có docker. **Chạy bằng compose project riêng** (`compose.p9wt.yml`, `WEB_PORT=58081`, PG/Qdrant cổng riêng) —
không `down` project chính đang phục vụ demo.

**What to build:** đóng gói ứng dụng quản trị thành service riêng (image từ cùng frontend, entry `dist-admin`), nối vào đường khởi
động chuẩn và định tuyến ở nginx ngoài: `location = /admin` ⇒ 301 sang `/admin/`; `location /admin/` ⇒ proxy sang service, **bỏ tiền
tố**; fallback SPA của chat không nuốt `/admin/`. Ticket này **sở hữu** `docker-compose.yml`/`compose.*.yml`, `deploy/nginx*.conf`,
`frontend/Dockerfile*`, `Makefile`, `deploy/README.md`.

**Tiêu chí:**

- [x] `docker compose config -q` hợp lệ; service quản trị có healthcheck; không publish cổng ra host.
- [x] **`make up` dựng cả service quản trị** (thêm vào target `up`); sau `make up` không cần lệnh phụ.
- [x] `curl -sI .../admin` ⇒ 301 tới `/admin/`; `curl -sI .../admin/` ⇒ 200 `text/html` của app quản trị.
- [x] Asset quản trị tải được dưới `/admin/assets/...`; asset chat dưới `/assets/...` vẫn 200; SSE chat không bị ảnh hưởng.
- [x] `deploy/README.md` ghi service mới + biến cổng/project name.
- [x] Ghi lệnh + output vào Comments.

## Comments

**Đã làm.** `web-admin` là service riêng (`frontend/Dockerfile`, `target: admin` ⇒ image `traffic-law-admin:<TAG>` chỉ có
`dist-admin` ở gốc), mount `deploy/nginx.admin.conf`, `expose: 80`, healthcheck `wget /`, **không** có `ports`. `web` build
`target: chat` ⇒ image chat không mang asset quản trị (đã kiểm `ls /usr/share/nginx/html/assets`: chat chỉ có
`index-*.js/css`, admin chỉ có `admin-*.js/css`). `make up` thêm `web-admin` vào bước cuối. `deploy/smoke.sh` canh hợp đồng
định tuyến (301 + index quản trị + asset 200 + asset thiếu 404).

**Bằng chứng (project riêng `p9wt06`, cổng 58081 — không đụng stack demo 8080):**

```
$ TAG=p9-06 docker compose -f docker-compose.yml -f compose.p9wt.yml -p p9wt06 config -q ; echo exit=$?
exit=0
$ docker compose config -q ; echo exit=$?
exit=0
$ ... make up            # bước cuối của log thật
 Container p9wt06-web-admin-1 Starting
 Container p9wt06-web-admin-1 Healthy
 Container p9wt06-api-1 Healthy
 Container p9wt06-web-1 Healthy
web: http://127.0.0.1:58081  ·  admin: http://127.0.0.1:58081/admin/  ·  health: http://127.0.0.1:58081/api/health
$ docker compose ... ps
p9wt06-web-1         127.0.0.1:58081->80/tcp    Up (healthy)
p9wt06-web-admin-1   80/tcp                    Up (healthy)      # không có cổng host
$ docker port p9wt06-web-admin-1
(rong)
$ curl -sI :58081/admin
HTTP/1.1 301 Moved Permanently
Location: /admin/
$ curl -sI :58081/admin/
HTTP/1.1 200 OK
Content-Type: text/html
$ curl -s :58081/admin/ | grep -o '<title>[^<]*</title>'
<title>Quản trị — Trợ lý luật giao thông</title>
$ curl -sI :58081/admin/assets/admin-jkkio5F8.js
HTTP/1.1 200 OK / application/javascript / Cache-Control: public, immutable
$ curl -sI :58081/assets/index-DKG5GQDA.js
HTTP/1.1 200 OK / application/javascript
$ curl -sI :58081/admin/assets/khong-co.js
HTTP/1.1 404 Not Found
$ curl -s :58081/admin/traces | grep -o '<title>[^<]*</title>'
<title>Quản trị — Trợ lý luật giao thông</title>            # fallback riêng của quản trị
$ ./deploy/smoke.sh   # SMOKE_ORIGIN=:58081
event: analyzing → retrieving → evidence → generating → checking → answer → done (9285 ms, event đầu +11 ms)
-- admin: 301 /admin → /admin/, index quản trị, asset /admin/assets/admin-jkkio5F8.js 200, asset thiếu 404
OK: health 200 + SSE qua nginx không bị buffer + /admin/ đúng tuyến   (exit 0)
```

**Sau khi `git merge p9/integration`** (frontend quản trị đã có 5 tab, chat đã bỏ quản trị): build lại `TAG=p9-06`, chạy lại
`make up` (128 s, `web-admin`/`api`/`web` đều healthy) và smoke — kết quả giống hệt ở trên, hash asset đổi theo bundle mới
(`admin-jkkio5F8.js`, `index-DKG5GQDA.js`), SSE có thêm `: ping` ở +24134 ms.

**Mutation** (bỏ hai `location /admin*` khỏi `deploy/nginx.conf`, reload nginx): `/admin` ⇒ 200 (không 301), `/admin/` ⇒ title
chat `Trợ lý luật giao thông`, và `./deploy/smoke.sh` **đỏ**: `FAIL: .../admin trả '200' Location ''` (exit 1). Hoàn nguyên ⇒ xanh.

**Ghi chú vận hành đã gặp:**

1. `absolute_redirect off` là bắt buộc trong cả hai conf, nếu không `301` là `http://<host>/admin/` **mất cổng** (nginx trong
   container nghe 80, cổng thật do compose map).
2. **Lỗi có sẵn, ngoài phạm vi vé này:** `make up` trên Qdrant **rỗng** hỏng ở `bootstrap` — `startup.qdrant_facts()` coi
   collection chưa tồn tại là `SourceUnavailable` nên `deploy/bootstrap.sh` in `LỖI: không kiểm được Qdrant … 404 Not found:
   Collection traffic_law_chunks doesn't exist!` rồi `exit 3` (đáng lẽ phải là nhánh "cần nhúng lại" = exit 2). Để kiểm vé này
   tôi copy collection từ Qdrant của stack demo bằng snapshot (tạo snapshot → tải → **xoá ngay** snapshot trên demo → upload vào
   Qdrant của project `p9wt06`; điểm: 3190, 1024 dims) rồi chạy `make up`; bootstrap khi đó in `Qdrant khớp Bản corpus …
   ⇒ bỏ qua nhúng`. Cần vé riêng cho lỗi này.
3. GPU đang bị stack demo giữ (3,9/6 GB): api của project thử nghiệm tự hạ cấp `dense tắt (OutOfMemoryError) ⇒ BM25` khi chat,
   nên smoke chạy được nhưng `degraded: true`. Không liên quan định tuyến.
