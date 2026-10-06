---
status: proposed
date: 2026-10-07
---

# Bảng trích bằng model vision (`annex_extracted`) được index nhưng không trích dẫn như nguyên văn

Pilot P1-08 (07/10/2026, ticket 08): 6 bảng của 74/2026/VBHN-TT-BXD, 27/VBHN-BXD và 58/VBHN-BXD,
6 lượt gọi `opencode-go/muse-spark-1.3-contributor#xhigh`, 7–93 giây/lượt, 100% số liệu khớp text layer
nguồn, không có số bịa, cả 6 artifact `auto_check: pass`. Quy ước "một unit = mọi trang bảng vắt qua,
gửi trong một lượt" là bắt buộc: tách trang làm mất tiêu đề cột (`[?]`).

**Đề xuất (chờ chủ dự án xác nhận):** index node `annex_extracted` vào BM25/Qdrant v1, nhưng

- mỗi node giữ `extracted_by`, `source_pages`, `auto_check`; chỉ index node `pass`, node
  `needs-review` không index;
- không bao giờ trích dẫn như nguyên văn: UI trích dẫn phải hiển thị nhãn "bảng trích bằng model"
  kèm ảnh trang gốc (việc của P4), vì nội dung đã qua model chứ không phải chữ trong nguồn.

## Considered Options

- **Bỏ `annex_extracted` khỏi v1, chỉ dùng provision**: bị loại, vì bảng tốc độ/khoảng cách (74-VBHN
  Điều 6, 11) và khung chương trình tập huấn (58/VBHN-BXD Điều 12) là nội dung trả lời chính cho câu hỏi
  dạng "tốc độ tối đa", "học bao nhiêu giờ", mà parser provision không biểu diễn được bảng.
- **Chỉ dùng text layer (`pdftotext -layout`) làm nguồn cho bảng**: bị loại, vì text layer cắt cụt nhãn
  hàng và làm mất liên hệ số ↔ nhãn (bằng chứng: 27/VBHN-BXD trang 6, `pdftotext` chỉ còn
  "xe trên sân tập lái của 01" cho cả một hàng dài).
- **OCR truyền thống (tesseract)**: bị loại từ trước ở ticket 08, chủ dự án chốt dùng model vision.

## Consequences

- Nguồn đổi (VBHN mới, tái bản Công báo) thì phải chạy lại và so `auto_check` trước khi index lại.
- Kiểm tự động hiện chỉ bắt số bịa/số sai, **không** bắt lỗi gán sai cột; bảng có cấu trúc gộp ô phức tạp
  vẫn cần người đọc đối chiếu trước khi coi là chuẩn.
- Nếu sau này có parser bảng tốt hơn, thay nguồn nhưng giữ nguyên nhãn `kind` để phân biệt với provision gốc.
