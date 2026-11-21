// Theme light/dark: mỗi app (chat / quản trị) một khóa riêng, độc lập, không đồng bộ chéo.
export const THEME_KEY = "tlc.theme";
export const ADMIN_THEME_KEY = "tlc.admin-theme";

/** Đặt theme lên `<html>` + lưu lựa chọn theo khóa của app gọi. */
export function applyTheme(dark: boolean, key: string = THEME_KEY) {
  document.documentElement.dataset.theme = dark ? "dark" : "light";
  try { localStorage.setItem(key, dark ? "dark" : "light"); } catch {}
}

/**
 * Đổi theme: wipe tròn từ điểm bấm (View Transitions API) + tắt transition màu riêng lẻ
 * trong lúc đổi để không fade/chớp trắng. Trình duyệt không hỗ trợ hoặc người dùng giảm
 * chuyển động: đổi ngay, không animation.
 */
export function switchTheme(e: { clientX: number; clientY: number }, next: boolean, key: string = THEME_KEY) {
  const root = document.documentElement;
  const apply = () => applyTheme(next, key);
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
}
