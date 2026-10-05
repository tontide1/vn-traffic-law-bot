---
status: accepted
date: 2026-10-05
---

# Retrieval tất định; mô hình ngôn ngữ chỉ phân tích câu hỏi và viết câu trả lời

Mỗi câu hỏi tốn đúng hai lần gọi mô hình ngôn ngữ. Lần một là analyzer, trả JSON theo schema gồm: ý định, câu hỏi viết lại thành câu độc lập, địa chỉ pháp lý được nhắc tới, loại phương tiện và các câu hỏi con. Lần hai là generator, trả lời có trích dẫn. Việc chọn bằng chứng do code tất định đảm nhận: tra theo cấu trúc, BM25, dense, RRF, lọc trạng thái hiệu lực và loại phương tiện, mở rộng theo tham chiếu chéo, rerank. Sau đó kiểm tra trích dẫn chạy bằng code; nếu không đạt thì sinh lại một lần, vẫn không đạt thì trả lời kèm cảnh báo. Cách này giúp hành vi đo được, lặp lại được, rẻ, và dễ cô lập từng thành phần khi làm ablation.

## Considered Options

- **Nhiều agent chuyên biệt** (orchestrator → knowledge → analyst/sanction/admin → validator, như Agentic-RAG-Traffic-Law): bị loại, vì tốn nhiều lần gọi LLM, khó đo và sai số lan truyền giữa các bước.
- **Validator hoặc recovery planner dùng LLM**: bị loại, vì kiểm tra trích dẫn tất định đã bắt được lỗi chính (con số không khớp bằng chứng) với chi phí bằng 0.
- **Web search fallback**: không có trong v1, để giữ khả năng tái lập kết quả đo.

## Consequences

- Câu hỏi thiếu loại phương tiện thì trả lời theo từng loại phương tiện, không hỏi lại người dùng.
- Hội thoại nhiều lượt: analyzer nhận 6 lượt gần nhất để viết lại câu hỏi thành câu độc lập.
