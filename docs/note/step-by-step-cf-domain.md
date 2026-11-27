# Step-by-step: từ mua domain tới tunnel + Access

Ghi lại đúng các bước đã làm ngày **15/11/2026** cho `vntrafficlawbot.app`, kèm bẫy đã gặp.
Dùng lại được cho domain khác: thay tên miền, giữ nguyên thứ tự.

Trạng thái cuối ngày 15/11: domain đã mua, zone **Active**, tunnel `tlc-demo` **Healthy**, route apex đã tạo,
HTTPS trả **530** (origin chưa chạy), **Access chưa làm** (defer tới sau khi local xong).

---

## 0. Chuẩn bị

- Tài khoản **Name.com** đã verify email, đã nối **GitHub Student Pack**.
- Tài khoản **Cloudflare** (free).
- Repo đã có `.env` (gitignored). **Không** dán token/key vào chat hay commit.

---

## 1. Mua domain (Name.com + Student Pack)

1. Vào offer Student Pack → Name.com → tìm tên miền.
2. Chọn TLD: `.app` (Google Registry, **HSTS preload** ⇒ bắt buộc HTTPS), `.dev` cũng được. Tránh `.live`
   ($54.99/năm) và tên có gạch nối.
3. Ở màn "Choose your domain protection": chọn **Domain Safe $0.00** (Domain Lock + WHOIS Privacy + SSL).
   **Bỏ tick Domain Safe Pro $7.99** — Dynamic DNS vô dụng khi dùng Cloudflare Tunnel, HTTPS Redirects và SSL
   Cloudflare đã lo.
4. Checkout: tổng phải **$0.00** (có thể + $0.20 phí ICANN). Nếu nhảy thành $22.99 ⇒ credit Student Pack
   chưa áp dụng, quay lại link offer.
5. Ghi lại: ngày hết hạn (15/11/2026 → **14/11/2027**), giá gia hạn ($26.99), auto-renew (đang OFF).
   Repo dùng domain này cho demo nên 1 năm là đủ; nhớ trước hạn nếu muốn giữ.

---

## 2. Thêm domain vào Cloudflare

1. Cloudflare → **Add a site** → nhập `vntrafficlawbot.app` → plan **Free**.
2. Màn "Import DNS records" → chọn **Manually enter DNS records**. **Không** chọn Automatic: domain đang
   parking ở `91.195.240.94`, automatic sẽ kéo A record parking vào và đụng CNAME apex của tunnel.
3. Cloudflare cảnh báo "Without DNS records, Cloudflare is unable to activate your site" → **Cancel**, thêm
   một record vô hại:
   - Type **TXT**, Name `_setup`, Content `pending`, TTL Auto → Save.
   - (Sau này xoá được; không ảnh hưởng gì.)
4. **Continue to activation** → Cloudflare hiện 2 nameserver.

---

## 3. Đổi nameserver ở Name.com

1. Name.com → My Domains → domain → **Manage Nameservers** (không phải "Manage DNS Records").
2. Chuyển sang **Custom nameservers**, xoá 4 NS của Name.com (`ns1–ns4.name.com`).
3. Thêm đúng 2 NS Cloudflare cấp, ví dụ lần này:
   - `brenda.ns.cloudflare.com`
   - `curt.ns.cloudflare.com`
4. **Save**.
5. Kiểm **DNSSEC** ở Name.com: nếu đang bật thì **tắt** trước khi propagate. Màn DNSSEC có form
   "Create Registry Level DNSSEC Record" — **không** điền, **không** bấm "Send to Registry" khi chưa bật
   DNSSEC ở Cloudflare.
6. Quay lại Cloudflare bấm **I updated my nameservers**. Zone sẽ **Pending** 5–60 phút.

---

## 4. Kiểm zone đã Active

Máy này **không có `dig`**. Dùng DNS-over-HTTPS:

```bash
q() { curl -s --max-time 20 -H 'accept: application/dns-json' \
  "https://cloudflare-dns.com/dns-query?name=$1&type=$2" \
  | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('Status'), [a.get('data') for a in d.get('Answer',[])])"; }

q vntrafficlawbot.app NS    # phải ra brenda.ns.cloudflare.com. + curt.ns.cloudflare.com.
q vntrafficlawbot.app SOA   # SOA phải do *.ns.cloudflare.com trả
q vntrafficlawbot.app A     # rỗng lúc này là ĐÚNG (chưa có record)
q _setup.vntrafficlawbot.app TXT  # "pending"
```

Dấu hiệu zone Active: SOA trả bởi `*.ns.cloudflare.com` (Cloudflare là authoritative).

---

## 5. Tạo tunnel (Zero Trust)

1. Cloudflare dashboard → **Zero Trust** → **Networks → Tunnels** → **Create a tunnel** → **Cloudflared**.
2. Name: `tlc-demo` → Save.
3. Màn "Setup Environment": chọn **Docker** (không chọn Windows/Debian).
4. Copy **token** trong lệnh (`--token eyJ...`) → dán vào `.env` của repo:

   ```
   TUNNEL_TOKEN=eyJ...
   ```

   Không dán token vào chat, không commit. Token = quyền chạy connector cho tunnel này; lộ thì vào
   dashboard **rotate** token.

5. **Không** dùng lệnh `docker run` trên dashboard làm cách chạy chính thức — connector phải nằm trong
   compose để thấy service `web`.

### Chạy thử connector (tuỳ chọn)

Lỗi hay gặp: `"cloudflared tunnel run" requires the ID or name of the tunnel…` — nghĩa là `--token` nhận
chuỗi **rỗng** (substitution không expand, thường do chạy sai thư mục hoặc shell không phải bash).

Chạy đúng, không phụ thuộc shell:

```bash
bash -c 'cd /home/tontide1/coding/vn-traffic-law-bot; set -a; . ./.env; set +a; \
  echo "len=${#TUNNEL_TOKEN}"; \
  exec docker run --rm --name cf-test cloudflare/cloudflared:latest \
    tunnel --no-autoupdate run --token "$TUNNEL_TOKEN"'
```

Kỳ vọng: `len=184`, log có `Registered tunnel connection` (4 dòng), dashboard tunnel **Healthy**.
`curl -sI https://vntrafficlawbot.app` vẫn **502/530** vì chưa có origin.

Xong thì dừng, đừng để chạy cùng connector của compose:

```bash
docker stop cf-test
```

---

## 6. Public hostname (route)

1. Tunnels → `tlc-demo` → tab **Public Hostname** → **Add a public hostname**.
2. Điền:

   | Trường | Giá trị |
   |---|---|
   | Subdomain | để trống (apex) — nếu UI bắt buộc thì `app` |
   | Domain | `vntrafficlawbot.app` |
   | Path | để trống |
   | Service Type | HTTP |
   | Service URL | `http://web:80` |

   `web:80` là tên service nginx trong compose; connector và nginx cùng network nên resolve được.
   Nếu chạy connector **ngoài** compose thì phải dùng `http://127.0.0.1:8080`.

3. **Add route**. Cloudflare tự tạo CNAME proxied ở apex trỏ `<tunnel-id>.cfargotunnel.com`.
4. Kiểm:

   ```bash
   q vntrafficlawbot.app A      # giờ phải ra IP Cloudflare (104.x / 172.67.x)
   curl -sI https://vntrafficlawbot.app   # 530/502 cho tới khi stack chạy
   ```

---

## 7. Access cho `/api/admin` (+ tuỳ chọn `/admin/`) (defer — làm sau khi local xong)

Điều kiện: **trước khi mở domain cho người ngoài**, phải có Access **hoặc** rate limit đăng nhập (vé 06)
+ mật khẩu admin mạnh.

1. Zero Trust → **Access → Applications → Add an application → Self-hosted**.
2. Application name `tlc-admin`, session 24h.
3. Public hostname: subdomain trống, domain `vntrafficlawbot.app`, path **`api/admin*`**
   (một path, không dấu `/` đầu, dấu `*` để phủ cả `/api/admin` và mọi path con).
4. **Add a policy**: name `admin-owner`, Action **Allow**, Include → **Emails** → email của bạn.
5. Save.

Kiểm (làm được cả khi origin chết):

```bash
curl -sI https://vntrafficlawbot.app/api/admin/accounts | head -5  # 302 → *.cloudflareaccess.com
curl -sI https://vntrafficlawbot.app/api/health | head -5          # 530 (không bị Access chặn)
```

Quan trọng: **không** đặt Access cho `/` — khách phải vào chat được. UI quản trị nay là **app riêng ở `/admin/`**
(nginx ngoài bỏ tiền tố `/admin/` rồi proxy sang container `web-admin`), chat ở `/` không còn màn quản trị. Nên:

- **Bắt buộc**: Access cho `api/admin*` — đây là cửa thật của API quản trị (Access hở thì server vẫn trả 401/403).
- **Tuỳ chọn, nên làm trước khi mở domain cho người ngoài**: thêm app thứ hai, path `admin*`, để chính màn đăng nhập
  quản trị nằm sau SSO. Cookie quản trị có `path=/api/admin` nên chặn `/admin*` **không** ảnh hưởng phiên đăng nhập.

*(cập nhật 17/11/2026 — UI quản trị tách sang `/admin/`, vé `p9-08`)*

---

## 8. Sau khi stack chạy (vé 05)

```bash
curl -sI https://vntrafficlawbot.app/api/health           # 200
curl -sI https://vntrafficlawbot.app/api/admin/accounts   # 302 (Access) hoặc 401/403 (nếu chưa Access)
curl -sN -X POST https://vntrafficlawbot.app/api/chat -H 'content-type: application/json' -d '{"question":"..."}' | head
```

Lượt SSE phải sống > 120 s (nhờ heartbeat 15 s, vé 09) — đây là cổng 17/11.

---

## 9. Bảng lỗi nhanh

| Hiện tượng | Nguyên nhân | Xử lý |
|---|---|---|
| Zone **Pending** mãi | NS ở registrar chưa đổi / còn NS cũ | Kiểm `q <domain> NS`; sửa ở Name.com; chờ 5–60 phút |
| Không resolve được domain | DNSSEC DS còn sót sau khi đổi NS | Tắt DNSSEC ở registrar, bật lại sau ở Cloudflare |
| `cloudflared … requires the ID or name` | `--token` rỗng | Dùng lệnh `bash -c` ở §5, kiểm `len=184` |
| `530` / Cloudflare 1033 | Connector không chạy **hoặc** `web:80` không resolve | Bật connector trong compose; kiểm tunnel Healthy |
| `502` | Connector chạy nhưng origin từ chối | Stack chưa up / nginx sai port |
| `/api/admin` trả 530 thay vì 302 | Path Access không khớp | Thêm app thứ hai với path `api/admin` |
| `curl` báo `Could not resolve host` | Apex chưa có A/AAAA (bình thường trước §6) | Làm §6, kiểm lại `q … A` |

---

## 10. Việc còn lại (cập nhật 26/11/2026)

- [x] Mua domain, add Cloudflare, đổi NS, zone Active.
- [x] Tunnel `tlc-demo` Healthy, route apex → `web:80`.
- [x] Access `api/admin*` + `admin*` (`tlc-admin`, 26/11/2026): đã xác minh `GET /api/admin`, `/api/admin/accounts`, `/api/admin/session`, `/admin`, `/admin/` trả `HTTP/2 302 → *.cloudflareaccess.com`, còn `/`, `/api/health` (`200`) và `POST /api/chat` (`422` với body rỗng) không bị chặn.
- [x] Connector trong compose (profile `tunnel`, `.env.tunnel` quyền `600`, `BEHIND_CLOUDFLARE=1`, 26/11/2026): `make tunnel` lên 4 kết nối QUIC; `deploy/smoke.sh` qua `https://vntrafficlawbot.app` pass trước khi bật Access (`analyzing` +348 ms → `done` +20.847 ms, `trace_id=7516` khớp `ip_hmac` IPv6 công cộng).
- [x] Lượt SSE > 120 s qua Cloudflare edge (26/11/2026): probe tạm qua `nginx` + `tunnel` (`cf-ray: a60981023fa4e6ca-HKG`) sống 135,2 s với 9 nhịp `: ping` mỗi 15 s, kết thúc `event: answer` + `done` (`HTTP/2 200`, không `524`); đã hoàn nguyên `deploy/nginx.conf` và xoá probe.

> Lưu ý: sau khi bật Access cho `admin*`, `deploy/smoke.sh` chạy trên domain công khai sẽ dừng ở bước kiểm `/admin` (do `302` Access), còn `make smoke` trên local (`http://127.0.0.1:8080`) vẫn xanh bình thường.
