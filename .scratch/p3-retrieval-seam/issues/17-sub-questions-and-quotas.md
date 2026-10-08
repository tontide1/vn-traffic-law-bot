# 17: Câu hỏi con và hạn mức trong Bằng chứng

**What to build:** Câu hỏi ghép (phạt tiền kèm trừ điểm, hai hành vi) hiện bị một vế lấn mất chỗ của vế kia. Bộ truy hồi nhận **1..n phần** (Câu hỏi con); mỗi phần chạy hybrid (và rerank nếu có) **riêng**; bước gộp lấy theo **hạn mức mỗi phần** và khử trùng theo chunk trong cùng N; các bước cấu trúc (S1, S3a, S2) áp trên danh sách đã gộp. Một phần chính là pipeline đơn nên số đo cũ giữ nguyên. Hạn mức khởi đầu chia đều N cho các phần, ô một phần không dùng hết được phần khác dùng (luôn đủ N); giá trị tune trên dev set ở ticket 18 (giả định khởi đầu, ghi lại nếu đổi).

Harness phải truyền được các phần: dòng dev set có thể mang danh sách câu thành phần (ticket 05 sinh chúng) và harness đưa chúng làm Câu hỏi con thay cho analyzer (chủ đề 2, chưa có). Câu ghép chưa tách (một phần) là baseline.

**Đọc trước:** [spec](../spec.md) (mục Câu hỏi con; user story 6), ADR-0004 (hạn mức Câu hỏi con), ADR-0018, `CONTEXT.md` (Câu hỏi con).

**Chạy trên:** Ubuntu (fixture, dense tắt); chỉ chạy test nhắm đích. Số đo trên tầng câu ghép do ticket 18 làm trên Arch.

**Blocked by:** 13 (Tra theo địa chỉ mức chunk và phân bổ ô).

**Status:** ready-for-agent

- [ ] Truy vấn nhận 1..n phần; mỗi phần chạy pipeline riêng; hạn mức mỗi phần nằm trong cấu hình.
- [ ] Một phần cho kết quả **y hệt** truy vấn đơn (test so Bằng chứng từng chunk và hạng).
- [ ] Khử trùng theo chunk trong cùng N; ô một phần không dùng hết được phần khác dùng; Bằng chứng vẫn đúng N khi còn ứng viên.
- [ ] Test fixture (mở rộng fixture dùng chung): hai phần có gold ở hai văn bản khác nhau, mỗi phần có ít nhất số chunk bằng hạn mức khi đủ ứng viên; so với gộp thành một câu thì có ca một vế lấn vế kia (ghi lại ca chứng minh).
- [ ] Các bước cấu trúc áp trên danh sách đã gộp, vẫn tuân trần ⌊N/2⌋ và ưu tiên S1 > S3a > S2 (test kết hợp S1 và hai phần).
- [ ] Harness đọc danh sách câu thành phần của một dòng dev set và truyền làm Câu hỏi con; câu không có danh sách chạy như một phần (test với tệp nhỏ tự dựng; không phụ thuộc tệp của ticket 05).
- [ ] `ruff check` sạch.
