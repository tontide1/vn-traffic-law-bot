# 01: Khung repo

**What to build:** Clone repo về là cài được bằng `uv`, chạy được `ruff` và `pytest`, và dựng được PostgreSQL + Qdrant bằng docker compose. Đây là nền cho mọi ticket P0 còn lại.

Bố cục đã chốt: một project uv ở root, package `traffic_law_chatbot` theo src layout, Python 3.11 (cổng wheel của ADR-0006). Các module con dự kiến là `corpus`, `retrieval`, `answer`, `api`, `eval`; chỉ tạo module khi có ticket cần đến, không dựng sẵn thư mục rỗng. `frontend/` thêm từ P4.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] `uv sync` cài được project `traffic_law_chatbot` (Python 3.11, src layout)
- [ ] `uv run ruff check` và `uv run pytest` đều xanh, có một smoke test import được package
- [ ] Docker compose dựng PostgreSQL và Qdrant với image pin đúng phiên bản, có healthcheck, volume có tên, port chỉ bind localhost; `docker compose up -d` cho cả hai service healthy
- [ ] `.env.example` liệt kê biến kết nối PG, Qdrant và `LLM_MODEL`, `LLM_API_BASE`, `GEMINI_API_KEY` (để trống; chủ dự án tự đặt key vào `.env` sau)
- [ ] README bỏ câu "`reference/` đã được gitignore" (đã cũ: `reference/` đang được track theo ý chủ dự án)

Việc nhẹ, chạy được trên máy Ubuntu.
