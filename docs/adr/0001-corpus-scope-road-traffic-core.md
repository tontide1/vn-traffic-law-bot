---
status: accepted
date: 2026-10-05
---

# Corpus chỉ gồm lõi văn bản giao thông đường bộ trung ương

Corpus v1 chỉ gồm: Luật 35/2024/QH15 và 36/2024/QH15; Nghị định 151, 158, 165, 168/2024/NĐ-CP, 94/2026/NĐ-CP (thay 160/2024/NĐ-CP đã bị bãi bỏ từ 01/07/2026) và 336/2025/NĐ-CP (xử phạt trong hoạt động đường bộ), cùng các văn bản sửa đổi của chúng; khoảng 10–15 Thông tư chọn theo nhóm câu hỏi người dùng (GPLX, đăng ký xe, đăng kiểm, sức khỏe người lái, báo hiệu đường bộ, tốc độ, tai nạn giao thông, tuần tra kiểm soát, vận tải); và hai VBHN 49/VBHN-VPQH, 55/VBHN-VPQH. Corpus nhỏ thì kiểm soát được chất lượng parse và gold set trong thời hạn freeze, mà vẫn đủ phức tạp (phân cấp, sửa đổi, tham chiếu chéo) để trả lời các câu hỏi nghiên cứu.

## Considered Options

- **1.500–2.500 văn bản** dựng bằng seed + closure quan hệ (ADR-0011/0012 của VinaLawRAG): bị loại, vì không thể parse, kiểm chứng và gán nhãn trong 26 ngày.
- **Corpus 328k chunk của UIT-DSC-2026**: bị loại, vì đa lĩnh vực và chunk theo cửa sổ 256 từ, không có địa chỉ pháp lý.

## Consequences

- Ngoài phạm vi: hàng không, đường sắt, đường thủy, hàng hải, văn bản địa phương, công văn, bản án, án lệ, nội dung blog/FAQ.
- Corpus chỉ gồm văn bản **đang có hiệu lực** tại ngày build. Văn bản đã ban hành nhưng chưa có hiệu lực (ví dụ Luật 24/2026/QH16, hiệu lực 01/03/2027) chưa được ingest; phải build lại corpus khi chúng có hiệu lực.
- Danh sách văn bản cụ thể nằm ở `docs/corpus/candidates.md` và phải được kiểm chứng trên vbpl.vn trước khi ingest.
- Ưu tiên nguồn HTML/DOCX từ vbpl.vn; PDF chỉ là phương án dự phòng.
