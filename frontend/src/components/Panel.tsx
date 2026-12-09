import { CalendarCheck, ChevronLeft, ChevronRight, Copy, Info, X } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import type { DisplayOrder } from "../lib/answerText";
import { fetchDocument, trangThaiLabel } from "../lib/documents";
import type { DocumentDetail, DocumentProvision } from "../lib/documents";
import { formatDate, hieuLucLabel, splitSoHieu } from "../lib/format";
import type { Chunk } from "../lib/types";

export function Address({ c }: { c: Chunk }) {
  const [a, code, b] = splitSoHieu(c.dia_chi, c.so_hieu);
  return <>{a}{code && <span className="code">{code}</span>}{b}</>;
}

type Tab = "trich_dan" | "toan_van";

/** Ba trạng thái của một lần tải toàn văn; lỗi được giữ lại để người dùng bấm "Thử lại". */
type FullText = { state: "loading" } | { state: "error" } | { state: "ok"; detail: DocumentDetail };

const NO_MATCH = { article: -1, clause: -1 };

/**
 * Chỉ số provision của điều/khoản đang trích (`-1` khi không khớp).
 *
 * `address` của dòng khoản chỉ là "Khoản 5" (lặp ở nhiều điều của cùng văn bản, không kèm số
 * điều) nên không so khớp một mình được: phải tìm khoản ĐẦU TIÊN sau dòng điều đang trích.
 */
function matchProvision(provisions: DocumentProvision[], c: Chunk) {
  const article = c.dieu ? provisions.findIndex((p) => p.kind === "article" && p.address === c.dieu) : -1;
  const clause = c.khoan
    ? provisions.findIndex((p, i) => i > article && p.kind === "clause" && p.address === c.khoan)
    : -1;
  return { article, clause };
}

interface Props { chunks: Chunk[]; n: number; onN: (n: number) => void; onClose: () => void; order: DisplayOrder }

/** Panel nguyên văn: desktop = cột phải; mobile = sheet trượt từ dưới (cùng một phần tử, đổi class theo breakpoint). */
export function Panel({ chunks, n, onN, onClose, order }: Props) {
  const [tab, setTab] = useState<Tab>("trich_dan");
  const [fullText, setFullText] = useState<Record<string, FullText>>({});
  const scrollRef = useRef<HTMLDivElement | null>(null);

  const c = chunks[n - 1];
  // `#pN` là hậu tố ID máy của VBHN; backend nhận `doc_id` gốc.
  const docId = c ? c.doc_id.split("#", 1)[0] : "";
  const entry = fullText[docId];

  const load = useCallback((id: string) => {
    setFullText((m) => ({ ...m, [id]: { state: "loading" } }));
    fetchDocument(id).then(
      (detail) => setFullText((m) => ({ ...m, [id]: { state: "ok", detail } })),
      () => setFullText((m) => ({ ...m, [id]: { state: "error" } })),
    );
  }, []);

  useEffect(() => {
    if (tab !== "toan_van" || !docId || entry) return;
    load(docId);
  }, [tab, docId, entry, load]);

  const match = entry?.state === "ok" && c ? matchProvision(entry.detail.provisions, c) : NO_MATCH;
  const scrollIdx = match.clause >= 0 ? match.clause : match.article;

  // Một phần tử duy nhất cho cả sheet mobile và cột phải desktop nên chỉ một lần cuộn.
  useEffect(() => {
    if (tab !== "toan_van") return;
    scrollRef.current?.scrollIntoView({ block: "start" });
  }, [tab, docId, scrollIdx]);

  if (!c) return null;
  const date = formatDate(c.ngay_hieu_luc);
  // Lướt theo thứ tự HIỂN THỊ để số trong pager luôn tăng/giảm liền 1..N, không nhảy theo số nội bộ.
  const at = order.byDisp.indexOf(n);
  const step = (delta: number) => onN(order.byDisp[(at + delta + order.byDisp.length) % order.byDisp.length]);
  const prev = () => step(-1);
  const next = () => step(1);
  const show = order.disp.get(n) ?? n;

  // Không `truncate`: nhãn tab bị cắt thành "Nguyên văn trích…" ở 375px; tablist cuộn ngang thay vì cắt chữ.
  const tabClass = (t: Tab) =>
    `pb-3 whitespace-nowrap shrink-0 ${tab === t ? "text-ink border-b-2 border-brand-400 -mb-px" : "text-ink-mute"}`;

  const doc = entry?.state === "ok" ? entry.detail.document : null;
  const docDate = formatDate(doc?.ngay_hieu_luc ?? null);
  const docMeta = [doc?.trang_thai && trangThaiLabel(doc.trang_thai), docDate && `Hiệu lực từ ${docDate}`]
    .filter(Boolean)
    .join(" · ");
  const provisions = entry?.state === "ok" ? entry.detail.provisions : [];

  return (
    <>
      <div className="fixed inset-0 z-20 bg-[#2E3E58]/30 min-[1280px]:hidden animate-scrim" onClick={onClose} role="presentation" />
      <aside aria-label="Nguyên văn trích dẫn"
        className="fixed z-30 inset-x-0 bottom-0 h-[78vh] animate-sheet-up min-[1280px]:static min-[1280px]:z-auto min-[1280px]:h-full min-[1280px]:w-[min(540px,42vw)] min-[1280px]:shrink-0 min-[1280px]:p-3 min-[1280px]:pl-0 min-[1280px]:animate-panel-in">
        <div className="h-full bg-surface rounded-t-2xl min-[1280px]:rounded-xl border-[1.5px] border-line-2 flex flex-col overflow-hidden shadow-xl min-[1280px]:shadow-[var(--shadow-sm)]">
          <div className="h-14 px-4 sm:px-5 flex items-end justify-between border-b border-line shrink-0">
            <div role="tablist" aria-label="Chế độ xem panel" className="flex items-end gap-3 sm:gap-6 text-[14px] font-semibold min-w-0 overflow-x-auto [scrollbar-width:none] [&::-webkit-scrollbar]:hidden">
              <button type="button" role="tab" aria-selected={tab === "trich_dan"} aria-label="Nguyên văn trích dẫn" onClick={() => setTab("trich_dan")} className={tabClass("trich_dan")}>
                <span aria-hidden="true" className="sm:hidden">Trích dẫn</span>
                <span aria-hidden="true" className="hidden sm:inline">Nguyên văn trích dẫn</span>
              </button>
              <button type="button" role="tab" aria-selected={tab === "toan_van"} onClick={() => setTab("toan_van")} className={tabClass("toan_van")}>Toàn văn</button>
            </div>
            <div className="pb-2.5 flex items-center gap-1 text-ink-mute shrink-0">
              {tab === "trich_dan" && (
                <>
                  <button type="button" onClick={prev} aria-label="Trích dẫn trước" className="w-7 h-7 rounded-lg border-[1.5px] border-line-3 hover:border-brand-400 flex items-center justify-center transition-colors"><ChevronLeft className="w-4 h-4" /></button>
                  <span className="text-[13px] font-semibold text-ink-mute px-1">{show} / {chunks.length}</span>
                  <button type="button" onClick={next} aria-label="Trích dẫn sau" className="w-7 h-7 rounded-lg border-[1.5px] border-line-3 hover:border-brand-400 flex items-center justify-center transition-colors"><ChevronRight className="w-4 h-4" /></button>
                </>
              )}
              <button type="button" onClick={onClose} title="Đóng" aria-label="Đóng" className="ml-2 w-7 h-7 rounded-lg flex items-center justify-center"><X className="w-4 h-4" /></button>
            </div>
          </div>
          <div role="tabpanel" className="flex-1 overflow-y-auto px-4 sm:px-6 py-5 flex flex-col gap-4 min-w-0">
            {tab === "trich_dan" ? (
              <>
                <div>
                  <div className="flex items-center gap-2"><span className="cite is-active"><span className="n">{show}</span></span><span className="text-[12px] font-semibold uppercase tracking-wider text-ink-mute">Địa chỉ pháp lý</span></div>
                  <h2 className="mt-2 text-[17px] font-bold text-ink leading-snug"><Address c={c} /></h2>
                  <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-[13px]">
                    <span className="status"><span className="dot" />{hieuLucLabel(c.hieu_luc)}</span>
                    {date && <span className="inline-flex items-center gap-1 text-ink-mute"><CalendarCheck className="w-3.5 h-3.5 text-ink-faint" />Hiệu lực từ {date}</span>}
                  </div>
                  {c.ghi_chu.length > 0 && (
                    <div className="mt-3 flex items-start gap-2 rounded-xl bg-surface-2 border border-line px-3 py-2 text-[13px] text-ink-soft">
                      <Info className="w-4 h-4 text-brand-400 shrink-0 mt-px" />
                      <span><b className="text-ink">Ghi chú hiệu lực:</b> {c.ghi_chu.join(" ")}</span>
                    </div>
                  )}
                </div>
                <p className="hl text-[14px] leading-[1.75] whitespace-pre-wrap" style={{ overflowWrap: "anywhere" }}>{c.noi_dung}</p>
              </>
            ) : (
              <>
                {doc && (
                  <div>
                    <div className="text-[12px] font-semibold uppercase tracking-wider text-ink-mute">Toàn văn văn bản</div>
                    <h2 className="mt-1 text-[15px] font-bold text-ink leading-snug">{doc.so_hieu} · {doc.ten}</h2>
                    {docMeta && <div className="mt-1 text-[13px] text-ink-mute">{docMeta}</div>}
                  </div>
                )}
                {(!entry || entry.state === "loading") && <p className="text-[14px] text-ink-mute">Đang tải toàn văn…</p>}
                {entry?.state === "error" && (
                  <div className="flex flex-col items-start gap-3">
                    <p className="text-[14px] text-ink-soft">Không tải được toàn văn, thử lại.</p>
                    <button type="button" onClick={() => load(docId)} className="h-8 px-3 rounded-lg border-[1.5px] border-line-3 hover:border-brand-400 text-[13px] font-semibold text-ink transition-colors">Thử lại</button>
                  </div>
                )}
                <div className="flex flex-col gap-2 text-[14px] leading-[1.75] text-ink-body">
                  {provisions.map((p, i) => {
                    const prevAddress = provisions[i - 1]?.address;
                    const lit = i === match.article || i === match.clause;
                    return (
                      <div key={`${p.id ?? p.kind}:${i}`} ref={i === scrollIdx ? scrollRef : undefined}
                        className={`border-l-2 pl-2.5 pr-2 ${lit ? "rounded-lg bg-brand-50 border-brand-400 py-1.5" : "border-transparent"}`}>
                        {p.address && p.address !== prevAddress && <div className="text-[12px] font-semibold uppercase tracking-wide text-ink-mute">{p.address}</div>}
                        <p className="whitespace-pre-wrap" style={{ overflowWrap: "anywhere" }}>{p.text}</p>
                        {p.status && p.status !== "con_hieu_luc" && <div className="mt-0.5 text-[12px] font-semibold text-ink-mute">{hieuLucLabel(p.status)}</div>}
                      </div>
                    );
                  })}
                </div>
              </>
            )}
          </div>
          <div className="shrink-0 px-4 sm:px-6 py-3 border-t border-line flex items-center justify-end text-[13px] text-ink-mute">
            <button type="button" onClick={() => navigator.clipboard?.writeText(`${c.dia_chi}\n${c.noi_dung}`)} className="inline-flex items-center gap-1.5 min-h-[24px]"><Copy className="w-3.5 h-3.5" />Sao chép trích dẫn</button>
          </div>
        </div>
      </aside>
    </>
  );
}
