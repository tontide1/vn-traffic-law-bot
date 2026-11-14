# syntax=docker/dockerfile:1.7
# Image API (vé p8/05). Base Python 3.11 slim của uv, **KHÔNG** base CUDA: wheel torch trên PyPI
# đã mang sẵn CUDA 13 runtime (vé p8/01, `research/01-docker-cuda-image.md`), base CUDA chỉ thêm
# ~1,4 GB và có nguy cơ nạp chồng lib CUDA cũ vào torch.
FROM ghcr.io/astral-sh/uv:python3.11-trixie-slim@sha256:7a0b97c592d27e887e0bb9be01c45135c8f0fc00719faa19ec1f8cbcc73d9b69

# UV_LINK_MODE=copy: cache mount của BuildKit không hardlink được sang tầng image.
# UV_PYTHON_DOWNLOADS=0: dùng đúng Python 3.11 của base, không tải thêm bản khác.
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=0 \
    HF_HOME=/models/hf \
    TRAFFIC_LAW_EMBED_TOKENIZER=/models/tokenizer.json \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

# Lớp 1: chỉ manifest ⇒ sửa source không phải cài lại torch (~2 GB wheel).
# `--frozen`: chưa copy `src/` nên chưa kiểm lock ở lớp này (lớp 2 mới `--locked`).
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --frozen --no-install-project --extra embed

# Lớp 2: source thật + project. Cài **editable** (mặc định của `uv sync`): `corpus/build.py`,
# `retrieval/retriever.py` tính đường dẫn artifact/toml bằng `Path(__file__).parents[3]` nên
# image phải giữ layout repo (`/app/src`, `/app/docs/corpus`, ...) chứ không phải site-packages.
COPY pyproject.toml uv.lock ./
COPY src ./src
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --extra embed

# Những gì tiến trình cần lúc chạy: CLI bootstrap (`scripts/`), entrypoint job, artifact corpus
# và bộ câu dựng sẵn (đi tắt Jev). `.dockerignore` đã loại `.env*`, `reference/`, `docs/corpus/sources`.
COPY scripts ./scripts
COPY deploy ./deploy
COPY docs/corpus ./docs/corpus
COPY data ./data

# Bake weights + tokenizer vào image: lượt chat đầu tiên không phải chờ tải 2,3 GB, và container
# chạy được khi máy không có mạng (`HF_HUB_OFFLINE=1` bật ở dưới). Build trên CPU để không cần GPU.
RUN python -m traffic_law_chatbot.corpus.embed_tokenizer \
    && python -c "\
from sentence_transformers import SentenceTransformer; \
SentenceTransformer('AITeamVN/Vietnamese_Embedding', device='cpu')" \
    && du -sh /models/hf /models/tokenizer.json

ENV HF_HUB_OFFLINE=1 \
    HF_HUB_DISABLE_TELEMETRY=1

# User không phải root. KHÔNG `chown -R /app`: chown rewrite toàn bộ cây file thành một tầng
# mới (đo được +8,6 GB với image này). Thư mục của image vốn chỉ đọc với app, và app không ghi
# vào `/app` (bytecode đã tắt); riêng `$HOME` do `useradd` tạo nên vẫn ghi được.
RUN useradd --create-home --uid 10001 --shell /usr/sbin/nologin app
USER app
ENV HOME=/home/app

EXPOSE 8765

# 503 (Qdrant/PG chết) làm `urlopen` ném HTTPError ⇒ container `unhealthy`, đúng ý.
# `start_period` rộng vì `Retriever.build` đọc artifact 31 MB + dựng chỉ mục địa chỉ.
HEALTHCHECK --interval=15s --timeout=5s --start-period=120s --retries=5 \
    CMD ["python", "-c", "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8765/api/health',timeout=4)"]

CMD ["uvicorn", "--factory", "traffic_law_chatbot.api:create_app", "--host", "0.0.0.0", "--port", "8765"]
