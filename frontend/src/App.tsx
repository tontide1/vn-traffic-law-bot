import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { AuthModal, SettingsModal } from "./components/AccountModal";
import { Composer } from "./components/Composer";
import { DocumentsView } from "./components/DocumentsView";
import { GuideModal } from "./components/GuideModal";
import { Home } from "./components/Home";
import { Panel } from "./components/Panel";
import { Sidebar } from "./components/Sidebar";
import { Topbar } from "./components/Topbar";
import { TurnView } from "./components/TurnView";
import { type Account, fetchConversations, fetchMe, fetchTurns, logout } from "./lib/account";
import { displayOrder } from "./lib/answerText";
import { loadHistory, saveHistory } from "./lib/history";
import { postChat } from "./lib/sse";
import { abortTurn, applyEvent, historyPayload, httpErrorReason, newTurn } from "./lib/turn";
import type { Conversation, Turn } from "./lib/types";

const THEME_KEY = "tlc.theme";
const SIDEBAR_KEY = "tlc.sidebar";
const initialTheme = () => { try { return localStorage.getItem(THEME_KEY) === "dark"; } catch { return false; } };
const initialSidebar = () => { try { return localStorage.getItem(SIDEBAR_KEY) !== "0"; } catch { return true; } };

// Lượt còn "pending" trong localStorage = trang bị đóng giữa chừng: coi như mất kết nối.
const restore = () => loadHistory().map((c) => ({ ...c, turns: c.turns.map((t) => abortTurn(t, "mat_ket_noi")) }));

export function App() {
  const [convs, setConvs] = useState<Conversation[]>(restore);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [panel, setPanel] = useState<{ turnId: string; n: number } | null>(null);
  const [guide, setGuide] = useState(false);
  const [menu, setMenu] = useState(false);
  const [dark, setDark] = useState(initialTheme);
  const [sidebarOpen, setSidebarOpen] = useState(initialSidebar);
  const [account, setAccount] = useState<Account | null>(null);
  const [accountModal, setAccountModal] = useState(false);
  const [view, setView] = useState<"chat" | "documents">("chat");
  const abortRef = useRef<AbortController | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    document.documentElement.dataset.theme = dark ? "dark" : "light";
    try { localStorage.setItem(THEME_KEY, dark ? "dark" : "light"); } catch {}
  }, [dark]);
  // Chuyển theme: wipe tròn từ điểm bấm (View Transitions API) + tắt transition màu riêng lẻ
  // trong lúc đổi để không fade/chớp trắng. Không hỗ trợ hoặc giảm chuyển động: đổi ngay.
  const switchTheme = (e: { clientX: number; clientY: number }) => {
    const next = !dark;
    const root = document.documentElement;
    const apply = () => {
      root.dataset.theme = next ? "dark" : "light";
      try { localStorage.setItem(THEME_KEY, next ? "dark" : "light"); } catch {}
      setDark(next);
    };
    // Gọi dạng method trên document: tách ra biến rồi gọi trần sẽ ném TypeError Illegal invocation.
    const doc = document as unknown as Document & { startViewTransition?(update: () => void): { finished: Promise<void> } };
    const reduce = typeof window.matchMedia === "function" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (!doc.startViewTransition || reduce) { apply(); return; }
    const r = Math.hypot(Math.max(e.clientX, window.innerWidth - e.clientX), Math.max(e.clientY, window.innerHeight - e.clientY));
    root.style.setProperty("--vt-x", `${e.clientX}px`);
    root.style.setProperty("--vt-y", `${e.clientY}px`);
    root.style.setProperty("--vt-r", `${r}px`);
    root.classList.add("vt-off");
    const off = () => root.classList.remove("vt-off");
    try {
      doc.startViewTransition(apply).finished.then(off, off);
    } catch { apply(); off(); }
  };
  useEffect(() => { try { localStorage.setItem(SIDEBAR_KEY, sidebarOpen ? "1" : "0"); } catch {} }, [sidebarOpen]);
  // Tài khoản: lịch sử ở PG, không ghi đè lịch sử khách trong localStorage (spec: không đồng bộ).
  useEffect(() => { if (!busy && !account) saveHistory(convs); }, [convs, busy, account]);

  const enter = useCallback(async (a: Account | null) => {
    setAccount(a);
    setView("chat");
    setActiveId(null);
    setPanel(null);
    setConvs(a ? await fetchConversations().catch(() => []) : restore());
  }, []);
  useEffect(() => { fetchMe().then((a) => { if (a) void enter(a); }); }, [enter]);

  const active = convs.find((c) => c.id === activeId) ?? null;
  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" }); }, [active?.turns]);

  const patchTurn = useCallback((cid: string, tid: string, fn: (t: Turn) => Turn) =>
    setConvs((cs) => cs.map((c) => c.id !== cid ? c : { ...c, updatedAt: Date.now(), turns: c.turns.map((t) => t.id === tid ? fn(t) : t) })), []);

  const send = useCallback(async (question: string) => {
    if (busy) return;
    const turn = newTurn(question);
    let cid = activeId;
    const prior = convs.find((c) => c.id === cid)?.turns ?? [];
    if (!cid) {
      cid = crypto.randomUUID();
      const conv: Conversation = { id: cid, title: question.length > 48 ? question.slice(0, 47) + "…" : question, updatedAt: Date.now(), turns: [turn] };
      setConvs((cs) => [conv, ...cs]);
      setActiveId(cid);
    } else {
      setConvs((cs) => cs.map((c) => c.id === cid ? { ...c, updatedAt: Date.now(), turns: [...c.turns, turn] } : c));
    }
    setBusy(true);
    setPanel(null);
    const ac = new AbortController();
    abortRef.current = ac;
    const id = cid;
    try {
      const serverId = convs.find((c) => c.id === id)?.serverId;
      const body = account ? { question, history: [], conversation_id: serverId } : { question, history: historyPayload(prior) };
      for await (const ev of postChat(body, ac.signal)) {
        patchTurn(id, turn.id, (t) => applyEvent(t, ev));
        if (ev.event === "done" && ev.data.conversation_id) {
          const sid = ev.data.conversation_id;
          setConvs((cs) => cs.map((c) => c.id === id ? { ...c, serverId: sid } : c));
        }
        if (ev.event === "done") break; // `done` là sự kiện cuối của hợp đồng: không đợi server đóng kết nối
      }
      patchTurn(id, turn.id, (t) => abortTurn(t, "mat_ket_noi")); // hết stream mà chưa có `done`
    } catch (e) {
      if (ac.signal.aborted) patchTurn(id, turn.id, (t) => abortTurn(t, "da_dung"));
      else patchTurn(id, turn.id, (t) => ({ ...abortTurn(t, "mat_ket_noi"), errorReason: httpErrorReason(e) }));
    } finally {
      abortRef.current = null;
      setBusy(false);
    }
  }, [account, activeId, busy, convs, patchTurn]);

  const rate = (tid: string, r: 1 | -1) => active && patchTurn(active.id, tid, (t) => ({ ...t, rating: r }));
  const panelTurn = useMemo(() => active?.turns.find((t) => t.id === panel?.turnId), [active, panel]);
  const last = active?.turns[active.turns.length - 1];
  const locked = last?.status === "budget" && new Date(active!.updatedAt).toDateString() === new Date().toDateString();
  const open = (id: string) => {
    setActiveId(id); setPanel(null); setMenu(false); setView("chat");
    const c = convs.find((x) => x.id === id);
    if (c?.serverId && !c.turns.length) {
      fetchTurns(c.serverId).then((turns) => setConvs((cs) => cs.map((x) => x.id === id ? { ...x, turns } : x))).catch(() => {});
    }
  };
  const sidebar = <Sidebar list={convs} activeId={activeId} account={account} onNew={() => { setView("chat"); setActiveId(null); setPanel(null); setMenu(false); }} onOpen={open}
    onClose={() => setMenu(false)} onAccount={() => { setAccountModal(true); setMenu(false); }} />;

  return (
    <div className="h-dvh w-screen overflow-hidden flex">
      <div
        className={`hidden lg:flex h-full shrink-0 overflow-hidden transition-[width] duration-[380ms] ease-[cubic-bezier(0.16,1,0.3,1)] ${
          sidebarOpen ? "w-[280px]" : "w-0"
        }`}
        aria-hidden={!sidebarOpen}
        inert={!sidebarOpen}
      >
        <div
          className={`w-[280px] h-full shrink-0 transition-[transform,opacity] duration-[380ms] ease-[cubic-bezier(0.16,1,0.3,1)] ${
            sidebarOpen ? "translate-x-0 opacity-100" : "-translate-x-8 opacity-0 pointer-events-none"
          }`}
        >
          {sidebar}
        </div>
      </div>
      {menu && (
        <div className="fixed inset-0 z-30 lg:hidden flex">
          {sidebar}
          <div className="flex-1 bg-[#2E3E58]/30 animate-scrim" onClick={() => setMenu(false)} role="presentation" />
        </div>
      )}
      <main className="flex-1 h-full flex flex-col bg-dot-grid min-w-0 transition-[all] duration-[380ms] ease-[cubic-bezier(0.16,1,0.3,1)]">
        <Topbar title={active?.title ?? null} dark={dark} onGuide={() => setGuide(true)} onTheme={switchTheme} onMenu={() => setMenu(true)}
          onDocuments={() => { setView("documents"); setPanel(null); setMenu(false); }} sidebarOpen={sidebarOpen} onSidebar={() => setSidebarOpen((v) => !v)} />
        {view === "documents" ? (
          <div className="flex-1 overflow-y-auto overflow-x-hidden">
            <DocumentsView onBack={() => setView("chat")} />
          </div>
        ) : active ? (
          <>
            <div className="flex-1 overflow-y-auto overflow-x-hidden">
              <div className="max-w-[1000px] mx-auto px-4 sm:px-6 pt-4 pb-6 flex flex-col gap-6">
                {active.turns.map((t) => (
                  <TurnView key={t.id} t={t} activeN={panel?.turnId === t.id ? panel.n : null}
                    onCite={(n) => setPanel({ turnId: t.id, n })} onRetry={send} onAsk={send} onRated={(r) => rate(t.id, r)} />
                ))}
                <div ref={bottomRef} />
              </div>
            </div>
            <div className="shrink-0 px-4 sm:px-6 pb-4 max-w-[1000px] mx-auto w-full">
              <Composer placeholder={locked ? "Tạm ngừng nhận câu hỏi đến hết hôm nay" : "Hỏi tiếp về luật giao thông…"} busy={busy} locked={!!locked} onSend={send} onStop={() => abortRef.current?.abort()} />
            </div>
          </>
        ) : (
          <div className="flex-1 overflow-y-auto overflow-x-hidden">
            <div className="flex flex-col items-center px-4 sm:px-6 max-w-[1000px] mx-auto w-full pb-6">
              <Home onAsk={send} disabled={busy} composer={
                <Composer placeholder="Bạn muốn hỏi gì về luật giao thông?" busy={busy} locked={false} onSend={send} onStop={() => abortRef.current?.abort()} note={false} />} />
              <p className="home-note">
                <span className="claim">Chatbot là một AI và có thể mắc sai sót.</span>
                <span className="facts">Thông tin chỉ mang tính tham khảo, không thay thế tư vấn pháp lý.</span>
              </p>
            </div>
          </div>
        )}
      </main>
      {panel && panelTurn && <Panel chunks={panelTurn.chunks} n={panel.n} onN={(n) => setPanel({ ...panel, n })} onClose={() => setPanel(null)} order={displayOrder(panelTurn.text, panelTurn.chunks.length)} />}
      {guide && <GuideModal onClose={() => setGuide(false)} />}
      {accountModal && !account && <AuthModal onClose={() => setAccountModal(false)} onDone={(a) => { setAccountModal(false); void enter(a); }} />}
      {accountModal && account && <SettingsModal account={account} onClose={() => setAccountModal(false)}
        onLogout={() => { setAccountModal(false); logout().catch(() => {}).finally(() => void enter(null)); }} />}
    </div>
  );
}
