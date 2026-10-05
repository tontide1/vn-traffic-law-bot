# 02: Spike BM25X — kiểm 3 cổng của ADR-0006

**What to build:** Trả lời có/không cho từng cổng của ADR-0006 trên một mẫu nhỏ: BM25X (1) nhận token do tokenizer pháp lý tách sẵn mà không tokenize lại, (2) hỗ trợ bigram, (3) có wheel cho Python 3.11. Tokenizer pháp lý được viết mới (chỉ tham khảo ý tưởng từ VinaLawRAG/`reference/`, không port) vì cả BM25X lẫn fallback đều cần nó.

Mẫu thử: vài Điều của NĐ 168/2024/NĐ-CP (text gốc có sẵn trong dữ liệu raw của `reference/Agentic-RAG-Traffic-Law/`, chỉ chép làm fixture test, không phải corpus).

**Blocked by:** 01

**Status:** ready-for-agent

- [ ] Tra API BM25X trong docs hiện hành qua ctx7 trước khi viết code (ADR-0006: không dựa vào trí nhớ)
- [ ] Tokenizer pháp lý viết mới theo thiết kế trong ADR-0006 (âm tiết, NFC, chữ thường, không loại stopword), có test chứng minh giữ nguyên `168/2024/NĐ-CP` và `Điều 5` thành token nguyên vẹn và giữ token "không"
- [ ] Trên fixture NĐ 168: index bằng token đã tách sẵn, truy vấn theo số hiệu và theo cụm từ trả về đúng Điều mong đợi
- [ ] Ghi kết luận đạt/không đạt cho từng cổng, kèm bằng chứng (phiên bản BM25X, lệnh chạy, output)
- [ ] Nếu có cổng không đạt: chọn fallback theo ADR-0006 (thư viện BM25 khác hoặc tự viết) và ghi ADR mới thay ADR-0006

Việc nhẹ, chạy được trên máy Ubuntu.
