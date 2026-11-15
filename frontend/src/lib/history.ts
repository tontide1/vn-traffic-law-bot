import type { Conversation } from "./types";

const KEY = "tlc.history.v1";
const MAX_CONVERSATIONS = 50;

export function loadHistory(): Conversation[] {
  try {
    const v = JSON.parse(localStorage.getItem(KEY) ?? "[]");
    return Array.isArray(v) ? v : [];
  } catch {
    return [];
  }
}

export function saveHistory(list: Conversation[]): void {
  const sorted = [...list].sort((a, b) => b.updatedAt - a.updatedAt).slice(0, MAX_CONVERSATIONS);
  try {
    localStorage.setItem(KEY, JSON.stringify(sorted));
  } catch {
    /* quota / chế độ riêng tư: bỏ qua, lịch sử chỉ còn trong phiên */
  }
}

const DAY = 86_400_000;
const startOfDay = (ts: number) => new Date(ts).setHours(0, 0, 0, 0);

export function dayLabel(ts: number, now = Date.now()): string {
  const diff = Math.round((startOfDay(now) - startOfDay(ts)) / DAY);
  if (diff <= 0) return "Hôm nay";
  if (diff === 1) return "Hôm qua";
  if (diff <= 7) return "7 ngày trước";
  return "Gần đây";
}

/** Nhóm theo ngày, mới nhất trước; giữ thứ tự nhóm Hôm nay → Hôm qua → 7 ngày trước → Gần đây. */
export function groupByDay(list: Conversation[], now = Date.now()): [string, Conversation[]][] {
  const order = ["Hôm nay", "Hôm qua", "7 ngày trước", "Gần đây"];
  const map = new Map<string, Conversation[]>();
  for (const c of [...list].sort((a, b) => b.updatedAt - a.updatedAt)) {
    const k = dayLabel(c.updatedAt, now);
    map.set(k, [...(map.get(k) ?? []), c]);
  }
  return order.filter((k) => map.has(k)).map((k) => [k, map.get(k)!]);
}
