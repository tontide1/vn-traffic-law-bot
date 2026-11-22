import type { ReactNode } from "react";
import { ArrowUpRight } from "lucide-react";
import { Logo } from "./ui";

// Câu gợi ý lấy từ dev set (docs/gold/devset-v1-colloquial.jsonl), giữ nhóm theo chủ đề trong dự liệu nhưng UI
// hiển thị phẳng 3 câu đầu, không nhãn nhóm (chủ dự án chọn trong live mode 15/11/2026).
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
      <div className="home-suggest">
        {GROUPS.flatMap(([, qs]) => qs).slice(0, 3).map((q) => (
          <button key={q} type="button" disabled={disabled} onClick={() => onAsk(q)} className="qrow">
            <span className="qtext">{q}</span>
            <ArrowUpRight className="w-4 h-4 ml-auto shrink-0 text-ink-ghost" aria-hidden />
          </button>
        ))}
      </div>
    </>
  );
}
