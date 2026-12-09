import { ChevronRight, CircleHelp, CircleUser, LogOut, MessageSquare, PanelLeftClose, Plus, Search, Settings, User, X, type LucideIcon } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { groupByDay } from "../lib/history";
import { type Account, type ConversationSearchHit, searchConversations } from "../lib/account";
import { type Snippet, foldVietnamese, snippetAround } from "../lib/search";
import type { Conversation } from "../lib/types";
import { Logo } from "./ui";

const MIN_Q = 2;
const DEBOUNCE_MS = 250;

interface Props {
  list: Conversation[];
  activeId: string | null;
  account: Account | null;
  onNew: () => void;
  onOpen: (id: string) => void;
  /** Mở hội thoại và cuộn tới lượt có `traceId` (null = không cuộn). */
  onOpenAt: (id: string, traceId: number | null) => void;
  onClose: () => void;
  /** Khách: mở form đăng nhập (khách không có menu tài khoản). */
  onLogin: () => void;
  onProfile: () => void;
  onSettings: () => void;
  onHelp: () => void;
  onLogout: () => void;
}

interface ResultRow {
  key: string;
  openId: string;
  title: string;
  /** Đoạn khớp trong tiêu đề (thay cho tiêu đề trần) — chỉ khi khớp ngay ở tiêu đề. */
  titleHit: Snippet | null;
  /** Đoạn khớp trong câu hỏi/câu trả lời. */
  bodyHit: Snippet | null;
  traceId: number | null;
}

const Snip = ({ s }: { s: Snippet }) => (
  <>{s.before}<mark className="bg-mark text-ink rounded-sm">{s.hit}</mark>{s.after}</>
);

const MenuItem = ({ icon: Icon, label, onClick }: { icon: LucideIcon; label: string; onClick: () => void }) => (
  <button type="button" role="menuitem" onClick={onClick}
    className="w-full flex items-center gap-2.5 px-2.5 py-2 rounded-lg text-[13px] font-semibold text-ink-soft hover:bg-surface-2 hover:text-ink">
    <Icon className="w-4 h-4 shrink-0" />{label}
  </button>
);

/** Khách: lọc local vì chưa có lịch sử trên máy chủ; cùng phép bỏ dấu với `unaccent` của PG. */
function localRows(list: Conversation[], q: string): ResultRow[] {
  const needle = foldVietnamese(q);
  const rows: ResultRow[] = [];
  for (const c of list) {
    if (foldVietnamese(c.title).includes(needle)) {
      rows.push({ key: c.id, openId: c.id, title: c.title, titleHit: snippetAround(c.title, q), bodyHit: null, traceId: null });
      continue;
    }
    const turn = c.turns.find((t) => foldVietnamese(t.question).includes(needle) || foldVietnamese(t.text).includes(needle));
    if (!turn) continue;
    const src = foldVietnamese(turn.question).includes(needle) ? turn.question : turn.text;
    rows.push({ key: c.id, openId: c.id, title: c.title, titleHit: null, bodyHit: snippetAround(src, q), traceId: turn.traceId });
  }
  return rows;
}

function serverRows(hits: ConversationSearchHit[], list: Conversation[], q: string): ResultRow[] {
  return hits.map((h) => {
    const title = h.title ?? "(không có tiêu đề)";
    // Kết quả tìm kiếm trả id hội thoại phía máy chủ; danh sách bên dưới dùng id local.
    const openId = list.find((c) => c.serverId === h.id)?.id ?? String(h.id);
    const onTitle = h.match?.field === "title";
    return {
      key: String(h.id),
      openId,
      title,
      titleHit: onTitle ? snippetAround(title, q) : null,
      bodyHit: h.match && !onTitle ? snippetAround(h.match.content, q) : null,
      traceId: h.match?.trace_id ?? null,
    };
  });
}

export function Sidebar({ list, activeId, account, onNew, onOpen, onOpenAt, onClose, onLogin, onProfile, onSettings, onHelp, onLogout }: Props) {
  const [searching, setSearching] = useState(false);
  const [text, setText] = useState("");
  const [query, setQuery] = useState("");
  const [hits, setHits] = useState<ConversationSearchHit[] | null>(null);
  const [loading, setLoading] = useState(false);
  const [failed, setFailed] = useState(false);
  // Menu tài khoản thay cho hàng "Cài đặt" riêng: trước đây cả khối tài khoản và hàng Cài đặt đều mở
  // đúng một hộp đổi mật khẩu nên người dùng tưởng email là lối vào cài đặt.
  const [menuOpen, setMenuOpen] = useState(false);
  const triggerRef = useRef<HTMLButtonElement | null>(null);
  const menuRef = useRef<HTMLDivElement | null>(null);
  useEffect(() => {
    if (!menuOpen) return;
    const onDown = (e: MouseEvent) => {
      const t = e.target as Node;
      if (!menuRef.current?.contains(t) && !triggerRef.current?.contains(t)) setMenuOpen(false);
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") { setMenuOpen(false); triggerRef.current?.focus(); }
    };
    document.addEventListener("mousedown", onDown);
    document.addEventListener("keydown", onKey);
    return () => { document.removeEventListener("mousedown", onDown); document.removeEventListener("keydown", onKey); };
  }, [menuOpen]);
  // Mở menu thì đưa tiêu điểm vào mục đầu: menu là lớp nổi nên Tab/Enter phải dùng được ngay.
  useEffect(() => { if (menuOpen) menuRef.current?.querySelector<HTMLButtonElement>("[role=menuitem]")?.focus(); }, [menuOpen]);

  useEffect(() => {
    if (!searching) return;
    const t = setTimeout(() => setQuery(text.trim()), DEBOUNCE_MS);
    return () => clearTimeout(t);
  }, [searching, text]);

  useEffect(() => {
    if (!searching || !account || query.length < MIN_Q) {
      setHits(null);
      setLoading(false);
      setFailed(false);
      return;
    }
    let live = true;
    setLoading(true);
    setFailed(false);
    searchConversations(query)
      .then((h) => { if (live) setHits(h); })
      .catch(() => { if (live) { setHits([]); setFailed(true); } })
      .finally(() => { if (live) setLoading(false); });
    return () => { live = false; };
  }, [searching, account, query]);

  const rows = useMemo(
    () => (query.length < MIN_Q ? [] : account ? (hits ? serverRows(hits, list, query) : []) : localRows(list, query)),
    [account, hits, list, query],
  );

  const close = () => { setSearching(false); setText(""); setQuery(""); setHits(null); setFailed(false); };

  return (
    // Nền sidebar = --paper (trùng nền dot-grid khu chat, không "trắng tinh"): chủ dự án chốt 21/11.
    <aside className="w-[280px] max-w-[85vw] shrink-0 h-full bg-paper border-r-2 border-line-2 shadow-[var(--shadow-sm)] flex flex-col">
      <div className="p-4 flex flex-col gap-3 flex-1 min-h-0">
        <div className="flex items-center justify-between py-1">
          <div className="flex items-center gap-2.5 min-w-0">
            {/* Logo là lối về trang chủ: khách quen bấm logo như mọi app chat, và trang chủ
                chính là "Cuộc trò chuyện mới" (cùng đích với nút bên dưới). */}
            <button type="button" onClick={onNew} className="flex items-center gap-2.5 min-w-0 text-left rounded-lg transition-opacity hover:opacity-80" aria-label="Về cuộc trò chuyện mới" title="Cuộc trò chuyện mới">
              <div className="w-9 h-9 shrink-0 rounded-xl bg-ink flex items-center justify-center"><Logo size={28} compact /></div>
              <span className="sidebar-brand sidebar-brand-lg">Trợ lý luật giao thông</span>
            </button>
          </div>
          <div className="flex items-center gap-1">
            <button type="button" onClick={onClose} className="text-ink-faint p-1.5 rounded-md lg:hidden" title="Đóng thanh bên" aria-label="Đóng thanh bên"><PanelLeftClose className="w-4 h-4" /></button>
          </div>
        </div>
        {searching ? (
          <div className="new-chat-row">
            <input
              autoFocus value={text} onChange={(e) => setText(e.target.value)}
              onKeyDown={(e) => { if (e.key === "Escape") close(); }}
              placeholder="Tìm hội thoại…" aria-label="Từ khoá tìm hội thoại"
              className="min-w-0 flex-1 bg-surface text-ink text-[14px] font-medium px-3 outline-none"
            />
            <button type="button" onClick={close} aria-label="Đóng tìm kiếm" title="Đóng tìm kiếm" className="w-10 shrink-0 flex items-center justify-center text-white"><X className="w-4 h-4" /></button>
          </div>
        ) : (
          <div className="new-chat-row">
            <button type="button" onClick={onNew} className="new-chat-btn"><Plus className="w-4 h-4 stroke-[2.5]" /><span>Cuộc trò chuyện mới</span></button>
            <span className="new-chat-search"><button type="button" onClick={() => setSearching(true)} aria-label="Tìm kiếm hội thoại" title="Tìm kiếm hội thoại" className="new-chat-search-btn"><Search className="w-4 h-4" /></button></span>
          </div>
        )}
        <nav className="mt-2 flex-1 overflow-y-auto pr-1 flex flex-col gap-4 text-[14px]" aria-label="Lịch sử hội thoại">
          {searching && query.length < MIN_Q && <span className="text-[13px] text-ink-mute px-2">Gõ ít nhất {MIN_Q} ký tự.</span>}
          {searching && query.length >= MIN_Q && (loading ? (
            <span className="text-[13px] text-ink-mute px-2">Đang tìm…</span>
          ) : rows.length === 0 ? (
            <span className="text-[13px] text-ink-mute px-2">{failed ? "Không tìm được hội thoại, hãy thử lại." : "Không tìm thấy hội thoại nào."}</span>
          ) : (
            <div className="flex flex-col gap-1">
              {rows.map((r) => (
                <button key={r.key} type="button" onClick={() => onOpenAt(r.openId, r.traceId)}
                  className="flex items-start gap-2.5 px-2.5 py-2 rounded-xl text-left text-ink-mute">
                  <MessageSquare className="w-4 h-4 shrink-0 mt-0.5 text-ink-ghost" />
                  <span className="min-w-0 flex flex-col gap-0.5">
                    <span className="truncate font-semibold text-ink">{r.titleHit ? <Snip s={r.titleHit} /> : r.title}</span>
                    {r.bodyHit && <span className="text-[13px] text-ink-mute line-clamp-2"><Snip s={r.bodyHit} /></span>}
                  </span>
                </button>
              ))}
            </div>
          ))}
          {(!searching || query.length < MIN_Q) && groupByDay(list).map(([label, items]) => (
            <div key={label} className="flex flex-col gap-1">
              <span className="text-[13px] font-semibold text-ink-mute px-2">{label}</span>
              {items.map((c) => (
                <button key={c.id} type="button" onClick={() => onOpen(c.id)}
                  className={`flex items-center gap-2.5 px-2.5 py-2 rounded-xl text-left ${c.id === activeId ? "bg-brand-50 border-2 border-brand-200 text-ink font-semibold" : "text-ink-mute"}`}>
                  <MessageSquare className={`w-4 h-4 shrink-0 ${c.id === activeId ? "text-brand-400" : "text-ink-ghost"}`} /><span className="truncate">{c.title}</span>
                </button>
              ))}
            </div>
          ))}
        </nav>
      </div>
      <div className="p-3 border-t-2 border-line-2">
        <div className="relative">
          {menuOpen && account && (
            <div ref={menuRef} role="menu" aria-label="Tài khoản"
              className="absolute bottom-full left-0 right-0 mb-2 p-1.5 bg-surface border-[1.5px] border-line-3 rounded-xl shadow-xl animate-slide-up">
              <div className="flex items-center gap-2.5 px-2.5 pt-1.5 pb-2.5 mb-1 border-b border-line">
                <div className="w-8 h-8 shrink-0 rounded-full bg-brand-100 text-brand-700 flex items-center justify-center"><User className="w-4 h-4" /></div>
                <div className="flex flex-col min-w-0">
                  <span className="text-[13px] font-bold text-ink leading-tight truncate">{account.display_name || account.email}</span>
                  {account.display_name && <span className="text-[12px] text-ink-mute leading-tight truncate">{account.email}</span>}
                  {!account.display_name && account.is_admin && <span className="text-[12px] text-ink-mute leading-tight">Quản trị viên</span>}
                </div>
              </div>
              <MenuItem icon={CircleUser} label="Hồ sơ" onClick={() => { setMenuOpen(false); onProfile(); }} />
              <MenuItem icon={Settings} label="Cài đặt" onClick={() => { setMenuOpen(false); onSettings(); }} />
              <MenuItem icon={CircleHelp} label="Trợ giúp" onClick={() => { setMenuOpen(false); onHelp(); }} />
              <div className="my-1 border-t border-line" />
              <MenuItem icon={LogOut} label="Đăng xuất" onClick={() => { setMenuOpen(false); onLogout(); }} />
            </div>
          )}
          <button ref={triggerRef} type="button" aria-haspopup={account ? "menu" : undefined} aria-expanded={account ? menuOpen : undefined}
            onClick={() => { if (account) setMenuOpen((v) => !v); else onLogin(); }}
            className="w-full flex items-center justify-between p-2.5 rounded-xl bg-brand-50 border-2 border-line-3 shadow-[var(--shadow-xs)] hover:border-brand-400 text-left transition-all">
            <div className="flex items-center gap-2.5 min-w-0">
              <div className="w-8 h-8 shrink-0 rounded-full bg-line text-ink-faint flex items-center justify-center"><User className="w-4 h-4" /></div>
              <div className="flex flex-col min-w-0" title={account?.email}>
                <span className="text-[13px] font-bold text-ink leading-tight truncate">{account ? account.display_name || account.email : "Khách"}</span>
                {/* Đã đăng nhập thì chỉ cần email: nhãn "Lịch sử lưu trên máy chủ" lặp lại một sự thật mặc định. */}
                {!account && <span className="text-[12px] text-ink-mute leading-tight">Đăng nhập để lưu lịch sử</span>}
              </div>
            </div>
            <ChevronRight className={`w-4 h-4 shrink-0 text-ink-ghost transition-transform duration-200 ${menuOpen ? "-rotate-90" : ""}`} />
          </button>
        </div>
      </div>
    </aside>
  );
}
