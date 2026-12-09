// Biểu đồ đường nhiều series cho số liệu theo ngày. Tương tác bằng "readout" cố định phía
// trên (không phải tooltip nổi): không cần đo vị trí chuột, vẫn đọc được số ở mọi bề rộng.
import { useState } from "react";
import { Grid, XLabels, staticFrame, useResponsiveFrame } from "./axis";
import { areaPath, linePath, nearestIndex, niceTicks, plotHeight, plotWidth, xAt, yAt } from "./scale";

export interface Series {
  key: string;
  label: string;
  /** Lớp Tailwind của nét (`text-st-*`/`text-brand-400`); màu đi qua token, không hex ở đây. */
  stroke: string;
  /** `null` = không có số liệu (đường bị cắt, không nối tắt). */
  values: (number | null)[];
  /** Nối qua ngày thiếu số liệu (dùng cho độ trễ: ngày không có lượt không phải "0 ms"). */
  connect?: boolean;
  /** Tô nền dưới đường; chỉ nên bật cho series chính. */
  area?: boolean;
}

export function LineChart({
  series,
  labels,
  label,
  format,
  height = 180,
}: {
  series: Series[];
  labels: string[];
  /** Mô tả cho trình đọc màn hình. */
  label: string;
  format?: (n: number) => string;
  height?: number;
}) {
  const { ref, frame: f } = useResponsiveFrame(height);
  const fmt = format ?? ((n: number) => String(n));
  const [active, setActive] = useState<number | null>(null);
  const n = labels.length;
  const max = Math.max(0, ...series.flatMap((s) => s.values.map((v) => v ?? 0)));
  const ticks = niceTicks(max);
  const top = ticks.at(-1) ?? 1;
  const h = plotHeight(f);
  const bottom = f.top + h;
  const w = plotWidth(f);
  const points = series.map((s) =>
    s.values.map((v, i) => (v === null ? null : { x: xAt(i, n, f.left, w), y: yAt(v, top, bottom, h) })),
  );
  const band = n > 0 ? w / n : w;
  const readout =
    active === null
      ? series.map((s) => `${s.label}: ${fmt(s.values.at(-1) ?? 0)}`).join(" · ")
      : `${labels[active]} · ${series
          .map((s) => `${s.label}: ${s.values[active] === null ? "—" : fmt(s.values[active] as number)}`)
          .join(" · ")}`;

  return (
    <figure className="flex flex-col gap-1.5 m-0">
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-[12px] text-ink-mute">
        {series.map((s) => (
          <span key={s.key} className="flex items-center gap-1.5">
            <span className={`${s.stroke} text-[12px] leading-none`} aria-hidden="true">●</span>
            {s.label}
          </span>
        ))}
      </div>
      <p className="text-[12px] font-semibold text-ink-soft" aria-live="polite" data-testid="chart-readout">
        {readout}
      </p>
      <div ref={ref} className="w-full">
      <svg viewBox={`0 0 ${f.width} ${f.height}`} width="100%" height={f.height} role="img" aria-label={label}>
        <Grid frame={f} ticks={ticks} format={fmt} />
        <XLabels frame={f} labels={labels} />
        {series.map((s, si) => {
          const path = linePath(s.connect ? points[si].filter((p) => p !== null) : points[si]);
          return (
            <g key={s.key}>
              {s.area && (
                <path d={areaPath(points[si], bottom)} className={`${s.stroke} fill-current`} fillOpacity={0.14} stroke="none" />
              )}
              <path d={path} className={s.stroke} fill="none" stroke="currentColor" strokeWidth={2} strokeLinejoin="round" strokeLinecap="round" />
              {n <= 40 &&
                points[si].map((p, i) =>
                  p ? <circle key={i} cx={p.x} cy={p.y} r={2.5} className={`${s.stroke} fill-current`} /> : null,
                )}
            </g>
          );
        })}
        {active !== null && series[0] && points[0][active] && (
          <line
            x1={points[0][active]!.x}
            x2={points[0][active]!.x}
            y1={f.top}
            y2={bottom}
            className="stroke-ink-faint"
            strokeWidth={1}
            strokeDasharray="3 3"
          />
        )}
        {labels.map((day, i) => (
          <rect
            key={day}
            x={f.left + i * band}
            y={f.top}
            width={band}
            height={h}
            className="fill-transparent"
            data-index={i}
            onMouseEnter={() => setActive(i)}
            onMouseLeave={() => setActive(null)}
          />
        ))}
      </svg>
      </div>
    </figure>
  );
}

/** Vạch nhỏ cho KPI: một đường, không trục, không tương tác. */
export function Sparkline({
  values,
  stroke,
  label,
}: {
  values: number[];
  stroke: string;
  label: string;
}) {
  const f = staticFrame(36);
  const inner = { ...f, left: 0, right: 0, top: 4, bottom: 4 };
  const h = plotHeight(inner);
  const top = Math.max(1, ...values);
  const pts = values.map((v, i) => ({
    x: xAt(i, values.length, 0, inner.width),
    y: yAt(v, top, inner.top + h, h),
  }));
  return (
    <svg viewBox={`0 0 ${inner.width} ${inner.height}`} className="w-full h-9" role="img" aria-label={label}>
      <path d={linePath(pts)} className={stroke} fill="none" stroke="currentColor" strokeWidth={2} />
    </svg>
  );
}

/** Chỉ số đọc nhanh ở đầu mỗi tab. */
export function Kpi({
  label,
  value,
  hint,
  tone,
  children,
}: {
  label: string;
  value: string;
  hint?: string;
  /** Lớp Tailwind chữ (`text-st-error`…) khi con số cần cảnh báo. */
  tone?: string;
  children?: React.ReactNode;
}) {
  return (
    <div className="rounded-xl border-[1.5px] border-line bg-surface shadow-[var(--shadow-sm)] p-3 flex flex-col gap-0.5 min-w-0">
      <span className="text-[12px] font-semibold uppercase tracking-[0.04em] text-ink-mute truncate">{label}</span>
      <span className={`text-[22px] font-bold leading-tight ${tone ?? "text-ink"}`}>{value}</span>
      {hint && <span className="text-[12px] text-ink-mute">{hint}</span>}
      {children}
    </div>
  );
}
