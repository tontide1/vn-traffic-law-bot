---
status: accepted
date: 2026-10-05
---

# Retrieval tất định; mô hình ngôn ngữ chỉ phân tích câu hỏi và viết câu trả lời

Mỗi câu hỏi tốn đúng hai lần gọi mô hình ngôn ngữ. Lần một là analyzer, trả JSON theo schema gồm: ý định, câu hỏi viết lại thành câu độc lập, địa chỉ pháp lý được nhắc tới (đã bỏ khỏi schema: xem addendum 08/10/2026), loại phương tiện và các câu hỏi con. Lần hai là generator, trả lời có trích dẫn. Việc chọn bằng chứng do code tất định đảm nhận: tra theo cấu trúc, BM25, dense, RRF, lọc trạng thái hiệu lực và loại phương tiện (nay là ghi chú hiệu lực và chuẩn hoá truy vấn: xem các addendum 08/10/2026), mở rộng theo tham chiếu chéo, rerank. Sau đó kiểm tra trích dẫn chạy bằng code; nếu không đạt thì sinh lại một lần, vẫn không đạt thì trả lời kèm cảnh báo. Cách này giúp hành vi đo được, lặp lại được, rẻ, và dễ cô lập từng thành phần khi làm ablation.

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
- **Addendum 08/10/2026 (địa chỉ pháp lý):** địa chỉ pháp lý do **code** nhận diện từ câu của người dùng (câu thô; chỉ khi câu thô không cho ứng viên và có lịch sử hội thoại mới parse thêm câu viết lại), không do analyzer. JSON của analyzer **không còn trường địa chỉ pháp lý**; các trường còn lại giữ nguyên. Lý do: tra theo địa chỉ đã được đo với bộ phân tích bằng code trên câu thô, và LLM hay bịa số hiệu (MEMORY.md) nên một địa chỉ do LLM chèn vào không kiểm được từ chữ của người dùng; trích dẫn sai nghiêm trọng hơn thiếu trích dẫn.
- **Addendum 08/10/2026 (loại phương tiện):** v1 **không lọc hoặc ưu tiên theo nhãn loại phương tiện rút từ cấu trúc**: nhãn từ tiêu đề chỉ phủ 26% chunk, và gold nháp chỉ có 5/100 câu nêu loại xe đúng chữ luật nên không đo được tác dụng. Loại phương tiện được xử lý phía câu hỏi bằng bảng ánh xạ từ đời thường sang cụm luật có nguồn (một bước chuẩn hoá truy vấn, đo như một biến thể), và câu trả lời vẫn tách theo loại xe như trên. Việc dùng nhãn cấu trúc làm lớp kiểm tra trích dẫn (con số đúng nhưng sai loại xe) được xét ở pipeline trả lời.
- **Addendum 08/10/2026 (địa chỉ không kèm số hiệu):** v1 **không** tra địa chỉ không kèm số hiệu trên mọi văn bản: 0/241 câu đánh giá thuộc loại này, và tra mọi văn bản nhồi ứng viên lạc đề ("Khoản 5 Điều 27" khớp 3 provision thuộc 3 văn bản không liên quan). Trace ghi kết quả phân giải của tra theo địa chỉ để đếm tần suất thật; hướng mở rộng đầu tiên là chỉ xét provision thuộc văn bản có tiêu đề "xử phạt" khi câu có từ khoá phạt/trừ điểm.
- **Addendum 08/10/2026 (chuẩn hoá truy vấn):** ngoài câu viết lại của analyzer, truy hồi có thêm một bước chuẩn hoá tất định: bảng ánh xạ từ viết tắt hoặc từ đời thường (GPLX, CSGT, "vượt đèn đỏ", "xe máy"…) sang cụm luật, **thêm** cụm luật vào cuối câu (giữ chữ gốc, không viết lại thành câu dài). Mỗi dòng bảng ghi nguồn (ID provision chứa cụm luật), có test kiểm cụm luật xuất hiện nguyên văn trong Bản corpus, và do chủ dự án duyệt từng dòng. Mặc định tắt theo ADR-0019.
