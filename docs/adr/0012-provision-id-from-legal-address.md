---
status: accepted
date: 2026-10-05
---

# ID của provision suy ra tất định từ địa chỉ pháp lý

Gold set (ADR-0009) lưu gold provision bằng ID, nên ID phải giữ nguyên qua mỗi lần parse lại corpus. ID được dựng từ số hiệu văn bản (VBHN kèm ngày, theo ADR-0002) và đường dẫn Điều › Khoản › Điểm, giữ nguyên ký hiệu gốc như "Điều 5a" hay "điểm đ". Chương và Mục không vào ID vì số Điều là duy nhất trong một văn bản.

## Considered Options

- **UUID kèm bảng ánh xạ**: bị loại, vì mỗi lần parse lại phải duy trì bảng ánh xạ và gold set dễ gãy.
- **Hash nội dung**: bị loại, vì sửa một lỗi parse hay một lỗi chính tả cũng làm đổi ID.

## Consequences

- Sửa parser làm thay đổi cách tách Điều/Khoản sẽ đổi ID của các provision liên quan; test regression của parser phải bắt được điều này trước khi gold set bị ảnh hưởng.

## Ghi chú bổ sung (07/10/2026)

Bản gốc có thể tự in trùng số cấp: 09/2025/TT-BXD in "5." hai lần ở Điều 2 và "11."
hai lần ở Điều 16, Công báo số 911 + 912 ngày 17-7-2025 in y hệt (bằng chứng:
`/tmp/09-2025.pdf` và `docs/corpus/sources/09-2025-TT-BXD.vbpl.html`). Khi đó ID giữ
nguyên ký hiệu gốc và lần xuất hiện thứ hai trở đi thêm hậu tố `#n`
(`09/2025/TT-BXD:Điều2.Khoản5#2`); văn bản chưa xác minh vẫn raise khi ID trùng.
