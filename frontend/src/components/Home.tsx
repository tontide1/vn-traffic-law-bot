import { PencilLine } from "lucide-react";
import type { ReactNode } from "react";
import { Logo } from "./ui";

// 4 câu gợi ý lấy từ dev set (docs/gold/devset-v1-colloquial.jsonl), nhóm theo chủ đề — khớp mockup 01.
// Chạy thật 31/10/2026: "Vượt đèn đỏ thì bị phạt thế nào?" trả "không tìm thấy căn cứ nêu mức phạt" và câu giấy
// phép liên vận trả lời theo provision đã sửa đổi, nên thay bằng hai câu đã đo là trả lời có trích dẫn (ticket 17).
const GROUPS: [string, string[]][] = [
  ["Xử phạt vi phạm", ["Đi xe máy không đội mũ bảo hiểm bị phạt bao nhiêu?", "Đi trong khu dân cư mà cứ bấm còi liên tục có bị phạt không?"]],
  ["Thủ tục & phạt nguội", ["Bị camera ghi hình lỗi giao thông thì làm sao biết để nộp phạt nguội?", "Bị phạt nguội thì có được xem lại hình ảnh vi phạm không?"]],
];

export function Home({ onAsk, disabled, composer }: { onAsk: (q: string) => void; disabled: boolean; composer: ReactNode }) {
  return (
    <>
      <div className="flex flex-col items-center text-center mt-6 sm:mt-10 mb-7">
        <Logo />
        <h1 className="mt-4 text-[26px] sm:text-[32px] font-extrabold tracking-tight text-ink leading-tight">Trợ lý luật giao thông</h1>
        <p className="mt-2 text-[15px] text-ink-mute font-medium">Hỏi đáp pháp luật giao thông đường bộ Việt Nam.</p>
      </div>
      <div className="w-full">{composer}</div>
      <div className="w-full mt-7 flex flex-col gap-2">
        {GROUPS.map(([label, qs], gi) => (
          <div key={label} className={`flex flex-col gap-2 ${gi ? "mt-3" : ""}`}>
            <span className="text-[11px] font-bold uppercase tracking-wider text-ink-faint px-0.5">{label}</span>
            {qs.map((q) => (
              <button key={q} type="button" disabled={disabled} onClick={() => onAsk(q)}
                className="flex items-center gap-3 px-3 py-2.5 rounded-lg border border-line bg-surface text-left disabled:opacity-60">
                <PencilLine className="w-4 h-4 text-ink-faint shrink-0" />
                <span className="flex-1 min-w-0 text-[13.5px] font-medium text-ink-soft sm:truncate">{q}</span>
                <span className="shrink-0 text-[12px] font-semibold text-brand-500">Hỏi thử</span>
              </button>
            ))}
          </div>
        ))}
      </div>
    </>
  );
}
