# 01: Khung repo

**What to build:** Clone repo về là cài được bằng `uv`, chạy được `ruff` và `pytest`, và dựng được PostgreSQL + Qdrant bằng docker compose. Đây là nền cho mọi ticket P0 còn lại.

Bố cục đã chốt: một project uv ở root, package `traffic_law_chatbot` theo src layout, Python 3.11 (cổng wheel của ADR-0006). Các module con dự kiến là `corpus`, `retrieval`, `answer`, `api`, `eval`; chỉ tạo module khi có ticket cần đến, không dựng sẵn thư mục rỗng. `frontend/` thêm từ P4.

**Blocked by:** None (can start immediately)

**Status:** ready-for-human

- [x] `uv sync` cài được project `traffic_law_chatbot` (Python 3.11, src layout)
- [x] `uv run ruff check` và `uv run pytest` đều xanh, có một smoke test import được package
- [x] Docker compose dựng PostgreSQL và Qdrant với image pin đúng phiên bản, có healthcheck, volume có tên, port chỉ bind localhost; `docker compose up -d` cho cả hai service healthy
- [x] `.env.example` liệt kê biến kết nối PG, Qdrant và `LLM_MODEL`, `LLM_API_BASE`, `GEMINI_API_KEY` (để trống; chủ dự án tự đặt key vào `.env` sau)
- [x] README bỏ câu "`reference/` đã được gitignore" (đã cũ: `reference/` đang được track theo ý chủ dự án)

Việc nhẹ, chạy được trên máy Ubuntu.

## Comments

- 05/10/2026: xong trên máy Arch (Omarchy). File mới: `pyproject.toml` (uv, `requires-python ==3.11.*`, src layout, ruff E+F + pytest ở extra `dev`), `src/traffic_law_chatbot/__init__.py`, `tests/test_smoke.py`, `docker-compose.yml` (`postgres:16.15`, `qdrant/qdrant:v1.19.2`), `.env.example`; sửa 1 câu README. Lệnh chạy: `uv sync --extra dev`, `uv run ruff check` (All checks passed), `uv run pytest -q` (1 passed), `docker compose up -d` (cả 2 service healthy, đã kiểm bằng `docker compose ps` + `curl 127.0.0.1:6333/` trả version 1.19.2 + `pg_isready` accepting connections). Lưu ý: `uv sync` mặc định không cài extra `dev` nên phải thêm `--extra dev`; ruff phải `exclude: reference` vì `reference/` chỉ đọc và có sẵn lỗi lint; healthcheck Qdrant dùng `bash -c '</dev/tcp/127.0.0.1/6333'` vì image Qdrant không có curl/wget. Chờ review rồi commit.
