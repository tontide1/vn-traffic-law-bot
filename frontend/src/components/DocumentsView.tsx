import { useEffect, useState } from "react";
import { type CorpusDocument, listDocuments, trangThaiLabel } from "../lib/documents";

const btn = "h-8 px-3 rounded-lg border border-line text-ink-mute text-[12.5px] font-semibold";
const th = "text-left font-semibold text-ink-faint px-3 py-2 whitespace-nowrap";
const td = "px-3 py-2 align-top text-ink-soft";

export function DocumentsView({ onBack }: { onBack: () => void }) {
  const [docs, setDocs] = useState<CorpusDocument[] | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    let live = true;
    listDocuments().then((d) => live && setDocs(d)).catch(() => live && setError(true));
    return () => { live = false; };
  }, []);

  return (
    <div className="max-w-[960px] mx-auto w-full px-4 sm:px-6 pt-4 pb-8 flex flex-col gap-4 text-[13.5px]">
      <div className="flex items-center justify-between gap-3">
        <h1 className="text-[18px] font-extrabold text-ink">Văn bản pháp luật</h1>
        <button type="button" onClick={onBack} className={btn}>Về trò chuyện</button>
      </div>
      {error && <p role="alert" className="text-[#B42318]">Không tải được danh sách văn bản, hãy thử lại.</p>}
      {!error && !docs && <p className="text-ink-faint">Đang tải…</p>}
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
                <tr key={d.doc_id} className="border-b border-line last:border-b-0">
                  <td className={`${td} font-mono whitespace-nowrap`}>{d.so_hieu}</td>
                  <td className={td}>{d.ten}</td>
                  <td className={`${td} whitespace-nowrap`}>{trangThaiLabel(d.trang_thai)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
