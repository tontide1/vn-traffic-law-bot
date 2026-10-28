import { ChevronRight, MessageSquare, PanelLeftClose, Plus, Search, Settings, ShieldCheck, User } from "lucide-react";
import { groupByDay } from "../lib/history";
import type { Account } from "../lib/account";
import type { Conversation } from "../lib/types";
import { Logo, SOON, SoonBadge } from "./ui";

interface Props {
  list: Conversation[];
  activeId: string | null;
  account: Account | null;
  onNew: () => void;
  onOpen: (id: string) => void;
  onClose: () => void;
  /** Guest: mở đăng nhập; tài khoản: mở Cài đặt. */
  onAccount: () => void;
  /** Chỉ hiện với tài khoản admin. */
  onAdmin: () => void;
}

export function Sidebar({ list, activeId, account, onNew, onOpen, onClose, onAccount, onAdmin }: Props) {
  return (
    <aside className="w-[280px] max-w-[85vw] shrink-0 h-full bg-surface border-r border-line flex flex-col">
      <div className="p-4 flex flex-col gap-3 flex-1 min-h-0">
        <div className="flex items-center justify-between py-1">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-ink flex items-center justify-center"><Logo size={20} /></div>
            <span className="font-bold text-[15px] text-ink tracking-tight leading-tight">Trợ lý luật<br />giao thông</span>
          </div>
          <button type="button" onClick={onClose} className="text-ink-faint p-1.5 rounded-md lg:hidden" title="Đóng thanh bên" aria-label="Đóng thanh bên"><PanelLeftClose className="w-4 h-4" /></button>
        </div>
        <button type="button" onClick={onNew} className="w-full h-10 px-4 rounded-xl bg-brand-400 text-white font-semibold text-[14px] flex items-center gap-2">
          <Plus className="w-4 h-4 stroke-[2.5]" /><span>Cuộc trò chuyện mới</span>
        </button>
        <div className="relative flex items-center cursor-not-allowed" title={SOON} data-soon>
          <Search className="w-4 h-4 text-ink-ghost absolute left-3" />
          <div className="w-full h-9 pl-9 pr-2 rounded-xl bg-surface-2 border border-line text-[13px] text-ink-ghost flex items-center justify-between">
            <span className="truncate">Tìm trong cuộc trò chuyện…</span>
            <span className="flex items-center gap-1 px-1.5 py-0.5 rounded-md text-[10.5px] font-semibold bg-line text-ink-faint whitespace-nowrap">Ctrl K <SoonBadge /></span>
          </div>
        </div>
        <nav className="mt-2 flex-1 overflow-y-auto pr-1 flex flex-col gap-4 text-[13.5px]" aria-label="Lịch sử hội thoại">
          {groupByDay(list).map(([label, items]) => (
            <div key={label} className="flex flex-col gap-1">
              <span className="text-[12.5px] font-semibold text-ink-faint px-2">{label}</span>
              {items.map((c) => (
                <button key={c.id} type="button" onClick={() => onOpen(c.id)}
                  className={`flex items-center gap-2.5 px-2.5 py-2 rounded-xl text-left ${c.id === activeId ? "bg-brand-50 border border-brand-200 text-ink font-semibold" : "text-ink-mute"}`}>
                  <MessageSquare className={`w-4 h-4 shrink-0 ${c.id === activeId ? "text-brand-400" : "text-ink-ghost"}`} /><span className="truncate">{c.title}</span>
                </button>
              ))}
            </div>
          ))}
          {!list.length && <p className="text-[12.5px] text-ink-faint px-2">Chưa có cuộc trò chuyện nào. {account ? "Lịch sử của tài khoản được lưu trên máy chủ." : "Lịch sử của khách được lưu ngay trong trình duyệt này."}</p>}
        </nav>
      </div>
      <div className="p-3 border-t border-line flex flex-col gap-1.5">
        <button type="button" onClick={onAccount} className="w-full flex items-center justify-between p-2.5 rounded-xl bg-surface-2 border border-line text-left">
          <div className="flex items-center gap-2.5 min-w-0">
            <div className="w-8 h-8 shrink-0 rounded-full bg-line text-ink-faint flex items-center justify-center"><User className="w-4 h-4" /></div>
            <div className="flex flex-col min-w-0"><span className="text-[13px] font-bold text-ink leading-tight truncate">{account ? account.email : "Khách"}</span>
              <span className="text-[11px] text-ink-faint leading-tight">{account ? "Lịch sử lưu trên máy chủ" : "Đăng nhập để lưu lịch sử"}</span></div>
          </div>
          <ChevronRight className="w-4 h-4 shrink-0 text-ink-ghost" />
        </button>
        {account?.is_admin && (
          <button type="button" onClick={onAdmin} className="w-full flex items-center justify-between px-2.5 py-2 rounded-xl text-ink-mute text-[13px] font-semibold">
            <div className="flex items-center gap-2.5"><ShieldCheck className="w-4 h-4 text-ink-faint" /><span>Quản trị</span></div>
            <ChevronRight className="w-4 h-4 text-ink-ghost" />
          </button>
        )}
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
