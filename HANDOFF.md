# HANDOFF — 14/11/2026 — P8 MVP đã ghép; phiên mới bắt đầu từ đây

Phiên trước: `git show 00b8fb6:HANDOFF.md` (13/11). Đọc `AGENTS.md` trước, rồi `deploy/README.md` nếu đụng
hạ tầng. Máy hiện tại: **Arch (Omarchy), GTX 1660S** ⇒ chạy được workload nặng.

## 0. Trạng thái git + máy

- `main` = `origin/main` = **`8408fb0`** (sau `e6789d9`, PR #7). Không còn PR mở, không còn remote branch `p8/*`.
- P8 đã merge đủ: 06 `81dc530` · 06b `1d33ebc` · 03 `01c2acf` · 05 `4ec1383` · 04 `08dc031` · 09 `06f25c8` ·
  07+08 `e6789d9` → `8408fb0`. Ticket 03/04/05/06/06b/07/08/09 `resolved`; `map.md` có **10 dòng Decisions**.
- **Uncommitted của chủ dự án — không tự xoá/sửa:** `.scratch/p4-answer-product/issues/17-…md`,
  `docs/adr/0020-…md` (đã có addendum 13/11), `.scratch/p3-retrieval-seam/issues/19-…md`,
  `docs/note/step-by-step-cf-domain.md`.
- **Đang chạy (14/11):**
  - Stack **main thật**: `http://127.0.0.1:8080`, health 200, key OpenRouter thật, Jev bật; `postgres`/`qdrant` của
    project `vn-traffic-law-bot` đang healthy.
  - Stack worktree `p8wt05`: `http://127.0.0.1:58080` (api `58000`, PG `55432`, Qdrant `56333`) dùng **key giả + stub**
    để test SSE; tắt bằng `docker compose -p p8wt05 down` (giữ volume) khi không cần.
- **Admin hiện chưa có**: DB main `accounts = 0`; bootstrap bỏ qua seed vì `.env` thiếu `ADMIN_EMAIL`/`ADMIN_PASSWORD`.
  Muốn vào webadmin: đặt 2 biến đó trong `.env` rồi `make seed-admin` (hoặc `make up`).

## 1. Đã xong phiên 14/11 (P8)

| việc | kết quả | bằng chứng |
|---|---|---|
| Container hoá API + deploy một origin | Dockerfile Python 3.11 + torch CUDA PyPI, `gpus: all`, bootstrap idempotent, nginx SPA + `/api` SSE, `make up/bootstrap/smoke/down/logs/tunnel/seed-admin` | `deploy/README.md`; PR #4 |
| Settings seam + khoá OpenRouter trong PG | `app_settings` + `settings_audit`, Fernet `SETTINGS_KEY`, resolver DB-thắng-env, admin GET/PUT có CSRF + audit, JevGate rebuild theo version | PR #3; 2 reviewer độc lập |
| Webadmin quản lý người dùng | cấp/thu admin (chặn tự thu + admin cuối, `FOR UPDATE`), xoá account một transaction (trace giữ + `account_id=NULL`, audit, purge câu hỏi), usage 30 ngày, CSRF router, UI tab Tài khoản | PR #6 |
| SSE heartbeat | `_sse_response` dùng chung cả 4 nhánh stream, `: ping` 15 s (`SSE_HEARTBEAT_SECONDS`), không đổi event contract | PR #2 |
| Đo + diễn tập demo (`p5/01`) | B1 chốt model; B2 fallback GLM thật; B3 150 lượt; B4 Jev 24/40 | `.scratch/p5-deploy/issues/01-…md` |
| Lớp 4 Jev (`p4/13`) | 24/40 chặn (60%), 3 lớp 1, 13 qua, nhóm (g) 0/6; $0,013807 | `.scratch/p4-answer-product/issues/13-…md` |
| Verify toàn bộ (`p8/08`) | **1112 passed**, ruff sạch, frontend build + 14 test, `make up` + bootstrap lần 2 + smoke thật 17,2 s | PR #7; `.scratch/p8-mvp-ship/issues/08-…md` |

**Số P8 chốt:**

- Model: `LLM_MODEL=deepseek/deepseek-v4.1-flash-1017`, `LLM_FALLBACK_MODELS=z-ai/glm-5.3-flash` (một model).
  Loại MiMo (p95 188,5 s > 180) và qwen (429 upstream).
- Demo: `GUEST_HOURLY_LIMIT=200`, `DAILY_BUDGET_USD=1.0`, `ACCOUNT_DAILY_LIMIT=100`,
  `MAX_CONCURRENT_REQUESTS=6`, `APP_PROFILE=demo`, effort analyzer/generator `low`.
- B2: `status=answer`, `detail.model.generator=z-ai/glm-5.3-flash`, $0,000258.
- B3: 150/150 HTTP 200, 145 answer + 5 refusal lớp 1, không 429/budget; **$0,098988**; p50 **7.505 ms**, p95
  **17.754 ms**, max 28.335 ms.
- Lớp 4: **24/40 (60%)** `chan_boi=4`, $0,013807. Tổng chi phí đo P8 ≈ **$0,113** (< $0,3).
- Full suite/tài liệu: `pytest -m "not integration"` **1112 passed, 5 deselected** (17:06, env sạch); ruff sạch;
  frontend 14 test.

## 2. Việc tiếp theo (ưu tiên phiên mới)

1. **Admin cho demo**: đặt `ADMIN_EMAIL` + `ADMIN_PASSWORD` trong `.env` → `make seed-admin`; kiểm login `/admin`,
   tab Tài khoản/Cấu hình. DB hiện 0 account.
2. **Tunnel + edge**: `cp .env.tunnel.example .env.tunnel`, điền `TUNNEL_TOKEN`; `make up` xong mới `make tunnel`.
   Đo một lượt **>120 s** qua `vntrafficlawbot.app` (Cloudflare edge cắt ~125 s) và xác nhận `: ping` giữ stream;
   hiện mới đo local 17,2 s (khoảng lặng <15 s nên chưa thấy ping). Access `/api/admin*` vẫn defer.
3. **`make up` từ volume sạch** trên project phụ (đừng `down -v` project chính): 05 đã đo 841 s; cần xác nhận sau
   khi merge đủ 03/04/09. Ghi thời gian + health.
4. **UI browser smoke**: chat SSE + admin tab Tài khoản/Cấu hình; UI mới kiểm `tsc`/build, chưa bấm thật.
5. **Nợ nhỏ**: `scripts/redteam_real.py` vẫn tự từ chối khi `JEV_ENABLED=1` (lớp 4 đã đo bằng client tạm) — sửa
   script hoặc ghi rõ; `docs/note/step-by-step-cf-domain.md` còn untracked.
6. **Nợ tài liệu cũ** (HANDOFF 13/11 §4.2): ADR-0020/0026, PLAN `:10,19,38,54`, ticket 15 — sửa sau khi chủ dự án
   duyệt vì đụng ADR/PLAN đã đăng ký.
7. **Sau MVP**: video K0-5 + 3 chương RQ1/RQ2/RQ4 (đã hoãn 13/11); xoá `reference/` (257 MB, tracked) trước khi
   public repo — chủ dự án.
8. **Chờ chủ dự án**: câu 21–22 `devset-v1-colloquial`; "nón bảo hiểm" vào dev set; prebuilt vs dev set câu "xe máy
   vượt đèn đỏ"; hạn nộp cuối.

## 3. Số cũ cần nhớ (đừng đo lại)

| số | giá trị | nguồn |
|---|---|---|
| RQ1 gold 95 | `b2` .7000/.5362 · `b2s1` .8053/.6587 · `b2s1s3a` .8000/.3797 (R@10/MRR) | `p3-retrieval-seam/issues/18-…md` |
| RQ2 mặc định `rjs3a` | gold R@10 **.8825**, MRR **.4630**; dev .7314; 759 ms, $0,337/1.000 câu | ADR-0030 |
| RQ3 macro | 28 câu có số: .637 → .663 (+2,6 điểm, p=0,169) | `gold-100/RESULTS.md` |
| RQ4 dev 255 | A0 .4667 · A1 .5216 · A2 .4608 · A3 **.6216 (+.1549)** | `p6-measurement/issues/04-…md` |
| ngưỡng cổng | Q1 **1,01** (tắt) · Q2 **0,90** · Q4 **0,7** · sàn khớp **0,6** | `answer/jev.py` |
| corpus | 50 văn bản · 32.040 provision · 4.947 quan hệ · 3.190 chunk · mã `2026-10-08@bfc575b04422` | `docs/corpus/artifacts/` |
| test | **1112** `not integration` (+5 deselected), frontend 14 | lần chạy 14/11 |

## 4. Bẫy phiên mới

- **Full suite phải chạy env sạch**: `env -u OPENROUTER_API_KEY -u JEV_ENABLED -u RETRIEVAL_PROFILE uv run pytest -m "not integration" -q`.
  Nếu shell đang source `.env` thật, `test_rj_ghi_…` gọi OpenRouter thật và fail — không phải lỗi code.
- `uv run pytest` không chạy (pytest ở extra `dev`): dùng `uv run --extra dev --extra embed …` khi cần dense.
- `ruff check .` hiện **sạch**; đừng để tái phát E501 ở `scripts/seed_admin.py`/`slide-video/scripts/tts.py`.
- `.env` **không đọc**: chỉ `set -a; . ./.env; set +a` khi chạy app/script; không `cat`/in key.
- Không `docker compose down -v`; stack chính đang giữ dữ liệu demo.
- `GUEST_HOURLY_LIMIT` trong `.env` demo là 200; mặc định code 20 ⇒ nếu quên, phòng demo 429 từ lượt 21.
- `make up` main dùng `env_file` + override `POSTGRES_HOST=postgres`, `QDRANT_URL=http://qdrant:6333`; `web` bind
  loopback (`WEB_BIND`); tunnel dùng `.env.tunnel` riêng.
- Nếu PG restart: `/api/health` tự gán lại `state.db_conn`; nếu Qdrant lệch mã Bản corpus, `api` crash-loop
  `CorpusMismatchError` ⇒ chạy `make bootstrap` (so **mã** + số điểm).
- Đừng dùng `scripts/redteam_real.py` cho lớp 4: nó từ chối khi `JEV_ENABLED=1`; hiện đã có số ở `p4/13`.

## 5. Tệp quan trọng

- `deploy/README.md` — 5 lệnh chạy, 9 bẫy, tunnel/LAN, GPU/CPU.
- `.scratch/p8-mvp-ship/{map.md,spec.md,issues/}` — quyết định + bằng chứng P8.
- `.scratch/p5-deploy/issues/01-…md` — B1/B2/B3 + hạn mức demo.
- `.scratch/p4-answer-product/issues/13-…md` — lớp 4 Jev.
- `.scratch/p6-measurement/issues/09-…md` — bảng 8 nhóm (security đã có lớp 4).
- `docs/adr/0008-…md` — addendum 14/11 (container, limits, model).
- `docs/reports/tien-do-10-11/` + `slide/` — báo cáo/deck (không phải MVP).

## 6. Lệnh vận hành

```bash
# Stack một origin (main)
make up            # build + postgres/qdrant + bootstrap + api/web; dùng .env thật
make bootstrap     # idempotent: PG corpus → Qdrant nếu lệch mã/điểm → seed admin nếu có biến
make smoke         # health + SSE thật qua nginx (SMOKE_REQUIRE_ANALYZING=1 để đòi analyzing)
make seed-admin    # reset mật khẩu admin có chủ đích (cần ADMIN_EMAIL trong .env)
make tunnel        # named tunnel; cần .env.tunnel + make up xong trước
make down          # giữ volume; KHÔNG dùng -v
make logs
```

- Test: `env -u OPENROUTER_API_KEY -u JEV_ENABLED -u RETRIEVAL_PROFILE uv run pytest -m "not integration" -q`
  (+ `--extra embed` nếu cần dense); lint `uv run ruff check .`; frontend `cd frontend && npm run build && npm test`.
- API thủ công: `set -a; . ./.env; set +a; uv run uvicorn --factory traffic_law_chatbot.api:create_app --host 127.0.0.1 --port 8765`.
- Trace: `docker exec vn-traffic-law-bot-postgres-1 sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Atc "…"'`.
- TTS/deck: `slide-video/scripts/tts.py` (đọc, không sửa) · `slide/tien-do-14-11/` build bằng `node build.js`.

## 7. Chi phí tích luỹ

P6-07 hàng RJ **$0,7012** · analyzer scope **$0,1498** · gold RQ3 **≈$0,1336** · red-team **$0,029** · Jev thử 16 lượt
**$0,0084** ⇒ **≈$1,02**. P8: B2 $0,000258 + B3 $0,098988 + lớp 4 $0,013807 ⇒ **≈$0,113**.
Tổng ước **≈$1,13**.

## 8. Skill nên gọi

`herdr-orch` (giao việc pane) · `grilling`/`domain-modeling` (chốt câu chữ, ADR) · `test-audit` (viết test) ·
`code-review` (trước merge) · `slide-deck`/`pptx` (deck) · `remotion-best-practices` (video) · `handoff` (chuyển phiên).

## 9. Quyết định đã chốt

| # | ngày | Quyết định |
|---|---|---|
| 1 | 08/11 | Jev bật **mặc định** (`rjs3a` + cổng), ADR-0030 |
| 2 | 09/11 | **Q1 tắt (1,01) / Q2 bật (0,90) / Q4 = 0,7** |
| 3 | 13/11 | MVP trước; video + 3 chương RQ sau MVP |
| 4 | 13/11 | Deck 32/18–20/13 pt, ≤ 4 bullet, mốc 14/11 |
| 5 | 14/11 | Container hoá API + một origin; `WEB_BIND` mặc định loopback; tunnel `.env.tunnel` riêng |
| 6 | 14/11 | Model deepseek + **một** fallback GLM; demo 200/giờ, $1,0/ngày, 6 concurrent, effort low |
| 7 | 14/11 | Admin: chặn tự thu quyền/tự xoá; audit grant/revoke/xoá, **không lưu email** trong audit |
| 8 | 14/11 | P8 xong khi 1112 test + ruff + frontend + `make up`/`smoke` xanh; tunnel >120 s còn nợ |

## 10. Còn chờ chủ dự án

- **Admin credentials**: đặt `ADMIN_EMAIL`/`ADMIN_PASSWORD` trong `.env` (DB đang 0 account).
- **Tunnel**: `.env.tunnel` + `make tunnel`, đo >120 s; Access `/api/admin*` có bật trước public không.
- **`make up` volume sạch** trên project phụ (không xoá volume chính).
- Câu 21–22 `devset-v1-colloquial`; "nón bảo hiểm" vào dev set; prebuilt vs dev set câu "xe máy vượt đèn đỏ".
- Xoá `reference/` (257 MB, tracked) trước khi public repo.
- Video K0-5 + 3 chương RQ1/RQ2/RQ4 và hạn nộp cuối.
- Tắt stack `p8wt05` (key giả) khi không cần; stack main đang ở `8080`.
