# 01: Tải file nguồn cho 19 đơn vị index v1

**What to build:** Repo có đủ file nguồn cho cả 19 đơn vị index trong `docs/corpus/candidates.md` § "Đơn vị index v1", kể cả các văn bản ở cột **+P**, để parser ở P1 chạy được mà không phải lên mạng. Mỗi file truy được về nguồn chính thống và ngày tải.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] Với mỗi văn bản: tải bản text (HTML toàn văn hoặc DOC/DOCX) nếu có, ưu tiên vbpl.vn (ADR-0001), kèm bản PDF Công báo/VBHN nếu có. Mọi file đều được commit (ADR-0010)
- [ ] Một file manifest liệt kê từng file: số hiệu (VBHN kèm ngày), đơn vị index số mấy, URL nguồn, ngày tải, định dạng
- [ ] Mỗi file được đối chiếu số hiệu và ngày trong header với `candidates.md`, vì số hiệu VBHN bị dùng lại qua các năm (`MEMORY.md`). Lệch thì không commit và ghi lại để chủ dự án xem
- [ ] Chốt các ô ❓ của bảng đơn vị index (41/VBHN-BCA; 24/2026/TT-BXD; 37/2026/TT-BCA có sửa 47/2024 không) bằng nội dung file tải về, cập nhật `candidates.md`
- [ ] Ghi nhận cấu trúc thật cho câu hỏi đang treo: văn bản nào có Phụ lục, QCVN kèm 51/2024/TT-BGTVT đánh số thế nào. Chỉ mô tả, chưa quyết cách tách provision
- [ ] Văn bản nào chỉ có PDF thì ghi rõ trong manifest để quyết ở P1 (ADR-0010)

Cần trình duyệt headless (vbpl.vn render bằng JavaScript). Việc nhẹ, chạy được trên máy Ubuntu. Chủ dự án kiểm thử ngẫu nhiên trước khi đánh dấu xong.
