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
