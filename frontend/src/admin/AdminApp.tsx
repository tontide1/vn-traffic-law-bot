import { useCallback, useEffect, useState } from "react";
import { AdminShell, type AdminTab } from "./components/AdminShell";
import { AdminTabs } from "./components/AdminTabs";
import { LoginScreen } from "./components/LoginScreen";
import { setSessionExpiredHandler, ApiError } from "./lib/api";
import { endSession, readSession, type AdminSession } from "./lib/session";

const THEME_KEY = "tlc.theme";

/** Chỉ đọc tông màu người dùng đã chọn trong app chat (cùng origin); ứng dụng quản trị không tự đổi. */
const savedTheme = () => {
  try {
    const saved = localStorage.getItem(THEME_KEY);
    if (saved === "dark" || saved === "light") return saved;
  } catch {}
  // jsdom (test) không có matchMedia: thiếu thì coi như giao diện sáng.
  return window.matchMedia?.("(prefers-color-scheme: dark)")?.matches ? "dark" : "light";
};

export function AdminApp() {
  const [session, setSession] = useState<AdminSession | null>(null);
  const [checking, setChecking] = useState(true);
  const [notice, setNotice] = useState<string | null>(null);
  const [tab, setTab] = useState<AdminTab>("accounts");

  useEffect(() => { document.documentElement.dataset.theme = savedTheme(); }, []);
  useEffect(() => {
    setSessionExpiredHandler(() => setSession(null));
    return () => setSessionExpiredHandler(null);
  }, []);
  // Danh tính lấy từ GET /api/admin/session: cookie quản trị (path=/api/admin) không đi tới /api/auth/me.
  useEffect(() => {
    readSession()
      .then(setSession)
      .catch((e: unknown) => {
        // 403 = còn cookie quản trị nhưng tài khoản đã bị thu quyền: im lặng ở đây thì người
        // dùng chỉ thấy form đăng nhập trống, trái spec "403 ⇒ thông báo không có quyền".
        if (e instanceof ApiError && e.status === 403)
          setNotice("Tài khoản này không có quyền quản trị.");
        setSession(null);
      })
      .finally(() => setChecking(false));
  }, []);

  // Xoá trạng thái cục bộ kể cả khi DELETE lỗi: người dùng đã yêu cầu ra khỏi phiên.
  const logout = useCallback(() => {
    endSession().catch(() => {}).finally(() => setSession(null));
  }, []);

  if (checking) {
    return <p className="min-h-dvh flex items-center justify-center text-[13.5px] text-ink-soft">Đang kiểm tra phiên…</p>;
  }
  if (!session)
    return (
      <LoginScreen
        onDone={(s) => {
          setNotice(null);
          setSession(s);
        }}
        notice={notice}
        onAttempt={() => setNotice(null)}
      />
    );
  return (
    <AdminShell email={session.email} tab={tab} onTab={setTab} onLogout={logout}>
      <AdminTabs tab={tab} me={session.email} role={session.role} />
    </AdminShell>
  );
}
