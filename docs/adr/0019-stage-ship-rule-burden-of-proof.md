---
status: accepted
date: 2026-10-08
---

# Một bước truy hồi chỉ được bật trong sản phẩm khi có bằng chứng tăng, đăng ký trước; bước vì đúng đắn đo bằng test tất định

Mặc định mọi bước vượt trên baseline hybrid (tra theo địa chỉ, mở rộng tham chiếu, rerank R1–R3, chuẩn hoá truy vấn) đều **tắt** trong sản phẩm. Một bước được bật khi, trên **dev set** (không dùng gold, ADR-0009): (1) trên tầng câu hỏi mà bước đó nhắm tới (tra theo địa chỉ → câu nêu địa chỉ; mở rộng tham chiếu → lớp L3; chuẩn hoá truy vấn → nhóm 0-hit), cận dưới khoảng tin cậy 95% (paired bootstrap) của hiệu so với bước liền trước lớn hơn 0 ở Recall@N hoặc MRR; (2) trên toàn dev set khoảng tin cậy của hiệu không nằm hoàn toàn dưới 0; (3) độ trễ p50/p95 và chi phí được ghi lại. Bước vì đúng đắn (không trích provision đã bãi bỏ, ghi chú khi bị sửa đổi hoặc chưa có hiệu lực) không xét theo Recall mà theo test tất định. Kết quả âm vẫn được báo cáo ở RQ1/RQ2; bước không qua quy tắc chỉ tắt trong sản phẩm, không bị xoá khỏi bảng ablation.

## Considered Options

- **Bật nếu không có bằng chứng hại**: bị loại vì với cỡ mẫu 100–190 câu, khoảng tin cậy của hiệu thường rộng ±3–5 điểm, nên một bước chỉ cho +0,3…+3,2 điểm không có ý nghĩa thống kê (mở rộng tham chiếu, đo sơ bộ 08/10/2026) vẫn qua, tức thêm phức tạp mà không có lợi đo được.
- **Bật hết S1–S3 vì là luận điểm của đồ án**: bị loại vì sản phẩm không được ship thứ đã biết là làm hại: S1 nhồi cả Điều từng làm R@5 tụt 0,786 → 0,357 (p=0,016).
- **Chọn cấu hình tốt nhất trên dev set theo nDCG@10**: bị loại vì không tách được đóng góp từng bước, trái mục tiêu RQ1/RQ2.

## Consequences

- Quy tắc được đăng ký trước khi có số đo hybrid của các bước; không đổi sau khi thấy kết quả.
- Tune tham số của một bước chạy trên dev set; gold chạy một lần cho cấu hình đã chọn (ADR-0009).
- Tầng câu hỏi mà một bước nhắm tới có thể rất nhỏ (gold nháp: 13 câu nêu địa chỉ, 10 câu 0-hit; dev set chưa có tầng 0-hit): cần mở rộng dev set của tầng đó, không nới quy tắc.
