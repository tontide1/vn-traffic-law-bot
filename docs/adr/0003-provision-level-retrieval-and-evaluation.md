---
status: accepted
date: 2026-10-05
---

# Truy hồi và đánh giá ở mức provision, không ở mức văn bản

Chunk được sinh từ provision theo cách thích ứng: Điều quá dài thì tách theo Khoản, Khoản quá dài thì tách theo Điểm; mỗi chunk mang tiêu đề các provision cha. Retrieval trả về chunk, và Recall@k, MRR, nDCG được tính theo gold provision. Pipeline champion của UIT-DSC-2026 gộp điểm về mức văn bản (second-max, α=0,10) vì đề bài đó chỉ yêu cầu `document_id`. Với corpus vài chục văn bản thì chọn đúng văn bản gần như luôn đúng, còn cái khó nằm ở việc chọn đúng Khoản/Điểm.

## Consequences

- Bước gộp điểm theo văn bản của champion bị bỏ. BM25, dense, RRF và reranker được giữ lại, nhưng số ứng viên và các hằng số phải tune lại trên dev set.
- Số liệu của champion (R@5 0,9513) không phải baseline của dự án này.
- Cách tách và nội dung mang theo của chunk được tinh chỉnh ở ADR-0016 (mang lời dẫn của provision cha, header không có Chương/Mục, trần 512 token).
