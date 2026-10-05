---
status: accepted
date: 2026-10-05
---

# Dùng BM25X làm engine truy hồi theo từ khóa, có cổng spike

Truy hồi theo từ khóa dùng BM25X (`lightonai/bm25x`, viết bằng Rust, chạy in-process). Đây là lựa chọn của chủ dự án, thay cho việc port `BM25Retriever` từ VinaLawRAG. Với corpus vài nghìn chunk, các lợi ích chính của BM25X (lưu index ra đĩa, cập nhật dần, tìm trên tập con) không còn quan trọng. Vì vậy quyết định này đi kèm một cổng spike bắt buộc ở P0:
1. BM25X nhận input đã được tokenizer pháp lý tách sẵn (giữ nguyên `168/2024/NĐ-CP`, `Điều 5`) mà không tokenize lại.
2. BM25X hỗ trợ bigram (champion dùng `ngram(1,2)`).
3. Có wheel cho Python 3.11.

## Consequences

- Nếu spike không đạt, port `BM25Retriever` cùng tokenizer pháp lý của VinaLawRAG (nhánh `main`, `backend/services/retrieval/`) và ghi một ADR mới thay thế ADR này.
- Phải tra API của BM25X trong docs hiện hành, không dựa vào trí nhớ.
