---
status: superseded by ADR-0014 (BM25X trượt cả 3 cổng spike P0-02)
date: 2026-10-05
---

# Dùng BM25X làm engine truy hồi theo từ khóa, có cổng spike

Truy hồi theo từ khóa dùng BM25X (`lightonai/bm25x`, viết bằng Rust, chạy in-process). Đây là lựa chọn của chủ dự án, thay cho việc port `BM25Retriever` từ VinaLawRAG. Với corpus vài nghìn chunk, các lợi ích chính của BM25X (lưu index ra đĩa, cập nhật dần, tìm trên tập con) không còn quan trọng. Vì vậy quyết định này đi kèm một cổng spike bắt buộc ở P0:
1. BM25X nhận input đã được tokenizer pháp lý tách sẵn (giữ nguyên `168/2024/NĐ-CP`, `Điều 5`) mà không tokenize lại.
2. BM25X hỗ trợ bigram (champion dùng `ngram(1,2)`).
3. Có wheel cho Python 3.11.

## Consequences

- Nếu spike không đạt, chọn một thư viện BM25 khác nhận được token tách sẵn, hoặc tự viết BM25, dựa trên docs hiện hành; rồi ghi một ADR mới thay thế ADR này. Không port `BM25Retriever` của VinaLawRAG (dự án đã dừng, chỉ dùng để tham khảo).
- Tokenizer pháp lý được viết mới cho dự án này: chuẩn hoá Unicode NFC, chữ thường, tách theo âm tiết; bigram do BM25 đảm nhận để xấp xỉ từ ghép; regex giữ số hiệu và địa chỉ pháp lý thành một token. Không dùng thư viện tách từ (thêm dependency, dễ tách sai trên văn phong pháp lý) và không loại stopword ("không đội mũ" ngược nghĩa với "đội mũ"). Tách từ bằng thư viện chỉ được đo như một biến thể nếu B0 yếu.
- Phải tra API của BM25X trong docs hiện hành, không dựa vào trí nhớ.
