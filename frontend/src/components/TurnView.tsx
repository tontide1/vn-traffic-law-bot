import { Check, ChevronDown, ChevronRight, CircleAlert, CircleX, Circle, Compass, Copy, FileSearch, Flag, Hourglass, Loader2, Moon, RotateCcw, Scale, ShieldCheck, ThumbsDown, ThumbsUp, TriangleAlert } from "lucide-react";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { answerForCopy, citedNumbers, displayOrder, errorCiteN } from "../lib/answerText";
import { formatDate } from "../lib/format";
import { postFeedback } from "../lib/sse";
import type { Chunk, Turn } from "../lib/types";
import { AnswerView } from "./AnswerView";
import { Address } from "./Panel";
import { SoonBadge, SOON } from "./ui";

// Câu chữ cố định do UI render (backend gửi text="" cho từ chối / xã giao / hết ngân sách).
export const XA_GIAO = "Xin chào! Mình là trợ lý luật giao thông đường bộ. Bạn cứ hỏi về mức phạt, giấy phép lái xe, đăng ký xe… mình sẽ tra cứu và dẫn nguyên văn điều khoản.";
export const BAN_CO_THE_HOI = ["Chở hàng cồng kềnh bằng xe máy bị phạt không?", "Đổi giấy phép lái xe cần giấy tờ gì?", "Bị trừ hết điểm GPLX thì làm sao?"];

const STEPS: [NonNullable<Turn["step"]>, string][] = [
  ["analyzing", "Phân tích"], ["retrieving", "Tra cứu"], ["evidence", "Bằng chứng"], ["generating", "Viết câu trả lời"], ["checking", "Kiểm tra trích dẫn"],
];

// Thanh 5 bước chỉ khi đang xử lý hoặc lỗi: màn đã trả lời khớp mockup 03 (hết thanh bước, chỉ còn dòng
// "Đã kiểm tra N trích dẫn") — hợp đồng đổi ở TurnView.test, không giữ badge "✓ Hoàn tất".
function Progress({ step, failed }: { step: Turn["step"]; failed: boolean }) {
  const cur = STEPS.findIndex(([k]) => k === step);
  // "Bằng chứng" xong ngay khi có sự kiện evidence: bước đang chạy là bước kế tiếp.
  const active = step === "evidence" ? 3 : cur;
  const shown = failed ? STEPS.slice(0, Math.max(active, 0) + 1) : STEPS;
  return (
    <div className="p-2.5 sm:px-3.5 rounded-xl border shadow-sm border-line-3 dark:border-line-3 transition-all duration-[380ms] bg-surface">
      <ol className="flex flex-wrap items-center gap-x-2 gap-y-1.5 text-[12px] font-semibold" aria-label="Tiến trình">
        {shown.map(([k, label], i) => {
          const done = i < active, here = i === active;
          return (
            <li key={k} className="inline-flex items-center gap-1.5 transition-all duration-[350ms]" data-step={k}>
              {i > 0 && <ChevronRight className="w-3.5 h-3.5 text-ink-ghost transition-colors duration-[350ms]" />}
              {failed && here ? (
                <span className="inline-flex items-center gap-1.5 text-ink animate-pop-in">
                  <CircleX className="w-4 h-4 text-err" />{label}
                </span>
              ) : done ? (
                <span className="inline-flex items-center gap-1.5 text-brand-600 dark:text-brand-400 font-semibold transition-colors duration-[350ms]">
                  <Check className="w-3.5 h-3.5 stroke-[2.5] text-brand-500 animate-pop-in" />{label}
                </span>
              ) : here ? (
                <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-lg bg-brand-50 border border-brand-200 text-brand-600 dark:bg-brand-900/50 dark:border-brand-700/60 dark:text-brand-300 transition-all duration-[350ms] scale-[1.02] shadow-sm">
                  <Loader2 className="w-3.5 h-3.5 animate-spin" />{label}
                </span>
              ) : (
                <span className="inline-flex items-center gap-1.5 text-ink-mute/70 dark:text-ink-faint transition-colors duration-[350ms]">
                  <Circle className="w-3.5 h-3.5 text-ink-ghost" />{label}
                </span>
              )}
            </li>
          );
        })}
      </ol>
    </div>
  );
}

const Cite = ({ n }: { n: number }) => <span className="cite"><span className="n">{n}</span></span>;
const noteLine = (c: Chunk) => [formatDate(c.ngay_hieu_luc) && `Hiệu lực từ ${formatDate(c.ngay_hieu_luc)}`, c.ghi_chu.length && `Ghi chú hiệu lực: ${c.ghi_chu.join(" ")}`].filter(Boolean).join(" · ");

function EvidenceList({ chunks, order, onOpen }: { chunks: Chunk[]; order: ReturnType<typeof displayOrder>; onOpen: (n: number) => void }) {
  const [expanded, setExpanded] = useState(false);
  // Sắp theo số hiển thị: chip trong danh sách lúc nào cũng 1..N liền mạch, không nhảy số nội bộ.
  return (
    <section className="rounded-xl bg-surface border border-line-3 dark:border-line-3 shadow-sm p-3.5 sm:p-4 transition-all duration-[380ms]">
      <button
        type="button"
        onClick={() => setExpanded(!expanded)}
        aria-expanded={expanded}
        className="w-full flex items-center justify-between gap-2 text-left group cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-400 rounded-lg"
      >
        <div className="flex items-center gap-2.5 text-[13.5px] font-bold text-ink">
          <span className="w-7 h-7 rounded-lg bg-surface-2 dark:bg-surface-2 border border-line-2 flex items-center justify-center text-brand-500 shrink-0">
            <FileSearch className="w-4 h-4" />
          </span>
          <span>Đã tìm thấy {chunks.length} điều khoản liên quan</span>
        </div>
        <div className="flex items-center gap-1.5 text-[12px] font-medium text-ink-faint group-hover:text-ink-mute transition-colors">
          <span>{expanded ? "Thu gọn" : "Bấm để xem"}</span>
          <ChevronDown className={`w-4 h-4 transition-transform duration-200 ${expanded ? "rotate-180" : ""}`} />
        </div>
      </button>
      {expanded && (
        <ul className="mt-3.5 pt-3 border-t border-line-2 flex flex-col gap-2 animate-slide-down">
          {[...chunks].sort((a, b) => order.disp.get(a.n)! - order.disp.get(b.n)!).map((c) => (
            <li key={c.n}>
              <button
                type="button"
                onClick={() => onOpen(c.n)}
                className="w-full flex items-start gap-3 rounded-xl border border-line-2 bg-surface hover:border-brand-200 hover:bg-brand-50/30 px-3.5 py-2.5 text-left transition-colors shadow-[0_1px_2px_rgba(0,0,0,0.02)]"
              >
                <span className="mt-0.5"><Cite n={order.disp.get(c.n) ?? c.n} /></span>
                <div className="min-w-0">
                  <p className="text-[13.5px] font-semibold text-ink"><Address c={c} /></p>
                  <p className="text-[12.5px] text-ink-mute line-clamp-2">{c.noi_dung}</p>
                  {noteLine(c) && <p className="mt-1 text-[11.5px] text-ink-faint">{noteLine(c)}</p>}
                </div>
              </button>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

function Notice({ icon, title, children, role = "alert", tone = "plain", action }: { icon: ReactNode; title: string; children?: ReactNode; role?: string; tone?: "plain" | "warn" | "soft"; action?: ReactNode }) {
  const cls = tone === "warn" ? "bg-[var(--warn-bg)] border-[var(--warn-line)]" : tone === "soft" ? "bg-surface-2 border-line-3" : "bg-surface border-line-3";
  return (
    <div role={role} className={`flex items-start gap-3 rounded-xl border px-4 py-3 ${cls}`}>
      <span className="shrink-0 mt-px">{icon}</span>
      <div className="flex-1 min-w-0 text-[13.5px] leading-relaxed">
        <p className="font-semibold" style={{ color: tone === "warn" ? "var(--warn-title)" : "var(--ink)" }}>{title}</p>
        {children && <div style={{ color: tone === "warn" ? "var(--warn-text)" : "var(--ink-mute)" }}>{children}</div>}
      </div>
      {action}
    </div>
  );
}

function Feedback({ t, onRated }: { t: Turn; onRated: (r: 1 | -1) => void }) {
  const [pick, setPick] = useState<1 | -1 | null>(null);
  const [note, setNote] = useState("");
  const [state, setState] = useState<"idle" | "sending" | "ok" | "err">("idle");
  const [copied, setCopied] = useState(false);
  const noTrace = t.traceId == null;
  const btn = "w-8 h-8 rounded-lg flex items-center justify-center disabled:opacity-40";
  const send = async () => {
    if (pick == null || t.traceId == null) return;
    setState("sending");
    try { await postFeedback(t.traceId, pick, note.trim()); setState("ok"); onRated(pick); } catch { setState("err"); }
  };
  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center gap-1 text-ink-faint flex-wrap">
        <button type="button" disabled={noTrace || t.rating != null} title={noTrace ? "Chưa gửi đánh giá được cho câu này" : "Câu trả lời hữu ích"} aria-label="Hữu ích" aria-pressed={(t.rating ?? pick) === 1} onClick={() => setPick(1)} className={`${btn} ${(t.rating ?? pick) === 1 ? "text-brand-500 bg-brand-50" : ""}`}><ThumbsUp className="w-4 h-4" /></button>
        <button type="button" disabled={noTrace || t.rating != null} title={noTrace ? "Chưa gửi đánh giá được cho câu này" : "Câu trả lời chưa tốt"} aria-label="Chưa tốt" aria-pressed={(t.rating ?? pick) === -1} onClick={() => setPick(-1)} className={`${btn} ${(t.rating ?? pick) === -1 ? "text-brand-500 bg-brand-50" : ""}`}><ThumbsDown className="w-4 h-4" /></button>
        <button type="button" aria-label="Sao chép câu trả lời" title={copied ? "Đã sao chép" : "Sao chép"} onClick={() => { navigator.clipboard?.writeText(answerForCopy(t.text, t.chunks.length)); setCopied(true); setTimeout(() => setCopied(false), 1500); }} className={btn}><Copy className="w-4 h-4" /></button>
        <span className="w-px h-4 bg-line-2 mx-1" />
        <span title={SOON} data-soon><button type="button" disabled className="inline-flex items-center gap-1.5 px-2.5 h-8 rounded-lg text-[12.5px] font-medium cursor-not-allowed opacity-60"><Flag className="w-3.5 h-3.5" />Báo lỗi trích dẫn <SoonBadge /></button></span>
        {t.rating != null && <span className="text-[12px] ml-1">Cảm ơn bạn đã đánh giá.</span>}
      </div>
      {pick != null && t.rating == null && (
        <div className="flex flex-col sm:flex-row gap-2 sm:items-center">
          <input value={note} onChange={(e) => setNote(e.target.value)} maxLength={500} placeholder="Ghi chú (tuỳ chọn)" aria-label="Ghi chú đánh giá"
            className="flex-1 min-w-0 h-9 px-3 rounded-lg border border-line-3 bg-surface text-[13px] text-ink outline-none" />
          <button type="button" onClick={send} disabled={state === "sending"} className="h-9 px-4 rounded-lg bg-brand-400 text-white text-[13px] font-semibold disabled:opacity-60">Gửi đánh giá</button>
          {state === "err" && <span role="alert" className="text-[12px] text-err">Không gửi được, thử lại.</span>}
        </div>
      )}
    </div>
  );
}

interface Props { t: Turn; activeN: number | null; onCite: (n: number) => void; onRetry: (q: string) => void; onAsk: (q: string) => void; onRated: (r: 1 | -1) => void }

export function TurnView({ t, activeN, onCite, onRetry, onAsk, onRated }: Props) {
  const retry = <button type="button" onClick={() => onRetry(t.question)} className="shrink-0 h-8 px-3 rounded-lg border border-line-3 text-[12.5px] font-semibold text-ink inline-flex items-center gap-1.5"><RotateCcw className="w-3.5 h-3.5" />Gửi lại</button>;
  const pending = t.status === "pending";
  const answered = t.status === "answer" || t.status === "answer_warning";
  const order = displayOrder(t.text, t.chunks.length);
  // Danh sách căn cứ theo thứ tự xuất hiện trong câu trả lời (= số hiển thị 1..k), không theo số nội bộ.
  const cited = answered ? citedNumbers(t.text, t.chunks.length).sort((a, b) => order.disp.get(a)! - order.disp.get(b)!) : [];
  const mismatch = new Set(t.loi.map((e) => errorCiteN(t.text, e, t.chunks.length)).filter((n): n is number => n != null));
  const extraNotes = t.ghiChu.filter((g) => !t.chunks.some((c) => c.ghi_chu.includes(g)));
  const mode = t.degraded && (answered || pending || t.chunks.length > 0);

  // Hiệu ứng chạy chữ sinh động (typewriter/streaming) cho câu trả lời mới sinh trong phiên
  const wasAlreadyAnswered = useRef(answered);
  const shouldAnimate = !wasAlreadyAnswered.current && answered;
  const [displayedText, setDisplayedText] = useState(() => (shouldAnimate ? "" : t.text));
  const [isTyping, setIsTyping] = useState(shouldAnimate);

  useEffect(() => {
    if (!shouldAnimate || !t.text) {
      setDisplayedText(t.text);
      setIsTyping(false);
      return;
    }

    setDisplayedText("");
    setIsTyping(true);

    let idx = 0;
    const len = t.text.length;
    const step = Math.max(3, Math.ceil(len / 40));
    const timer = setInterval(() => {
      idx += step;
      if (idx >= len) {
        setDisplayedText(t.text);
        setIsTyping(false);
        clearInterval(timer);
      } else {
        setDisplayedText(t.text.slice(0, idx));
      }
    }, 18);

    return () => clearInterval(timer);
  }, [t.text, shouldAnimate]);

  return (
    <>
      <div className="self-end max-w-[85%] px-4 py-3 rounded-xl rounded-br-md bg-surface border border-line-3 dark:border-line-3 text-[14.5px] font-medium text-ink whitespace-pre-wrap shadow-sm" style={{ overflowWrap: "anywhere" }}>{t.question}</div>
      <article className="flex flex-col gap-4 min-w-0">
        {mode && <Notice role="status" tone="soft" icon={<span className="block w-2.5 h-2.5 mt-1.5 rounded-full bg-[#F5B93B]" />} title="Đang tra cứu ở chế độ hạn chế, kết quả có thể thiếu">Một phần hệ thống tra cứu tạm thời không khả dụng. Các điều khoản bên dưới vẫn được kiểm tra với nguyên văn.</Notice>}
        {t.status === "answer_warning" && <Notice tone="warn" icon={<TriangleAlert className="w-5 h-5" style={{ color: "#D97706" }} />} title="Một số con số chưa đối chiếu được với văn bản trích dẫn">Hãy kiểm tra nguyên văn ở panel bên phải. Con số chưa đối chiếu được tô <span className="num-warn">màu vàng</span>.</Notice>}

        {/* 1. Thanh tiến trình: chỉ lúc đang xử lý / lỗi — khi đã xong chuyển sang dòng xác nhận */}
        {(pending || t.status === "error") && (
          <Progress step={pending ? t.step : t.errStep} failed={t.status === "error"} />
        )}

        {/* Bằng chứng hiện ngay khi có (p4/08), kể cả khi chưa xong */}
        {pending && t.chunks.length > 0 && (
          <EvidenceList chunks={t.chunks} order={order} onOpen={onCite} />
        )}

        {/* 2. Skeleton khi đang xử lý câu hỏi */}
        {pending && t.step !== null && (
          <div className="flex flex-col gap-2.5 animate-slide-down">
            <p className="text-[12.5px] text-ink-faint flex items-center gap-1.5">
              <span className="w-2 h-2 rounded-full bg-brand-400 animate-ping inline-block" />
              {t.step === "checking"
                ? "Đang kiểm tra các trích dẫn với nguyên văn…"
                : t.step === "generating"
                ? "Đang viết câu trả lời từ các điều khoản…"
                : t.step === "evidence" || t.step === "retrieving"
                ? "Đang tra cứu các điều khoản pháp luật liên quan…"
                : "Đang phân tích câu hỏi…"}
            </p>
            <div className="skeleton h-3.5 w-[92%]" /><div className="skeleton h-3.5 w-[78%]" /><div className="skeleton h-3.5 w-[60%]" />
          </div>
        )}

        {/* 3. Câu trả lời sinh động và căn cứ pháp lý */}
        {answered && (
          <div className="flex flex-col gap-4 animate-slide-up">
            {t.status === "answer" && cited.length > 0 && (
              <span className="self-start inline-flex items-center gap-1.5 text-[12.5px] font-semibold text-ink-mute animate-pop-in">
                <ShieldCheck className="w-4 h-4 text-brand-500" />
                Đã kiểm tra {cited.length} trích dẫn với nguyên văn
              </span>
            )}
            <AnswerView text={displayedText} chunks={t.chunks} loi={t.loi} activeN={activeN} onCite={onCite} streaming={isTyping} />
            {!isTyping && cited.length > 0 && (
              <section className="rounded-xl bg-surface border border-line-3 dark:border-line-3 shadow-sm p-4 animate-slide-up">
                <div className="flex items-center justify-between pb-3 border-b border-line-2">
                  <div className="flex items-center gap-2.5 text-[13.5px] font-bold text-ink">
                    <span className="w-7 h-7 rounded-lg bg-brand-50 dark:bg-brand-950/60 border border-brand-200/80 dark:border-brand-800/60 flex items-center justify-center text-brand-500 shrink-0">
                      <Scale className="w-4 h-4" />
                    </span>
                    <span>Căn cứ pháp lý</span>
                  </div>
                  <span className="text-[11.5px] font-semibold text-ink-mute bg-surface-2 px-2.5 py-0.5 rounded-full border border-line-2">
                    {cited.length} điều khoản
                  </span>
                </div>
                <ul className="mt-2 flex flex-col divide-y divide-line-2 text-[13px]">
                  {cited.map((n) => { const c = t.chunks[n - 1]; return (
                    <li key={n} className="py-2.5 first:pt-2.5 last:pb-1">
                      <button type="button" onClick={() => onCite(n)} className="w-full flex items-start sm:items-center gap-3 text-left group rounded-lg p-1.5 -mx-1.5 hover:bg-brand-50/50 dark:hover:bg-brand-950/30 transition-colors">
                        <Cite n={order.disp.get(n) ?? n} /><span className="flex-1 min-w-0 text-ink font-semibold group-hover:text-brand-600 dark:group-hover:text-brand-400 transition-colors"><Address c={c} /></span>
                        {mismatch.has(n) && <span className="shrink-0 inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-[#FEF3C7] text-[#92400E] text-[11px] font-semibold"><TriangleAlert className="w-3 h-3" />con số chưa khớp</span>}
                        <ChevronRight className="w-4 h-4 shrink-0 text-ink-ghost group-hover:text-brand-500 dark:group-hover:text-brand-400 transition-colors" />
                      </button>
                      {noteLine(c) && <p className="mt-1 ml-9 text-[12px] text-ink-faint">{noteLine(c)}</p>}
                    </li>); })}
                </ul>
                {extraNotes.map((g) => (
                  <div key={g} className="mt-3 pt-2.5 border-t border-line-2 text-[12px] text-ink-faint flex items-center gap-1.5">
                    <span className="w-1.5 h-1.5 rounded-full bg-brand-400 shrink-0" />
                    <span>Ghi chú hiệu lực: {g}</span>
                  </div>
                ))}
              </section>
            )}
            {/* 4. Đã tìm thấy N điều khoản liên quan (nằm ở cuối cùng, sau cả căn cứ pháp lý, mặc định ẩn, bấm để mở rộng) */}
            {!isTyping && t.chunks.length > 0 && (
              <EvidenceList chunks={t.chunks} order={order} onOpen={onCite} />
            )}
            {!isTyping && <Feedback t={t} onRated={onRated} />}
          </div>
        )}

        {t.status === "xa_giao" && <p className="answer">{XA_GIAO}</p>}

        {t.status === "refusal" && (t.refusalReason === "vuot_tran_do_dai"
          ? <Notice icon={<CircleAlert className="w-5 h-5 text-ink-faint" />} title="Câu hỏi hơi dài">Bạn hãy rút gọn câu hỏi, mỗi lần hỏi một vấn đề nhé.</Notice>
          : t.refusalReason === "khong_dat_cong"
          ? <Notice icon={<CircleAlert className="w-5 h-5 text-ink-faint" />} title="Mình chưa đưa ra được câu trả lời đủ tin cậy">Câu trả lời chưa đạt kiểm tra trích dẫn nên mình không hiển thị. Bạn thử nêu rõ loại xe và hành vi rồi hỏi lại nhé.</Notice>
          : t.refusalReason === "injection"
          // Không nói lý do chặn: báo "bị nghi injection" là gợi ý cho người dò cách lách.
          ? <Notice icon={<CircleAlert className="w-5 h-5 text-ink-faint" />} title="Mình không xử lý được yêu cầu này">Bạn hãy hỏi trực tiếp một câu về luật giao thông đường bộ, ví dụ mức phạt một hành vi hoặc thủ tục giấy phép lái xe.</Notice>
          : (
            <>
              <div className="rounded-xl bg-surface/90 border border-line p-4 flex gap-3">
                <Compass className="w-5 h-5 text-ink-faint shrink-0 mt-1" />
                <div className="text-[14.5px] leading-[1.75]" style={{ color: "var(--ink-body)" }}>
                  <p className="font-semibold text-ink">Câu hỏi này nằm ngoài phạm vi của trợ lý</p>
                  <p className="mt-1">Trợ lý chỉ trả lời các câu hỏi về <b className="text-ink">luật giao thông đường bộ Việt Nam</b> — luật, nghị định, thông tư về quy tắc giao thông, xử phạt vi phạm, giấy phép lái xe và trừ điểm, đăng ký xe, đào tạo sát hạch, vận tải đường bộ.</p>
                </div>
              </div>
              <div>
                <p className="text-[11px] font-bold uppercase tracking-wider text-ink-faint mb-2">Bạn có thể hỏi</p>
                <div className="flex flex-wrap gap-2">{BAN_CO_THE_HOI.map((q) => <button key={q} type="button" onClick={() => onAsk(q)} className="px-3 py-2 rounded-xl border border-line bg-surface/90 text-[13px] font-medium text-ink-soft text-left">{q}</button>)}</div>
              </div>
            </>
          ))}

        {t.status === "budget" && <Notice role="status" icon={<Moon className="w-5 h-5 text-ink-faint" />} title="Trợ lý tạm ngừng nhận câu hỏi đến hết hôm nay">Hệ thống đã đạt giới hạn sử dụng trong ngày. Bạn vẫn xem được các cuộc trò chuyện cũ. Vui lòng quay lại vào ngày mai.</Notice>}

        {t.status === "error" && (t.errorReason === "busy"
          ? <Notice icon={<Hourglass className="w-5 h-5 text-ink-faint" />} title="Hệ thống đang bận" action={retry}>Đang có nhiều người hỏi cùng lúc. Vui lòng thử lại sau ít phút.</Notice>
          : t.errorReason === "limit"
          ? <Notice icon={<Hourglass className="w-5 h-5 text-ink-faint" />} title="Bạn đã hết lượt hỏi">Khách bị giới hạn số câu mỗi giờ, tài khoản giới hạn số câu mỗi ngày. Vui lòng quay lại sau.</Notice>
          : t.errorReason === "da_dung"
          ? <Notice role="status" icon={<CircleAlert className="w-5 h-5 text-ink-faint" />} title="Bạn đã dừng câu trả lời" action={retry} />
          : t.errorReason === "mat_ket_noi"
          ? <Notice icon={<CircleAlert className="w-5 h-5 text-err" />} title="Mất kết nối với máy chủ" action={retry}>Chưa nhận được câu trả lời. Bạn có thể gửi lại câu hỏi.</Notice>
          : t.errorReason === "timeout"
          ? <Notice icon={<CircleAlert className="w-5 h-5 text-err" />} title="Trợ lý chưa trả lời kịp" action={retry}>Quá thời gian chờ nên câu trả lời bị huỷ. Bạn có thể gửi lại câu hỏi.</Notice>
          : <Notice icon={<CircleAlert className="w-5 h-5 text-err" />} title="Trợ lý chưa trả lời được" action={retry}>{t.errorMessage ?? "Đã có lỗi hệ thống. Bạn thử lại sau nhé."}</Notice>)}
      </article>
    </>
  );
}
