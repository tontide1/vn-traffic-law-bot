# 05: Container hoá API + deploy một origin (worktree 3)

**Type:** task · **Status:** resolved (14/11/2026, merge `4ec1383`, PR #4) · **Blocked by:** 01 · **Chạy trên:** Arch · **PR:** `p8/05-container-deploy`

## What to build

`make up` trên máy GPU dựng đủ hệ thống **một origin**, chạy được lượt chat thật:

- **Dockerfile** API: base `python:3.11-slim` (hoặc image uv cùng tag), **không** base CUDA (vé 01); `uv sync --locked --extra embed` (torch 2.14.1 = CUDA 13.0 từ PyPI); user không phải root; bake weights (`HF_HOME`, `HF_HUB_OFFLINE=1`, tokenizer cache); `HEALTHCHECK` gọi `/api/health` bằng `python -c urllib`; **`.dockerignore` mới** loại `reference/`, `.env*`, `.git`, `data/`, `artifacts/`, `.worktrees/`; không nhúng secret vào image.
- **`/api/health`** (router mới `api/health.py`): trả `{status, corpus, qdrant, pg, model}`; 503 nếu Qdrant/PG chết. `app.py` chỉ thêm 1 dòng `include_router`.
- **`docker-compose.yml`**: giữ `postgres` + `qdrant`; thêm `api` (GPU, env_file, depends_on healthy, healthcheck), `web` (nginx serve `frontend/dist` + proxy `/api`), `bootstrap` (job một lần: migrate → `scripts/load_pg_corpus.py` → `embed_index` nếu thiếu collection → `seed_admin`).
- **nginx**: một origin; SSE `proxy_buffering off`, `proxy_read_timeout ≥ 300s`, HTTP/1.1, `gzip off` (theo vé 02); smoke phải chờ được lượt > 120 s (cần vé 09 merge trước bước smoke).
- **Makefile**: `make up`, `make bootstrap`, `make smoke`, `make down`, `make logs`; `.env.example` cập nhật biến mới (`SETTINGS_KEY`… bàn giao với vé 03).
- **Bootstrap idempotent**: chạy 2 lần không lỗi, không embed lại nếu collection đã đủ.

## Vùng file sở hữu

`Dockerfile` (mới), `.dockerignore` (mới), `docker-compose.yml`, `deploy/` (mới: nginx conf, entrypoint), `Makefile` (mới), `api/health.py` (mới), `api/app.py` (**chỉ** 1 dòng include), `.env.example`, `.github/workflows/ci.yml` (tuỳ chọn, chỉ thêm job build nếu kịp).

## Tiêu chí

- [ ] `docker build` xanh; ghi **thời gian build** và dung lượng image thật; build context **không** chứa `.env`/`reference/` (kiểm bằng log build hoặc `du -sh`).
- [ ] `docker run --gpus all <image> python -c "import torch; print(torch.__version__, torch.cuda.is_available())"` ⇒ `2.14.1+cu130 True`. **Đo sau khi chủ dự án cài `nvidia-container-toolkit`**; trước đó ghi "chưa đo" kèm bằng chứng (`docker info` không có runtime nvidia).
- [ ] `make up` từ volume sạch ⇒ `/api/health` 200; `make bootstrap` chạy 2 lần liên tiếp đều exit 0.
- [ ] Một lượt chat thật qua nginx (`http://127.0.0.1:8080/api/chat`) nhận đủ chuỗi SSE `analyzing → … → done`, không bị buffer, và thấy ít nhất một dòng `: ping` khi generator chậm (vé 09). **Trong worktree**: chỉ cần SSE passthrough qua nginx (kể cả luồng lỗi thiếu key) — không dùng key thật. Lượt chat thật + `: ping` do integrator đo sau merge (vé 07/08).
- [ ] `docker compose config` không lộ secret; image không chứa `.env`/key (kiểm `docker history` + grep).
- [ ] `make down && make up` không mất dữ liệu (volume giữ).
- [ ] README/deploy ghi 5 lệnh chạy tay + 3 bẫy.

## Không làm

Không sửa `api/settings.py`, `api/admin.py`, `api/auth.py`, `frontend/src/components/AdminView.tsx` (thuộc vé 03/04). Nếu cần biến env mới, ghi vào ticket này + báo integrator vá `.env.example` sau merge.

## Answer

Đã merge `4ec1383` (PR #4, rebase, 14/11/2026). Nội dung: `Dockerfile` + `.dockerignore` + `docker-compose.yml` (api/bootstrap/web/tunnel), `deploy/{nginx.conf,bootstrap.sh,smoke.sh,README.md}`, `Makefile`, `/api/health`, `WEB_BIND`/`BEHIND_PROXY`/`BEHIND_CLOUDFLARE` seam, `.env.tunnel` tách secret khỏi container third-party, `seed_admin --create-only`.

Bằng chứng (đo trên Arch, GTX 1660S, driver 615.78.08):

- `docker build` cold **231 s**; context **33,9 MB** (`.env*`/`reference/` bị loại); image `traffic-law-api` **14,1 GB** (`docker image ls`; `du` nội dung ~8,3 GB — chênh do cộng tầng, ghi nợ tối ưu image).
- GPU trong image: `2.14.1+cu130 True` (sau khi cài `nvidia-container-toolkit` 1.20.1).
- `make up` volume sạch **841 s** → health 200; bootstrap lần 2 **4 s** exit 0; `down` + `up` giữ volume **111 s**.
- SSE qua nginx (stack local, stub upstream chậm 6 s): `analyzing` +15 ms, `error` +12,4 s, `done` — không bị gom; smoke mutation làm origin buffer ⇒ exit 1; thêm `SMOKE_REQUIRE_PING` cho vé 09.
- `/api/health` trả 200/503 đúng khi PG/Qdrant chết; PG restart được `_check_pg` gán lại `state.db_conn` (test mới), không còn 500 ngầm.
- 2 reviewer độc lập `pass-with-findings`; vòng 2 sửa smoke xanh giả, tunnel secret/`latest`, `WEB_BIND`, bootstrap kiểm **mã** Bản corpus, seed admin không reset, health rebind, test `/api/chat` + `X-Real-IP`; `pytest` 5 tệp **48 passed**, ruff sạch.

Ngoài vùng file gốc (đã được integrator cho phép): `api/auth.py`, `api/config.py`, `api/rate_limit.py` (IP thật sau nginx — finding review vòng 1), `scripts/seed_admin.py`, `frontend/Dockerfile`, `frontend/.dockerignore`.

Chưa đo/ghi nợ: một lượt chat thật + `: ping` qua tunnel (sau vé 09/07), tối ưu image 14,1 GB, security header nginx/root README (vé 08).
