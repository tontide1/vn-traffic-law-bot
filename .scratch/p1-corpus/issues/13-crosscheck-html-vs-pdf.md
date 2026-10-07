# 13: Đối chiếu HTML với PDF cho 11 văn bản (cổng làm sạch)

**What to build:** Với 11 văn bản có đủ hai nguồn độc lập (HTML vbpl và PDF Công báo): 168, 336, 184, 236, 238, 94/2026, 105/2026, 12/2025 (PDF 2 phần), 13/2025 (PDF 2 phần), 65/2024, 72/2024, parse cả hai nguồn bằng cùng parser đã làm sạch (ADR-0017), rồi so **từng provision theo ID**. Đây là cách phát hiện lỗi parser và lỗi làm sạch đáng tin nhất mà không cần ai đọc tay.

Phân loại mọi khác biệt: lỗi parser, lỗi HTML của vbpl (như "đ)" thay "d)" ở NĐ 168, manifest mục 7), lỗi lớp text PDF, khác biệt hợp lệ giữa hai bản. **Mọi khác biệt về con số pháp lý** (tiền, điểm trừ, thời hạn, số hiệu) phải được giải thích trong manifest; khác biệt chữ còn lại được ghi lại. Nếu parser PDF không hợp PDF của văn bản sửa đổi hoặc Thông tư thường thì **hạ cổng** xuống so sánh cấp Điều/Khoản/Điểm (số lượng, số hiệu, con số), không dừng ticket; ghi rõ lý do hạ.

**Việc nặng: chỉ chạy trên máy Arch** (AGENTS.md). Agent trên Ubuntu viết công cụ và test bằng fixture nhỏ; bạn chạy lệnh đủ một lần trên Arch (hoặc chuyển pane sang Arch).

**Đọc trước:** `.scratch/p1-corpus/spec.md`, ADR-0017 (mục "Cổng kiểm chứng"), `docs/corpus/manifest.md` (errata), `MEMORY.md`.

**Blocked by:** 11.

**Status:** ready-for-agent

- [ ] Công cụ đối chiếu chạy được trên từng văn bản và xuất báo cáo: provision chỉ có ở một nguồn, provision khác nội dung (sau chuẩn hoá khoảng trắng và dấu câu), kèm đoạn khác
- [ ] Báo cáo chạy trên Arch cho cả 11 văn bản được đính vào `## Comments`
- [ ] Mọi khác biệt về con số pháp lý được giải thích trong manifest (kèm tham chiếu ảnh trang PDF nếu cần); không còn khác biệt số chưa giải thích
- [ ] Mỗi lỗi parser phát hiện được mở thành ticket mới hoặc sửa ngay nếu nhỏ; mỗi lỗi nguồn (vbpl) được ghi errata có đối chiếu
- [ ] Nếu cổng bị hạ cho văn bản nào, ghi văn bản và lý do
- [ ] Công cụ tái chạy được cho Bản corpus sau này; test của công cụ chạy được trên Ubuntu bằng fixture nhỏ; `ruff check` sạch

## Comments
