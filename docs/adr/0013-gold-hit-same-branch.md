---
status: accepted
date: 2026-10-05
---

# Một chunk trúng gold provision khi cùng nhánh trong cây cấu trúc

Chunk được tách thích ứng (ADR-0003), nên provision của chunk thường không trùng khớp với gold provision. Khi tính Recall@k, MRR và nDCG, một chunk được coi là trúng một gold provision nếu provision của chunk là chính gold provision, là tổ tiên của nó (chunk chứa gold), hoặc là con cháu của nó (chunk nằm trong gold). Với câu hỏi có nhiều gold provision, Recall là tỷ lệ gold provision được trúng.

## Considered Options

- **Chỉ trúng khi trùng khớp**: bị loại, vì một gold Khoản dài bị tách thành các chunk Điểm sẽ không bao giờ trúng.
- **Chỉ trúng khi chunk là gold hoặc tổ tiên của gold**: bị loại vì cùng lý do trên.

## Consequences

- Một chunk ở mức Điều chứa nhiều Khoản vẫn được tính trúng; chunk chỉ ở mức Điều khi Điều đủ ngắn để không bị tách, nên độ "rộng" của một lần trúng có giới hạn.
- Mọi con số trong báo cáo đồ án phụ thuộc quy tắc này; đổi quy tắc thì phải chạy lại toàn bộ bảng ablation.
- **Addendum 12/10/2026:** gold bị bãi bỏ toàn bộ nên không chunk nào cùng nhánh trong index (ví dụ `151/2024/NĐ-CP:Điều18`) là gold **không thể trúng**, không phải lỗi retriever. Các câu như vậy ở lại trong gold set nhưng **loại khỏi mẫu số Recall/MRR/nDCG** và được đo riêng bằng Ghi chú hiệu lực S3a (đã bị bãi bỏ bởi …). Danh sách lấy từ cùng phép kiểm với `unretrievable_golds` (`scripts/eval_retrieval.py`); gold set nháp hiện có 5 câu (55, 56, 96, 97, 98).
