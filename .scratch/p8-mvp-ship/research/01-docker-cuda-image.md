# Research: Image cho API — Python 3.11 + uv + torch (vé p8/01)

Ngày: 15/11/2026 · Người làm: researcher (context mới) · Máy đích: Arch (Omarchy)
Phạm vi: **chỉ đọc repo + docs sống**. Không sửa code sản phẩm, không đọc `.env`, không chạy `docker build`
(phiên này không có tool `bash`) ⇒ mọi số thật nằm ở mục **Cần đo** để vé 05 đo ngay ở bước đầu.

Câu hỏi của vé: base image nào, cài `uv` ra sao, weights tải lúc nào, GPU passthrough thế nào, healthcheck
không cần `curl`, giữ image < ~8 GB.

## Summary

Đóng API vào `python:3.11-slim` (Debian trixie/bookworm) hoặc image uv dựng sẵn cùng tag, **không** dùng
`nvidia/cuda:12.6.*-runtime-ubuntu24.04`: torch wheel trên PyPI đã **bundle sẵn CUDA runtime**, nên base image CUDA chỉ
tăng ~1,4 GB và có nguy cơ nạp nhầm thư viện CUDA cũ. Điểm quyết định: `uv.lock` của repo **không** pin torch `+cu126`
như comment trong `pyproject.toml`, mà resolve `torch==2.14.1` từ **PyPI** kèm `nvidia-*-cu13` (tức bản CUDA **13.0**) —
nên `uv sync --locked --extra embed` trong image sẽ cho wheel cu13 và máy phải có driver NVIDIA **≥ 580.65.06**.
Muốn đúng `cu126` (driver ≥ 560.35.05) thì phải khai `[[tool.uv.index]] cu126 explicit` + `[tool.uv.sources] torch` rồi
**relock** — tức sửa `pyproject.toml` + `uv.lock`, phải là vé riêng, không làm lẫn trong vé 01.

## Findings

1. **Base image: `python:3.11-slim` (hoặc `ghcr.io/astral-sh/uv:python3.11-trixie-slim`), không phải `nvidia/cuda`.**
   **Nguồn:** uv docker guide (https://docs.astral.sh/uv/guides/integration/docker/) — danh sách tag
   `ghcr.io/astral-sh/uv:python3.11-trixie-slim`; kích thước `nvidia/cuda:12.6.3-runtime-ubuntu24.04` = 1,42 GB nén
   (https://hub.docker.com/layers/nvidia/cuda/12.6.3-runtime-ubuntu24.04/), `-cudnn-runtime` = 1,96 GB.
   **Support:** direct evidence (tag + số kích thước) + **researcher inference** (torch wheel tự mang CUDA libs nên base
   CUDA là thừa; và `LD_LIBRARY_PATH=/usr/local/cuda/lib64` của image đó có thể nạp chồng lib cũ). **Confidence:** high
   cho kích thước/tag, medium cho "không cần base CUDA" — Cần đo #3 sẽ chốt.
   *Lưu ý riêng của `nvidia/cuda:*-ubuntu24.04`: Ubuntu 24.04 không có Python 3.11 trong repo mặc định, mà
   `pyproject.toml` yêu cầu `requires-python = "==3.11.*"` ⇒ chọn nhánh này phải thêm `uv python install 3.11` +
   `UV_PYTHON_PREFERENCE=only-managed`, tức thêm một lớp cài đặt nữa. Đây là lý do phụ để loại.*

2. **`uv.lock` resolve torch từ PyPI = wheel CUDA 13.0, không phải cu126.** **Nguồn:** `uv.lock:1206-1218`
   (`name = "torch"`, `version = "2.14.1"`, `source = { registry = "https://pypi.org/simple" }`) với deps
   `cuda-bindings`, `cuda-toolkit[…cublas, cudart, cudnn…]`, `nvidia-cudnn-cu13`, `nvidia-cusparselt-cu13`,
   `nvidia-nccl-cu13`, `nvidia-nvshmem-cu13` + `triton` (mọi thứ `marker = "sys_platform == 'linux'"`).
   **Nguồn phụ:** PyTorch 2.11 release notes — "Starting with PyTorch 2.11, `pip install torch` on PyPI installs CUDA 13.0
   wheels by default for both Linux x86_64 and Linux aarch64"
   (https://github.com/pytorch/pytorch/releases/tag/v2.11.0). **Support:** direct evidence. **Confidence:** high.
   **Researcher inference:** nếu P0-08 và các lượt đo dense trên Arch chạy được bằng chính `uv sync` này thì host **đã**
   có driver ≥ 580 — xác nhận bằng một lệnh `nvidia-smi` ở Cần đo #0.

3. **`cu126` chỉ còn tới torch 2.14 — vừa khớp pin của repo, nhưng phải relock mới dùng.** **Nguồn:**
   https://dev-discuss.pytorch.org/t/notice-cuda-12-6-wheels-will-no-longer-be-published-from-pytorch-2-15-drops-maxwell-pascal-volta/3432 —
   "PyTorch 2.14 is the last release to ship any CUDA 12.x wheels", "From 2.15, CUDA 12.6 is a build-from-source-only
   configuration". Hệ quả: `2.14.1` là bản **cuối** còn wheel cu126 ⇒ nếu driver host < 580 thì đây là đường duy nhất, và
   nó chỉ dùng được đúng ở phiên bản đang pin. **Support:** direct evidence (chính sách phát hành) + interpretation
   (áp vào pin của repo). **Confidence:** high cho chính sách, medium cho việc index cu126 thật sự còn file `cp311` của
   2.14.1 (đo bằng `curl` ở Cần đo #4).

4. **Cách khai index cu126 đúng, và ai phải sửa gì.** `UV_INDEX`/`--index` chỉ tác động lúc **resolve**, và
   `[tool.uv.sources]` chỉ nhận index **có tên khai trong `pyproject.toml`** ("Named indexes referenced via
   `tool.uv.sources` must be defined within the project's pyproject.toml file; indexes provided via the command-line,
   environment variables, or user-level configuration will not be recognized" —
   https://docs.astral.sh/uv/concepts/indexes/). Thêm nữa `--locked` **fail** khi lock không khớp resolve mới.
   ⇒ Đường chuẩn (dán được vào repo, không dùng env):

   ```toml
   [[tool.uv.index]]
   name = "pytorch-cu126"
   url = "https://download.pytorch.org/whl/cu126"
   explicit = true

   [tool.uv.sources]
   torch = [{ index = "pytorch-cu126", marker = "sys_platform == 'linux'" }]
   ```

   rồi `uv lock` (đổi `uv.lock`) → build lại bằng `uv sync --locked --extra embed`.
   **Ai sửa:** chủ dự án/agent ở **vé riêng** (đụng `pyproject.toml` + `uv.lock` = thay đổi sản phẩm, đổi wheel set sang
   `nvidia-*-cu12` và đổi toàn bộ sha256 trong lock). Vé 01 **không** làm; vé 01 chỉ chốt: *giữ PyPI/cu13 nếu driver host
   ≥ 580*. **Support:** direct evidence (uv docs) + **inference** (hệ quả `--locked`). **Confidence:** high.

5. **Lệnh uv dùng trong image (2 lớp, đúng thứ tự cache).** Dán được vào Dockerfile:

   ```dockerfile
   FROM ghcr.io/astral-sh/uv:python3.11-trixie-slim AS builder
   ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_NO_DEV=1 UV_PYTHON_DOWNLOADS=0
   WORKDIR /app
   RUN --mount=type=cache,target=/root/.cache/uv \
       --mount=type=bind,source=uv.lock,target=uv.lock \
       --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
       uv sync --frozen --no-install-project --extra embed
   COPY . /app
   RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked --no-editable --extra embed
   ```

   `--frozen` ở lớp 1 (chưa copy source/pyproject nên `--locked` không kiểm được), `--locked` ở lớp 2 (lock lệch thì
   **đỏ** — đúng ý), `--no-editable` để stage cuối không cần source. **Nguồn:** uv docker guide (mục *Intermediate
   layers*, *Non-editable installs*). **Support:** direct evidence. **Confidence:** high.
   Bẫy: quên `--extra embed` ở **lớp 1** thì lớp 2 cài lại torch (mất cache, build lâu gấp đôi).

6. **Weights: nạp lúc chạy, hiện không có bước tải trước ⇒ nên bake ở build.** `load_model()` gọi
   `SentenceTransformer("AITeamVN/Vietnamese_Embedding", device=…, model_kwargs={"torch_dtype": …})`
   (`src/traffic_law_chatbot/retrieval/embed_index.py`, hàm `load_model`); `Retriever.build()`
   (`src/traffic_law_chatbot/retrieval/retriever.py`) **không** nạp model ⇒ model nạp ở lượt `dense` đầu tiên, trong tiến
   trình API. Thêm nữa `corpus/embed_tokenizer.py` tự tải `tokenizer.json` (17.098.251 byte, sha256 `b74659c7…38094a`) về
   `~/.cache/traffic-law-chatbot/` **lúc chạy** nếu thiếu ⇒ container không có HOME ghi được, hoặc không có mạng, là chết
   ở lượt đầu.
   **Khuyến nghị:** bake weights ở build (`HF_HOME=/models/hf`, `HF_HUB_OFFLINE=1`) và bake luôn tokenizer
   (`TRAFFIC_LAW_EMBED_TOKENIZER=/models/tokenizer.json` — biến đã có trong `.env.example`); volume chỉ dùng để **ghi**
   cache phụ, không phải nguồn weights. **Support:** direct evidence (code) + interpretation. **Confidence:** high cho
   "nạp lúc chạy"; medium cho dung lượng (ước ~2,3 GB/model vì BGE-M3 ~568M tham số fp32 — **chưa đo**).

7. **Reranker không cần bake cho MVP.** Mặc định sản phẩm là profile `jev` (`rjs3a`) — bước xếp lại chạy qua API Jev,
   không nạp `AITeamVN/Vietnamese_Reranker` cục bộ (ADR-0030; `.env.example` ghi `RETRIEVAL_PROFILE=jev` là mặc định).
   Chỉ profile `rerank` (`r1`/`r2`) mới cần weights reranker ⇒ bake cả reranker là +~2,3 GB vô ích cho đường ship.
   **Support:** direct evidence (ADR-0030 + `.env.example`); phần "RERANK_MODEL chỉ nạp ở r1/r2" là **researcher inference**
   (chưa đọc hết `retrieval/rerank.py`). **Confidence:** medium.

8. **GPU passthrough: `gpus: all` (Compose ≥ 2.30) hoặc `deploy.resources.reservations.devices`.**
   Docker docs: service-level `gpus` "specifies GPU devices to be allocated for container usage. This is equivalent to a
   device request with an implicit `gpu` capability", và "`gpus` also can be set as string `all` to allocate all available
   GPU devices" (https://docs.docker.com/reference/compose-file/services/); thuộc tính này vào Compose ở **v2.30.0**
   ("Convert GPUs to DeviceRequests with implicit "gpu" capability",
   https://github.com/docker/compose/releases/v2.30.0). Bản `deploy.resources.reservations.devices` **bắt buộc** có
   `capabilities: [gpu]`, thiếu là lỗi deploy (https://docs.docker.com/compose/how-tos/gpu-support/). Host phải có
   NVIDIA Container Toolkit. **Support:** direct evidence. **Confidence:** high cho cú pháp; medium cho con số version
   (docs chính thức không ghi version ⇒ đo `docker compose version` ở Cần đo #0).
   Đoạn compose tối thiểu:

   ```yaml
     api:
       build: .
       gpus: all
       environment:
         QDRANT_URL: http://qdrant:6333
         HF_HOME: /models/hf
         HF_HUB_OFFLINE: "1"
         TRAFFIC_LAW_EMBED_TOKENIZER: /models/tokenizer.json
   ```

9. **Healthcheck không cần `curl`.** `python:3.11-slim` không có `curl`/`wget` (Debian slim; đo lại ở Cần đo #5).
   App **không** có route `/health` (chỉ `POST /api/chat` — `api/app.py:228`, `POST /api/feedback` — `api/app.py:541`,
   cộng router auth/admin/documents), nhưng `FastAPI(...)` được dựng **không** tắt docs (`api/app.py:125-129`) ⇒
   `/openapi.json` trả 200, không chạm DB, không cần auth. Healthcheck một dòng, không sửa sản phẩm:

   ```yaml
   healthcheck:
     test: ["CMD", "python", "-c", "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8765/openapi.json',timeout=3)"]
     interval: 10s
     timeout: 5s
     retries: 6
     start_period: 40s
   ```

   **Support:** direct evidence (code) + interpretation (`/openapi.json` là mặc định của FastAPI, không phải cam kết của
   dự án, có thể bị tắt sau này). **Confidence:** high cho "không cần curl", medium cho độ bền của route docs.
   *Bẫy phụ:* healthcheck kiểu này chỉ chứng minh **HTTP process sống**, không chứng minh GPU/embedding sống — cần bước
   smoke riêng (Cần đo #6). Cách bền: thêm `GET /healthz` (5 dòng, không auth, không DB) ở vé khác; đó là sửa sản phẩm.

10. **Mục tiêu "< 8 GB" khó đạt với bộ cu13; ước 9–12 GB.** Từ `uv.lock` (kích thước wheel **nén**): torch 554,6 MB +
    triton 247,9 MB + `nvidia-cusolver` 200,9 MB + `nvidia-nccl-cu13` 216,0 MB + `nvidia-cusparselt-cu13` 170,1 MB +
    `nvidia-cusparse` 145,9 MB + `nvidia-curand` 59,5 MB (+ `nvidia-cudnn-cu13` chưa đọc) ⇒ riêng phần đã đếm
    **> 1,6 GB nén**, giải nén thường gấp ~1,5–2×. **Nguồn:** `uv.lock` (từng `size =`). **Support:** direct evidence cho
    từng wheel; interpretation cho tổng image. **Confidence:** medium (phải đo). Giảm cân theo thứ tự rẻ→đắt:
    (a) `--no-install-package triton` (~250 MB nén; **inference**: chỉ dùng cho compile/inductor, `encode()` không cần),
    (b) hai image `api-cpu` / `api-gpu` thay vì một image gánh cả hai profile — ADR-0008 vốn đã đặt 3 profile
    `cpu`/`gpu`/`local-llm`, (c) không bake reranker (mục 7), (d) multi-stage chỉ copy `.venv` sang `python:3.11-slim` sạch.

11. **Bắt buộc thêm `.dockerignore` trước lần build đầu.** Repo **chưa có** `.dockerignore`, mà `.gitignore` để
    `# reference/` ở dạng **comment** (nên `reference/` vẫn nằm trên đĩa: 257 MB / 397 tệp — `PLAN.md` mục Rủi ro),
    cộng `.venv/`, `frontend/node_modules`, `slide/`, `/artifacts/`. `.env` bị gitignore nhưng **có trên đĩa** ⇒
    `COPY . /app` sẽ mang `.env` vào image (rò khoá OpenRouter/JWT). **Support:** direct evidence (không có tệp +
    nội dung `.gitignore`). **Confidence:** high. `.dockerignore` tối thiểu: `.git`, `.venv`, `reference`, `node_modules`,
    `artifacts`, `slide`, `docs/reports`, `*.log`, `.env*` — **giữ** `docs/corpus/artifacts/` (runtime đọc
    `build.COMMITTED` trong `retrieval/retriever.py`/`corpus/build.py`).

## Bảng chọn base image

| Phương án | Khi nào chọn | Ưu | Nhược / bẫy |
|---|---|---|---|
| **`ghcr.io/astral-sh/uv:python3.11-trixie-slim`** (hoặc `python:3.11-slim` + `COPY --from=ghcr.io/astral-sh/uv:<pin> /uv /uvx /bin/`) — **đề xuất** | Mặc định; driver host ≥ 580 (wheel PyPI = cu13) | Python 3.11 đúng pin, có `uv` sẵn, glibc ≥ 2.28 khớp `manylinux_2_28` của torch, nhỏ (~150 MB) | Không có `curl`/`wget`, không có `nvidia-smi` (mất một kênh chẩn đoán); phải pin version uv |
| `nvidia/cuda:12.6.3-runtime-ubuntu24.04` (+ `uv python install 3.11`) | **Chỉ khi** buộc có toolkit/CUDA 12.6 trong image, hoặc muốn `nvidia-smi` trong container | Có `nvidia-smi`, lib CUDA hệ thống | +1,42 GB nén; Python mặc định 3.12 (trái pin); `LD_LIBRARY_PATH` có thể nạp cuDNN/cudart **12.6** chồng lên lib torch tự mang (cu13) ⇒ lỗi `undefined symbol`/`driver version is insufficient` rất khó truy |
| `python:3.11-alpine` | Không | Nhỏ | **Loại**: musl, wheel torch là `manylinux_2_28` (glibc) ⇒ không cài được |
| `pytorch/pytorch:*` | Không | Có torch sẵn | **Loại**: base đã ~7 GB, torch trong đó không khớp `uv.lock` ⇒ mất tính "lock là nguồn sự thật" |

## Contradictions

1. **`pyproject.toml` ghi torch "(cu126)" nhưng `uv.lock` resolve từ PyPI + `nvidia-*-cu13`.**
   `pyproject.toml` khối `[project.optional-dependencies].embed` (comment "torch 2.14.1+cu126 … đo ở P0-08") vs
   `uv.lock:1206-1218`. Không thể cả hai đúng: specifier `==2.14.1` **không** mang local version `+cu126`, nên resolver
   lấy wheel PyPI (cu13). Đây là nợ tài liệu **và** nợ cấu hình, không phải lỗi đọc. Vé 01 phải ghi rõ chọn nhánh nào;
   sửa `pyproject`/`uv.lock` là vé riêng.
2. **ADR-0008 mô tả profile `cpu` là mặc định, nhưng mặc định truy hồi của sản phẩm chạy `dense` (cần torch) và `jev`
   (cần mạng).** ADR-0008 ("profile `cpu`, mặc định, không reranker") vs ADR-0020 amendment 30/10/2026 ("**cả hai**
   profile đều chạy dense trên GPU") + ADR-0030 (`rjs3a`/`jev` là mặc định). Hệ quả: image `api-cpu` **vẫn** cần
   `--extra embed` nếu muốn dense; không có Qdrant thì bộ truy hồi hạ cấp BM25 (`degraded`). Vé 05/07 phải chọn: 1 image
   gánh cả hai, hay 2 image (cpu không torch, gpu có torch).
3. **`.env.example` khai `RETRIEVAL_PROFILE` hai lần với hai giá trị** (`none_rerank` ở khối "Giới hạn / an toàn",
   `jev` ở khối Jev). Cả hai đang bị comment nên không phải lỗi chạy, nhưng dễ dẫn tới chép sai khi viết env cho compose.

## Missing evidence

- **Driver NVIDIA trên host Arch** (chưa đo) — biến quyết định giữa cu13 (≥ 580.65) và cu126 (≥ 560.28). Bảng của NVIDIA:
  CUDA 13.x cần `>= 580`; CUDA 12.6 GA cần `>= 560.28.03`
  (https://docs.nvidia.com/cuda/archive/13.0.0/pdf/CUDA_Toolkit_Release_Notes.pdf).
- **Index `download.pytorch.org/whl/cu126` còn wheel `cp311` của 2.14.1 hay không** (chính sách nói 2.14 là bản cuối có
  CUDA 12.x, nhưng phải `curl` mới biết file thật).
- **Thời gian build lần đầu + dung lượng image thật** (vé yêu cầu số thật; phiên này không có `bash`).
- **Dung lượng weights thật** của `AITeamVN/Vietnamese_Embedding` (ước 2,3 GB) và việc mô hình nạp lười đúng như suy luận
  (chưa đọc hết `retrieval/rerank.py`, chưa thấy loader trong đường `dense`).
- **`python:3.11-slim` có thật sự thiếu `curl`/`wget`** (suy từ Debian slim; 1 lệnh là biết).
- **`docker compose` trên máy là bản nào** (cần ≥ 2.30 cho `gpus: all`; nếu cũ hơn dùng
  `deploy.resources.reservations.devices`).
- Có cần `HF_TOKEN` để tải `AITeamVN/*` (repo gated?) — không kiểm được nếu không gọi Hub.

## Sources

- **Kept:** `uv.lock` (torch + toàn bộ `nvidia-*-cu13` + kích thước từng wheel) — bằng chứng gốc cho cu13 vs cu126.
- **Kept:** uv — *Using uv in Docker* https://docs.astral.sh/uv/guides/integration/docker/ — pattern 2 lớp,
  `--frozen`/`--locked`, `--no-editable`, `UV_COMPILE_BYTECODE`, tag `python3.11-trixie-slim`.
- **Kept:** uv — *Package indexes* https://docs.astral.sh/uv/concepts/indexes/ — `[[tool.uv.index]]` + `explicit = true`;
  `tool.uv.sources` chỉ nhận index có tên khai trong `pyproject.toml`.
- **Kept:** uv — *Using uv with PyTorch* https://docs.astral.sh/uv/guides/integration/pytorch/ — khối `cu126`, marker
  `sys_platform`.
- **Kept:** PyTorch 2.11 release notes https://github.com/pytorch/pytorch/releases/tag/v2.11.0 — PyPI wheel = CUDA 13.0 từ
  2.11; CUDA 13 chỉ còn Turing (sm_75) trở lên.
- **Kept:** PyTorch dev-discuss (notice cu126)
  https://dev-discuss.pytorch.org/t/notice-cuda-12-6-wheels-will-no-longer-be-published-from-pytorch-2-15-drops-maxwell-pascal-volta/3432
  — "2.14 is the last release to ship any CUDA 12.x wheels".
- **Kept:** CUDA Toolkit 13.0 release notes https://docs.nvidia.com/cuda/archive/13.0.0/pdf/CUDA_Toolkit_Release_Notes.pdf —
  CUDA 13.x cần driver ≥ 580; 12.6 GA cần ≥ 560.28.03; Maxwell/Pascal/Volta bị bỏ.
- **Kept:** Docker — *Define services* https://docs.docker.com/reference/compose-file/services/ (`gpus`, `all`) và
  *GPU access* https://docs.docker.com/compose/how-tos/gpu-support/ (`capabilities` bắt buộc).
- **Kept:** docker/compose v2.30.0 https://github.com/docker/compose/releases/v2.30.0 — "Convert GPUs to DeviceRequests
  with implicit "gpu" capability".
- **Kept:** Hugging Face env vars https://huggingface.co/docs/huggingface_hub/package_reference/environment_variables —
  `HF_HOME`, `HF_HUB_CACHE`, `HF_HUB_OFFLINE`; và *Understand caching*
  https://huggingface.co/docs/huggingface_hub/guides/manage-cache.
- **Kept:** nvidia/cuda 12.6.3-runtime-ubuntu24.04 layers https://hub.docker.com/layers/nvidia/cuda/12.6.3-runtime-ubuntu24.04/
  — 1,42 GB nén.
- **Kept (repo):** `pyproject.toml`, `uv.lock`, `docker-compose.yml`, `docs/adr/0005-*.md` (stack; model chạy in-process),
  `docs/adr/0008-*.md` (PC nhà + Cloudflare Tunnel, 3 profile, artifact dựng sẵn), `docs/adr/0020-*.md` (profile truy hồi),
  `docs/adr/0030-*.md`, `.env.example`, `src/traffic_law_chatbot/api/app.py`,
  `src/traffic_law_chatbot/retrieval/{embed_index,retriever,startup}.py`,
  `src/traffic_law_chatbot/corpus/embed_tokenizer.py`, `.gitignore`, `HANDOFF.md`, `PLAN.md`, `TODO.md`.
- **Rejected/deprioritized:** StackOverflow "docker compose equivalent of docker run --gpus=all" — cũ (trước `gpus:`),
  chỉ dùng để biết bẫy `count: 1` vs `all`. Blog `pythonresources.com` (uv+Docker) — trùng uv docs, chỉ dùng làm nguồn phụ
  cho pitfall `UV_PYTHON_DOWNLOADS=0`. `gpucompat.com` — trang tổng hợp, chỉ tham khảo chéo.

## Cần đo

> Không chạy trong vé 01 (phiên này không có `bash`). Vé 05 chạy **đúng thứ tự** dưới đây trên máy Arch và dán output thật
> vào Comments vé 05. Mọi lệnh chỉ đọc/đo, không sửa repo.

**#0 — Bối cảnh máy (quyết định cu13 hay cu126; chạy trước tiên).**

```bash
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv
docker version --format '{{.Server.Version}}'; docker compose version
docker info --format '{{json .Runtimes}}'
nvidia-ctk --version || echo "CHƯA có nvidia-container-toolkit"
```
Tiêu chí: `driver_version` **≥ 580.65** ⇒ nhánh cu13 (PyPI, **không** sửa `uv.lock`); **560.28–579.x** ⇒ buộc nhánh cu126
(phải relock, vé riêng); **< 560** ⇒ dừng, không build GPU. `docker compose version ≥ v2.30` ⇒ dùng `gpus: all`; ngược
lại dùng `deploy.resources.reservations.devices` với `capabilities: [gpu]`. `.Runtimes` phải chứa `nvidia`.

**#1 — Kích thước build context (trước khi build).**

```bash
du -sh . reference frontend docs/corpus/artifacts .venv 2>/dev/null
```
Tiêu chí: sau khi thêm `.dockerignore`, context < 200 MB (`reference/` = 0 byte, `docs/corpus/artifacts` vẫn còn).
Context > 1 GB ⇒ `.dockerignore` chưa ăn.

**#2 — Build + đo (lần đầu, cache rỗng).**

```bash
docker builder prune -af >/dev/null    # chỉ khi chấp nhận mất cache
/usr/bin/time -f 'BUILD_WALL=%e s' docker build -t traffic-law-api:dev . 2>&1 | tail -30
docker image ls traffic-law-api:dev --format 'IMAGE_SIZE={{.Size}}'
docker history --no-trunc traffic-law-api:dev | sed -n '1,8p'
```
Tiêu chí: ghi **thời gian thật** (kỳ vọng 6–20 phút, phần lớn là tải torch) và **dung lượng thật**; nếu > 8 GB ghi rõ đã
áp mitigation nào (Findings 10) và số sau mitigation.

**#3 — GPU passthrough + torch đúng CUDA.**

```bash
docker run --rm --gpus all traffic-law-api:dev nvidia-smi
docker run --rm --gpus all traffic-law-api:dev python -c "
import torch
print('torch', torch.__version__, 'cuda_build', torch.version.cuda)
print('cap', torch.cuda.get_device_capability(0), 'name', torch.cuda.get_device_name(0))
print('available', torch.cuda.is_available())
x = torch.randn(1024, 1024, device='cuda', dtype=torch.float16); print('matmul_ok', tuple(x@x))
"
```
Tiêu chí: `torch 2.14.1`; `cuda_build` = `13.0` (nhánh PyPI) **hoặc** `12.6` (nhánh relock) — phải khớp nhánh đã chọn ở #0;
`cap (7, 5)`, name chứa `1660`, `available True`, `matmul_ok (1024, 1024)`. Nếu `available False` ⇒ in thêm
`torch.cuda.get_arch_list()` + `nvidia-smi` **trong** container để phân biệt "thiếu nvidia runtime" với "wheel sai arch".

**#4 — Index cu126 có 2.14.1 cho cp311 không (chỉ cần nếu #0 ra driver < 580).**

```bash
curl -s https://download.pytorch.org/whl/cu126/torch/ \
  | grep -oE 'torch-2\.14\.1[^"<]*cp311[^"<]*x86_64\.whl' | sort -u | head
```
Tiêu chí: ≥ 1 dòng. Không có dòng nào ⇒ cu126 cho 2.14.1 **không tồn tại** ⇒ chỉ còn 2 lựa chọn: nâng driver host, hoặc hạ
pin torch về bản cuối có cu126 (đổi `pyproject` + `uv.lock` — vé riêng, ảnh hưởng số P0-08).

**#5 — Image slim có gì cho healthcheck.**

```bash
docker run --rm traffic-law-api:dev sh -c 'for b in curl wget python bash; do printf "%s: " "$b"; command -v "$b" || echo KHONG; done'
```
Tiêu chí: `curl`/`wget` = `KHONG`, `python` = có. Healthcheck phải dùng `python` (hoặc `bash` nếu image có).

**#6 — Weights bake + chạy offline + VRAM (sau khi có bước bake).**

```bash
docker run --rm traffic-law-api:dev du -sh /models/hf /models/tokenizer.json
docker run --rm --gpus all -e HF_HUB_OFFLINE=1 -e TRAFFIC_LAW_EMBED_TOKENIZER=/models/tokenizer.json \
  traffic-law-api:dev python -c "
import time, torch
from traffic_law_chatbot.retrieval.embed_index import load_model
t=time.perf_counter(); m=load_model('cuda'); print('load_s', round(time.perf_counter()-t,1))
v=m.encode(['Điều 6 Nghị định 168/2024/NĐ-CP quy định gì'], normalize_embeddings=True)
print('shape', v.shape, 'vram_mb', round(torch.cuda.max_memory_allocated()/1e6))
"
```
Tiêu chí: `shape (1, 1024)`; chạy được khi **không có mạng** (không cần tải tokenizer, không gọi Hub); `vram_mb` < 3.000
(GPU 6 GB, còn chỗ cho blur/khác); ghi `load_s` lần đầu (dùng cho `start_period`). Lần 2 phải nhanh hơn rõ rệt.

**#7 — Healthcheck chạy thật.**

```bash
docker run -d --name tl-api --gpus all -p 127.0.0.1:8765:8765 --env-file .env traffic-law-api:dev \
  uv run uvicorn --factory traffic_law_chatbot.api:create_app --host 0.0.0.0 --port 8765
sleep 20
docker exec tl-api python -c "import urllib.request;r=urllib.request.urlopen('http://127.0.0.1:8765/openapi.json',timeout=3);print(r.status)"
docker inspect --format '{{if .State.Health}}{{.State.Health.Status}}{{else}}no-healthcheck{{end}}' tl-api
docker logs --tail 30 tl-api; docker rm -f tl-api
```
Tiêu chí: `200`; nếu service khai `healthcheck` thì `healthy` trong `start_period` (đặt ≥ `load_s` + 2× thời gian
`Retriever.build`, ~40 s). Dùng `--env-file .env` nhưng **không in nội dung**; `.env` thiếu `GUEST_IP_SECRET` thì app
**không** khởi động (`api/config.py`) — đó là tín hiệu cấu hình, không phải lỗi image.

**#8 — Kiểm lock khớp trong image (bẫy `--locked`).**

```bash
docker run --rm traffic-law-api:dev uv sync --locked --extra embed --dry-run
docker run --rm traffic-law-api:dev python -c "import sentence_transformers as s, transformers as t, qdrant_client as q; print(s.__version__, t.__version__, q.__version__)"
```
Tiêu chí: `dry-run` xanh (không đòi tải/ghi lock) và in `6.1.0 5.18.0 1.19.1`. Nếu `dry-run` đòi cập nhật lock ⇒ build đã
lén resolve lại (Dockerfile thiếu `--locked`) — dừng, sửa Dockerfile.

## Next steps

1. Chạy **#0** ngay: driver version quyết định toàn bộ nhánh còn lại (cu13 sẵn lock vs cu126 phải relock).
2. Nếu chọn cu126: mở vé riêng "pin torch cu126 bằng `[tool.uv.index]`": sửa `pyproject.toml` + `uv lock`, thêm test so
   `torch.version.cuda == "12.6"`, và ghi rõ số P0-08 đo trên wheel nào.
3. Quyết định 1 image hay 2 (`api-cpu` / `api-gpu`) theo Contradictions #2 — ảnh hưởng cả mốc "< 8 GB" và profile compose.
4. Thêm vé nhỏ `GET /healthz` (5 dòng, không auth, không DB) để healthcheck không phụ thuộc `/openapi.json`; trước mắt dùng
   `python -c urllib` như Findings 9.
5. Viết `.dockerignore` (Findings 11) **trước** lần build đầu tiên để không mang `reference/` và `.env` vào image.
