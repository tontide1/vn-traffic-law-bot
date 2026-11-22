import { useEffect, useMemo, useRef, useState } from "react";
import {
  type CorpusDocument, type DocumentDetail, type LookupHit,
  fetchDocument, listDocuments, searchDocuments, trangThaiLabel,
} from "../lib/documents";
import { formatDate, hieuLucLabel } from "../lib/format";
import { type Snippet, snippetAround } from "../lib/search";
import { SidePanel } from "./SidePanel";

const MIN_Q = 2;
const DEBOUNCE_MS = 250;

const btn = "h-8 px-3 rounded-lg border border-line text-ink-mute text-[13px] font-semibold";
const th = "text-left font-semibold text-ink-faint px-3 py-2 whitespace-nowrap";
const td = "px-3 py-2 align-top text-ink-soft";

interface DocGroup { doc_id: string; so_hieu: string; ten: string; hits: LookupHit[] }

const Snip = ({ s }: { s: Snippet }) => (
  <>{s.before}<mark className="bg-mark text-ink rounded-sm">{s.hit}</mark>{s.after}</>
);

export function DocumentsView({ onBack }: { onBack: () => void }) {
  const [docs, setDocs] = useState<CorpusDocument[] | null>(null);
  const [docsError, setDocsError] = useState(false);
  const [text, setText] = useState("");
  const [query, setQuery] = useState("");
  const [hits, setHits] = useState<LookupHit[] | null>(null);
  const [hitsLoading, setHitsLoading] = useState(false);
  const [hitsError, setHitsError] = useState(false);
  const [detail, setDetail] = useState<DocumentDetail | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState(false);
  const [focusDieu, setFocusDieu] = useState<string | null>(null);
  const provRefs = useRef<Record<number, HTMLDivElement | null>>({});

  useEffect(() => {
    let live = true;
    listDocuments().then((d) => live && setDocs(d)).catch(() => live && setDocsError(true));
    return () => { live = false; };
  }, []);

  useEffect(() => {
    const t = setTimeout(() => setQuery(text.trim()), DEBOUNCE_MS);
    return () => clearTimeout(t);
  }, [text]);

  // Backend trả rỗng với `q` dưới 2 ký tự: chặn ngay ở đây để mỗi lần gõ không tạo request vô ích.
  useEffect(() => {
    if (query.length < MIN_Q) {
      setHits(null);
      setHitsLoading(false);
      setHitsError(false);
      return;
    }
    let live = true;
    setHitsLoading(true);
    setHitsError(false);
    searchDocuments(query)
      .then((h) => { if (live) setHits(h); })
      .catch(() => { if (live) { setHits([]); setHitsError(true); } })
      .finally(() => { if (live) setHitsLoading(false); });
    return () => { live = false; };
  }, [query]);

  useEffect(() => {
    if (!detail || focusDieu == null) return;
    // So khớp CHÍNH XÁC ("Điều 9" không được khớp "Điều 90"); `address` NULL ở dòng preamble.
    const at = detail.provisions.findIndex((x) => x.address === focusDieu);
    const el = at >= 0 ? provRefs.current[at] : null;
    if (el) el.scrollIntoView({ block: "start" });
    setFocusDieu(null);
  }, [detail, focusDieu]);

  const groups = useMemo(() => {
    const byDoc = new Map<string, DocGroup>();
    for (const h of hits ?? []) {
      const g = byDoc.get(h.doc_id) ?? { doc_id: h.doc_id, so_hieu: h.so_hieu ?? h.doc_id, ten: h.ten ?? "", hits: [] };
      g.hits.push(h);
      byDoc.set(h.doc_id, g);
    }
    return [...byDoc.values()];
  }, [hits]);

  const openDetail = async (docId: string, dieu: string | null) => {
    setDetail(null);
    setDetailError(false);
    setFocusDieu(dieu);
    setDetailLoading(true);
    try {
      setDetail(await fetchDocument(docId));
    } catch {
      setDetailError(true);
    } finally {
      setDetailLoading(false);
    }
  };

  const closeDetail = () => { setDetail(null); setDetailError(false); };
  // Đọc trước khi JSX thu hẹp kiểu `detail` (nhánh không-detail nó là `never`).
  const openedDocId = detail?.document.doc_id ?? null;

  /** Toàn văn một văn bản trong panel phải; cả bảng và kết quả tìm kiếm đều mở bằng cách này. */
  const detailPanel = detail || detailLoading || detailError ? (
    <SidePanel title={detail?.document.ten ?? "Đang tải văn bản…"} onClose={closeDetail}
      meta={detail && (
        <>
          <span className="font-mono">{detail.document.so_hieu}</span>
          {" · "}{detail.document.trang_thai ? trangThaiLabel(detail.document.trang_thai) : "Chưa rõ hiệu lực"}
          {formatDate(detail.document.ngay_hieu_luc) ? ` · Hiệu lực từ ${formatDate(detail.document.ngay_hieu_luc)}` : ""}
        </>
      )}>
      {detailLoading && <p className="text-ink-faint">Đang tải văn bản…</p>}
      {detailError && <p role="alert" className="text-[#B42318]">Không tải được văn bản này, hãy thử lại.</p>}
      {detail && (
        <>
          {detail.provisions.length === 0 && <p className="text-ink-faint">Văn bản chưa có điều khoản nào trong kho dữ liệu.</p>}
          <div className="flex flex-col divide-y divide-line">
            {detail.provisions.map((p, i) => (
              // `id` NULL ở 44 dòng của một văn bản (preamble) nên không dùng làm key/ref.
              <div key={`${p.id ?? p.kind}:${i}`} ref={(el) => { provRefs.current[i] = el; }} className="py-3 flex flex-col gap-1">
                <div className="flex flex-wrap items-baseline gap-2">
                  {p.address && <span className="font-semibold text-ink">{p.address}</span>}
                  {p.status && <span className="text-[12px] font-semibold text-ink-faint">{hieuLucLabel(p.status)}</span>}
                </div>
                <p className="text-ink-soft whitespace-pre-wrap">{p.text}</p>
              </div>
            ))}
          </div>
        </>
      )}
    </SidePanel>
  ) : null;

  return (
    <div className="w-full px-4 sm:px-6 pt-4 pb-8 flex flex-col gap-4 text-[14px]">
      <div className="flex items-center justify-between gap-3">
        <h1 className="text-[18px] font-extrabold text-ink">Văn bản pháp luật</h1>
        <button type="button" onClick={onBack} className={btn}>Về trò chuyện</button>
      </div>

      {detailPanel}
      {/* Bảng/kết quả tìm kiếm luôn ở đây; panel chi tiết đè lên trên, đóng là thấy lại. */}
      <>
          <input
            value={text} onChange={(e) => setText(e.target.value)} aria-label="Tìm trong văn bản pháp luật"
            placeholder="Tìm theo số hiệu, điều, khoản hoặc nội dung…"
            className="w-full h-10 rounded-xl border border-line bg-surface px-3 text-[14px] text-ink outline-none placeholder:text-ink-ghost"
          />
          {query.length >= MIN_Q ? (
            <>
              {hitsLoading && <p className="text-ink-faint">Đang tra cứu…</p>}
              {!hitsLoading && hitsError && <p role="alert" className="text-[#B42318]">Không tra cứu được, hãy thử lại.</p>}
              {!hitsLoading && !hitsError && groups.length === 0 && <p className="text-ink-faint">Không tìm thấy điều khoản nào khớp.</p>}
              {!hitsLoading && groups.length > 0 && (
                <div className="flex flex-col gap-3">
                  {groups.map((g) => (
                    <section key={g.doc_id} className="rounded-xl border border-line bg-surface overflow-hidden">
                      <div className="px-3 py-2 border-b border-line bg-surface-2 flex flex-col gap-0.5">
                        <span className="font-mono text-[13px] text-ink-faint">{g.so_hieu}</span>
                        <span className="font-semibold text-ink">{g.ten}</span>
                      </div>
                      <div className="flex flex-col divide-y divide-line">
                        {g.hits.map((h, i) => {
                          const snip = snippetAround(h.snippet, query);
                          return (
                            <button key={`${h.dia_chi}-${i}`} type="button" onClick={() => void openDetail(g.doc_id, h.dieu)}
                              className="px-3 py-2.5 text-left flex flex-col gap-0.5 hover:bg-surface-2">
                              <span className="flex flex-wrap items-baseline gap-2">
                                <span className="font-semibold text-ink">{h.dia_chi}</span>
                                {h.hieu_luc && <span className="text-[12px] font-semibold text-ink-faint">{hieuLucLabel(h.hieu_luc)}</span>}
                              </span>
                              <span className="text-[13px] text-ink-mute line-clamp-2">{snip ? <Snip s={snip} /> : h.snippet}</span>
                            </button>
                          );
                        })}
                      </div>
                    </section>
                  ))}
                </div>
              )}
            </>
          ) : (
            <>
              {docsError && <p role="alert" className="text-[#B42318]">Không tải được danh sách văn bản, hãy thử lại.</p>}
              {!docsError && !docs && <p className="text-ink-faint">Đang tải…</p>}
              {docs && docs.length === 0 && <p className="text-ink-faint">Chưa có văn bản nào.</p>}
              {docs && docs.length > 0 && (
                <div className="overflow-x-auto rounded-xl border border-line bg-surface">
                  <table className="w-full min-w-[560px] border-collapse">
                    <thead className="bg-surface-2 border-b border-line">
                      <tr>
                        <th className={th}>Số hiệu</th>
                        <th className={th}>Tên văn bản</th>
                        <th className={th}>Trạng thái hiệu lực</th>
                      </tr>
                    </thead>
                    <tbody>
                      {docs.map((d) => (
                        <tr key={d.doc_id} onClick={() => void openDetail(d.doc_id, null)}
                          className={`border-b border-line last:border-b-0 cursor-pointer hover:bg-surface-2 ${openedDocId === d.doc_id ? "bg-brand-50" : ""}`}>
                          <td className={`${td} font-mono whitespace-nowrap`}>{d.so_hieu}</td>
                          <td className={td}>{d.ten}</td>
                          <td className={`${td} whitespace-nowrap`}>{trangThaiLabel(d.trang_thai)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </>
          )}
      </>
    </div>
  );
}
