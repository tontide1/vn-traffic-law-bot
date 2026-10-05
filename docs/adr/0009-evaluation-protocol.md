---
status: accepted
date: 2026-10-05
---

# Giao thức đánh giá: gold set khóa, dev set tổng hợp, chống rò rỉ khi fine-tune

Gold set gồm 100 câu: mô hình ngôn ngữ viết nháp, chủ dự án duyệt và viết lại theo cách người dùng thật hỏi. Gold set được khóa và chỉ dùng để báo cáo. Mọi việc tinh chỉnh (số ứng viên, hằng số RRF, prompt) đều chạy trên dev set tổng hợp. Các biến thể được so sánh bằng paired bootstrap, vì với 100 câu thì khoảng tin cậy 95% của từng con số riêng lẻ rộng khoảng ±7–10 điểm.

## Consequences

- Dữ liệu fine-tune reranker (RQ2) do mô hình ngôn ngữ sinh. Phải loại các câu train gần trùng với câu trong gold set (theo độ tương đồng embedding), và không được sinh dữ liệu train từ chính câu hỏi trong gold set.
- Chênh lệch dưới khoảng 5 điểm nhiều khả năng không có ý nghĩa thống kê. Báo cáo phải ghi rõ khoảng tin cậy.
- Dev set v1 nhỏ, khoảng 100 câu: khoảng 80 câu L1–L2, mỗi câu do mô hình ngôn ngữ viết từ một provision chọn ngẫu nhiên (phân tầng theo văn bản) và lấy chính provision đó làm gold; khoảng 20 câu L3 sinh từ cặp provision có liên quan. Dev set cũng phải qua bộ lọc gần trùng với gold set như dữ liệu fine-tune, nếu không việc tune sẽ ngầm overfit vào gold set. Mở rộng dev set khi kết quả tune bị nhiễu hoặc sau freeze. Gold set giữ nguyên 100 câu.
- Mọi con số trong báo cáo chạy trên một bản corpus đã khoá. Mã bản corpus (ngày build + git commit) được ghi vào artifact, trace và mọi file kết quả đo.
