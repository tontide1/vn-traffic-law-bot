# 03: Kiểm mẫu giả định "bản hợp nhất đã gồm nội dung sửa đổi" (nghiên cứu)

**What to build:** Bước Hiệu lực (S3a, ticket 14) dựa trên một giả định chưa đối chiếu từng chữ: với chunk `bi_sua_doi` mà nội dung sửa đổi (`via`) **đã nằm trong chính bản hợp nhất** chứa nó (209 chunk, nhóm "G1" trong spec), chữ của bản hợp nhất đã là chữ sau sửa đổi, nên Bằng chứng chỉ cần một Ghi chú hiệu lực, không cần thêm chunk. (209 chunk còn lại, nhóm "G2", có văn bản sửa đổi riêng nằm trong index và được xử lý khác.) Ticket này đối chiếu giả định với dữ liệu thật và kết luận có phải chỉnh quy tắc S3a hay không. **Không sửa code truy hồi.**

Rủi ro cần soi riêng: sửa đổi có hiệu lực **sau** ngày của bản hợp nhất (khoảng 6 dòng hiệu lực 2027–2029 ở Bản corpus chốt, trạng thái vẫn "còn hiệu lực"), và sửa đổi một phần mà chunk mang cả phần cũ lẫn phần mới.

**Đọc trước:** [spec](../spec.md) (mục Hiệu lực và Ghi chú hiệu lực; Rủi ro số 1), ADR-0002, ADR-0018, `CONTEXT.md` (Provision sửa đổi, Trạng thái hiệu lực).

**Chạy trên:** Ubuntu (đọc dữ liệu, không nặng). Nếu dùng subagent từ Claude Code thì chỉ `haiku` với `effort: high` (CLAUDE.md).

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [ ] Tái hiện phân nhóm 418 chunk `bi_sua_doi` thành 209 (có văn bản sửa đổi riêng trong index) + 209 (`via` nằm trong bản hợp nhất) từ dữ liệu của Bản corpus chốt; nếu số khác thì ghi số thật và nguyên nhân trước khi làm tiếp.
- [ ] Quét tự động toàn bộ nhóm "`via` trong bản hợp nhất": tỉ lệ chunk mà con số pháp lý và cụm then chốt của nội dung sửa đổi có mặt trong chữ chunk; liệt kê mọi ca không khớp.
- [ ] Đọc tay một mẫu có seed (≥ 30 chunk, phủ nhiều bản hợp nhất khác nhau) cộng **mọi** ca lệch của bước quét; mỗi ca ghi chunk ID, nội dung sửa đổi, đoạn chữ hợp nhất tương ứng, phán quyết (đã phản ánh / chưa / không xác định được).
- [ ] Nhóm sửa đổi có hiệu lực sau ngày bản hợp nhất được tách ra báo riêng.
- [ ] Kết luận trong `## Comments`: giả định đúng đến mức nào; quy tắc S3a "chỉ Ghi chú" giữ nguyên hay cần coi một số ca như nhóm G2. Nếu đề xuất đổi quy tắc thì ghi đề xuất sửa spec/ADR, **không tự sửa**; chủ dự án xem các ca lệch.
- [ ] Kiến trúc sư kiểm độc lập ít nhất 5 ca của mẫu trước khi nhận kết luận (không tin báo cáo của subagent).
