# 03: Spike BM25X — so với mốc BM25 trên UIT-DSC val

**What to build:** Biết BM25X có cho chất lượng truy hồi tương đương `BM25Retriever` của VinaLawRAG hay không, trên cùng dữ liệu và cùng cách đo. Mốc (VinaLawRAG `main`, `benchmarks/results/champion_acceptance/ablation_fp16.json`, dòng `bm25`): 1.399 câu val, corpus dedup 327.840 chunk, R@5 = 0,8556, R@20 = 0,9383, latency p50 ≈ 0,010 s, p95 ≈ 0,015 s.

**Blocked by:** 02 (chỉ làm nếu cả 3 cổng đạt)

**Status:** wontfix

- [ ] Dùng artifact UIT-DSC có sẵn trên máy Arch (chỉ đọc), đúng cấu hình BM25 của mốc (tokenizer, ngram, k1, b) và đúng định nghĩa Recall@k của harness `benchmarks/` trong VinaLawRAG
- [ ] Báo R@5, R@20, latency p50/p95 của BM25X cạnh mốc
- [ ] Kết luận tương đương nếu R@5 không thấp hơn mốc quá 1 điểm phần trăm; nếu thấp hơn, ghi nguyên nhân nghi ngờ (khác tokenize, tham số, cách chấm) trước khi kết luận
- [ ] Kết quả và lệnh chạy ghi vào mục Comments của ticket này

**Việc nặng: chỉ chạy trên máy Arch** (`AGENTS.md`). Kiểm tra hệ điều hành trước khi chạy.

## Comments

- 05/10/2026: chuyển `wontfix`. VinaLawRAG là dự án đã dừng, chỉ dùng để tham khảo, nên so với BM25 của nó ít giá trị. Chất lượng BM25X được đo ở dòng B0 trên dev set và gold set của chính dự án (P2).
