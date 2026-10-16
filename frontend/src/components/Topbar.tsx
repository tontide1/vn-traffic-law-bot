import { BookOpen, ChevronDown, CircleHelp, Menu, Moon, Sun } from "lucide-react";
import { SOON } from "./ui";

interface Props { title: string | null; dark: boolean; onGuide: () => void; onTheme: () => void; onMenu: () => void }

export function Topbar({ title, dark, onGuide, onTheme, onMenu }: Props) {
  const btn = "inline-flex items-center gap-2 px-3 py-1.5 rounded-xl border border-line-2 bg-surface/90 text-[12.5px] font-semibold text-ink-mute";
  return (
    <header className="h-14 px-3 sm:px-6 flex items-center justify-between gap-2 shrink-0 z-10">
      <div className="flex items-center gap-2 min-w-0">
        <button type="button" onClick={onMenu} className="lg:hidden w-9 h-9 rounded-xl border border-line-2 bg-surface/90 text-ink-faint flex items-center justify-center shrink-0" aria-label="Mở thanh bên"><Menu className="w-4 h-4" /></button>
        {title && (<><span className="text-[14px] font-semibold text-ink truncate">{title}</span><ChevronDown className="w-4 h-4 text-ink-faint shrink-0 hidden sm:block" /></>)}
      </div>
      <div className="flex items-center gap-2 shrink-0">
        <span title={SOON} data-soon><button type="button" disabled aria-label="Văn bản pháp luật" className={`${btn} cursor-not-allowed opacity-80`}><BookOpen className="w-4 h-4 text-ink-faint" /><span className="hidden sm:inline">Văn bản pháp luật</span></button></span>
        <button type="button" onClick={onGuide} aria-label="Hướng dẫn" className={btn}><CircleHelp className="w-4 h-4 text-ink-faint" /><span className="hidden sm:inline">Hướng dẫn</span></button>
        <button type="button" onClick={onTheme} className="w-9 h-9 rounded-xl border border-line-2 bg-surface/90 text-ink-faint flex items-center justify-center" title="Chuyển chế độ giao diện" aria-label="Chuyển chế độ giao diện">{dark ? <Moon className="w-4 h-4" /> : <Sun className="w-4 h-4" />}</button>
      </div>
    </header>
  );
}
