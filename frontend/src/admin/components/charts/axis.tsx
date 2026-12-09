// Trục + lưới dùng chung cho mọi biểu đồ đường/cột: một chỗ quyết định nên hai biểu đồ
// cạnh nhau không lệch thang hoặc lệch nhãn.
import { useEffect, useRef, useState } from "react";
import { frame as makeFrame, plotHeight, plotWidth, yAt, type Frame } from "./scale";

export const staticFrame = makeFrame;

/** Khung theo bề rộng thật của khối chứa: `viewBox` bằng đúng số pixel đang vẽ, nên chữ trục */
export function useResponsiveFrame(height: number) {
  const ref = useRef<HTMLDivElement | null>(null);
  const [width, setWidth] = useState(640);
  useEffect(() => {
    const element = ref.current;
    if (!element || typeof ResizeObserver === "undefined") return;
    const observer = new ResizeObserver(([entry]) => {
      const next = Math.round(entry.contentRect.width);
      if (next > 0) setWidth(Math.max(320, next));
    });
    observer.observe(element);
    return () => observer.disconnect();
  }, []);
  // Điện thoại: bớt lề trái (nhãn trục Y ngắn) để vùng vẽ còn chỗ.
  const base = makeFrame(height);
  return { ref, frame: { ...base, width, left: width < 420 ? 44 : base.left } };
}

export function Grid({
  frame,
  ticks,
  format,
}: {
  frame: Frame;
  ticks: number[];
  format: (n: number) => string;
}) {
  const top = ticks.at(-1) ?? 1;
  const height = plotHeight(frame);
  const bottom = frame.top + height;
  return (
    <g aria-hidden="true">
      {ticks.map((tick) => {
        const y = yAt(tick, top, bottom, height);
        return (
          <g key={tick}>
            <line
              x1={frame.left}
              x2={frame.left + plotWidth(frame)}
              y1={y}
              y2={y}
              className="stroke-line-2"
              strokeWidth={1}
            />
            <text x={frame.left - 8} y={y + 3.5} textAnchor="end" className="fill-ink-mute text-[11px]">
              {format(tick)}
            </text>
          </g>
        );
      })}
    </g>
  );
}

export function XLabels({ frame, labels }: { frame: Frame; labels: string[] }) {
  const n = labels.length;
  if (!n) return null;
  const slots = frame.width < 420 ? 3 : frame.width < 620 ? 4 : 5;
  const shown =
    n <= slots
      ? labels.map((_, i) => i)
      : Array.from({ length: slots }, (_, k) => Math.round((k * (n - 1)) / (slots - 1)));
  const y = frame.top + plotHeight(frame) + 16;
  return (
    <g aria-hidden="true">
      {shown.map((i) => {
        const x = n <= 1 ? frame.left : frame.left + (i * plotWidth(frame)) / (n - 1);
        const anchor = i === 0 ? "start" : i === n - 1 ? "end" : "middle";
        return (
          <text key={i} x={x} y={y} textAnchor={anchor} className="fill-ink-mute text-[11px]">
            {labels[i]}
          </text>
        );
      })}
    </g>
  );
}
