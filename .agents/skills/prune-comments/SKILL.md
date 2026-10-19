---
name: prune-comments
description: Rà và gỡ comment dư thừa trong code đã thay đổi, giữ tài liệu kỹ thuật
disable-model-invocation: true
---

Rà comment trong code đã thay đổi so với base ref người dùng đưa (trống thì dùng `HEAD`), gồm cả thay đổi chưa commit. Chuẩn giữ/gỡ là dòng "Comment trong code…" trong `AGENTS.md`.

1. Lấy phạm vi: `git diff <base> --name-only` cộng file untracked. Chỉ xét comment nằm trong các hunk đã đổi. Xong khi có danh sách hunk.
2. Phân loại **từng** comment trong phạm vi:
   - **Gỡ**: kể lại việc code làm, banner trang trí, code bị comment-out.
   - **Giữ**: lý do (why), ràng buộc bên ngoài, gotcha, tham chiếu ADR/ticket/điều luật, docstring API công khai, ghi chú `ponytail:`, license header.
   - **Cần kiến trúc**: comment đang bù cho tên mơ hồ, abstraction khó hiểu hoặc workaround tránh được. Giữ nguyên, ghi vào báo cáo.
   Xong khi mọi comment trong phạm vi đã có nhãn.
3. Gỡ comment nhãn **Gỡ**; hành vi code giữ nguyên. Chạy `uv run ruff check` trên các file đã sửa cho xanh.
4. Báo cáo bằng tiếng Việt:
   - **Đã gỡ**: `path:line` kèm nội dung tóm tắt.
   - **Cần thay đổi kiến trúc**: `path:line`, vấn đề, hướng sửa đề xuất.
