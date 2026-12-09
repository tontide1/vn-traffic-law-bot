// Hình học thuần của chart SVG: không React, không DOM — test được bằng số, và một chỗ
// duy nhất quyết định thang trục/path nên mọi biểu đồ đọc cùng một luật.

export interface Point {
  x: number;
  y: number;
}

/** Mốc lưới trục Y: chia `intervals` khoảng đều nhau với bước "đẹp" (1/2/5 × 10^k) sao cho */
export function niceTicks(max: number, intervals = 4): number[] {
  if (!Number.isFinite(max) || max <= 0) return [0, 1];
  const raw = max / intervals;
  const magnitude = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 5, 10].find((m) => raw <= m * magnitude * 1.0000001) ?? 10;
  const size = step * magnitude;
  return Array.from({ length: intervals + 1 }, (_, i) => Number((size * i).toPrecision(12)));
}

export const niceMax = (max: number, intervals = 4): number =>
  niceTicks(max, intervals).at(-1) ?? 1;

export function xAt(i: number, n: number, left: number, width: number): number {
  if (n <= 1) return left + width / 2;
  return left + (i * width) / (n - 1);
}

export const yAt = (value: number, top: number, bottom: number, height: number): number =>
  bottom - (value / (top || 1)) * height;

export function linePath(points: (Point | null)[]): string {
  let path = "";
  let pen = false;
  for (const p of points) {
    if (!p) {
      pen = false;
      continue;
    }
    path += `${pen ? " L" : " M"}${round(p.x)},${round(p.y)}`;
    pen = true;
  }
  return path.trim();
}

export function areaPath(points: (Point | null)[], baseline: number): string {
  const solid = points.filter((p): p is Point => p !== null);
  if (!solid.length) return "";
  const first = solid[0];
  const last = solid.at(-1)!;
  return `${linePath(solid)} L${round(last.x)},${round(baseline)} L${round(first.x)},${round(baseline)} Z`;
}

/** Nối chồng cho cột stacked: `rows[col][layer]` → `[from, to]` của từng lớp trong cột. */
export function stackOffsets(rows: number[][]): [number, number][][] {
  return rows.map((col) => {
    let run = 0;
    return col.map((value) => {
      const from = run;
      run += value;
      return [from, run] as [number, number];
    });
  });
}

/** Chỉ số điểm gần nhất theo hoành độ chuột, trong `[0, count - 1]`. */
export function nearestIndex(count: number, fraction: number): number {
  if (count <= 1) return 0;
  const raw = Math.round(fraction * (count - 1));
  return Math.min(count - 1, Math.max(0, raw));
}

const round = (n: number) => Math.round(n * 100) / 100;

/** Khung vẽ: `viewBox` cố định + `w-full` trên SVG — jsdom đo được, không cần ResizeObserver. */
export interface Frame {
  width: number;
  height: number;
  left: number;
  right: number;
  top: number;
  bottom: number;
}

export const frame = (height = 180): Frame => ({
  width: 640,
  height,
  left: 56,
  right: 14,
  top: 14,
  bottom: 24,
});

export const plotWidth = (f: Frame) => f.width - f.left - f.right;
export const plotHeight = (f: Frame) => f.height - f.top - f.bottom;
