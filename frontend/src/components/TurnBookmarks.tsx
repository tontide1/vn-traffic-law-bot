import { useMemo, useState } from "react";
import type { Turn } from "../lib/types";

const MAX_COLLAPSED_BARS = 3;

function visibleIndices(total: number, activeIdx: number): number[] {
  if (total <= MAX_COLLAPSED_BARS) {
    return Array.from({ length: total }, (_, i) => i);
  }
  const anchor = activeIdx >= 0 ? activeIdx : total - 1;
  const start = Math.max(0, Math.min(anchor - 1, total - MAX_COLLAPSED_BARS));
  return [start, start + 1, start + 2];
}

interface Props {
  turns: Turn[];
  activeId: string | null;
  onJump: (turnId: string) => void;
}

export function TurnBookmarks({ turns, activeId, onJump }: Props) {
  const [expanded, setExpanded] = useState(false);

  const activeIdx = useMemo(() => {
    if (!turns.length) return -1;
    if (!activeId) return turns.length - 1;
    const idx = turns.findIndex((t) => t.id === activeId);
    return idx >= 0 ? idx : turns.length - 1;
  }, [turns, activeId]);

  const collapsedIndices = useMemo(
    () => visibleIndices(turns.length, activeIdx),
    [turns.length, activeIdx],
  );

  if (!turns.length) return null;

  return (
    <nav
      aria-label="Mục lục câu hỏi"
      onMouseEnter={() => setExpanded(true)}
      onMouseLeave={() => setExpanded(false)}
      onFocus={() => setExpanded(true)}
      onBlur={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget)) setExpanded(false);
      }}
      className="hidden md:flex flex-col items-end absolute right-4 top-1/2 -translate-y-1/2 z-20"
    >
      {!expanded ? (
        <div
          className="flex flex-col items-end gap-2 py-2.5 px-2 -mr-2 cursor-pointer"
          title="Rê chuột để xem nhanh các câu hỏi"
        >
          {collapsedIndices.map((idx) => {
            const turn = turns[idx];
            const isActive = idx === activeIdx;
            return (
              <button
                key={turn.id}
                type="button"
                aria-label={`Câu hỏi ${idx + 1}: ${turn.question}`}
                onClick={() => onJump(turn.id)}
                className="group py-1 pl-2 flex items-center justify-end focus-visible:outline-none"
              >
                <span
                  className={`block h-[3px] rounded-full transition-all duration-300 ease-[cubic-bezier(0.16,1,0.3,1)] ${
                    isActive
                      ? "w-7 bg-brand-500"
                      : "w-4 bg-line-3 group-hover:w-6 group-hover:bg-brand-400"
                  }`}
                />
              </button>
            );
          })}
        </div>
      ) : (
        <div className="animate-bookmark-panel w-[264px] max-h-[55vh] overflow-y-auto overflow-x-hidden rounded-xl bg-surface/95 backdrop-blur-md border-[1.5px] border-line-2 shadow-lg p-1.5 flex flex-col gap-0.5">
          {turns.map((turn, idx) => {
            const isActive = idx === activeIdx;
            return (
              <button
                key={turn.id}
                type="button"
                onClick={() => {
                  onJump(turn.id);
                  setExpanded(false);
                }}
                style={{ animationDelay: `${Math.min(idx * 24, 180)}ms` }}
                className={`animate-bookmark-item group w-full flex items-center gap-2.5 px-2.5 py-2 rounded-lg text-left transition-colors duration-150 ${
                  isActive
                    ? "bg-brand-50 text-ink font-semibold"
                    : "text-ink-soft hover:bg-surface-2 hover:text-ink"
                }`}
              >
                <span
                  className={`text-[11px] tabular-nums shrink-0 w-4 text-right ${
                    isActive ? "text-brand-600 font-bold" : "text-ink-faint"
                  }`}
                >
                  {idx + 1}
                </span>
                <span className="flex-1 min-w-0 truncate text-[13px] leading-snug">
                  {turn.question}
                </span>
                <span
                  className={`block h-[3px] rounded-full shrink-0 transition-all duration-200 ${
                    isActive
                      ? "w-5 bg-brand-500"
                      : "w-3 bg-line-3 group-hover:w-4 group-hover:bg-brand-400"
                  }`}
                />
              </button>
            );
          })}
        </div>
      )}
    </nav>
  );
}
