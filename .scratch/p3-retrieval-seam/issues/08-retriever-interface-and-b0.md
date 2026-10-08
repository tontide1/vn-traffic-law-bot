# 08: Bộ truy hồi cho B0: giao diện, cấu hình có tên, Bằng chứng N chunk

**What to build:** Dựng điểm vào truy hồi **duy nhất** (một module sâu, giao diện nhỏ) mà sản phẩm và harness đo cùng gọi, và cho nó chạy đúng một biến thể: **B0 (BM25)**. Giao diện nhận một truy vấn và một cấu hình, trả Bằng chứng.

- **Truy vấn:** câu thô của người dùng; một hoặc nhiều phần (Câu hỏi con), mỗi phần có câu độc lập; cờ cho biết có lịch sử hội thoại. **Không có trường địa chỉ pháp lý** (ADR-0004, addendum: địa chỉ do code nhận diện).
- **Cấu hình:** dữ liệu mô tả một Biến thể: bước nào bật, tham số từng bước, ngân sách N. Biến thể của bảng ablation là cấu hình **có tên**, không phải nhánh code. Cấu hình có mã băm ổn định. Giá trị khởi đầu (N = 10, pool hybrid 20 mỗi nguồn, RRF k = 60, trần S1 4 / S3a 2 / S2 3, trần cấu trúc ⌊N/2⌋) nằm trong cấu hình, không hard-code ở từng bước.
- **Bằng chứng:** danh sách có thứ tự đúng N chunk khi còn đủ ứng viên; mỗi chunk có ID chunk, provision, địa chỉ pháp lý hiển thị, văn bản nguyên văn, trạng thái, `via`, nhãn bước đã đề xuất và hạng; danh sách Ghi chú hiệu lực (rỗng ở ticket này, ticket 14 điền); cờ chế độ hạn chế (ticket 11); vết (mã Bản corpus, tên Biến thể, mã băm cấu hình, kết quả từng bước).
- **Vòng đời:** dựng **một lần** lúc khởi động từ artifact của Bản corpus (ticket 02), không phụ thuộc PG, gọi đồng bộ.

Harness gọi bộ truy hồi cho B0, vẫn tính metric theo **đơn vị cũ** (đổi đơn vị là việc của ticket 09) nên số B0 phải giữ nguyên. Ticket này cũng dựng **fixture nhỏ** dùng chung (vài văn bản trích dạng artifact thật); các ticket 13, 14, 15 **mở rộng** fixture này cho ca của mình, không tự dựng fixture riêng.

**Đọc trước:** [spec](../spec.md) (mục Điểm vào truy hồi; Testing Decisions), ADR-0018, ADR-0019, ADR-0005, `CONTEXT.md` (Bằng chứng, Ngân sách bằng chứng, Biến thể, Câu hỏi con).

**Chạy trên:** Ubuntu (dense tắt, không GPU, không Qdrant); chỉ chạy test nhắm đích.

**Blocked by:** 01 (Chuyển phép ghép truy hồi từ script đo vào thư viện), 02 (Tệp chunk sẵn sàng index).

**Status:** ready-for-agent

- [ ] Giao diện đúng như mô tả; truy vấn một phần cho kết quả giống truy vấn đơn; không có trường địa chỉ pháp lý trong truy vấn.
- [ ] B0 là cấu hình có tên; mã băm cấu hình ổn định giữa các lần chạy và giữa các tiến trình (test); cấu hình có tên cho đúng danh sách bước của biến thể.
- [ ] Dựng một lần lúc khởi động; gọi lặp lại không dựng lại chỉ mục; không có truy vấn PG khi truy hồi (test bằng cách chạy không có PG).
- [ ] Test hành vi trên fixture (dense tắt): Bằng chứng đúng N chunk khi đủ ứng viên; thiếu ứng viên thì trả ít hơn mà không lỗi; mỗi chunk có nhãn bước và hạng; chunk mang văn bản nguyên văn, trạng thái và `via`.
- [ ] Fixture gồm ít nhất ba văn bản trích, ít nhất 2×N chunk, và một văn bản có ID mang hậu tố `#pN`; ghi rõ trong ticket nào mở rộng thêm ca nào.
- [ ] Harness gọi bộ truy hồi cho B0, in mã Bản corpus, tên Biến thể và mã băm cấu hình; số B0 trên dev set hợp nhất **khớp số trước**: R@5 .3150 / R@10 .4173 / MRR .2142 / nDCG@10 .2621 (lệnh ở ticket 01); bảng trước/sau trong `## Comments`.
- [ ] Test dense-tắt trên Bản corpus chốt (ví dụ parity B0) **không** gắn `integration` và chạy được nhắm đích trên Ubuntu; chỉ test cần dense, rerank hoặc Qdrant mới gắn `integration` (quy tắc chốt 08/10/2026).
- [ ] `ruff check` sạch; test nhắm đích xanh trên Ubuntu.
