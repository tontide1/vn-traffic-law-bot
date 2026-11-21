import { ChevronRight, MessageSquare, PanelLeftClose, Plus, Search, Settings, User } from "lucide-react";
import { groupByDay } from "../lib/history";
import type { Account } from "../lib/account";
import type { Conversation } from "../lib/types";
import { Logo, SOON } from "./ui";

interface Props {
  list: Conversation[];
  activeId: string | null;
  account: Account | null;
  onNew: () => void;
  onOpen: (id: string) => void;
  onClose: () => void;
  /** Guest: mở đăng nhập; tài khoản: mở Cài đặt. */
  onAccount: () => void;
}

export function Sidebar({ list, activeId, account, onNew, onOpen, onClose, onAccount }: Props) {
  return (
    // Nền sidebar = --paper (trùng nền dot-grid khu chat, không "trắng tinh"): chủ dự án chốt 21/11.
    <aside className="w-[280px] max-w-[85vw] shrink-0 h-full bg-paper border-r-[1.5px] border-line flex flex-col">
      <div className="p-4 flex flex-col gap-3 flex-1 min-h-0">
        <div className="flex items-center justify-between py-1">
          <div className="flex items-center gap-2.5 min-w-0">
            <div className="w-9 h-9 shrink-0 rounded-xl bg-ink flex items-center justify-center"><Logo size={28} compact /></div>
            <span className="sidebar-brand sidebar-brand-lg">Trợ lý luật giao thông</span>
          </div>
          <div className="flex items-center gap-1">
            <button type="button" onClick={onClose} className="text-ink-faint p-1.5 rounded-md lg:hidden" title="Đóng thanh bên" aria-label="Đóng thanh bên"><PanelLeftClose className="w-4 h-4" /></button>
          </div>
        </div>
        <div className="new-chat-row">
          <button type="button" onClick={onNew} className="new-chat-btn"><Plus className="w-4 h-4 stroke-[2.5]" /><span>Cuộc trò chuyện mới</span></button>
          <span title={SOON} data-soon className="new-chat-search"><button type="button" disabled aria-label="Tìm kiếm (sắp có)" className="new-chat-search-btn"><Search className="w-4 h-4" /></button></span>
        </div>
        <nav className="mt-2 flex-1 overflow-y-auto pr-1 flex flex-col gap-4 text-[14px]" aria-label="Lịch sử hội thoại">
          {groupByDay(list).map(([label, items]) => (
            <div key={label} className="flex flex-col gap-1">
              <span className="text-[13px] font-semibold text-ink-faint px-2">{label}</span>
              {items.map((c) => (
                <button key={c.id} type="button" onClick={() => onOpen(c.id)}
                  className={`flex items-center gap-2.5 px-2.5 py-2 rounded-xl text-left ${c.id === activeId ? "bg-paper border-[1.5px] border-brand-200 text-ink font-semibold" : "text-ink-mute"}`}>
                  <MessageSquare className={`w-4 h-4 shrink-0 ${c.id === activeId ? "text-brand-400" : "text-ink-ghost"}`} /><span className="truncate">{c.title}</span>
                </button>
              ))}
            </div>
          ))}
        </nav>
      </div>
      <div className="p-3 border-t-[1.5px] border-line flex flex-col gap-1.5">
        <button type="button" onClick={onAccount} className="w-full flex items-center justify-between p-2.5 rounded-xl bg-surface-2 border-[1.5px] border-line text-left">
          <div className="flex items-center gap-2.5 min-w-0">
            <div className="w-8 h-8 shrink-0 rounded-full bg-line text-ink-faint flex items-center justify-center"><User className="w-4 h-4" /></div>
            <div className="flex flex-col min-w-0"><span className="text-[13px] font-bold text-ink leading-tight truncate">{account ? account.email : "Khách"}</span>
              <span className="text-[12px] text-ink-faint leading-tight">{account ? "Lịch sử lưu trên máy chủ" : "Đăng nhập để lưu lịch sử"}</span></div>
          </div>
          <ChevronRight className="w-4 h-4 shrink-0 text-ink-ghost" />
        </button>
        <span title={account ? undefined : "Đăng nhập để đổi mật khẩu"} className="block">
          <button type="button" disabled={!account} onClick={onAccount} className="w-full flex items-center justify-between px-2.5 py-2 rounded-xl text-ink-mute text-[13px] font-semibold disabled:cursor-not-allowed">
            <div className="flex items-center gap-2.5"><Settings className="w-4 h-4 text-ink-faint" /><span>Cài đặt</span></div>
            <ChevronRight className="w-4 h-4 text-ink-ghost" />
          </button>
        </span>
      </div>
    </aside>
  );
}
