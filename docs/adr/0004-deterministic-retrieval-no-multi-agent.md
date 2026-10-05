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
- Hội thoại nhiều lượt: analyzer nhận 6 lượt gần nhất để viết lại câu hỏi thành câu độc lập. Với tài khoản, các lượt lấy từ PG; với guest, frontend gửi kèm và server không lưu.
- Retrieval dùng câu hỏi do analyzer viết lại: câu độc lập, có dấu, dùng thuật ngữ pháp lý (ví dụ "mũ bảo hiểm" thay cho "nón bảo hiểm"). Dùng câu hỏi gốc, hoặc gộp ứng viên của cả hai, là cờ trong config để đo trên dev set, vì repo 2 từng thấy query rewrite làm giảm Recall.
- Tên thường gọi: analyzer chỉ trích ra chuỗi tên; một bảng viết tay trong git ánh xạ tên sang số hiệu (một tên có thể ứng với nhiều văn bản). Tên trỏ tới văn bản đã hết hiệu lực (ví dụ NĐ 100/2019) thì câu trả lời ghi rõ văn bản thay thế, còn truy hồi chạy theo nội dung câu hỏi. Địa chỉ pháp lý không kèm số hiệu thì tra trên mọi văn bản.
- Ý định có ba giá trị: hỏi luật; xã giao (chào hỏi, cảm ơn: trả câu mẫu cố định, không truy hồi, không gọi generator); ngoài phạm vi (từ chối). Việc tra theo cấu trúc được kích hoạt khi câu hỏi có địa chỉ pháp lý, không phụ thuộc ý định.
- Câu hỏi con: mỗi câu hỏi con được truy hồi riêng và có hạn mức chỗ riêng trong bằng chứng, để câu này không lấn mất chỗ của câu khác; bằng chứng là hợp các phần. Câu hỏi đơn có danh sách câu hỏi con rỗng. Hạn mức và tổng số chunk trong bằng chứng được tune trên dev set.
- Câu trả lời theo khuôn: Kết luận (1–2 câu, có con số pháp lý và trích dẫn), rồi Chi tiết (tách theo loại phương tiện khi câu hỏi không nêu). Phần Căn cứ và câu miễn trừ do UI render từ danh sách trích dẫn; mô hình ngôn ngữ không viết hai phần này, nên không bịa được địa chỉ pháp lý. Con số pháp lý phải được chép nguyên văn để kiểm tra trích dẫn so khớp được.
- Từ chối: câu hỏi mà analyzer gắn ý định "ngoài phạm vi" (khác lĩnh vực, hoặc ngoài corpus theo ADR-0001) bị từ chối ngay, không truy hồi; khi bằng chứng không đủ, generator trả lời "không tìm thấy căn cứ". v1 không dùng ngưỡng điểm reranker để từ chối, vì profile `cpu` không có reranker và ngưỡng phải tune trên dev set.
