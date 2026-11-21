**Status:** done

# 03 — Tab Chi phí + tab Feedback thành bảng điều khiển

## Việc

- Tab Chi phí: KPI kỳ 30 ngày (tổng chi phí, số lượt, chi phí/lượt, ngày đắt nhất, cảnh báo `cost_unknown` khi > 0) + vùng
  chi phí theo ngày + cột lượt theo ngày + bảng 30 dòng gập lại được (`<details>`), giữ nguyên nội dung bảng cũ.
- Tab Feedback: KPI tỉ lệ hữu ích (`up/(up+down)`), số lượt đánh giá, số ngày có đánh giá + cột up/down theo ngày; khi chưa có
  đánh giá thì nói rõ "chưa có đánh giá" thay vì chart rỗng.

## Xong khi

- `AdminTabs.test.tsx` stub `/api/admin/stats/daily` và khẳng định KPI + chart render đúng số giả; bảng cũ vẫn còn.

## Comments

- Dữ liệu dev hiện có **1 feedback** ⇒ phần feedback phải tử tế với ca gần rỗng (đây là ca thường gặp, không phải ca biên).
