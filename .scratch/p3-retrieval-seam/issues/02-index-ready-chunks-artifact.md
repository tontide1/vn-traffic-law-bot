# 02: Tệp chunk sẵn sàng index thành artifact của Bản corpus

**What to build:** Chunk hiện luôn bị chunk hoá lại lúc chạy (cần tokenizer 17 MB), nên đổi mã chunker hoặc tokenizer sẽ làm ranh giới chunk lệch khỏi snapshot Qdrant đã nạp. Thêm vào bộ artifact của Bản corpus một tệp **chunk sẵn sàng index**: mỗi dòng một chunk đã áp trạng thái hiệu lực (bỏ chunk của provision bị bãi bỏ, cắt dòng bãi bỏ một phần), mang mã Bản corpus và đủ các trường mà payload Qdrant hiện có (ID provision, văn bản, loại, trạng thái, Khoản cha, phần, `via`). Dựng BM25, nạp Qdrant và (sau này) dựng bộ truy hồi đều đọc từ tệp này, không chunk hoá lại. Theo ADR-0008 (addendum 08/10/2026): không còn thư mục chỉ mục BM25, BM25 dựng lại lúc khởi động từ tệp chunk; tokenizer của model nhúng không nằm trong artifact mà tải cùng model.

**Đọc trước:** [spec](../spec.md) (mục Dữ liệu lúc chạy), ADR-0008 (addendum artifact), ADR-0014, ADR-0016.

**Chạy trên:** Ubuntu (dựng tệp và BM25 là việc nhẹ, khoảng 5,6 s và 524 MB RAM); Arch chỉ để đối chiếu chỉ-đọc với collection Qdrant đang có.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [ ] Bước dựng artifact sinh tệp chunk; dựng hai lần cho tệp byte-identical (như `provisions.jsonl` ở P1).
- [ ] Số lượng khớp Bản corpus chốt: 3.199 chunk thô → 3.190 chunk sau áp trạng thái, trong đó 418 chunk `bi_sua_doi`; mọi dòng mang mã `2026-10-08@bfc575b04422`.
- [ ] Tương đương với đường cũ (chunk hoá lại rồi áp trạng thái): cùng tập ID chunk, cùng văn bản, cùng trạng thái và `via` (test trên Bản corpus chốt).
- [ ] BM25 dựng từ tệp chunk, không chunk hoá lại và không cần tokenizer của model nhúng; b0 cho số **y hệt** trước: union dev R@5 .2992 / MRR .1994 / nDCG@10 .2430 (lệnh ở ticket 01). Thời gian dựng và RAM đỉnh được đo và ghi lại (ADR-0008 ước tính khoảng 2 s).
- [ ] Bộ nạp Qdrant đọc từ tệp chunk. Đối chiếu chỉ-đọc trên Arch với collection `traffic_law_chunks`: 3.190 điểm, cùng tập ID điểm (uuid5 theo ID chunk), cùng payload ⇒ **không phải nhúng lại**.
- [ ] Tệp chunk nằm trong danh sách artifact của Bản corpus, cạnh `provisions.jsonl`; `ruff check` sạch, test nhắm đích xanh.
