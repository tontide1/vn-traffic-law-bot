import { CalendarCheck, ChevronLeft, ChevronRight, Copy, Info, X } from "lucide-react";
import type { DisplayOrder } from "../lib/answerText";
import { formatDate, hieuLucLabel, splitSoHieu } from "../lib/format";
import type { Chunk } from "../lib/types";
import { SoonBadge, SOON } from "./ui";

export function Address({ c }: { c: Chunk }) {
  const [a, code, b] = splitSoHieu(c.dia_chi, c.so_hieu);
  return <>{a}{code && <span className="code">{code}</span>}{b}</>;
}

interface Props { chunks: Chunk[]; n: number; onN: (n: number) => void; onClose: () => void; order: DisplayOrder }

/** Panel nguyên văn: desktop = cột phải; mobile = sheet trượt từ dưới (cùng một phần tử, đổi class theo breakpoint). */
export function Panel({ chunks, n, onN, onClose, order }: Props) {
  const c = chunks[n - 1];
  if (!c) return null;
  const date = formatDate(c.ngay_hieu_luc);
  // Lướt theo thứ tự HIỂN THỊ để số trong pager luôn tăng/giảm liền 1..N, không nhảy theo số nội bộ.
  const at = order.byDisp.indexOf(n);
  const step = (delta: number) => onN(order.byDisp[(at + delta + order.byDisp.length) % order.byDisp.length]);
  const prev = () => step(-1);
  const next = () => step(1);
  const show = order.disp.get(n) ?? n;
  return (
    <>
      <div className="fixed inset-0 z-20 bg-[#2E3E58]/30 min-[1184px]:hidden animate-scrim" onClick={onClose} role="presentation" />
      <aside aria-label="Nguyên văn trích dẫn"
        className="fixed z-30 inset-x-0 bottom-0 h-[78vh] animate-sheet-up min-[1184px]:static min-[1184px]:z-auto min-[1184px]:h-full min-[1184px]:w-[540px] min-[1184px]:shrink-0 min-[1184px]:p-3 min-[1184px]:pl-0 min-[1184px]:animate-panel-in">
        <div className="h-full bg-surface rounded-t-2xl min-[1184px]:rounded-xl border border-line-2 flex flex-col overflow-hidden shadow-xl min-[1184px]:shadow-none">
          <div className="h-14 px-4 sm:px-5 flex items-end justify-between border-b border-line shrink-0">
            <div className="flex items-end gap-4 sm:gap-6 text-[13.5px] font-semibold min-w-0">
              <span className="pb-3 text-ink border-b-2 border-brand-400 -mb-px whitespace-nowrap">Nguyên văn trích dẫn</span>
              <span className="pb-3 text-ink-ghost hidden sm:inline-flex items-center gap-1.5 cursor-not-allowed" title={SOON} data-soon>Toàn văn <SoonBadge /></span>
            </div>
            <div className="pb-2.5 flex items-center gap-1 text-ink-faint shrink-0">
              <button type="button" onClick={prev} aria-label="Trích dẫn trước" className="w-7 h-7 rounded-lg border border-line flex items-center justify-center"><ChevronLeft className="w-4 h-4" /></button>
              <span className="text-[12px] font-semibold text-ink-mute px-1">{show} / {chunks.length}</span>
              <button type="button" onClick={next} aria-label="Trích dẫn sau" className="w-7 h-7 rounded-lg border border-line flex items-center justify-center"><ChevronRight className="w-4 h-4" /></button>
              <button type="button" onClick={onClose} title="Đóng" aria-label="Đóng" className="ml-2 w-7 h-7 rounded-lg flex items-center justify-center"><X className="w-4 h-4" /></button>
            </div>
          </div>
          <div className="flex-1 overflow-y-auto px-4 sm:px-6 py-5 flex flex-col gap-4 min-w-0">
            <div>
              <div className="flex items-center gap-2"><span className="cite is-active"><span className="n">{show}</span></span><span className="text-[11.5px] font-semibold uppercase tracking-wider text-ink-faint">Địa chỉ pháp lý</span></div>
              <h2 className="mt-2 text-[17px] font-bold text-ink leading-snug"><Address c={c} /></h2>
              <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-[12px]">
                <span className="status"><span className="dot" />{hieuLucLabel(c.hieu_luc)}</span>
                {date && <span className="inline-flex items-center gap-1 text-ink-mute"><CalendarCheck className="w-3.5 h-3.5 text-ink-faint" />Hiệu lực từ {date}</span>}
              </div>
              {c.ghi_chu.length > 0 && (
                <div className="mt-3 flex items-start gap-2 rounded-xl bg-surface-2 border border-line px-3 py-2 text-[12.5px] text-ink-soft">
                  <Info className="w-4 h-4 text-brand-400 shrink-0 mt-px" />
                  <span><b className="text-ink">Ghi chú hiệu lực:</b> {c.ghi_chu.join(" ")}</span>
                </div>
              )}
            </div>
            <p className="hl text-[13.5px] leading-[1.75] whitespace-pre-wrap" style={{ overflowWrap: "anywhere" }}>{c.noi_dung}</p>
          </div>
          <div className="shrink-0 px-4 sm:px-6 py-3 border-t border-line flex items-center justify-end text-[12px] text-ink-faint">
            <button type="button" onClick={() => navigator.clipboard?.writeText(`${c.dia_chi}\n${c.noi_dung}`)} className="inline-flex items-center gap-1.5"><Copy className="w-3.5 h-3.5" />Sao chép trích dẫn</button>
          </div>
        </div>
      </aside>
    </>
  );
}
