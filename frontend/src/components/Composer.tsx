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
      <div className={`w-full rounded-xl border border-line-3 p-3 sm:p-4 ${locked ? "bg-surface-2" : "bg-surface"}`}>
        <textarea
          value={v} rows={rowsFor(v)} disabled={locked} placeholder={placeholder} aria-label="Câu hỏi"
          onChange={(e) => setV(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); submit(); } }}
          className="w-full resize-none bg-transparent outline-none text-[14.5px] font-medium text-ink placeholder:text-ink-ghost disabled:cursor-not-allowed"
        />
        <div className="flex items-center justify-between gap-2 pt-3 sm:pt-4">
          <div className="flex items-center gap-2 min-w-0 flex-wrap">
            <SoonButton className={soon}><Paperclip className="w-3.5 h-3.5" /><span>Đính kèm ảnh/biên bản</span><SoonBadge /></SoonButton>
            <SoonButton className={soon}><Search className="w-3.5 h-3.5" /><span>Tra cứu văn bản</span><SoonBadge /></SoonButton>
          </div>
          {busy ? (
            <button type="button" onClick={onStop} className="h-10 pl-3 pr-4 shrink-0 rounded-lg bg-ink text-paper text-[13px] font-semibold flex items-center gap-2">
              <span className="w-3 h-3 rounded-[3px] bg-paper" />Dừng tạo
            </button>
          ) : (
            <button type="button" onClick={submit} disabled={locked || !v.trim()} aria-label="Gửi câu hỏi"
              className="w-10 h-10 shrink-0 rounded-full bg-brand-400 text-white flex items-center justify-center disabled:bg-line-2 disabled:text-ink-ghost disabled:cursor-not-allowed">
              <ArrowUp className="w-5 h-5 stroke-[2.5]" />
            </button>
          )}
        </div>
      </div>
      {note && (
        <p className="mt-2.5 flex items-start justify-center gap-1.5 text-[11.5px] text-ink-faint text-center">
          <Info className="w-3.5 h-3.5 text-ink-ghost shrink-0 mt-px" />
          <span>Thông tin chỉ mang tính tham khảo và không thay thế tư vấn pháp lý. Câu hỏi được lưu để cải thiện chất lượng trả lời; với tài khoản, câu hỏi gắn với email của bạn. Dữ liệu được xoá sau khi bảo vệ đồ án.</span>
        </p>
      )}
    </>
  );
}
