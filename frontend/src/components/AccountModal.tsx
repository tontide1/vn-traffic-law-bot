import { X } from "lucide-react";
import { useState, type FormEvent, type ReactNode } from "react";
import { changePassword, login, register, type Account } from "../lib/account";
import { ApiError } from "../lib/sse";

const input = "h-10 px-3 rounded-xl bg-surface-2 border border-line text-[14px] text-ink outline-none focus:border-brand-400";
const primary = "h-10 px-5 rounded-xl bg-brand-400 text-white text-[14px] font-semibold disabled:opacity-60";

const message = (e: unknown) => (e instanceof ApiError && e.detail ? e.detail : "Không kết nối được máy chủ, hãy thử lại.");

function Shell({ title, onClose, children }: { title: string; onClose: () => void; children: ReactNode }) {
  return (
    <div className="fixed inset-0 z-40 bg-[#2E3E58]/30 flex items-center justify-center p-3" onClick={onClose} role="presentation">
      <div role="dialog" aria-modal aria-labelledby="account-title" onClick={(e) => e.stopPropagation()}
        className="w-[400px] max-w-full bg-surface rounded-xl flex flex-col overflow-hidden">
        <div className="px-5 pt-5 pb-3 flex items-start justify-between">
          <h2 id="account-title" className="text-[19px] font-extrabold text-ink">{title}</h2>
          <button type="button" onClick={onClose} aria-label="Đóng" className="w-8 h-8 rounded-lg flex items-center justify-center text-ink-faint"><X className="w-4 h-4" /></button>
        </div>
        {children}
      </div>
    </div>
  );
}

export function AuthModal({ onClose, onDone }: { onClose: () => void; onDone: (a: Account) => void }) {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      onDone(await (mode === "login" ? login : register)(email, password));
    } catch (err) {
      setError(err instanceof ApiError && err.status === 422 ? "Email không hợp lệ hoặc mật khẩu dưới 8 ký tự." : message(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Shell title={mode === "login" ? "Đăng nhập" : "Tạo tài khoản"} onClose={onClose}>
      <form onSubmit={submit} className="px-5 pb-5 flex flex-col gap-3 text-[13.5px]">
        <p className="text-ink-mute">Lịch sử hội thoại của tài khoản được lưu trên máy chủ. Lịch sử khách trong trình duyệt này không được chuyển sang.</p>
        <label className="flex flex-col gap-1 text-ink-soft font-semibold">Email
          <input className={input} type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} /></label>
        <label className="flex flex-col gap-1 text-ink-soft font-semibold">Mật khẩu
          <input className={input} type="password" autoComplete={mode === "login" ? "current-password" : "new-password"} required minLength={8} maxLength={128}
            value={password} onChange={(e) => setPassword(e.target.value)} /></label>
        {error && <p role="alert" className="text-[13px] text-[#B42318]">{error}</p>}
        <button type="submit" disabled={busy} className={primary}>{mode === "login" ? "Đăng nhập" : "Đăng ký"}</button>
        <button type="button" onClick={() => { setMode(mode === "login" ? "register" : "login"); setError(null); }} className="text-brand-500 font-semibold">
          {mode === "login" ? "Chưa có tài khoản? Đăng ký" : "Đã có tài khoản? Đăng nhập"}</button>
      </form>
    </Shell>
  );
}

export function SettingsModal({ account, onClose, onLogout }: { account: Account; onClose: () => void; onLogout: () => void }) {
  const [oldPw, setOldPw] = useState("");
  const [newPw, setNewPw] = useState("");
  const [note, setNote] = useState<{ ok: boolean; text: string } | null>(null);
  const [busy, setBusy] = useState(false);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    try {
      await changePassword(oldPw, newPw);
      setNote({ ok: true, text: "Đã đổi mật khẩu." });
      setOldPw("");
      setNewPw("");
    } catch (err) {
      setNote({ ok: false, text: message(err) });
    } finally {
      setBusy(false);
    }
  };

  return (
    <Shell title="Cài đặt" onClose={onClose}>
      <form onSubmit={submit} className="px-5 pb-4 flex flex-col gap-3 text-[13.5px]">
        <p className="text-ink-mute">Đăng nhập với <b className="text-ink">{account.email}</b></p>
        <h3 className="font-bold text-ink">Đổi mật khẩu</h3>
        <label className="flex flex-col gap-1 text-ink-soft font-semibold">Mật khẩu hiện tại
          <input className={input} type="password" autoComplete="current-password" required value={oldPw} onChange={(e) => setOldPw(e.target.value)} /></label>
        <label className="flex flex-col gap-1 text-ink-soft font-semibold">Mật khẩu mới (ít nhất 8 ký tự)
          <input className={input} type="password" autoComplete="new-password" required minLength={8} maxLength={128} value={newPw} onChange={(e) => setNewPw(e.target.value)} /></label>
        {note && <p role="status" className={`text-[13px] ${note.ok ? "text-brand-500" : "text-[#B42318]"}`}>{note.text}</p>}
        <button type="submit" disabled={busy} className={primary}>Lưu mật khẩu mới</button>
      </form>
      <div className="px-5 py-4 border-t border-line flex justify-end">
        <button type="button" onClick={onLogout} className="h-10 px-5 rounded-xl border border-line text-ink text-[14px] font-semibold">Đăng xuất</button>
      </div>
    </Shell>
  );
}
