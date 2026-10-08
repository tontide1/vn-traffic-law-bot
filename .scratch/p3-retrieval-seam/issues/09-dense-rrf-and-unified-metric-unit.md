# 09: Thêm dense và RRF (B1, B2), khoá GPU, đơn vị đo thống nhất

**What to build:** Đưa **B1 (dense)** và **B2 (hybrid RRF)** vào bộ truy hồi dưới dạng cấu hình có tên: nhúng truy vấn và tìm trong Qdrant nằm bên trong bộ truy hồi, mọi lần gọi mô hình trên GPU đi qua **một khoá duy nhất** (backend một worker, ADR-0005). Đồng thời **thống nhất đơn vị đo** để B0, B1, B2 so được với nhau:

- Hiện B0/B1 không khử trùng provision còn B2 trở đi thì có, và B2 lấy k *provision* đầu thay vì k *chunk* đầu, nên so B0/B1 với B2 lẫn hiệu ứng khử trùng.
- Đơn vị mới: Recall@k, MRR, nDCG@10 tính trên **k chunk đầu của Bằng chứng**, đổi sang provision rồi khử trùng, với k ≤ N (ADR-0003, ADR-0013).

Đây là một thay đổi **riêng** có bảng số trước/sau; sau ticket này bộ số mới là **baseline mới**.

**Đọc trước:** [spec](../spec.md) (mục Hybrid và rerank; Harness đo; Ngân sách bằng chứng), ADR-0005, ADR-0013, ADR-0018, Comments của P1-19 (cách nạp model nhúng: `max_seq_length` 2048 đặt tường minh, chữ thô không tách từ).

**Chạy trên:** Arch (GPU, Qdrant). Code và test fixture viết được trên Ubuntu; đo và test `integration` chạy trên Arch.

**Blocked by:** 08 (Bộ truy hồi cho B0).

**Status:** ready-for-agent

- [ ] B1 và B2 chạy qua bộ truy hồi; pool 20 mỗi nguồn và RRF k = 60 lấy từ cấu hình; chunk hybrid mang nhãn nguồn (BM25 / dense / hợp nhất).
- [ ] Mọi lần gọi mô hình nhúng đi qua một khoá GPU duy nhất bên trong bộ truy hồi: test hai luồng gọi đồng thời với bộ nhúng giả đo thời gian không cho thấy hai lần nhúng chồng nhau.
- [ ] Nhập thư viện bộ truy hồi không kéo `torch`/`qdrant_client`, để test fixture vẫn chạy được trên máy không có extra `embed`.
- [ ] Đơn vị đo thống nhất cho B0, B1, B2 theo mô tả trên; test đơn vị kiểm: Bằng chứng có hai chunk cùng provision thì metric đếm provision đó một lần, và k chunk đầu (không phải k provision) quyết định phần được tính.
- [ ] Bảng số **trước/sau** cho B0, B1, B2 trên dev set hợp nhất, `llm-addr` và (chỉ để đối chiếu, không dùng tune, ADR-0009) gold nháp: "trước" lấy từ lần chạy của ticket 01/08, "sau" là đơn vị mới; giải thích mọi chênh lệch lớn. Các số trước đã ghi: gold nháp b0 .375 / .263 / .2989, b1 .455 / .344 / .3861, b2 .445 / .370 / .4057 (R@5 / MRR / nDCG@10, HANDOFF §4).
- [ ] Test `integration` parity (tự skip khi thiếu extra `embed` hoặc Qdrant) được **thay** từ số cũ của ticket 01 sang số baseline mới cho b2; baseline mới ghi vào `## Comments` cùng mã Bản corpus.
- [ ] Nửa ghim **b2s1** của test ở ticket 01 (S1 cũ ở mức provision, sẽ bị ticket 13 thay) phải có quyết định rõ trong `## Comments`: hoặc ghim lại b2s1 theo đơn vị mới, hoặc gỡ nửa ghim đó kèm lý do. Không để test đỏ và không xoá không lý do; các biến thể `s1`/`b2s1` hiện có vẫn chạy được (ghi rõ đơn vị khi in) cho tới khi ticket 13 thay S1.
- [ ] `ruff check` sạch; test fixture xanh trên Ubuntu; test `integration` xanh trên Arch.
