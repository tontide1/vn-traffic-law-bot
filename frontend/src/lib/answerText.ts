import type { CheckError } from "./types";

// Lớp 5 (ADR-0025): câu trả lời hiển thị như văn bản thuần. Chỉ `[n]` → chip, giữ xuống dòng / gạch đầu dòng.
// Module này chỉ tạo cấu trúc dữ liệu; component React render qua text node nên không có đường HTML.

export type Seg =
  | { t: "text"; text: string }
  | { t: "cite"; n: number }
  | { t: "warn"; text: string; kind: string }
  | { t: "strong"; text: string };

export type Block =
  | { t: "para"; label: string | null; segs: Seg[] }
  | { t: "bullets"; items: Seg[][] };

const CITE = /\[(\d+)\]/g;
const LABEL = /^(Kết luận|Chi tiết)\s*:\s*/;
const BULLET = /^\s*[-*•]\s+/;

// Sáu loại con số pháp lý phải in đậm (spec P4 "Kiểm tra trích dẫn"): tiền đồng, điểm, tháng, ngày,
// tốc độ km/h, nồng độ cồn. Tách token số + đơn vị chứ không cả cụm — mô phỏng theo mockup 03,
// và không đổi nội dung chữ để offset tô vàng (loi.start/end) không lệch.
// Khoảng tiền có đơn vị chỉ ở số sau ("từ 800.000 đến 1.000.000 đồng") ⇒ đầu khoảng cũng đậm, bắt
// theo đúng quy định "bắt cả hai đầu" của citation_check.
const STRONG =
  /\d{1,3}(?:\.\d{3})+\s*đồng|\d{1,3}(?:\.\d{3})+(?=\s*(?:đến|tới|–|-)\s*\d{1,3}(?:\.\d{3})+\s*đồng)|\d+(?:[.,]\d+)?\s*(?:điểm|tháng|ngày|km\/h|miligam(?:\s*\/\s*(?:100\s*mililít\s*máu|1\s*lít\s*khí thở))?)/gi;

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
    if (n < 1 || n > nChunks) continue;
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
    // Đoạn tô vàng đã là nhấn mạnh sẵn: không tách thêm <b> bên trong để khỏi cắt đôi khoảng tô.
    else if (warn) segs.push({ t: "warn", text: piece, kind: warn.kind });
    else segs.push(...strongs(piece));
  }
  return segs;
}

/** Tách một chuỗi thuần thành text/strong — chỉ bọc span, chữ giữ nguyên từng ký tự. */
function strongs(piece: string): Seg[] {
  const out: Seg[] = [];
  let at = 0;
  for (const m of piece.matchAll(STRONG)) {
    if (m.index! > at) out.push({ t: "text", text: piece.slice(at, m.index) });
    out.push({ t: "strong", text: m[0] });
    at = m.index! + m[0].length;
  }
  if (at < piece.length) out.push({ t: "text", text: piece.slice(at) });
  return out;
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

export type DisplayOrder = { disp: Map<number, number>; byDisp: number[] };

/**
 * Số nội bộ n (thứ tự bảng bằng chứng, cũng là giá trị `[n]` model viết) → số hiển thị:
 * 1..k theo thứ tự xuất hiện trong câu trả lời, các chunk chưa trích xếp sau theo thứ tự bảng.
 * Số nội bộ KHÔNG đổi ở bất kỳ đâu ngoài giao diện: trace vẫn ghi `[n]` gốc nên eval G0/G1
 * (so câu trả lời trước/sau khi bỏ kiểm trích dẫn) vẫn so được.
 */
export function displayOrder(text: string, nChunks: number): DisplayOrder {
  const byDisp: number[] = [];
  const seen = new Set<number>();
  for (const m of text.matchAll(CITE)) {
    const n = Number(m[1]);
    if (n >= 1 && n <= nChunks && !seen.has(n)) { seen.add(n); byDisp.push(n); }
  }
  for (let n = 1; n <= nChunks; n++) if (!seen.has(n)) byDisp.push(n);
  const disp = new Map<number, number>();
  byDisp.forEach((n, i) => disp.set(n, i + 1));
  return { disp, byDisp };
}

/**
 * Bản sao cho clipboard: đánh số lại theo số hiển thị để dán ra ngoài khớp những gì đang thấy;
 * `[n]` ngoài 1..N giữ nguyên chữ (đúng hợp đồng ADR-0025 lớp 5).
 */
export function answerForCopy(text: string, nChunks: number): string {
  const { disp } = displayOrder(text, nChunks);
  return text.replace(CITE, (m, d: string) => {
    const k = disp.get(Number(d));
    return k ? `[${k}]` : m;
  });
}
