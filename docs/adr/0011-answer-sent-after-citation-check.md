---
status: accepted
date: 2026-10-05
---

# Câu trả lời chỉ gửi sau khi qua kiểm tra trích dẫn; SSE chỉ đẩy tiến trình và bằng chứng

Kiểm tra trích dẫn (ADR-0004) cần câu trả lời đầy đủ và có thể sinh lại một lần. Nếu stream câu trả lời theo từng token, người dùng có thể đã đọc một con số pháp lý sai trước khi phép kiểm tra phát hiện ra. Vì vậy SSE (ADR-0005) chỉ đẩy các sự kiện tiến trình (phân tích, truy hồi, kiểm tra) và bằng chứng; câu trả lời được gửi một lần sau khi kiểm tra xong, kèm cảnh báo nếu vẫn không đạt.

## Considered Options

- **Stream token của lần sinh đầu; nếu kiểm tra trượt thì gửi sự kiện để UI xoá và stream lần sinh thứ hai**: bị loại, vì người dùng vẫn thấy con số sai trong chốc lát và UI phức tạp hơn.

## Consequences

- Người dùng chờ hết thời gian sinh mới thấy câu trả lời; bù lại bằng việc hiện bằng chứng ngay khi truy hồi xong.
- Không cần stream từ LiteLLM; spike LiteLLM chỉ kiểm JSON theo schema và `response_cost`.
