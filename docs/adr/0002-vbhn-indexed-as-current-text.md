---
status: accepted
date: 2026-10-05
---

# Index VBHN làm văn bản hiện hành; văn bản gốc và sửa đổi chỉ để truy xuất nguồn

Với Luật 35/2024/QH15 và 36/2024/QH15, nội dung được index để truy hồi là VBHN (49/VBHN-VPQH, 55/VBHN-VPQH). Văn bản gốc và văn bản sửa đổi vẫn được lưu trong corpus cùng quan hệ "hợp nhất"/"sửa đổi", nhưng không được index. VBHN được định danh bằng số hiệu **kèm ngày**, vì số hiệu VBHN-VPQH không chứa năm và các số bị dùng lại qua từng năm. Lý do: tự áp từng sửa đổi vào văn bản gốc theo từng provision không khả thi trong v1, còn index cả hai bản thì dễ trích dẫn trúng nội dung đã bị sửa.

## Consequences

- Vì VBHN không phải nguồn pháp lý độc lập, trích dẫn hiển thị số hiệu văn bản gốc (kèm ghi chú "theo VBHN …").
- Văn bản nào đã bị sửa đổi mà chưa có VBHN thì index văn bản gốc và văn bản sửa đổi như hai văn bản riêng, kèm quan hệ "sửa đổi".
- Trích dẫn tới một provision sửa đổi hiển thị theo địa chỉ pháp lý của provision bị sửa đổi, kèm ghi chú, ví dụ "Khoản Y Điều X NĐ 168/2024 (được sửa đổi bởi Khoản Z Điều 1 NĐ 238/2026)". ID và gold provision vẫn theo địa chỉ pháp lý của chính provision sửa đổi (ADR-0012).
- **Addendum 05/10/2026:** với những provision mà văn bản sửa đổi nêu đích danh trong điều khoản thi hành, trạng thái hiệu lực được gắn ở mức provision:
  - provision **bị bãi bỏ** thì không index;
  - provision **bị sửa đổi hoặc thay thế** thì vẫn index, gắn quan hệ tới provision mới, và retrieval ưu tiên provision mới.
  Quy tắc này áp dụng mỗi khi có một văn bản sửa đổi đang có hiệu lực mà text được index chưa bao gồm: văn bản chưa có VBHN, hoặc VBHN có ngày **trước** văn bản sửa đổi (ví dụ 14/VBHN-BCA ngày 26/04/2025 chưa gồm 105/2026/TT-BCA). Danh sách các cặp cụ thể (gồm 168 ↔ 238/2026, 151 ↔ 184/2025 + 236/2026, 65/2024 ↔ 105/2026, 79/2024 ↔ 37/2026) nằm ở `docs/corpus/candidates.md`, mục "Đơn vị index v1". Lý do: 168 là văn bản người dùng hỏi nhiều nhất, nếu index nguyên văn thì chatbot sẽ trích dẫn mức phạt đã hết hiệu lực. Quản lý phiên bản đầy đủ theo provision (dựng lại nội dung sau mỗi lần sửa đổi) vẫn để sau v1.
