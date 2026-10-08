---
status: accepted
date: 2026-10-08
---

# Mọi biến thể được so ở cùng ngân sách bằng chứng N chunk; bước cấu trúc thay chỗ, không cộng thêm

Bằng chứng gửi cho mô hình ngôn ngữ gồm tối đa N chunk (ngân sách bằng chứng). Khi so các biến thể trong bảng ablation (ADR-0009), mọi biến thể đều xuất đúng N chunk và Recall@N, MRR, nDCG được tính trên danh sách đó. Các bước cấu trúc (tra theo địa chỉ, ưu tiên provision sửa đổi, mở rộng tham chiếu) **thay chỗ** các ứng viên điểm thấp nhất của B2 chứ không cộng thêm; ô nào một bước không lấp được thì trả lại ứng viên kế tiếp, nên danh sách cuối luôn đủ N khi còn ứng viên. Lý do: một bước cộng thêm luôn tăng Recall chỉ vì có nhiều chunk hơn, không chứng minh được nó "hiểu cấu trúc"; N cũng là ngân sách thật của sản phẩm (token, độ trễ, chi phí) vì mô hình ngôn ngữ chỉ đọc N chunk.

## Considered Options

- **Cộng thêm e chunk rồi so với baseline cũng lấy N+e chunk**: bị loại làm phép đo chính, vì mỗi hàng ablation có ngân sách riêng nên khó so; chỉ giữ làm phân tích phụ.
- **Cộng thêm, báo cáo riêng Recall@N và Recall@(N+e)**: bị loại vì không tách được "hiểu cấu trúc" khỏi "lấy nhiều chunk hơn". Đo sơ bộ (BM25, 08/10/2026): trên gold nháp, ở cùng ngân sách chunk, BM25 lấy sâu hơn cứu gold ngang hoặc hơn mở rộng tham chiếu khi dùng từ 3 hạt giống trở lên.
- **Danh sách "tối đa N" (co lại khi bước không đủ chunk)**: bị loại vì đo sơ bộ cho kết quả âm trên gold nháp (−2,5 đến 0,0 điểm Recall@10), trong khi bản bù đủ N cho +0,3 đến +3,2 điểm trên 189 câu.

## Consequences

- N và trần chunk của từng bước cấu trúc được tune trên dev set (ADR-0009).
- Mỗi chunk trong bằng chứng mang nhãn bước đã đề xuất và hạng, để harness quy kết quả về từng bước.
- Ngân sách tính bằng số chunk, không bằng token. Nếu sau này đổi trần chunk (ví dụ 1024) thì phải so theo token và mint Bản corpus mới.
- Ghi chú hiệu lực đi kèm bằng chứng không chiếm ô trong N.
