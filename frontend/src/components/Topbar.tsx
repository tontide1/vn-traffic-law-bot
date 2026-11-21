import { BookOpen, ChevronDown, CircleHelp, Menu, Moon, PanelLeftClose, PanelLeftOpen, Sun } from "lucide-react";
interface Props { title: string | null; dark: boolean; onGuide: () => void; onTheme: (e: { clientX: number; clientY: number }) => void; onMenu: () => void; onDocuments: () => void; sidebarOpen?: boolean; onSidebar?: () => void }

export function Topbar({ title, dark, onGuide, onTheme, onMenu, onDocuments, sidebarOpen, onSidebar }: Props) {
  const btn = "inline-flex items-center gap-2 px-3 py-1.5 rounded-xl border border-line-2 bg-surface/90 text-[13px] font-semibold text-ink-mute";
  return (
    <header className="h-14 px-3 sm:px-6 flex items-center justify-between gap-2 shrink-0 z-10">
      <div className="flex items-center gap-2 min-w-0">
        {onSidebar && (
          <button
            type="button"
            onClick={onSidebar}
            className="hidden lg:inline-flex w-9 h-9 rounded-xl border border-line-2 bg-surface/90 text-ink-faint items-center justify-center shrink-0"
            aria-label={sidebarOpen ? "Ẩn thanh bên" : "Hiện thanh bên"}
            title={sidebarOpen ? "Ẩn thanh bên" : "Hiện thanh bên"}
          >
            {sidebarOpen ? <PanelLeftClose className="w-4 h-4" /> : <PanelLeftOpen className="w-4 h-4" />}
          </button>
        )}
        <button type="button" onClick={onMenu} className="lg:hidden w-9 h-9 rounded-xl border border-line-2 bg-surface/90 text-ink-faint flex items-center justify-center shrink-0" aria-label="Mở thanh bên"><Menu className="w-4 h-4" /></button>
        {title && (<><span className="text-[14px] font-semibold text-ink truncate">{title}</span><ChevronDown className="w-4 h-4 text-ink-faint shrink-0 hidden sm:block" /></>)}
      </div>
      <div className="flex items-center gap-2 shrink-0">
        <button type="button" onClick={onDocuments} aria-label="Văn bản pháp luật" className={btn}><BookOpen className="w-4 h-4 text-ink-faint" /><span className="hidden sm:inline">Văn bản pháp luật</span></button>
        <button type="button" onClick={onGuide} aria-label="Hướng dẫn" className={btn}><CircleHelp className="w-4 h-4 text-ink-faint" /><span className="hidden sm:inline">Hướng dẫn</span></button>
        <button type="button" onClick={onTheme} className="w-9 h-9 rounded-xl border border-line-2 bg-surface/90 text-ink-faint flex items-center justify-center" title="Chuyển chế độ giao diện" aria-label="Chuyển chế độ giao diện">{dark ? <Moon className="w-4 h-4" /> : <Sun className="w-4 h-4" />}</button>
      </div>
    </header>
  );
}
