# 10: Khởi động an toàn: so mã Bản corpus giữa artifact, Qdrant và PG

**What to build:** Khi khởi động, bộ truy hồi so **mã Bản corpus** của ba nguồn: artifact (tệp chunk và provision), payload các điểm trong Qdrant, và PG. Lệch thì **từ chối chạy** với thông báo nêu cả ba mã; có cờ dev cho phép bỏ qua (kèm cảnh báo to). Mục đích: không bao giờ trả trích dẫn sai địa chỉ mà không ai biết vì Qdrant, PG và artifact thuộc ba lần build khác nhau. Lỗi dữ liệu (thiếu artifact, thiếu tệp chunk) cũng phải báo to và rõ lúc khởi động thay vì trả kết quả sai.

Một nguồn **không truy cập được** (Qdrant hoặc PG đang tắt) khác với một nguồn **lệch mã** (chủ dự án chốt 08/10/2026): không truy cập được thì ghi cảnh báo và vết, **không** từ chối khởi động; Qdrant tắt thì bộ truy hồi vào chế độ hạn chế (ticket 11). Chỉ lệch mã mới từ chối.

**Đọc trước:** [spec](../spec.md) (mục Dữ liệu lúc chạy; user story 30, 41, 54), ADR-0008 (addendum artifact), ADR-0009 (mã Bản corpus), Comments của P1-19 và P1-20 (payload Qdrant và bảng PG đều mang mã Bản corpus).

**Chạy trên:** Ubuntu cho phần so sánh (ba nguồn giả); Arch cho test `integration` với Qdrant và PG thật. Chỉ chạy test nhắm đích trên Ubuntu.

**Blocked by:** 02 (Tệp chunk sẵn sàng index), 09 (Thêm dense và RRF).

**Status:** ready-for-agent

- [ ] Ba mã trùng thì khởi động bình thường; mã được ghi vào vết của mọi Bằng chứng.
- [ ] Lệch ở bất kỳ nguồn nào thì từ chối khởi động; thông báo nêu mã của cả ba nguồn và nguồn nào lệch (test với ba nguồn giả, chạy được không cần dịch vụ).
- [ ] Collection Qdrant chứa lẫn điểm của hai Bản corpus, hoặc số điểm khác số chunk của tệp chunk, bị phát hiện là lệch.
- [ ] Cờ dev cho phép bỏ qua kiểm tra và in cảnh báo rõ; mặc định không bật.
- [ ] Nguồn không truy cập được: ghi cảnh báo và đánh dấu "kiểm chưa đủ" trong vết, không từ chối; test với Qdrant giả bị ngắt (quyết định ở trên).
- [ ] Thiếu artifact hoặc thiếu tệp chunk: báo lỗi nêu rõ tệp thiếu và cách dựng lại, không trả kết quả.
- [ ] Test `integration` trên Arch với Qdrant và PG thật cho kết quả khớp `2026-10-08@bfc575b04422`; `ruff check` sạch.
