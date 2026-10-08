# 11: Chế độ hạn chế khi dense không dùng được

**What to build:** Khi dense (Qdrant hoặc mô hình nhúng) không dùng được ở một lần gọi, bộ truy hồi **hạ cấp thay vì lỗi**: trả Bằng chứng từ BM25 (cộng các bước cấu trúc khi chúng đã có, ticket 13–15), kèm **cờ chế độ hạn chế** và lý do trong vết. Hạ cấp theo từng lần gọi và tự phục hồi khi dense trở lại, không cần khởi động lại. Người tự host nhờ vậy vẫn hỏi được lúc xử lý sự cố; người dùng cuối nhờ cờ này (tầng trên render) mà không hiểu thiếu kết quả là "không có quy định". Cách báo người dùng và cách generator xử lý thuộc chủ đề 2, ngoài ticket này.

Các nguyên nhân hạ cấp cần phủ: Qdrant không kết nối hoặc lỗi giữa chừng; mô hình nhúng chưa nạp hoặc lỗi nạp; máy không có extra `embed` (ví dụ profile không GPU).

**Đọc trước:** [spec](../spec.md) (mục Chế độ hạn chế; user story 12, 45, 54), ADR-0008 (profile `cpu`, `gpu`), ADR-0004.

**Chạy trên:** Ubuntu (dense giả bị lỗi; không cần GPU); chỉ chạy test nhắm đích.

**Blocked by:** 09 (Thêm dense và RRF).

**Status:** ready-for-agent

- [ ] Dense lỗi (Qdrant ngắt, mô hình không nạp, thiếu extra) thì Bằng chứng vẫn đủ N chunk từ BM25, cờ hạn chế bật, lý do ghi vào vết; không ném lỗi ra ngoài.
- [ ] Hạ cấp theo từng lần gọi: dense giả lỗi rồi hết lỗi thì lần gọi sau trở lại hybrid, không cần dựng lại bộ truy hồi (test).
- [ ] Khi dense bình thường, cờ hạn chế tắt và kết quả không đổi so với ticket 09 (test).
- [ ] Dense lỗi một nửa chừng (nhúng xong nhưng Qdrant lỗi, hoặc ngược lại) vẫn hạ cấp sạch, không để trạng thái lửng (khoá GPU được nhả).
- [ ] Cờ hạn chế và lý do nằm trong Bằng chứng và vết (test), để tầng trên dùng; ticket 13 thêm test "Tra theo địa chỉ vẫn chạy ở chế độ hạn chế".
- [ ] `ruff check` sạch; test nhắm đích xanh trên Ubuntu.
