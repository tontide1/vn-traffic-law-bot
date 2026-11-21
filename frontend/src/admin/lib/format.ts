// Định dạng số dùng chung cho các tab quản trị: một chỗ quyết định cách hiển thị tiền, phần
// trăm, độ trễ và số lớn, để KPI và bảng không nói hai kiểu khác nhau.
export const usd = (n: number) => `$${n.toFixed(4)}`;

/** Đếm theo cách đọc tiếng Việt: 1.234; 2,5 k; 1,2 tr. */
export function count(n: number): string {
  if (n >= 1_000_000) return `${(n / 1_000_000).toLocaleString("vi-VN", { maximumFractionDigits: 1 })} tr`;
  if (n >= 10_000) return `${(n / 1_000).toLocaleString("vi-VN", { maximumFractionDigits: 1 })} k`;
  return n.toLocaleString("vi-VN");
}

/** Độ trễ: dưới 1 giây giữ mili giây, trên thì đổi sang giây để mắt khỏi đếm số 0. */
export const ms = (n: number | null) =>
  n === null ? "—" : n < 1000 ? `${n} ms` : `${(n / 1000).toLocaleString("vi-VN", { maximumFractionDigits: 1 })} s`;

export const percent = (part: number, whole: number) =>
  whole > 0 ? `${((part / whole) * 100).toLocaleString("vi-VN", { maximumFractionDigits: 1 })}%` : "—";
