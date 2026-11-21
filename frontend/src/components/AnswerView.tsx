import { displayOrder, parseAnswer, type Seg } from "../lib/answerText";
import { citeTag } from "../lib/format";
import type { CheckError, Chunk } from "../lib/types";

interface Props {
  text: string;
  chunks: Chunk[];
  loi: CheckError[];
  activeN: number | null;
  onCite: (n: number) => void;
  streaming?: boolean;
}

// Chỉ render qua text node của React (tự escape): không có đường HTML/markdown từ đầu ra model (ADR-0025 lớp 5).
function Segs({ segs, ...p }: { segs: Seg[]; disp: Map<number, number> } & Omit<Props, "text" | "loi">) {
  return (
    <>
      {segs.map((s, i) => {
        if (s.t === "text") return <span key={i}>{s.text}</span>;
        if (s.t === "strong") return <b key={i}>{s.text}</b>;
        if (s.t === "warn")
          return <mark key={i} className="num-warn" title="Con số chưa đối chiếu được với nguyên văn trích dẫn" data-warn>{s.text}</mark>;
        // data-cite giữ số nội bộ (mở panel, activeN); số người đọc thấy là số hiển thị.
        const tag = citeTag(p.chunks[s.n - 1]);
        const show = p.disp.get(s.n) ?? s.n;
        return (
          <button key={i} type="button" data-cite={s.n} onClick={() => p.onCite(s.n)}
            className={`cite cursor-pointer ${p.activeN === s.n ? "is-active" : ""}`} aria-label={`Xem nguyên văn trích dẫn ${show}`}>
            <span className="n">{show}</span>{tag}
          </button>
        );
      })}
    </>
  );
}

export function AnswerView({ text, chunks, loi, activeN, onCite, streaming = false }: Props) {
  const blocks = parseAnswer(text, chunks.length, loi);
  const p = { chunks, activeN, onCite, disp: displayOrder(text, chunks.length).disp };
  return (
    <div className="answer">
      {blocks.map((b, i) =>
        b.t === "bullets" ? (
          <ul key={i} className="bullets">
            {b.items.map((it, j) => <li key={j}><Segs segs={it} {...p} /></li>)}
          </ul>
        ) : (
          <p key={i} className="para">
            {b.label && <b className="font-bold text-ink">{b.label}: </b>}
            <Segs segs={b.segs} {...p} />
          </p>
        ),
      )}
      {streaming && <span className="streaming-cursor" aria-hidden />}
    </div>
  );
}
