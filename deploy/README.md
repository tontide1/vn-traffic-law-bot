# Deploy một origin (vé p8/05 + p9/06)

Ứng dụng chạy **một origin**: nginx phục vụ SPA chat, proxy `/api` (SSE) sang FastAPI và proxy `/admin/`
sang ứng dụng quản trị; PostgreSQL và Qdrant là service riêng trong cùng compose network. Client chỉ
thấy một host, nên cookie phiên `SameSite=Lax` hoạt động mà không cần CORS (ADR-0008 addendum), và
cookie quản trị (`path=/api/admin`) vẫn đi tới được API qua chính origin đó.

```
trình duyệt ──► web (nginx :8080) ─┬─► /                 → SPA chat (frontend/dist)
                                   ├─► /admin/           → web-admin (nginx nội bộ, dist-admin)
                                   └─► /api/…            → api (uvicorn :8765) ─┬─► postgres
                                                                               └─► qdrant
```

## 5 lệnh chạy tay

```bash
cp .env.example .env          # 1. điền GUEST_IP_SECRET, LLM_MODEL, OPENROUTER_API_KEY,
                              #    ADMIN_EMAIL + ADMIN_PASSWORD (để bootstrap seed admin)
make up                       # 2. build image → postgres/qdrant → bootstrap → api + web + web-admin
                              #    (chờ healthy; quản trị có sẵn ở /admin/, không cần lệnh phụ)
make bootstrap                # 3. chạy lại job dữ liệu khi cần (idempotent, không embed lại nếu đủ)
make smoke                    # 4. /api/health 200 + một lượt SSE thật qua nginx
make down                     # 5. tắt máy chủ (volume giữ nguyên dữ liệu; `down -v` mới xoá)
```

`make logs` theo dõi log mọi service. Đổi cổng/stack song song bằng
`COMPOSE_FILE=docker-compose.yml:override.yml COMPOSE_PROJECT_NAME=<khác> make up`.

**Nâng cấp từ bản trước P9:** phiên có claim `typ`, nên **mọi** cookie phát hành trước bản này (bản cũ chỉ có `tlc_session`)
bị từ chối ⇒ người dùng và admin phải đăng nhập lại một lần sau khi deploy (không cần xoá cookie tay).

Biến môi trường dùng khi dựng (tất cả có mặc định trong `docker-compose.yml`/`.env.example`):

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `WEB_PORT` | `8080` | Cổng host của `web` — cổng **duy nhất** người dùng mở; `/admin/` đi qua chính cổng này |
| `WEB_BIND` | `127.0.0.1` | Địa chỉ bind của `web` (`0.0.0.0` chỉ trong LAN tin cậy, xem bẫy 7) |
| `TAG` | `dev` | Tag image `traffic-law-api:<TAG>`, `traffic-law-web:<TAG>`, `traffic-law-admin:<TAG>` |
| `COMPOSE_PROJECT_NAME` | tên thư mục | Project compose riêng khi chạy song song (volume, network, tên container) |
| `POSTGRES_HOST_PORT`, `QDRANT_HTTP_PORT`, `QDRANT_GRPC_PORT` | `5432`, `6333`, `6334` | Cổng host của PG/Qdrant (chỉ để debug; app đi qua mạng compose) |

`web-admin` **không** publish cổng nào (chỉ `expose: 80` trong mạng compose): mọi thứ đi qua `web`,
nên không có biến cổng riêng cho nó và không `curl` thẳng được từ host.

## Kiểm `/admin/`

```bash
curl -sI http://127.0.0.1:8080/admin      # 301, Location: /admin/ (tương đối, xem bẫy 10)
curl -sI http://127.0.0.1:8080/admin/     # 200 text/html — index.html của ứng dụng quản trị
curl -s  http://127.0.0.1:8080/admin/ | grep -o '<title>[^<]*</title>'   # "Quản trị — …"
curl -sI http://127.0.0.1:8080/admin/assets/<tệp-admin>.js   # 200, Cache-Control immutable
curl -sI http://127.0.0.1:8080/assets/<tệp-chat>.js          # 200 — location mới không nuốt asset chat
curl -sI http://127.0.0.1:8080/admin/assets/khong-co.js      # 404 — fallback chat không nuốt asset quản trị
```

Tên tệp asset lấy từ image: `docker run --rm --entrypoint ls traffic-law-admin:dev /usr/share/nginx/html/assets`.

`make smoke` cần một khoá LLM có hiệu lực: từ vé p8/03, không có `OPENROUTER_API_KEY` ở đâu thì
`POST /api/chat` phát `error` + `done` ngay (không qua analyzer), nên smoke báo thiếu event
`analyzing` kèm gợi ý cấu hình khoá — đúng hợp đồng, không phải lỗi nginx.

## Preflight trước demo

`make preflight` kiểm nhanh và fail-fast trước khi demo:

1. `/api/health` 200 và `status`/`qdrant`/`pg` đều `ok`.
2. `corpus` trong health khớp mã Bản corpus của artifact đã commit (`build.COMMITTED`).
3. Khoá OpenRouter hiệu dụng (DB thắng env); chỉ in bản che `sk-or-…abcd`, không in khoá.
4. Credit qua `GET https://openrouter.ai/api/v1/key`: FAIL khi còn dưới `$0,50`
   (`--min-credit-usd`), 401 hoặc 402. `limit_remaining=null` (key không đặt hạn mức riêng)
   là WARN và dùng `effective_budget.remaining_usd` nếu có; lượt thật là chốt chặn cuối để bắt 402.
5. Tổng `traces.cost_usd` hôm nay (UTC) so `DAILY_BUDGET_USD`: WARN từ 70 %, FAIL từ 100 %.
6. Một lượt `/api/chat` thật qua nginx: đòi `evidence` + `answer` + `done`, FAIL nếu
   `error`/`refusal`/timeout. Bước này tốn khoảng `$0,001`; bỏ bằng
   `make preflight PREFLIGHT_ARGS=--skip-turn`.

Mã thoát: script trả `0` khi không có FAIL (WARN vẫn `0`), `1` khi có FAIL; `make` báo lỗi
(mã `2`) khi recipe thất bại. Lệnh chạy trong container `api` để đọc đúng env/khoá mà app đang
dùng (khoá trong `.env` có thể khác khoá container đã nhận lúc khởi động); origin mặc định
`http://web` — nginx nội bộ, vẫn đi qua đúng đường SSE. Đổi bằng `PREFLIGHT_ORIGIN=...`, thêm
cờ bằng `PREFLIGHT_ARGS=...`. Không restart; lượt thật chỉ thêm một trace như một lượt guest
bình thường.

## Header bảo mật và nén asset

Cả hai conf đặt `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`,
`X-Frame-Options: DENY` và `Content-Security-Policy`; mọi header dùng `always` nên 301 `/admin` và
4xx/5xx cũng có. Không bật HSTS ở origin: sau Cloudflare tunnel request tới đây là http, HSTS phải
đặt ở edge.

CSP đang chọn **A — giữ Google Fonts CDN** (`frontend/index.html:10`, `frontend/admin.html:11`):
`style-src` mở `https://fonts.googleapis.com`, `font-src` mở `https://fonts.gstatic.com`. Vì vậy
demo vẫn phụ thuộc mạng ngoài: chặn Google Fonts thì font rơi về fallback hệ thống
(`frontend/src/index.css:42`), giao diện vẫn dùng được nhưng khác font. `style-src` vẫn cần
`'unsafe-inline'` vì React dùng style attribute (`style={{…}}`).

Muốn chuyển **B (self-host)**: tải woff2 vào `frontend/public/fonts/`, bỏ hai thẻ `<link>` font,
thêm `@font-face` trỏ `/fonts/...`, bỏ hai domain khỏi CSP rồi build lại image `web`/`web-admin`
(`make up` hoặc `docker compose build web web-admin`) — phần còn lại của CSP không đổi.

`gzip off` giữ ở cấp server (SSE); `gzip on` **chỉ trong `location /assets/`** của cả hai conf
(`gzip_types` js/css/json/svg, `gzip_min_length 1024`, `gzip_comp_level 5`, `gzip_vary on`).
Asset quản trị được `web-admin` nén tại `/assets/` rồi nginx ngoài proxy xuyên qua. `/api/`
không có `gzip on` nên stream vẫn không bị nén/gom.

```bash
docker compose exec -T web nginx -t && docker compose exec -T web-admin nginx -t
curl -sI http://127.0.0.1:8080/ | grep -iE 'content-security|x-frame|referrer|x-content'
# tên tệp lấy từ image: docker run --rm --entrypoint ls traffic-law-web:dev /usr/share/nginx/html/assets
curl -sI -H 'Accept-Encoding: gzip' http://127.0.0.1:8080/assets/<tệp-chat>.js        # Content-Encoding: gzip
curl -sI -H 'Accept-Encoding: gzip' http://127.0.0.1:8080/admin/assets/<tệp-admin>.js # Content-Encoding: gzip
curl -sI http://127.0.0.1:8080/api/health                                             # KHÔNG có Content-Encoding
```

`/admin/` đi qua proxy nên response mang header hai lần (nginx ngoài + `web-admin`); hai giá trị
giống nhau nên trình duyệt xử lý như một. Response `/api/` cũng mang bộ header này (vô hại).

## Backup và diễn tập khôi phục

`make backup` tạo `backups/YYYYmmdd-HHMMSS/` gồm:

- `pg.dump` — `pg_dump -Fc` của DB đang chạy (logical, consistent);
- `qdrant.snapshot` — snapshot collection `traffic_law_chunks` tải qua HTTP;
- `counts_before.txt`, `counts_after.txt` — số hàng 12 bảng ngay trước/sau dump;
- `MANIFEST.txt` — giờ, mã corpus, `points_count`, kích thước + sha256, số hàng 4 bảng chính.

`backups/` bị gitignore, tạo mode 700/file 600 vì chứa hash mật khẩu + câu hỏi người dùng.
Mặc định lưu **cùng ổ** với volume (chống lỗi logic/migration, không chống mất ổ) — copy định kỳ
sang ổ ngoài nếu cần, hoặc `BACKUP_DIR=/mnt/... make backup`.

Giữ **7** bản mới nhất; chỉ xoá sau khi bản mới đã `pg_restore --list` OK và có MANIFEST marker;
chỉ xoá thư mục khớp tên timestamp do script tạo, không đụng file khác. `BACKUP_KEEP=N` để đổi.

`make restore-check` (hoặc `./deploy/restore_check.sh backups/<ts>`) restore vào DB tạm
`traffic_law_restore_check_*` và collection tạm `..._restore_check_*`, so số hàng/points với
MANIFEST rồi xoá đúng tài nguyên tạm đó; không ghi vào DB/collection live.

- Bảng corpus (`documents`, `provisions`) phải khớp tuyệt đối; bảng append-only (`traces`, …)
  chấp nhận nằm trong khoảng `[trước, sau]` của chính lượt dump — không so với live hiện tại để
  tránh nhầm drift với lỗi restore.
- Qdrant `points_count` phải khớp tuyệt đối với MANIFEST.

Snapshot Qdrant tạo đồng bộ, collection 29 MB nên chỉ vài giây; `pg_dump` 94 MB giữ lock
`ACCESS SHARE`, không downtime. Restore check dùng thêm ~100–300 MB tạm. Chưa bật timer (cần
`sudo systemctl`; xem HANDOFF nhóm E).

## Kích thước và thời gian đo trên máy này (Arch, GTX 1660 SUPER, driver 615.78.08)

| Phép đo | Số thật |
|---|---|
| `docker build` (cold, `--no-cache`) | **231 s** |
| Build context | **33,9 MB** (repo 317 MB; `.dockerignore` loại `.env*`, `reference/`, `docs/corpus/sources`) |
| Image `traffic-law-api` | `docker image ls` **14,1 GB**; nội dung rootfs `/app` 5,9 GB + `/models` 2,2 GB + `/usr` 163 MB. Chênh lệch: `image ls` cộng dung lượng **từng tầng** (`.venv` + torch/nvidia xuất hiện ở tầng cài đặt, weights ở tầng bake), còn `du` trong container chỉ đếm file cuối. Nợ: chưa tối ưu (cắt `triton`, `nvidia-*` không dùng, hoặc tách image `api-cpu`) — xem `docker history --no-trunc traffic-law-api:dev` |
| GPU trong image | `docker run --rm --gpus all traffic-law-api:dev python -c "import torch; print(torch.__version__, torch.cuda.is_available())"` → `2.14.1+cu130 True` |
| Image `traffic-law-web` | **94,3 MB** |
| Image `traffic-law-admin` (cùng `frontend/Dockerfile`, `target: admin`) | **94,3 MB**; tầng `nginx:1.29-alpine` và tầng `npm ci` dùng chung với image web nên đĩa thật tăng không đáng kể |
| `make up` từ volume sạch | **841 s** (nhúng 3.190 chunk lần đầu, peak VRAM 1.714 MB) |
| `make bootstrap` lần 2 | **4 s**, exit 0 |
| `make down && make up` (giữ volume) | **111 s**, dữ liệu còn nguyên |

## 10 bẫy đã gặp

1. **PG rỗng hoặc Qdrant lệch ⇒ API từ chối khởi động** (`CorpusMismatchError`: artifact, Qdrant
   và PG phải cùng một Bản corpus). Vì vậy `make up` chạy `bootstrap` **trước** khi dựng `api`;
   nếu tự dựng tay, phải theo đúng thứ tự đó.
2. **nginx cache IP của container.** `proxy_pass http://api:8765;` phân giải một lần lúc nginx
   khởi động ⇒ container `api` bị tạo lại là IP đổi và mọi request trả `502 Host is unreachable`.
   Config dùng `resolver 127.0.0.11 valid=10s` + biến `$api_upstream` để phân giải lại mỗi request.
3. **SSE chỉ sống nếu tắt buffer.** Thiếu `proxy_buffering off` thì stream vẫn 200 nhưng về một
   cục; `proxy_read_timeout` mặc định 60 s cắt lượt dài (app cho phép 180 s). Đo được: upstream
   chậm 6 s ⇒ `analyzing` tới ngay, `evidence` tới sau 5,8 s (không bị gom).
4. **Image phải giữ layout repo.** `corpus/build.py` và `retrieval/retriever.py` tính đường dẫn
   artifact/toml bằng `Path(__file__).parents[3]`, nên image cài project ở dạng **editable**
   (`/app/src`, `/app/docs/corpus`). Thêm `--no-editable` là app không tìm thấy Bản corpus.
5. **`chown -R /app` làm image phình gấp đôi.** Mỗi lần chown là một tầng mới ghi lại toàn bộ file
   (+8,6 GB đo được). Image chỉ `useradd` rồi `USER app`; thư mục image vốn chỉ đọc với app.
6. **GPU: thiếu NVIDIA Container Toolkit thì `gpus: all` báo lỗi khó hiểu**
   (`failed to discover GPU vendor from CDI: no known GPU vendor found`). Cần
   `nvidia-container-toolkit` + CDI spec (`/var/run/cdi/nvidia.yaml`) rồi restart docker;
   kiểm nhanh: `docker run --rm --gpus all <image> python -c "import torch;print(torch.cuda.is_available())"`.

7. **Mở web ra LAN là mở luôn khả năng giả IP.** `WEB_BIND=0.0.0.0` (LAN rehearsal, spec §demo
   local + LAN) chỉ dùng trong mạng tin cậy. Khi đã bật nginx ra ngoài, `X-Real-IP` do nginx ghi
   nên client LAN không tự đặt được — nhưng nếu bật `BEHIND_CLOUDFLARE=1` thì nginx **không** ghi
   đè `CF-Connecting-IP`, tức client LAN tự khai được IP để né hạn mức. Vì vậy: dùng tunnel thì
   giữ `WEB_BIND=127.0.0.1` (chỉ cloudflared gọi vào), đừng mở cả hai.
8. **Bootstrap không reset mật khẩu admin** (`seed_admin.py --create-only`): `make up` lặp lại vẫn
   giữ mật khẩu cũ. Muốn đặt lại có chủ đích: `make seed-admin` (không kèm `--create-only`).
9. **Máy không có GPU** (hoặc chưa cài NVIDIA Container Toolkit): bỏ `gpus: all` của service
   `api` và `bootstrap` (file override), đặt `EMBED_DEVICE=cpu` cho bootstrap — nhúng 3.190 chunk
   trên CPU rất chậm (ước vài chục phút), lượt chat vẫn chạy nhưng truy hồi dense hạ cấp BM25.
   Cổng host đổi được bằng `POSTGRES_HOST_PORT`, `QDRANT_HTTP_PORT`, `QDRANT_GRPC_PORT`, `WEB_PORT`.
10. **`/admin` thiếu `/` cuối, và đừng cho hai SPA tranh fallback.** `location = /admin` trả `301`
   sang `/admin/` (asset trong `dist-admin` có base `/admin/`, thiếu `/` là 404). `location /admin/`
   proxy sang `web-admin` và **bỏ tiền tố** (`rewrite … break`), nên container quản trị phục vụ
   `dist-admin` ở gốc; thêm `/admin` vào `root` của nó là mọi thứ thành 404. Hai location này phải
   khai trước `location /` của chat, nếu không fallback SPA chat nuốt `/admin/`. Và vì nginx trong
   container chỉ nghe cổng 80 còn cổng thật do compose map, cả hai conf đặt `absolute_redirect off`
   — thiếu nó `301` sẽ là `http://<host>/admin/` **mất cổng** (`:8080` thành `:80`) và trình duyệt
   đi sai chỗ.

`docker compose config` không in giá trị từ `env_file` (chỉ in tên tệp), nên secret phải nằm trong
`.env` + `env_file:` — **không** khai trong `environment:` (khai ở đó là `config` in ra giá trị).

## Cửa thoát khẩn cấp: nâng tài khoản lên `super_admin` bằng SQL (ADR-0034)

Server chặn không cho hạ hoặc xoá `super_admin` cuối cùng qua API (HTTP 400). Trong trường hợp khẩn cấp
hoặc hệ thống bị mất quyền `super_admin`, có thể dùng SQL trực tiếp qua container PostgreSQL để nâng tài
khoản lên `super_admin` (đồng bộ `is_admin = TRUE` và `role = 'super_admin'`):

```bash
docker compose exec postgres psql -U traffic -d traffic_law -c \
  "UPDATE accounts SET is_admin = TRUE, role = 'super_admin' WHERE email = 'admin@example.vn';"
```

Hoặc chạy lại script seed:

```bash
docker compose exec api python scripts/seed_admin.py --email admin@example.vn
```

## Tunnel (stretch, không thuộc đường ship)

```bash
cp .env.tunnel.example .env.tunnel   # chỉ TUNNEL_TOKEN (container third-party không thấy secret app)
make up                              # stack phải xanh TRƯỚC (bootstrap cần chạy một mình)
make tunnel                          # = docker compose up -d tunnel
```

Đừng dùng `docker compose --profile tunnel up -d`: trên volume sạch nó dựng `tunnel` **song song**
với `bootstrap`/`api`, trước khi có Bản corpus.

- `BEHIND_CLOUDFLARE=1` trong `.env` để tin `CF-Connecting-IP`; `web` giữ bind loopback.
- **Edge Cloudflare cắt stream sau ~125 s im lặng** (Proxy Read Timeout, chỉ Enterprise nâng được).
  App cho phép một lượt 180 s mà event cuối `answer` chỉ phát ở cuối ⇒ heartbeat `: ping` của vé
  **p8/09** mới là thứ giữ stream sống khi generator chậm; trước khi vé 09 merge, lượt > 125 s qua
  tunnel sẽ bị 524 (local/LAN không bị).
- **Quick tunnel không dùng được**: Cloudflare ghi rõ quick tunnel không hỗ trợ SSE (research 02),
  nên phải là named tunnel + tên miền trên Cloudflare. Trước khi mở cho người ngoài cần Cloudflare
  Access cho `/api/admin*` (hoặc rate limit đăng nhập của vé p8/06).
