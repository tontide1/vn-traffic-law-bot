# traffic-law-chatbot

Chatbot hỏi–đáp pháp luật giao thông đường bộ Việt Nam. Mỗi câu trả lời có trích dẫn tới Điều/Khoản/Điểm của văn bản. Đồng thời là đồ án tốt nghiệp đo hiệu quả của retrieval hiểu cấu trúc văn bản luật.

> **Trạng thái (14/11/2026):** MVP P8 đã ghép xong trên `main` — API + SPA một origin, container CUDA, webadmin (tài khoản + cấu hình khoá OpenRouter), SSE có heartbeat. Chạy thử: `cp .env.example .env` rồi điền biến bắt buộc, `make up`, `make smoke` (xem `deploy/README.md`). Hướng dẫn đo/kiểm đầy đủ ở `PLAN.md`, `HANDOFF.md` và `.scratch/p8-mvp-ship/`.

## Tài liệu

- `CONTEXT.md`: thuật ngữ của dự án
- `PLAN.md`: mục tiêu, câu hỏi nghiên cứu, các giai đoạn tới freeze 20/11/2026
- `HANDOFF.md`: trạng thái phiên gần nhất và việc tiếp theo
- `MEMORY.md`: bài học và quy ước cho agent
- `docs/adr/`: các quyết định kiến trúc
- `docs/corpus/`: danh sách văn bản (`candidates.md`), nguồn và bản dựng corpus (`artifacts/`)
- `docs/gold/`: gold set nháp và dev set
- `docs/research/`: tài liệu nghiên cứu tham khảo (có tài liệu lịch sử từ dự án cũ, xem ghi chú đầu từng tài liệu)
- `.scratch/`: spec và ticket (issue tracker cục bộ, xem `docs/agents/issue-tracker.md`)
- `AGENTS.md`, `docs/agents/`: hướng dẫn cho coding agent

## Phát triển

- Python 3.11 quản lý bằng `uv`; lint bằng `ruff`; test bằng `pytest`.
- `uv run --extra dev pytest tests/ -q -m "not integration"`: bỏ các test cần Qdrant hoặc GPU. Test cần PostgreSQL đánh dấu `pg` và tự bỏ qua khi không có dịch vụ. Bộ test đầy đủ và các job nặng chạy trên máy có GPU (`--extra embed`), xem `HANDOFF.md` mục 7.
- `docker-compose.yml` dựng PostgreSQL + Qdrant cho test; `make up` dựng thêm `api`/`web` (một origin, xem `deploy/README.md`).

`reference/` chứa hai repo tham khảo chỉ để đọc (không thuộc dự án, không port code).

*Thông tin chỉ mang tính tham khảo, không thay thế tư vấn pháp lý.*
