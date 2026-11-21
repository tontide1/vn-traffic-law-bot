// Client số liệu gộp cho biểu đồ (vé admin-data-viz/01). Một call duy nhất cho cả bốn
// vùng visualize: số liệu theo ngày đã gộp ở backend, không suy từ danh sách trace phân trang.
import { call } from "./api";

/** Đúng sáu value của `traces.status` (migration 002), thứ tự cố định. */
export const TRACE_STATUSES = [
  "answer",
  "answer_warning",
  "refusal",
  "xa_giao",
  "error",
  "budget",
] as const;

export type TraceStatus = (typeof TRACE_STATUSES)[number];

/** Nhãn hiển thị + lớp Tailwind của từng trạng thái. Lớp viết đủ chuỗi literal để
 * Tailwind JIT sinh CSS (`fill-*` cho SVG, `text-*` cho nét, `bg-*` cho thanh HTML);
 * đừng ghép chuỗi động, Tailwind sẽ không thấy. */
export const STATUS_META: Record<
  TraceStatus,
  { label: string; fill: string; text: string; bar: string }
> = {
  answer: { label: "Trả lời", fill: "fill-st-answer", text: "text-st-answer", bar: "bg-st-answer" },
  answer_warning: { label: "Trả lời có cảnh báo", fill: "fill-st-warning", text: "text-st-warning", bar: "bg-st-warning" },
  refusal: { label: "Từ chối", fill: "fill-st-refusal", text: "text-st-refusal", bar: "bg-st-refusal" },
  xa_giao: { label: "Xã giao", fill: "fill-st-xa-giao", text: "text-st-xa-giao", bar: "bg-st-xa-giao" },
  error: { label: "Lỗi", fill: "fill-st-error", text: "text-st-error", bar: "bg-st-error" },
  budget: { label: "Vượt ngân sách", fill: "fill-st-budget", text: "text-st-budget", bar: "bg-st-budget" },
};

export interface DayStats {
  day: string;
  turns: number;
  cost_usd: number;
  guests: number;
  accounts: number;
  by_status: Record<TraceStatus, number>;
  latency_p50_ms: number | null;
  latency_p95_ms: number | null;
  tokens: { prompt: number; completion: number; cached: number; reasoning: number };
  cost_unknown: number;
  degraded: number;
  feedback_up: number;
  feedback_down: number;
}

/** Tổng cả kỳ: percentile là của cả kỳ, không phải trung bình percentile từng ngày. */
export type TotalStats = Omit<DayStats, "day">;

export interface Stats {
  /** Đủ `days` ngày lịch liên tiếp, cũ nhất trước; ngày không có lượt vẫn có dòng 0. */
  days: DayStats[];
  totals: TotalStats;
}

export const fetchStats = (days = 30) =>
  call<Stats>("GET", `/api/admin/stats/daily?days=${days}`);
