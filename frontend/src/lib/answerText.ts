import type { CheckError } from "./types";

// Lớp 5 (ADR-0025): câu trả lời hiển thị như văn bản thuần. Chỉ `[n]` → chip, giữ xuống dòng / gạch đầu dòng.
// Module này chỉ tạo cấu trúc dữ liệu; component React render qua text node nên không có đường HTML.

export type Seg =
  | { t: "text"; text: string }
  | { t: "cite"; n: number }
  | { t: "warn"; text: string; kind: string };

export type Block =
  | { t: "para"; label: string | null; segs: Seg[] }
  | { t: "bullets"; items: Seg[][] };

const CITE = /\[(\d+)\]/g;
const LABEL = /^(Kết luận|Chi tiết)\s*:\s*/;
const BULLET = /^\s*[-*•]\s+/;

/** Đưa vị trí lỗi về khoảng hợp lệ trong text (vị trí từ Python; lệch thì tìm lại theo nội dung). */
function warnRanges(text: string, loi: CheckError[]): { start: number; end: number; kind: string }[] {
  const out: { start: number; end: number; kind: string }[] = [];
  for (const e of loi) {
    if (!e.text) continue;
    let start = e.start;
    if (text.slice(start, e.end) !== e.text) start = text.indexOf(e.text);
    if (start < 0) continue;
    out.push({ start, end: start + e.text.length, kind: e.kind });
  }
  return out;
}

function segments(line: string, base: number, nChunks: number, warns: ReturnType<typeof warnRanges>): Seg[] {
  const cuts = new Set<number>([0, line.length]);
  const cites: { start: number; end: number; n: number }[] = [];
  for (const m of line.matchAll(CITE)) {
    const n = Number(m[1]);
    if (n < 1 || n > nChunks) continue; // [n] ngoài 1..N: để nguyên chữ
    cites.push({ start: m.index!, end: m.index! + m[0].length, n });
    cuts.add(m.index!).add(m.index! + m[0].length);
  }
  for (const w of warns) {
    const a = Math.max(w.start - base, 0);
    const b = Math.min(w.end - base, line.length);
    if (a < b) cuts.add(a).add(b);
  }
  const pts = [...cuts].sort((x, y) => x - y);
  const segs: Seg[] = [];
  for (let i = 0; i < pts.length - 1; i++) {
    const [a, b] = [pts[i], pts[i + 1]];
    const cite = cites.find((c) => c.start === a && c.end === b);
    const warn = warns.find((w) => w.start - base <= a && b <= w.end - base);
    const piece = line.slice(a, b);
    if (cite) segs.push({ t: "cite", n: cite.n });
    else if (warn) segs.push({ t: "warn", text: piece, kind: warn.kind });
    else segs.push({ t: "text", text: piece });
  }
  return segs;
}

export function parseAnswer(text: string, nChunks: number, loi: CheckError[] = []): Block[] {
  const warns = warnRanges(text, loi);
  const blocks: Block[] = [];
  let offset = 0;
  for (const raw of text.split("\n")) {
    const lineStart = offset;
    offset += raw.length + 1;
    const line = raw.replace(/\r$/, "");
    if (!line.trim()) continue;
    const bullet = BULLET.exec(line);
    if (bullet) {
      const item = segments(line.slice(bullet[0].length), lineStart + bullet[0].length, nChunks, warns);
      const last = blocks[blocks.length - 1];
      if (last?.t === "bullets") last.items.push(item);
      else blocks.push({ t: "bullets", items: [item] });
      continue;
    }
    const label = LABEL.exec(line);
    const skip = label ? label[0].length : 0;
    blocks.push({ t: "para", label: label ? label[1] : null, segs: segments(line.slice(skip), lineStart + skip, nChunks, warns) });
  }
  return blocks;
}

/** Các [n] thực sự xuất hiện (hợp lệ) — dùng cho dòng "Đã kiểm tra n trích dẫn". */
export function citedNumbers(text: string, nChunks: number): number[] {
  const s = new Set<number>();
  for (const m of text.matchAll(CITE)) {
    const n = Number(m[1]);
    if (n >= 1 && n <= nChunks) s.add(n);
  }
  return [...s].sort((a, b) => a - b);
}

/** [n] gần nhất sau (rồi trước) vị trí lỗi trong cùng dòng: câu của lỗi trích chunk nào (để gắn "1 con số chưa khớp"). */
export function errorCiteN(text: string, e: CheckError, nChunks: number): number | null {
  const ls = text.lastIndexOf("\n", e.start) + 1;
  const le = text.indexOf("\n", e.end) < 0 ? text.length : text.indexOf("\n", e.end);
  const cites = [...text.slice(ls, le).matchAll(CITE)].map((m) => ({ at: ls + m.index!, n: Number(m[1]) })).filter((c) => c.n >= 1 && c.n <= nChunks);
  return (cites.find((c) => c.at >= e.end) ?? cites[cites.length - 1])?.n ?? null;
}
