# Spec: MVP ship — container hoá API, webadmin cấu hình/người dùng, deploy một origin

**Status:** draft để chủ dự án duyệt (14/11/2026) · **Effort:** `.scratch/p8-mvp-ship/` · **Map:** [map.md](map.md)
**Mốc:** freeze feature **20/11/2026**. Thuật ngữ theo `CONTEXT.md`; quyết định nền ở ADR-0005, 0008, 0022, 0024, 0028, 0030 và council memo 14/11/2026.

## Problem Statement

Sản phẩm đã có lõi trả lời (analyzer → retrieval `b2s1s3a` + Jev → generator → kiểm tra trích dẫn), SSE, auth đầy đủ (đăng ký/đăng nhập/đổi mật khẩu, cookie httpOnly, lịch sử PG) và trang admin cơ bản (khoá tài khoản, mật khẩu tạm, trace, feedback, chi phí/ngày). Nhưng **không có gì để chạy thật**:

- `docker-compose.yml` chỉ có postgres + qdrant; không Dockerfile, không service `api`/`web`, không nginx, không healthcheck, không `.dockerignore` (build context sẽ mang `reference/` 257 MB **và `.env`**).
- Toàn bộ cấu hình đọc `os.environ` mỗi lần gọi (`api/config.py`, `answer/llm.py:91`, `answer/jev.py:349-372,570`). Muốn đổi `OPENROUTER_API_KEY` phải sửa file + restart — không có đường cho admin.
- Quản lý người dùng thiếu: không cấp/thu admin, không xoá tài khoản, không xem usage/chi phí theo tài khoản.
- Code lệch ADR-0008: chưa có job xoá trace 90 ngày, chưa giới hạn đăng ký/đăng nhập theo IP, cookie `lax` trong khi ADR ghi `Strict`, copy UI ghi "ẩn danh" sai sự thật với tài khoản.
- Nợ đo chặn cổng P5: `p5/01` chưa ghi lại số, B2/B3 chưa chạy trên bản deploy, `p4/13` lớp 4 (Jev) chưa chạy.

## Solution

Sáu luồng việc, mỗi luồng một worktree/PR, merge tuần tự:

1. **Settings seam + key trong PG** (vé 03): một hàm resolve khoá duy nhất, admin đặt key, hiệu lực ngay, không đổi hợp đồng khởi động.
2. **Container hoá + deploy một origin** (vé 05): image `python:3.11-slim` + torch CUDA 13 từ lock, compose `api` (GPU) + `web` (nginx static + proxy SSE) + `bootstrap` idempotent, `make up`.
3. **Quản lý người dùng** (vé 04): cấp/thu admin, xoá + ẩn danh, usage/cost 30 ngày, CSRF.
4. **Đóng deviations ADR-0008** (vé 06): retention 90 ngày, giới hạn đăng ký/đăng nhập theo IP, sửa copy, addendum.
5. **Heartbeat SSE** (vé 09): comment `: ping` mỗi 15 s, server-only.
6. **Đo + diễn tập + tích hợp** (vé 07, 08): ghi `p5/01`, B2/B3, `p4/13`, merge và verify toàn bộ.

**Demo = stack local + LAN**, tunnel là stretch. Đã mua `vntrafficlawbot.app` ngày 15/11/2026; quick tunnel vẫn không dùng được (không hỗ trợ SSE, vé 02) nên named tunnel + Access chỉ làm **sau khi `make up` local xanh**, cổng 17/11. Không phải tiêu chí đạt freeze.

## User Stories

**Chủ dự án (admin)**

1. Là admin, tôi đăng nhập bằng tài khoản seed CLI và vào được trang Quản trị; người thường bị 403 ở mọi endpoint.
2. Là admin, tôi dán `OPENROUTER_API_KEY` vào tab Cấu hình, lưu, và **lượt chat kế tiếp** dùng khoá mới **không cần restart**; tôi chỉ thấy bản che (`sk-or-…abcd`), không bao giờ thấy lại khoá đầy đủ.
3. Là admin, tôi thấy trạng thái "Jev đang bật/tắt + lý do" để biết key có hiệu lực chưa.
4. Là admin, tôi cấp/thu quyền admin, xoá một tài khoản (hội thoại mất, trace giữ nhưng ẩn danh), và xem 30 ngày usage/chi phí của từng tài khoản.
5. Là chủ hệ thống, tôi chạy `make up` trên máy GPU và có hệ thống một origin; `make bootstrap` chạy lại không phá dữ liệu.
6. Là chủ hệ thống, tôi biết hệ thống sống qua `GET /api/health` (kèm trạng thái corpus/Qdrant/PG/model).
7. Là chủ hệ thống, trace cũ hơn 90 ngày bị xoá bằng một script chạy được bằng cron.

**Người dùng cuối**

8. Là khách, tôi hỏi và thấy tiến trình SSE như hiện tại; stream không bị cắt khi generator chậm (nhờ heartbeat).
9. Là người dùng, tôi đăng ký/đăng nhập như hiện tại; đăng ký và đăng nhập sai bị giới hạn theo IP (429), không ảnh hưởng người khác.
10. Là người dùng, tôi đọc đúng sự thật về việc câu hỏi được lưu (không còn chữ "ẩn danh" khi tài khoản gắn email).

**Tác giả đồ án**

11. Là tác giả, `p5/01` có đủ 5/5 ô với số đo thật, model + hạn mức đã chốt, để cổng P5 không còn mở.
12. Là tác giả, B2 chứng minh fallback thật; B3 có số 150 lượt trên bản deploy; `p4/13` lớp 4 có tỷ lệ chặn.

## Implementation Decisions

### 1. Settings & secret (vé 03)

**Hợp đồng dữ liệu**

```sql
-- db/migrations/004_settings.sql
CREATE TABLE IF NOT EXISTS app_settings (
    key         TEXT PRIMARY KEY,
    value_enc   BYTEA NOT NULL,        -- Fernet(SETTINGS_KEY)
    version     BIGINT NOT NULL DEFAULT 1,
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_by  BIGINT REFERENCES accounts (id) ON DELETE SET NULL
);
CREATE TABLE IF NOT EXISTS settings_audit (
    id        BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    key       TEXT NOT NULL,
    actor_id  BIGINT REFERENCES accounts (id) ON DELETE SET NULL,
    action    TEXT NOT NULL CHECK (action IN ('set', 'clear')),
    version   BIGINT NOT NULL,
    at        TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

**Precedence và seam**

- `resolve_openrouter_key()` trong `api/settings.py`: **DB thắng env**; DB trống ⇒ `OPENROUTER_API_KEY`; cả hai trống ⇒ `None`.
- Bốn điểm đọc **buộc** đi qua resolver: `answer/llm.py` (header `Authorization`), `answer/jev.py::co_khoa`, `answer/jev.py::noul_config`, và chỗ dựng `JevGate` (`jev.from_env`/`api/app.py`). `rg OPENROUTER_API_KEY src/` phải chỉ còn trong `api/settings.py`.
- **Không mutate `os.environ`** (tránh lọt `/proc`, docker inspect, log). Key đi qua **tham số** vào `chat_completion`, `NoulConfig`, `JevGate`.
- `JevGate` dựng một lần (`api/app.py:143`) ⇒ thêm kiểm `version`: mỗi lượt so version đã dựng với version trong DB; khác ⇒ dựng lại gate (dùng lại `PrebuiltBank` nếu có thể) và ghi log. Không restart.
- **Không đổi hợp đồng boot**: `GUEST_IP_SECRET`, `LLM_MODEL` vẫn bắt buộc và hard-fail (`api/app.py:75-77`, `api/config.py`). `OPENROUTER_API_KEY` không bao giờ bắt buộc lúc boot.

**Hợp đồng API admin**

| Endpoint | Request | Response |
|---|---|---|
| `GET /api/admin/settings/openrouter-key` | — | `{configured: bool, masked: "sk-or-…abcd" \| null, version: int, updated_at: str \| null, updated_by: str \| null, jev: {enabled: bool, reason: str}, env_fallback: bool}` |
| `PUT /api/admin/settings/openrouter-key` | `{key: str}` + header `X-Requested-With: XMLHttpRequest` | `{configured: true, masked, version}` |

- Thiếu `SETTINGS_KEY` (env) ⇒ `PUT` **503**, `GET` trả `configured=false` + `reason="chưa cấu hình SETTINGS_KEY"`.
- Key < 20 ký tự hoặc chứa khoảng trắng ⇒ 422.
- Bản che = 6 ký tự đầu + `…` + 4 ký tự cuối; không log, không vào `traces.detail`, không vào response lỗi.
- Ở UI: tab **Cấu hình**, không bao giờ prefill khoá; nút Lưu có xác nhận; hiển thị `jev` state.

### 2. Quản lý người dùng (vé 04)

| Endpoint | Ghi chú |
|---|---|
| `POST /api/admin/accounts/{id}/admin` `{is_admin}` | Tự thu quyền mình ⇒ 400; thu admin cuối cùng ⇒ 400 |
| `DELETE /api/admin/accounts/{id}` | Transaction: `traces.account_id = NULL` (giữ câu hỏi, ẩn danh) → xoá `conversations` (messages CASCADE) → xoá account; audit. `?purge_questions=true` xoá cả `cau_hoi_tho` trong trace của account đó (chỉ dùng khi cần xoá thật) |
| `GET /api/admin/accounts/{id}/usage?days=30` | `{turns, cost_usd, last_active_at, status_breakdown}` |

- Mọi endpoint ghi của admin yêu cầu header CSRF `X-Requested-With: XMLHttpRequest` (thiếu ⇒ 403). Frontend `lib/admin.ts` gửi kèm.
- Không làm: hạn mức riêng từng user, tìm kiếm/phân trang (SQL thay thế), tạo tài khoản hộ.

### 3. Container + deploy (vé 05)

**Image**

- Base `python:3.11-slim` (hoặc `ghcr.io/astral-sh/uv:python3.11-trixie-slim`), **không** base CUDA.
- `uv sync --locked --extra embed` (torch 2.14.1 = CUDA 13.0 từ PyPI; host driver 615.78.08 đã kiểm).
- Bake weights (`HF_HOME`, `HF_HUB_OFFLINE=1`), tokenizer cache (`TRAFFIC_LAW_EMBED_TOKENIZER`); user non-root; `HEALTHCHECK` bằng `python -c urllib`.
- `.dockerignore` loại `reference/`, `.env*`, `.git/`, `data/`, `artifacts/`, `.worktrees/`, `slide*`, `docs/reports`.

**Compose (một origin)**

| Service | Vai trò | Ghi chú |
|---|---|---|
| `postgres` | giữ nguyên | volume `pgdata` |
| `qdrant` | giữ nguyên | volume `qdrant_storage` |
| `api` | uvicorn 1 worker, `gpus: all` | `env_file: .env`, depends_on healthy, healthcheck `/api/health` |
| `web` | nginx: serve `frontend/dist` + proxy `/api` | SSE: `proxy_buffering off`, `proxy_http_version 1.1`, `Connection ""`, `proxy_read_timeout 300s`, `gzip off` |
| `bootstrap` | job một lần | `migrate` → `scripts/load_pg_corpus.py` → `embed_index` **chỉ khi** thiếu collection → `seed_admin`; idempotent |

- `make up` = build + up -d + chờ health; `make bootstrap`; `make smoke` (health + 1 lượt SSE ngắn); `make down`; `make logs`.
- `GET /api/health` (router mới `api/health.py`): `{status, corpus, qdrant, pg, model, version}`; 503 nếu Qdrant/PG chết; `app.py` chỉ thêm 1 dòng include.
- Tunnel (stretch, cổng 17/11): `deploy/cloudflared` + profile `tunnel` trong compose, đọc `TUNNEL_TOKEN` từ env; smoke qua `https://vntrafficlawbot.app/api/health`. **Access cho `api/admin*` làm sau khi local xong** — trước khi mở cho người ngoài phải có Access *hoặc* (vé 06 xong) rate limit đăng nhập + mật khẩu admin mạnh.

### 4. ADR-0008 compliance (vé 06)

- `scripts/purge_traces.py --days 90 [--dry-run]`: `DELETE FROM traces WHERE created_at < now() - interval` + log số dòng; ví dụ systemd timer.
- `GuestRateLimiter` bucket riêng: đăng ký **20/giờ/IP** (vé 06b nâng từ 5 vì phòng demo đi chung một IP NAT), override
  `REGISTER_HOURLY_LIMIT` (int > 0, hỏng/<= 0 ⇒ 20); đăng nhập 10/phút/IP (429). Không khoá vĩnh viễn.
- Cookie: giữ `SameSite=Lax` + **addendum ADR-0008** (một origin, điều hướng top-level); **không CORS** vì một origin.
- Sửa copy `frontend/src/App.tsx:154`: bỏ "ẩn danh"; nêu rõ lưu để cải thiện chất lượng, tài khoản gắn email, xoá sau bảo vệ.
- Addendum ADR-0008 ghi: container hoá + một origin + Lax/no-CORS + Access/tunnel hoãn + retention job đã có + PII chưa kiểm.
- Sửa `p6/09` cho khớp code (Q1 tắt/Q2 0,9/Q4 0,7) và ghi rõ lớp 4 chờ `p4/13`.

### 5. Heartbeat SSE (vé 09)

- Comment `: ping\n\n` mỗi `SSE_HEARTBEAT_SECONDS` (mặc định 15) khi queue im; áp cho cả 3 nhánh stream (thường, blocked, budget).
- Không phải event; không vào `saved_events`; client đã bỏ qua dòng `:` (`frontend/src/lib/sse.ts:19`).

### 6. Cấu hình chốt cho bản demo

`LLM_MODEL=deepseek/deepseek-v4.1-flash-1017` · `LLM_FALLBACK_MODELS=z-ai/glm-5.3-flash` (đúng 1) · `GUEST_HOURLY_LIMIT=200` · `DAILY_BUDGET_USD=1.0` · `ACCOUNT_DAILY_LIMIT=100` · `MAX_CONCURRENT_REQUESTS=6` · `APP_PROFILE=demo` · `LLM_ANALYZER_EFFORT=low` · `LLM_GENERATOR_EFFORT=low` · `JEV_ENABLED=1` · `JEV_MODEL` ghim (không dùng alias) · `SETTINGS_KEY=<Fernet key>`.

## Test plan

| Hợp đồng | Test ở biên mạnh nhất |
|---|---|
| Resolver DB > env, phủ 4 điểm | `tests/test_settings.py` với fake transport, assert header + `default_config()` ra `jev` |
| Key không rò | quét `traces.detail`, log capture, response admin |
| Gate rebuild theo version | đếm lần dựng gate |
| CSRF admin | 403 khi thiếu header trên mọi route ghi |
| Cấp/thu admin, admin cuối, tự thu | `tests/test_admin.py` |
| Xoá account ẩn danh trace | test PG thật |
| Retention job | seed trace cũ/mới, dry-run + thật |
| Rate limit đăng ký/đăng nhập | 429 đúng ngưỡng, IP khác 201 |
| Heartbeat | fake turn chậm, ≥ 3 `: ping` trước `answer`, không lọt `saved_events` |
| Health | 200 bình thường, 503 khi Qdrant chết (fake) |
| Deploy | `make up` volume sạch + `make bootstrap` ×2 + 1 lượt SSE qua nginx |

Nguyên tắc: mỗi hợp đồng **một** test; test đỏ trước khi sửa; mutation một chỗ để thấy đỏ (bài học MEMORY.md).

## Cut order (nếu trượt)

1. `p4/13` và phần `p6/09` → chạy sau freeze, ghi nhãn.
2. Usage/cost 30 ngày + xoá tài khoản trong UI → SQL thay thế.
3. Cấu hình tunnel/Access trong `deploy/` → bỏ hẳn, demo local.
4. Container hoá `web` (gộp static vào API) — **không** cắt container `api` (đã chốt 14/11).

## Out of scope

- **Named tunnel + Cloudflare Access**: domain đã có (`vntrafficlawbot.app`), nhưng chỉ là **stretch** sau khi `make up` local xanh; trượt cổng 17/11 thì demo local + LAN.
- Domain riêng, HTTPS cam kết uptime, backup, monitoring, đa worker.
- Xác minh email, quên mật khẩu SMTP, RBAC nhiều admin, role `lawyer`, thanh toán.
- Hạn mức riêng từng user, tìm kiếm/phân trang tài khoản.
- CI build image (chỉ thêm nếu image xanh trước 16/11).
- Profile `local-llm`, cloud GPU.

## Open decisions

1. Zone Cloudflare cho `vntrafficlawbot.app` đã Active chưa? Nếu chưa thì tunnel chưa làm được; demo local không phụ thuộc mục này.
2. Ngưỡng heartbeat 15 s có đủ khi có tunnel thật không? Cần đo nếu mở lại tunnel.
3. `cryptography` pin phiên bản nào — chốt lúc implement bằng ctx7, không đoán.

## Phase 2 — worktree/PR plan (chưa thực thi)

| PR | Branch | Worktree | Chặn bởi | Vùng file sở hữu |
|---|---|---|---|---|
| 03 | `p8/03-settings-key` | `.worktrees/p8-03` | — | `api/settings.py`, `db/migrations/004_settings.sql`, `answer/{llm,jev}.py`, `api/admin.py` (settings), `api/app.py` (wiring), `AdminView.tsx`/`lib/admin.ts` (Cấu hình), `tests/test_settings.py` |
| 05 | `p8/05-container-deploy` | `.worktrees/p8-05` | 01 | `Dockerfile`, `.dockerignore`, `docker-compose.yml`, `deploy/`, `Makefile`, `api/health.py`, `api/app.py` (1 dòng), `.env.example` |
| 04 | `p8/04-admin-users` | `.worktrees/p8-04` | 03 | `api/admin.py` (accounts), `db/app.py`, `AdminView.tsx`/`lib/admin.ts` (Tài khoản), `tests/test_admin.py` |
| 06 | `p8/06-adr0008-compliance` | `.worktrees/p8-06` | — | `scripts/purge_traces.py`, `api/auth.py`, `api/rate_limit.py`, `frontend/src/App.tsx`, `docs/adr/0008-*`, `.scratch/p6-measurement/issues/09-*` |
| 09 | `p8/09-sse-heartbeat` | `.worktrees/p8-09` | — | `api/app.py` (streaming), `api/config.py`, `tests/test_api_sse.py` |
| 07 | `p8/07-measure` | main tree | 03, 05 | `.scratch/p5-deploy/issues/01-*`, `.scratch/p4-answer-product/issues/13-*`, `PLAN.md` |
| 08 | `p8/08-integration` | main tree | 03–06, 09 | merge + `PLAN.md`/`HANDOFF.md`/`TODO.md`/map |

**Quy tắc vận hành**

- Mỗi worktree một Herdr tab, một agent, một branch; agent **được commit** trên branch mình, **không** push `main`, **không** merge; xong thì mở PR (gh đã đăng nhập) hoặc đưa branch cho integrator.
- PG riêng mỗi worktree: `POSTGRES_DB=traffic_law_wt<NN>`; Qdrant collection riêng nếu đụng index; GPU dùng tuần tự.
- Worktree **không** có `.env` thật; test dùng fake/`SETTINGS_KEY` sinh tại chỗ. Key thật chỉ ở main tree cho vé 07.
- Merge order `03 → 05 → 04 → 06 → 09 → 07 → 08`; conflict dự kiến ở `api/app.py`, `lib/admin.ts`, `.env.example`.
- **Review**: PR core **03** và **05** có **2 agent review độc lập** trước khi merge; PR còn lại merge khi verify của chính nó xanh. **Không** chạy full-site test giữa các PR — chạy một lần ở vé 08; bug phát hiện muộn ghi lại, chỉ fix P0 trước freeze.
- Cổng cứng: image xanh **16/11 18:00**; `make up` + smoke local xanh **17/11 18:00**; freeze **20/11**.
