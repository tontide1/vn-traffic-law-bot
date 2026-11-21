/** So khớp văn bản tiếng Việt không phân biệt dấu cho tìm kiếm phía client.
 *
 * Cùng phép biến đổi với `unaccent` ở PostgreSQL và `retrieval/fold.py` ở Python; lệch
 * một chỗ là kết quả của khách (lọc local) khác tài khoản (lọc server).
 */

export const foldVietnamese = (s: string) =>
  s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/đ/g, "d").replace(/Đ/g, "D").toLowerCase();

export interface Snippet { before: string; hit: string; after: string }

/** Đoạn quanh chỗ khớp đầu tiên, tách riêng phần khớp để UI tô sáng; `null` nếu không khớp.
 *
 * Bỏ dấu làm đổi độ dài chuỗi nên phải giữ bảng ánh xạ về chỉ số gốc, không được cắt
 * chuỗi đã bỏ dấu rồi hiển thị.
 */
export function snippetAround(text: string, q: string, width = 60): Snippet | null {
  const needle = foldVietnamese(q).trim();
  if (!needle) return null;
  let folded = "";
  const map: number[] = [];
  for (let i = 0; i < text.length; i += 1) {
    for (const ch of foldVietnamese(text[i])) {
      folded += ch;
      map.push(i);
    }
  }
  const at = folded.indexOf(needle);
  if (at < 0) return null;
  const start = map[at];
  const end = map[at + needle.length - 1] + 1;
  const from = Math.max(0, start - width);
  const to = Math.min(text.length, end + width);
  return {
    before: (from > 0 ? "…" : "") + text.slice(from, start),
    hit: text.slice(start, end),
    after: text.slice(end, to) + (to < text.length ? "…" : ""),
  };
}
