# MEMORY

Những bài học agent cần nhớ cho lần sau. Lý do của các quyết định nằm ở `docs/adr/`, việc đang làm nằm ở `PLAN.md`, spec và ticket nằm ở `.scratch/`.

## Lessons

- README của các repo tham khảo không khớp với code. Repo 2 mô tả node "grade" nhưng code không có, và ghi e5-small trong khi code dùng e5-base. Kết luận dựa vào code, không dựa vào README.
- Mẫu `.gitignore` cho Python có dòng `lib/`, dòng này đã chặn luôn `src/lib/` của frontend repo 2 khiến frontend không build được. Phải kiểm tra `.gitignore` không chặn thư mục chứa source.
- LLM hay bịa số hiệu văn bản (VBHN, Thông tư). Chỉ ghi những số hiệu đã kiểm chứng trên vbpl.vn.
- Số đo của champion UIT-DSC là ở mức văn bản, trên 328k chunk, nên không dùng làm baseline (ADR-0003).
- Ở repo 2, query rewrite làm giảm Recall và reranker không làm tăng Recall (`research/results/metrics/rq9_*`, `rq10_*`). Đo trước khi bật hai bước này.

## Conventions

- Chạy Python qua `uv run`. Các job GPU nặng (fine-tune, full ablation) chạy trên Kaggle.
- VinaLawRAG và `reference/` chỉ được đọc, không được sửa.
