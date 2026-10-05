---
status: accepted
date: 2026-10-05
---

# Bản public chạy trên PC nhà qua Cloudflare Tunnel; bản tự host dùng artifact dựng sẵn

Bản public chạy trên PC của chủ dự án (Ryzen 5600, 32GB, GTX 1660S 6GB), mở ra internet qua Cloudflare Tunnel, với profile `gpu` để có reranker. Lý do: miễn phí, và chất lượng retrieval khớp với bản được đo trong đồ án. Người tự host chạy `docker compose` với profile `cpu` (mặc định, không reranker), `gpu`, hoặc `local-llm` (thêm Ollama). Họ tải artifact dựng sẵn (snapshot Qdrant, thư mục index BM25X, corpus jsonl) bằng `make bootstrap` thay vì tự ingest và embed.

## Consequences

- Uptime của bản public phụ thuộc vào PC nhà. Phương án tối ưu deploy (VPS, cloud GPU) sẽ xem lại nếu còn thời gian sau freeze.
- Bản public bắt buộc có: guest với hạn mức thấp theo IP; tài khoản email/mật khẩu (JWT); rate limit; trần ngân sách LLM theo ngày; CORS giới hạn domain; câu miễn trừ trách nhiệm pháp lý.
- Deploy chạy thủ công; không chạy lệnh dọn volume (`docker system prune --volumes`).
- Reranker chạy trên CPU quá chậm (khoảng 47 s/câu theo đo của TRAFFIC_LAW_LLM_RAG_AGENTIC), nên profile `cpu` tắt reranker.
