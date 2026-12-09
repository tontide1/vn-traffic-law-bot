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
const HEADING_KINDS = new Set(["chapter", "section"]);

/** Nhãn "Chương I"/"Mục 1" nằm dính ngay đầu `text` (parser không tách):
 * "Chương INHỮNG QUY ĐỊNH CHUNG", "Mục 1\u00a0VI PHẠM…" (238/238 dòng khớp). */
const LABEL_RE = /^(Chương|Mục|Phần)\s+([IVXL]+|\d+)\s*[.:]?\s*/i;
/** Loại văn bản dán liền tiêu đề: "NGHỊ ĐỊNHQuy định xử phạt…" (2/1.323 dòng preamble). */
const DOC_TYPES = [
  "THÔNG TƯ LIÊN TỊCH", "THÔNG TƯ", "NGHỊ ĐỊNH", "NGHỊ QUYẾT", "QUYẾT ĐỊNH",
  "BỘ LUẬT", "LUẬT", "PHÁP LỆNH", "CHỈ THỊ", "QUY CHẾ", "THÔNG BÁO",
];

const chuanHoa = (s: string) => s.replace(/\u00a0/g, " ");

/** Tách nhãn Chương/Mục khỏi tiêu đề đã dính trong text; nhãn in hoa lại cho đều (3 dòng
 * trong kho lưu "CHƯƠNG V" còn `address` là "Chương V"). */
function tachNhan(text: string): { nhan: string | null; tieuDe: string } {
  const t = chuanHoa(text).trim();
  const m = LABEL_RE.exec(t);
  if (!m) return { nhan: null, tieuDe: t };
  const tu = m[1][0].toUpperCase() + m[1].slice(1).toLowerCase();
  return { nhan: `${tu} ${m[2].toUpperCase()}`, tieuDe: t.slice(m[0].length).trim() };
}

function tachLoai(text: string): { loai: string | null; con: string } {
  const t = chuanHoa(text).trim();
  for (const p of DOC_TYPES) {
    if (t.startsWith(p) && t.length > p.length && !/\s/.test(t[p.length])) {
      return { loai: p, con: t.slice(p.length).trim() };
    }
  }
  return { loai: null, con: t };
}

/** Nhãn hiệu lực chỉ có nghĩa khi điều khoản bị sửa đổi/bãi bỏ; "Còn hiệu lực" là
 * mặc định của 31.181/32.040 dòng nên hiện ra chỉ thành nhiễu lặp ở mọi dòng. */
const canhBao = (status: string | null) =>
  status === "bi_sua_doi" || status === "bi_bai_bo" ? hieuLucLabel(status) : null;

const btn = "h-8 px-3 rounded-lg border-[1.5px] border-line-3 hover:border-brand-400 bg-surface shadow-[var(--shadow-xs)] text-ink-mute hover:text-ink text-[13px] font-semibold transition-all";
const th = "text-left text-[12px] font-semibold uppercase tracking-[0.03em] text-ink-soft px-3 py-2.5 whitespace-nowrap";
const td = "px-3 py-3 align-top text-[13.5px] text-ink-body";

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
    <SidePanel wide title={detail?.document.ten ?? "Đang tải văn bản…"} onClose={closeDetail}
      meta={detail && (
        <>
          <span className="font-mono">{detail.document.so_hieu}</span>
          {" · "}{detail.document.trang_thai ? trangThaiLabel(detail.document.trang_thai) : "Chưa rõ hiệu lực"}
          {formatDate(detail.document.ngay_hieu_luc) ? ` · Hiệu lực từ ${formatDate(detail.document.ngay_hieu_luc)}` : ""}
        </>
      )}>
      {detailLoading && <p className="text-ink-mute">Đang tải văn bản…</p>}
      {detailError && <p role="alert" className="text-err">Không tải được văn bản này, hãy thử lại.</p>}
      {detail && (
        <>
          {detail.provisions.length === 0 && <p className="text-ink-mute">Văn bản chưa có điều khoản nào trong kho dữ liệu.</p>}
          <div className="flex flex-col">
            {detail.provisions.map((p, i) => {
              // `id` NULL ở 44 dòng của một văn bản (preamble) nên không dùng làm key/ref.
              const key = `${p.id ?? p.kind}:${i}`;
              const ref = (el: HTMLDivElement | null) => { provRefs.current[i] = el; };
              const chip = canhBao(p.status);
              const nhan = chip && <p className="mt-0.5 text-[12px] font-semibold text-warn-title">{chip}</p>;

              if (HEADING_KINDS.has(p.kind)) {
                const h = tachNhan(p.text);
                return (
                  <div key={key} ref={ref} className="mt-6 flex flex-col items-center first:mt-0">
                    <p className="text-[13px] font-bold uppercase tracking-wide text-ink">{h.nhan ?? p.address}</p>
                    {h.tieuDe && <p className="mt-1 text-center text-[14px] font-semibold text-ink whitespace-pre-wrap">{h.tieuDe}</p>}
                    {nhan}
                  </div>
                );
              }

              if (p.kind === "preamble") {
                const { loai, con } = tachLoai(p.text);
                return (
                  <div key={key} ref={ref} className="mt-1.5 first:mt-0">
                    {loai && <p className="text-center text-[15px] font-bold uppercase text-ink">{loai}</p>}
                    <p className={`whitespace-pre-wrap leading-[1.75] text-ink-body ${loai ? "mt-1 text-center font-semibold text-ink" : ""}`}>{con}</p>
                    {nhan}
                  </div>
                );
              }

              // Địa chỉ của clause/item/content chỉ là nhãn khối cha (19 giá trị "Điểm a" cho 5.948
              // dòng) còn câu chữ đã tự mang số thứ tự ("2. …", "a) …") ⇒ không in lại.
              return (
                <div key={key} ref={ref} className={p.kind === "article" ? "mt-4" : "mt-1.5"}>
                  <p className={`whitespace-pre-wrap leading-[1.75] ${p.kind === "article" ? "font-semibold text-ink text-[14px]" : "text-ink-body"}`}>{p.text}</p>
                  {nhan}
                </div>
              );
            })}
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
            className="w-full h-10 rounded-xl border-[1.5px] border-line-3 bg-surface px-3 text-[14px] text-ink outline-none focus:border-brand-400"
          />
          {query.length >= MIN_Q ? (
            <>
              {hitsLoading && <p className="text-ink-mute">Đang tra cứu…</p>}
              {!hitsLoading && hitsError && <p role="alert" className="text-err">Không tra cứu được, hãy thử lại.</p>}
              {!hitsLoading && !hitsError && groups.length === 0 && <p className="text-ink-mute">Không tìm thấy điều khoản nào khớp.</p>}
              {!hitsLoading && groups.length > 0 && (
                <div className="flex flex-col gap-3">
                  {groups.map((g) => (
                    <section key={g.doc_id} className="rounded-xl border border-line-2 bg-surface overflow-hidden">
                      <div className="px-3 py-2 border-b border-line-2 bg-surface-2 flex flex-col gap-0.5">
                        <span className="font-mono text-[13px] text-ink-mute">{g.so_hieu}</span>
                        <span className="font-semibold text-ink">{g.ten}</span>
                      </div>
                      <div className="flex flex-col divide-y divide-line">
                        {g.hits.map((h, i) => {
                          const snip = snippetAround(h.snippet, query);
                          return (
                            <button key={`${h.dia_chi}-${i}`} type="button" onClick={() => void openDetail(g.doc_id, h.dieu)}
                              className="px-3 py-2.5 text-left flex flex-col gap-0.5 hover:bg-surface-2 transition-colors">
                              <span className="flex flex-wrap items-baseline gap-2">
                                <span className="font-semibold text-ink">{h.dia_chi}</span>
                                {canhBao(h.hieu_luc) && <span className="text-[12px] font-semibold text-warn-title">{canhBao(h.hieu_luc)}</span>}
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
              {docsError && <p role="alert" className="text-err">Không tải được danh sách văn bản, hãy thử lại.</p>}
              {!docsError && !docs && <p className="text-ink-mute">Đang tải…</p>}
              {docs && docs.length === 0 && <p className="text-ink-mute">Chưa có văn bản nào.</p>}
              {docs && docs.length > 0 && (
                <div className="overflow-x-auto rounded-xl border-[1.5px] border-line-2 bg-surface shadow-[var(--shadow-sm)]">
                  <table className="w-full min-w-[560px] border-collapse">
                    <thead className="bg-surface-2 border-b border-line-2">
                      <tr>
                        <th className={th}>Số hiệu</th>
                        <th className={th}>Tên văn bản</th>
                        <th className={th}>Trạng thái hiệu lực</th>
                      </tr>
                    </thead>
                    <tbody>
                      {docs.map((d) => (
                        <tr key={d.doc_id} onClick={() => void openDetail(d.doc_id, null)}
                          className={`border-b border-line last:border-b-0 cursor-pointer hover:bg-surface-2 transition-colors ${openedDocId === d.doc_id ? "bg-brand-50" : ""}`}>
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
