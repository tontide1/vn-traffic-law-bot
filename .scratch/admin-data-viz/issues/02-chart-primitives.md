**Status:** done

# 02 — Bộ chart SVG tự viết (không thêm dependency)

## Việc

- `src/admin/components/charts/scale.ts`: hàm thuần — `niceMax`, `niceTicks`, `linePath`, `areaPath`, `stackBands`, `nearestIndex`.
- Component: `LineChart` (một/nhiều series, trục Y + lưới + readout khi hover), `StackedBars` (6 trạng thái/ngày),
  `BarList` (thanh ngang có nhãn), `Sparkline`, `Waterfall` (thời gian từng bước), `Kpi` (số lớn + phụ + sparkline tuỳ chọn).
- Token màu trạng thái `--st-answer|warning|refusal|xa_giao|error|budget` (cặp sáng/tối) trong `src/index.css` + map trong
  `tailwind.config.js`; component không viết hex.

## Xong khi

- `scale.test.ts` phủ thang trục/path/stack; `charts.test.tsx` khẳng định số cột, `aria-label`, hover đổi readout, và trạng thái
  "chưa có dữ liệu".

## Comments

- SVG dùng `viewBox` cố định + `w-full`: jsdom đo layout được, không phụ thuộc `ResizeObserver`.
- Readout thay cho tooltip nổi: không cần đo vị trí chuột, vẫn đọc được số ở mọi bề rộng.
