import { LogOut, Menu, MessageSquare, Moon, PanelLeftClose, ScrollText, Settings, ShieldCheck, Sun, Users, Wallet } from "lucide-react";
import { useState, type ReactNode } from "react";
import { Brand } from "./Brand";

/** Năm tab nghiệp vụ của trang quản trị; ticket p9-03 đổ nội dung vào từng tab. */
export const ADMIN_TABS = [
  ["accounts", "Tài khoản", Users],
  ["traces", "Trace", ScrollText],
  ["feedback", "Feedback", MessageSquare],
  ["cost", "Chi phí", Wallet],
  ["settings", "Cấu hình", Settings],
] as const;

export type AdminTab = (typeof ADMIN_TABS)[number][0];

interface Props {
  email: string;
  tab: AdminTab;
  onTab: (tab: AdminTab) => void;
  onLogout: () => void;
  dark: boolean;
  onTheme: (e: { clientX: number; clientY: number }) => void;
  children?: ReactNode;
}

export function AdminShell({ email, tab, onTab, onLogout, dark, onTheme, children }: Props) {
  const [menu, setMenu] = useState(false);
  const title = ADMIN_TABS.find(([key]) => key === tab)?.[1] ?? "";

  const sidebar = (
    <aside className="w-[240px] max-w-[85vw] shrink-0 h-full bg-surface border-r-2 border-line-2 shadow-[var(--shadow-sm)] flex flex-col">
      <div className="px-4 py-4 flex items-center gap-2.5">
        <div className="w-9 h-9 shrink-0 rounded-xl bg-ink flex items-center justify-center"><Brand /></div>
        <div className="flex flex-col min-w-0">
          <span className="sidebar-brand">Trợ lý luật giao thông</span>
          <span className="text-[12px] font-bold uppercase tracking-[0.05em] text-ink-soft leading-tight">Quản trị</span>
        </div>
        <button type="button" onClick={() => setMenu(false)} title="Đóng thanh bên" aria-label="Đóng thanh bên"
          className="ml-auto shrink-0 text-ink-mute p-1.5 rounded-md lg:hidden"><PanelLeftClose className="w-4 h-4" /></button>
      </div>
      <nav aria-label="Mục quản trị" className="px-3 mt-1 flex-1 min-h-0 overflow-y-auto flex flex-col gap-1">
        {ADMIN_TABS.map(([key, label, Icon]) => {
          const on = key === tab;
          return (
            <button key={key} type="button" aria-current={on ? "page" : undefined}
              onClick={() => { onTab(key); setMenu(false); }}
              className={`flex items-center gap-2.5 px-2.5 py-2 rounded-xl border text-[14px] text-left ${on ? "bg-brand-50 border-brand-200 text-ink font-semibold" : "border-transparent text-ink-mute"}`}>
              <Icon className={`w-4 h-4 shrink-0 ${on ? "text-brand-400" : "text-ink-faint"}`} />
              <span className="truncate">{label}</span>
            </button>
          );
        })}
      </nav>
      <div className="p-3 border-t border-line-2 flex flex-col gap-1.5">
        <div className="flex items-center gap-2.5 px-2 py-1 min-w-0">
          <div className="w-8 h-8 shrink-0 rounded-full bg-line text-ink-mute flex items-center justify-center"><ShieldCheck className="w-4 h-4" /></div>
          <div className="flex flex-col min-w-0">
            <span className="text-[13px] font-bold text-ink leading-tight truncate">{email}</span>
            <span className="text-[12px] text-ink-soft leading-tight">Phiên 8 giờ</span>
          </div>
        </div>
        <button type="button" onClick={onLogout}
          className="w-full flex items-center gap-2.5 px-2.5 py-2 rounded-xl border-[1.5px] border-line-3 hover:border-brand-400 bg-surface shadow-[var(--shadow-xs)] text-ink-mute hover:text-ink text-[13px] font-semibold transition-all">
          <LogOut className="w-4 h-4 text-ink-mute" /><span>Đăng xuất</span>
        </button>
      </div>
    </aside>
  );

  return (
    <div className="h-dvh w-screen overflow-hidden flex">
      <div className="hidden lg:block h-full">{sidebar}</div>
      {menu && (
        <div className="fixed inset-0 z-30 lg:hidden flex">
          {sidebar}
          <div className="flex-1 bg-[#2E3E58]/30" onClick={() => setMenu(false)} role="presentation" />
        </div>
      )}
      <main className="flex-1 min-w-0 h-full flex flex-col bg-dot-grid">
        <header className="h-14 px-3 sm:px-6 flex items-center gap-2 shrink-0">
          <button type="button" onClick={() => setMenu(true)} aria-label="Mở thanh bên"
            className="lg:hidden w-9 h-9 shrink-0 rounded-xl border-[1.5px] border-line-3 bg-surface/95 shadow-[var(--shadow-xs)] text-ink-mute hover:border-brand-400 hover:text-ink flex items-center justify-center transition-all"><Menu className="w-4 h-4" /></button>
          <h1 className="text-[15px] font-semibold text-ink truncate flex-1 min-w-0">{title}</h1>
          <div className="ml-auto shrink-0 flex items-center gap-2">
            <button type="button" onClick={onTheme} aria-label="Chuyển chế độ giao diện" title="Chuyển chế độ giao diện"
              className="w-9 h-9 shrink-0 rounded-xl border-[1.5px] border-line-3 bg-surface/95 shadow-[var(--shadow-xs)] hover:shadow-[var(--shadow-sm)] text-ink-faint hover:border-brand-400 hover:text-ink flex items-center justify-center transition-all">{dark ? <Moon className="w-4 h-4" /> : <Sun className="w-4 h-4" />}</button>
          </div>
        </header>
        <div className="flex-1 overflow-y-auto overflow-x-hidden px-4 sm:px-6 pb-6">
          <div className="w-full">{children ?? <p className="text-[14px] text-ink-soft">Chưa có nội dung.</p>}</div>
        </div>
      </main>
    </div>
  );
}
