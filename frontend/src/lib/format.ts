import type { Chunk } from "./types";

/** "2025-01-01" → "01/01/2025" (không qua Date để khỏi lệch múi giờ). */
export function formatDate(iso: string | null): string | null {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso ?? "");
  return m ? `${m[3]}/${m[2]}/${m[1]}` : null;
}

export const HIEU_LUC: Record<string, string> = {
  con_hieu_luc: "Còn hiệu lực",
  bi_sua_doi: "Đã được sửa đổi, bổ sung",
  bi_bai_bo: "Đã bị bãi bỏ",
};

export const hieuLucLabel = (s: string) => HIEU_LUC[s] ?? s;

/** Nhãn chip trong câu trả lời: "Điều 7" (rỗng nếu chunk không có điều). */
export const citeTag = (c: Chunk | undefined) => c?.dieu ?? "";

/** Tách số hiệu văn bản trong địa chỉ để hiển thị font mono (vd. "168/2024/NĐ-CP"). */
export function splitSoHieu(dia_chi: string, so_hieu: string | null): [string, string | null, string] {
  if (!so_hieu) return [dia_chi, null, ""];
  const i = dia_chi.indexOf(so_hieu);
  return i < 0 ? [dia_chi, null, ""] : [dia_chi.slice(0, i), so_hieu, dia_chi.slice(i + so_hieu.length)];
}
