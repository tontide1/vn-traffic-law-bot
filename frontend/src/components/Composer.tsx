import { ArrowUp, Info } from "lucide-react";
import { useState } from "react";
import { rowsFor } from "../lib/composer";

interface Props {
  placeholder: string;
  busy: boolean;
  locked: boolean;
  onSend: (q: string) => void;
  onStop: () => void;
  note?: boolean;
}

export function Composer({ placeholder, busy, locked, onSend, onStop, note = true }: Props) {
  const [v, setV] = useState("");
  const submit = () => {
    const q = v.trim();
    if (!q || busy || locked) return;
    onSend(q);
    setV("");
  };
  return (
    <>
      {/* Nút nằm trong luồng flex, không absolute: khi absolute thì đệm trên 25px dưới 17px (đo), nhìn lệch bốn phía. */}
      <div className={`relative w-full rounded-xl border-[1.5px] border-line-3 p-3 sm:p-4 shadow-[var(--shadow-sm)] transition-colors focus-within:border-brand-500 focus-within:ring-2 focus-within:ring-brand-400/30 ${locked ? "bg-surface-2" : "bg-surface"}`}>
        <div className="flex items-end gap-2">
          <textarea
            value={v} rows={rowsFor(v)} disabled={locked} placeholder={placeholder} aria-label="Câu hỏi"
            onChange={(e) => setV(e.target.value)}
            onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); submit(); } }}
            className="flex-1 min-w-0 resize-none bg-transparent outline-none text-[14px] font-medium leading-5 text-ink disabled:cursor-not-allowed"
          />
          {busy ? (
            <button type="button" onClick={onStop} className="shrink-0 h-10 pl-3 pr-4 rounded-lg bg-ink text-paper text-[13px] font-semibold flex items-center gap-2">
              <span className="w-3 h-3 rounded-[3px] bg-paper" />Dừng tạo
            </button>
          ) : (
            <button type="button" onClick={submit} disabled={locked || !v.trim()} aria-label="Gửi câu hỏi"
              className="shrink-0 w-10 h-10 rounded-full bg-brand-700 text-white flex items-center justify-center disabled:bg-line-2 disabled:text-ink-ghost disabled:cursor-not-allowed">
              <ArrowUp className="w-5 h-5 stroke-[2.5]" />
            </button>
          )}
        </div>
      </div>
      {note && (
        <p className="mt-2.5 flex items-start justify-center gap-1.5 text-[13px] leading-[1.55] text-ink-soft text-center">
          <Info className="w-3.5 h-3.5 text-ink-ghost shrink-0 mt-px" />
          <span>Thông tin chỉ mang tính tham khảo, không thay thế tư vấn pháp lý.</span>
        </p>
      )}
    </>
  );
}
