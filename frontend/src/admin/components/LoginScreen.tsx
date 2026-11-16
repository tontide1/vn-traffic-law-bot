import { useState, type FormEvent } from "react";
import { ApiError } from "../lib/api";
import { startSession, type AdminSession } from "../lib/session";
import { Brand } from "./Brand";

const input = "h-10 px-3 rounded-xl bg-surface-2 border border-line text-[14px] text-ink outline-none focus:border-brand-400";
const label = "flex flex-col gap-1 text-[13px] font-semibold text-ink-soft";
const primary = "h-10 px-5 rounded-xl bg-brand-400 text-white text-[14px] font-semibold disabled:opacity-60";

/** Không hiện `detail` của backend ở màn đăng nhập: thông điệp không được tiết lộ tài khoản có tồn tại. */
const errorText = (e: unknown) => {
  if (!(e instanceof ApiError)) return "Không kết nối được máy chủ, hãy thử lại.";
  if (e.status === 401) return "Email hoặc mật khẩu không đúng.";
  if (e.status === 403) return "Tài khoản này không có quyền quản trị.";
  if (e.status === 422) return "Email không hợp lệ hoặc mật khẩu dưới 8 ký tự.";
  if (e.status === 429) return "Quá nhiều lần thử, chờ một phút rồi đăng nhập lại.";
  return "Không kết nối được máy chủ, hãy thử lại.";
};

/**
 * `notice`: lý do đã có sẵn trước khi người dùng gõ gì (vd. bị thu quyền giữa phiên).
 * `onAttempt`: lượt đăng nhập mới là một ý định mới ⇒ chủ ứng dụng xoá `notice`, nếu không
 * form sẽ hiện đồng thời hai cảnh báo mâu thuẫn (notice cũ + lỗi vừa xảy ra).
 */
export function LoginScreen({
  onDone,
  notice,
  onAttempt,
}: {
  onDone: (s: AdminSession) => void;
  notice?: string | null;
  onAttempt?: () => void;
}) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    onAttempt?.();
    try {
      onDone(await startSession(email, password));
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-dvh bg-dot-grid flex items-center justify-center px-4 py-10">
      <div className="w-full max-w-[380px] flex flex-col gap-6">
        <div className="flex items-center gap-2.5">
          <div className="w-9 h-9 rounded-xl bg-ink flex items-center justify-center"><Brand /></div>
          <div className="flex flex-col min-w-0">
            <span className="sidebar-brand">Trợ lý luật giao thông</span>
            <span className="text-[11px] font-bold uppercase tracking-[0.05em] text-ink-soft leading-tight">Quản trị</span>
          </div>
        </div>
        <form onSubmit={submit} aria-label="Đăng nhập quản trị" className="bg-surface border border-line rounded-xl p-5 flex flex-col gap-3">
          <h1 className="text-[19px] font-extrabold text-ink">Đăng nhập quản trị</h1>
          {notice && <p role="alert" className="text-[13px] text-[#B42318]">{notice}</p>}
          <p className="text-[13px] text-ink-soft">Phiên quản trị sống 8 giờ và tách khỏi phiên chat trong cùng trình duyệt.</p>
          <label className={label}>Email
            <input className={input} type="email" autoComplete="username" required value={email} onChange={(e) => setEmail(e.target.value)} />
          </label>
          <label className={label}>Mật khẩu
            <input className={input} type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} />
          </label>
          {error && <p role="alert" className="text-[13px] text-[#B42318]">{error}</p>}
          <button type="submit" disabled={busy} className={primary}>Đăng nhập</button>
        </form>
        <p className="text-[12px] leading-[1.55] text-ink-soft">
          Trang dành cho người vận hành sản phẩm. Người tra cứu luật dùng ứng dụng chat ở trang chính.
        </p>
      </div>
    </div>
  );
}
