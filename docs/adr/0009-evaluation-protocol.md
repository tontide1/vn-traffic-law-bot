---
status: accepted
date: 2026-10-05
---

# Giao thức đánh giá: gold set khóa, dev set tổng hợp, chống rò rỉ khi fine-tune

Gold set gồm 100 câu: mô hình ngôn ngữ viết nháp, chủ dự án duyệt và viết lại theo cách người dùng thật hỏi. Gold set được khóa và chỉ dùng để báo cáo. Mọi việc tinh chỉnh (số ứng viên, hằng số RRF, prompt) đều chạy trên dev set tổng hợp. Các biến thể được so sánh bằng paired bootstrap, vì với 100 câu thì khoảng tin cậy 95% của từng con số riêng lẻ rộng khoảng ±7–10 điểm.

## Consequences

- Dữ liệu fine-tune reranker (RQ2) do mô hình ngôn ngữ sinh. Phải loại các câu train gần trùng với câu trong gold set (theo độ tương đồng embedding), và không được sinh dữ liệu train từ chính câu hỏi trong gold set.
- Chênh lệch dưới khoảng 5 điểm nhiều khả năng không có ý nghĩa thống kê. Báo cáo phải ghi rõ khoảng tin cậy.
