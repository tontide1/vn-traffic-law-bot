import { ArrowUp, Info, Paperclip, Search } from "lucide-react";
import { useState } from "react";
import { rowsFor } from "../lib/composer";
import { SoonBadge, SoonButton } from "./ui";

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
  const soon = "inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md border border-line bg-surface-2 text-[12px] font-medium text-ink-ghost whitespace-nowrap";
  return (
    <>
      {/* Dải nút "Sắp có" đặt ngay trên khung gõ (ngoài khung) — markup SoonButton giữ nguyên, chỉ đổi vị trí
          để khung input thấp hơn (chủ dự án chọn 21/11). */}
      <div className="flex items-center gap-2 min-w-0 flex-wrap mb-2">
        <SoonButton className={soon}><Paperclip className="w-3.5 h-3.5" /><span>Đính kèm ảnh/biên bản</span><SoonBadge /></SoonButton>
        <SoonButton className={soon}><Search className="w-3.5 h-3.5" /><span>Tra cứu văn bản</span><SoonBadge /></SoonButton>
      </div>
      <div className={`relative w-full rounded-xl border border-line-3 p-3 sm:p-4 ${locked ? "bg-surface-2" : "bg-surface"}`}>
        <textarea
          value={v} rows={rowsFor(v)} disabled={locked} placeholder={placeholder} aria-label="Câu hỏi"
          onChange={(e) => setV(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); submit(); } }}
          className={`w-full resize-none bg-transparent outline-none text-[14.5px] font-medium text-ink placeholder:text-ink-ghost disabled:cursor-not-allowed ${busy ? "pr-28" : "pr-12"}`}
        />
        {busy ? (
          <button type="button" onClick={onStop} className="absolute right-3 bottom-3 sm:right-4 sm:bottom-4 h-10 pl-3 pr-4 rounded-lg bg-ink text-paper text-[13px] font-semibold flex items-center gap-2">
            <span className="w-3 h-3 rounded-[3px] bg-paper" />Dừng tạo
          </button>
        ) : (
          <button type="button" onClick={submit} disabled={locked || !v.trim()} aria-label="Gửi câu hỏi"
            className="absolute right-3 bottom-3 sm:right-4 sm:bottom-4 w-10 h-10 rounded-full bg-brand-400 text-white flex items-center justify-center disabled:bg-line-2 disabled:text-ink-ghost disabled:cursor-not-allowed">
            <ArrowUp className="w-5 h-5 stroke-[2.5]" />
          </button>
        )}
      </div>
      {note && (
        <p className="mt-2.5 flex items-start justify-center gap-1.5 text-[12px] leading-[1.55] text-ink-soft text-center">
          <Info className="w-3.5 h-3.5 text-ink-ghost shrink-0 mt-px" />
          <span>Thông tin chỉ mang tính tham khảo, không thay thế tư vấn pháp lý.</span>
        </p>
      )}
    </>
  );
}
