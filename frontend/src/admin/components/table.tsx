import { ArrowDown, ArrowUp, ArrowUpDown } from "lucide-react";
import { Fragment, useState, type ReactNode } from "react";
import { count } from "../lib/format";

/* Bảng dữ liệu dùng chung cho các tab (phương án A): header sắp xếp được, ô số canh phải,
 * trạng thái tải/rỗng/lỗi nằm ngay trong thân bảng, phân trang biết mình đang xem đoạn nào. */

const thBase = "px-3 py-0 text-xs font-semibold uppercase tracking-[0.03em] text-ink-soft";
const cellHead = "flex h-11 items-center";

/** Nút tiêu đề sắp xếp: một nhịp bấm — tăng → giảm → bỏ sắp. */
export function SortTh<T>({
  label,
  sortKey,
  sort,
  onSort,
  align = "left",
  hide = "",
}: {
  label: string;
  sortKey: string;
  sort: { key: string; dir: 0 | 1 | -1 };
  onSort: (key: string) => void;
  align?: "left" | "right";
  hide?: string;
}) {
  const on = sort.key === sortKey && sort.dir !== 0;
  const Icon = on ? (sort.dir === 1 ? ArrowUp : ArrowDown) : ArrowUpDown;
  return (
    <th scope="col" className={`p-0 ${align === "right" ? "text-right" : ""} ${hide}`}>
      <button type="button" onClick={() => onSort(sortKey)} aria-sort={on ? (sort.dir === 1 ? "ascending" : "descending") : "none"}
        className={`flex h-11 w-full items-center gap-1 whitespace-nowrap px-3 text-xs font-semibold uppercase tracking-[0.03em] ${align === "right" ? "flex-row-reverse" : ""} ${on ? "text-ink" : "text-ink-soft hover:text-ink"}`}>
        {label}
        <Icon className={`size-3.5 shrink-0 ${on ? "text-brand-600" : "text-ink-mute"}`} />
      </button>
    </th>
  );
}

/** Th tiêu đề tĩnh (không sắp xếp). */
export function StaticTh({ label, align = "left", hide = "" }: { label: string; align?: "left" | "right"; hide?: string }) {
  return (
    <th scope="col" className={`${thBase} ${hide} ${align === "right" ? "text-right" : ""}`}>
      <span className={cellHead}>{label}</span>
    </th>
  );
}

/** Sắp xếp phía client trên các dòng đang tải về (mỗi trang API chỉ trả một đoạn). */
export function useSort<T>(rows: T[], get: Record<string, (r: T) => string | number | null>) {
  const [sort, setSort] = useState<{ key: string; dir: 0 | 1 | -1 }>({ key: "", dir: 0 });
  const sorted = sort.dir !== 0 && get[sort.key]
    ? [...rows].sort((a, b) => {
        const va = get[sort.key](a);
        const vb = get[sort.key](b);
        // Dòng giá trị trống ("—") luôn xếp cuối ở cả hai chiều.
        const c = va == null ? 1 : vb == null ? -1
          : typeof va === "number" && typeof vb === "number" ? va - vb
          : String(va).localeCompare(String(vb), "vi");
        return c * sort.dir;
      })
    : rows;
  const onSort = (key: string) =>
    setSort((s) => (s.key === key ? { key, dir: s.dir === 1 ? -1 : s.dir === -1 ? 0 : 1 } : { key, dir: 1 }));
  return { sorted, sort, onSort };
}

/** Hàng trạng thái nằm trong thân bảng: đang tải (gạch xám), rỗng, hoặc lỗi kèm nút thử lại. */
export function TableState({ colSpan, error, empty, loading, onRetry, emptyText, skeleton = 6 }: {
  colSpan: number;
  error: string | null;
  empty: boolean;
  loading: boolean;
  onRetry: () => void;
  emptyText: string;
  skeleton?: number;
}) {
  if (error) {
    return (
      <tr><td colSpan={colSpan} className="px-4 py-8">
        <div role="alert" className="flex flex-col items-center gap-2 text-center">
          <p className="text-[13px] font-semibold text-err">{error}</p>
          <button type="button" onClick={onRetry} className="h-8 rounded-lg border-[1.5px] border-line-3 hover:border-brand-400 px-3 text-[13px] font-semibold text-ink-mute hover:text-ink transition-colors">Thử lại</button>
        </div>
      </td></tr>
    );
  }
  if (loading) {
    return (
      <>
        {Array.from({ length: skeleton }, (_, i) => (
          <tr key={i} className="border-t border-line"><td colSpan={colSpan} className="px-3 py-3">
            <div className="skeleton h-3.5 rounded" style={{ width: `${[64, 40, 30, 24, 36, 56][i % 6]}%` }} />
          </td></tr>
        ))}
      </>
    );
  }
  if (empty) {
    return <tr><td colSpan={colSpan} className="px-4 py-8 text-center text-[13px] text-ink-soft">{emptyText}</td></tr>;
  }
  return null;
}

/** Chân bảng: đang xem đoạn nào + Trước/Sau. `total` chỉ truyền khi API cho biết tổng thật. */
export function TablePager({ offset, setOffset, rows, total, pageSize }: {
  offset: number;
  setOffset: (n: number) => void;
  rows: number;
  total?: number;
  pageSize: number;
}) {
  const at = total != null
    ? `${offset + 1}–${Math.min(offset + rows, total)} trong ${count(total)}`
    : rows > 0 ? `${offset + 1}–${offset + rows}` : "";
  return (
    <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2 border-t border-line px-4 py-2.5">
      <p className="whitespace-nowrap text-[13px] tabular-nums text-ink-mute">
        {at}{total == null && rows > 0 ? " trong trang này" : ""}
      </p>
      <div className="flex items-center gap-2">
        <button type="button" className="h-8 rounded-lg border-[1.5px] border-line-3 hover:border-brand-400 px-3 text-[13px] font-semibold text-ink-mute hover:text-ink transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
          disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - pageSize))}>Trước</button>
        <button type="button" className="h-8 rounded-lg border-[1.5px] border-line-3 hover:border-brand-400 px-3 text-[13px] font-semibold text-ink-mute hover:text-ink transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
          disabled={rows < pageSize} onClick={() => setOffset(offset + pageSize)}>Sau</button>
      </div>
    </div>
  );
}

/** Chip trạng thái tròn nhỏ: chấm màu + nhãn, dùng cho trạng thái trace/feedback/rating. */
export function Badge({ dot, tone, children }: { dot: string; tone: string; children: ReactNode }) {
  return (
    <span className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-full px-2.5 py-0.5 text-[12px] font-semibold ${tone}`}>
      <span className={`size-1.5 rounded-full ${dot}`} />
      {children}
    </span>
  );
}

/** Vùng bảng có viền: bảng cuộn ngang độc lập, chân bảng (phân trang) nằm ngoài cuộn. */
export function TableShell({ toolbar, pager, children }: { toolbar?: ReactNode; pager?: ReactNode; children: ReactNode }) {
  return (
    <div className="flex flex-col gap-2">
      {toolbar}
      <div className="overflow-hidden rounded-xl border-[1.5px] border-line-2 bg-surface shadow-[var(--shadow-sm)]">
        <div className="overflow-x-auto">{children}</div>
        {pager && <Fragment>{pager}</Fragment>}
      </div>
    </div>
  );
}
