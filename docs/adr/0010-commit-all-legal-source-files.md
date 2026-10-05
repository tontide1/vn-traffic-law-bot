---
status: accepted
date: 2026-10-05
---

# Commit toàn bộ file nguồn văn bản pháp luật vào git, kể cả PDF

Mọi file nguồn của các văn bản trong corpus (HTML toàn văn, DOC/DOCX, PDF Công báo/VBHN) được commit vào repo, để ai clone repo cũng parse và kiểm chứng lại được đúng bản đã dùng mà không phụ thuộc vào việc trang nguồn còn sống hay đã đổi nội dung. PDF được giữ vì đó là bản dùng để kiểm chứng số hiệu, ngày ký và header sửa đổi. Theo Điều 15 khoản 2 Luật Sở hữu trí tuệ, văn bản quy phạm pháp luật, văn bản hành chính và bản dịch chính thức của chúng không thuộc phạm vi bảo hộ quyền tác giả (đối chiếu qua nguồn thứ cấp ngày 05/10/2026, chưa đọc bản gốc), nên việc commit không phụ thuộc repo private hay public.

## Considered Options

- **Không commit, chỉ ghi URL và tải lại khi build**: bị loại, vì trang nguồn có thể đổi hoặc gỡ văn bản, làm kết quả đo không tái lập được.
- **Chỉ commit HTML/DOCX, để PDF ngoài git**: bị loại theo lựa chọn của chủ dự án; PDF scan nặng (khoảng 15 MB như NĐ 336/2025) nhưng vẫn chấp nhận được với corpus 19 đơn vị index.

## Consequences

- Lịch sử git lớn dần theo PDF; muốn gỡ thì phải rewrite history.
- GitHub chặn file trên 100 MB; nếu gặp file như vậy thì quyết định lại (ví dụ Git LFS) lúc đó.
- Chỉ commit văn bản đã được đánh dấu ✅ trong `docs/corpus/candidates.md`.
