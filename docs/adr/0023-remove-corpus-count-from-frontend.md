---
status: accepted
date: 2026-10-15
---

# Bỏ dòng dữ liệu corpus ("50 văn bản … · cập nhật 08/10/2026") khỏi frontend

Chủ dự án chốt **không hiển thị** dòng dữ liệu corpus (badge/bộ đếm dạng "50 văn bản giao thông đường bộ · cập nhật 08/10/2026") ở bất kỳ đâu trong frontend: trang chủ, màn hội thoại, các biến thể và màn mobile. Quyết định này thay điều "Badge đổi chữ thành …" trong mục UI của spec P4.

**Lý do.** Con số và ngày cập nhật là dữ liệu vận hành (số dòng của bảng `documents` và mã Bản corpus), thay đổi theo mỗi lần dựng corpus; hiển thị trên UI bắt buộc một cơ chế lấy số thời gian chạy và một chỗ cập nhật chữ mỗi lần mint Bản corpus mới, trong khi không mang giá trị cho người dùng cuối lúc hỏi–đáp.

**Phạm vi ảnh hưởng.**

- Frontend: bỏ badge ở trang chủ; không thêm ở các màn khác. Thông tin phạm vi cho người dùng vẫn có ở **modal "Hướng dẫn"** (phạm vi corpus, cách hỏi, miễn trừ — đã có trong spec) và ở **câu Từ chối** ("Trợ lý chỉ trả lời các câu hỏi về luật giao thông đường bộ…" — câu chữ cố định UI render, đã có trong spec): hai chỗ này mô tả phạm vi bằng lời, **không** nêu số đếm và ngày cập nhật.
- Trace, báo cáo đo và log console **không bị ảnh hưởng**: mã Bản corpus (`2026-10-08@bfc575b04422`) vẫn được ghi đầy đủ ở mọi đầu ra đo và trace (ADR-0021, đầu ra harness). ADR này chỉ thu hẹp phần **hiển thị cho người dùng**.

## Consequences

- Frontend (ticket 08) không cần đọc số dòng `documents` hay mã Bản corpus để hiển thị; loại bỏ một điểm phụ thuộc UI → DB.
- Không cấm hiển thị số đếm **trong tương lai** nếu chủ dự án muốn: phải mở lại ADR này và lấy số thời gian chạy (không ghi cứng).
- Các mockup Stitch hiện có vẫn giữ badge ở ID cũ (v3); các bản dùng làm gốc từ nay là bản không badge (Trang chủ v5/v6 trở đi).
