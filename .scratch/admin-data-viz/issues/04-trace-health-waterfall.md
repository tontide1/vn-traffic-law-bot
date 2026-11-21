**Status:** done

# 04 — Tab Trace: sức khoẻ trace + waterfall chi tiết + guest vs tài khoản

## Việc

- Tab Trace: KPI (tỉ lệ trả lời, refusal, error, p50/p95, degraded, `cost_unknown`) + cột chồng 6 trạng thái theo ngày + hai
  đường p50/p95 + bảng trace cũ (giữ lọc trạng thái, paging).
- Mở một trace: `Waterfall` thời gian từng bước từ `detail.ms` (analyzer → retrieval → jev → generator → check, kèm `*_retry`),
  bảng token/chi phí từng lần gọi (`detail.analyzer.usage`, `detail.generations[].usage`, `detail.jev.cost_usd`,
  `detail.chi_phi`), cờ `cost_unknown`; khối JSON thô chuyển vào `<details>`.
- Tab Tài khoản: KPI (số tài khoản, số admin, số bị khoá) + cột chồng guest/tài khoản theo ngày + `BarList` top tài khoản theo
  lượt; bảng tài khoản cũ giữ nguyên hành vi (kể cả ẩn nút dòng của chính mình).

## Xong khi

- Test jsdom: waterfall dựng đúng các bước từ `detail.ms` (kể cả khi thiếu `jev`/`retry`), token tổng từ `analyzer` + `generations`
  hiển thị đúng; tab Tài khoản hiển thị KPI và thanh top tài khoản.

## Comments

- `detail.ms` có `total` là tổng thời gian; các bước còn lại cộng lại có thể nhỏ hơn `total` (phần ngoài bước được đo) — waterfall
  hiển thị phần dư thành "khác", không giãn tỉ lệ cho khớp.
