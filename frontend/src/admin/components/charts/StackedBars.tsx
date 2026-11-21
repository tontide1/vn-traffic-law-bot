// Cột chồng theo ngày (trạng thái trace, guest/tài khoản). Cùng "readout" như LineChart để
// hai loại biểu đồ đọc giống nhau.
import { useState } from "react";
import { Grid, XLabels, useResponsiveFrame } from "./axis";
import { plotHeight, plotWidth, stackOffsets, yAt, niceTicks } from "./scale";

export interface StackColumn {
  label: string;
  /** Lớp Tailwind tô cột (`fill-st-*`); `value` = 0 vẫn phải có mặt để giữ đúng thứ tự lớp. */
  segments: { fill: string; value: number }[];
}

export function StackedBars({
  columns,
  label,
  legend,
  height = 180,
  format,
}: {
  columns: StackColumn[];
  label: string;
  legend: { label: string; fill: string }[];
  height?: number;
  format?: (n: number) => string;
}) {
  const { ref, frame: f } = useResponsiveFrame(height);
  const fmt = format ?? ((n: number) => String(n));
  const [active, setActive] = useState<number | null>(null);
  const n = columns.length;
  const offsets = stackOffsets(columns.map((c) => c.segments.map((s) => s.value)));
  const totals = columns.map((c) => c.segments.reduce((sum, s) => sum + s.value, 0));
  const ticks = niceTicks(Math.max(0, ...totals));
  const top = ticks.at(-1) ?? 1;
  const h = plotHeight(f);
  const bottom = f.top + h;
  const w = plotWidth(f);
  const band = n > 0 ? w / n : w;
  const barWidth = Math.max(1, band * (n > 90 ? 0.9 : 0.72));
  const readout =
    active === null
      ? `Tổng kỳ: ${fmt(totals.reduce((a, b) => a + b, 0))}`
      : `${columns[active].label} · ${fmt(totals[active])}` +
        (() => {
          const parts = columns[active].segments
            .map((s, si) => ({ ...s, value: s.value }))
            .map((s, si) => (s.value ? `${legend[si]?.label ?? ""} ${fmt(s.value)}` : ""))
            .filter(Boolean);
          return parts.length ? ` (${parts.join(", ")})` : "";
        })();

  return (
    <figure className="flex flex-col gap-1.5 m-0">
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-[12px] text-ink-mute">
        {legend.map((item) => (
          <span key={item.label} className="flex items-center gap-1.5">
            <svg width="10" height="10" aria-hidden="true">
              <rect width="10" height="10" rx="2" className={item.fill} />
            </svg>
            {item.label}
          </span>
        ))}
      </div>
      <p className="text-[12px] font-semibold text-ink-soft" aria-live="polite" data-testid="chart-readout">
        {readout}
      </p>
      <div ref={ref} className="w-full">
      <svg viewBox={`0 0 ${f.width} ${f.height}`} width="100%" height={f.height} role="img" aria-label={label}>
        <Grid frame={f} ticks={ticks} format={fmt} />
        <XLabels frame={f} labels={columns.map((c) => c.label)} />
        {columns.map((column, ci) =>
          column.segments.map((segment, si) => {
            const [from, to] = offsets[ci][si];
            if (to <= from) return null;
            const y = yAt(to, top, bottom, h);
            return (
              <rect
                key={`${ci}-${si}`}
                x={f.left + ci * band + (band - barWidth) / 2}
                y={y}
                width={barWidth}
                height={Math.max(0.5, yAt(from, top, bottom, h) - y)}
                className={segment.fill}
              />
            );
          }),
        )}
        {columns.map((column, ci) => (
          <rect
            key={column.label}
            x={f.left + ci * band}
            y={f.top}
            width={band}
            height={h}
            className="fill-transparent"
            data-index={ci}
            onMouseEnter={() => setActive(ci)}
            onMouseLeave={() => setActive(null)}
          />
        ))}
      </svg>
      </div>
    </figure>
  );
}
