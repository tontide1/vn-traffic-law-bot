# 01: Image CUDA + Python 3.11 + torch cu126 cho API (research)

**Type:** research · **Status:** resolved (14/11/2026) · **Blocked by:** — · **Chạy trên:** Arch

## Question

Chọn được cách đóng gói API vào container **chắc chắn build được** trên máy Arch này, trong ngân sách thời gian tới 16/11 18:00:

1. Base image nào (ubuntu 24.04 + CUDA 12.6 runtime? `nvidia/cuda:12.6.*-runtime-ubuntu24.04`, `python:3.11-slim` + pip index cu126, hay image khác) khớp pin trong `pyproject.toml`: `torch==2.14.1` (comment ghi `+cu126`), `sentence-transformers==6.1.0`, `transformers==5.18.0`, Python `==3.11.*`.
2. Cách cài bằng `uv`: `uv sync --locked --extra embed` trong image có dùng được không; index phụ `https://download.pytorch.org/whl/cu126` khai ở đâu (env `UV_INDEX`/`UV_EXTRA_INDEX_URL` hay `--index`); ai phải sửa `pyproject.toml`/`uv.lock` (nếu cần).
3. Trọng số `AITeamVN/Vietnamese_Embedding` tải lúc build hay lúc chạy; volume HF cache; ước lượng dung lượng và thời gian build lần đầu trên máy này.
4. GPU passthrough: `docker compose` cần `deploy.resources.reservations.devices` hay `gpus: all`; kiểm bằng `docker run --gpus all … nvidia-smi`; `torch.cuda.is_available()` trong image.
5. Healthcheck không cần `curl` (image có `wget`/python) và cách giữ image < ~8 GB nếu được.

## Cách làm

- Đọc `pyproject.toml`, `Dockerfile` hiện có (không có), `docker-compose.yml`, `docs/adr/0005`, `docs/adr/0008`, `docs/adr/0020`.
- Tra docs sống của uv (container), PyTorch index, NVIDIA Container Toolkit, sentence-transformers cache — không viết theo trí nhớ.
- Nếu agent có `bash`: được phép chạy thử **một** `docker build` tối thiểu và `docker run --gpus all` để lấy số thật (máy Arch, được workload nặng); nếu không có `bash`, ghi **lệnh chính xác** vào mục `## Cần đo` để vé 05 đo ngay ở bước đầu. Không cài gì vào host ngoài docker image.

## Tiêu chí

- [ ] Bảng chọn base image + lý do, kèm **thời gian build thật** và dung lượng image đo được trên máy này.
- [ ] Lệnh `uv` chính xác để cài `--extra embed` với torch cu126 trong image (dán được vào Dockerfile).
- [ ] Quyết định: weights tải lúc build hay lúc chạy + volume + cách kiểm SHA/tokenizer.
- [ ] Đoạn compose/`docker run` GPU tối thiểu đã chạy thật, có `nvidia-smi` + `torch.cuda.is_available() == True`.
- [ ] Healthcheck command không phụ thuộc `curl`.
- [ ] Ghi rõ **bẫy** gặp được (wheel sai CUDA, build context quá lớn, cache uv, `--no-install-project`…).

## Comments

- Kết quả ghi vào `.scratch/p8-mvp-ship/research/01-docker-cuda-image.md`, tóm tắt vào đây. Không sửa code sản phẩm.

## Answer

Chi tiết: [research/01-docker-cuda-image.md](../research/01-docker-cuda-image.md). Chốt 14/11/2026 sau khi supervisor kiểm máy thật:

- **Base image**: `python:3.11-slim` (hoặc `ghcr.io/astral-sh/uv:python3.11-trixie-slim`), **không** dùng `nvidia/cuda:*` — torch wheel bundle CUDA runtime; base CUDA thêm ~1,4 GB và có nguy cơ nạp chồng lib cũ.
- **CUDA**: `uv.lock:1206-1218` resolve `torch==2.14.1` từ PyPI kèm `nvidia-*-cu13` ⇒ wheel **CUDA 13.0**, trái comment `+cu126` trong `pyproject.toml`. Máy này: driver **615.78.08**, venv `2.14.1+cu130`, `torch.cuda.is_available() == True` ⇒ **đường cu13 chạy được, không cần relock**. Đường cu126 (wheel `2.14.1+cu126` có thật trên index) chỉ dùng khi driver < 580.
- **Weights**: bake lúc build (`HF_HOME`, `HF_HUB_OFFLINE=1`), tokenizer 17 MB vào `~/.cache/traffic-law-chatbot` (`TRAFFIC_LAW_EMBED_TOKENIZER`); reranker không cần vì mặc định `jev`.
- **GPU**: `gpus: all` (Compose ≥ 2.30) + NVIDIA Container Toolkit; kiểm `nvidia-smi` trong container.
- **Healthcheck**: dùng `python -c urllib.request` (vé 05 tạo `/api/health`), không phụ thuộc `curl`.
- **Bẫy**: chưa có `.dockerignore` ⇒ context mang `reference/` 257 MB + `.env`; `uv sync` phải `--locked --extra embed`.
