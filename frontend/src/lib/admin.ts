// Trang admin (P4-10): mọi lệnh gọi đi qua /api/admin; backend trả 401/403 cho khách và thành viên thường.
import { call } from "./account";
import { ApiError } from "./sse";

export const PAGE = 50;

export interface AdminAccount { id: number; email: string; is_admin: boolean; locked: boolean; created_at: string }
export interface AdminTrace {
  id: number; created_at: string; account_id: number | null; status: string; intent: string | null;
  degraded: boolean; cost_usd: number; latency_ms: number; cau_hoi: string | null;
}
export interface AdminTraceDetail { id: number; created_at: string; status: string; cost_usd: number; latency_ms: number; detail: unknown }
export interface AdminFeedback {
  id: number; trace_id: number; rating: 1 | -1; note: string | null; created_at: string;
  status: string; intent: string | null; cau_hoi: string | null;
}
export interface DailyCost { day: string; turns: number; cost_usd: number }
// Usage 30 ngày theo tài khoản (vé p8/04): tài khoản chưa hỏi vẫn có dòng 0/0.
export interface AdminUsage {
  account_id: number; email: string; turns: number; cost_usd: number;
  last_active_at: string | null; last_status: string | null;
}
// Cấu hình (vé p8/03): chỉ bản che của khoá, không bao giờ khoá đầy đủ.
export interface KeyStatus {
  configured: boolean; masked: string | null; source: "db" | "env" | null; version: number;
  updated_at: string | null; updated_by: string | null; env_fallback: boolean;
  settings_ready: boolean; reason: string | null; decrypt_failed: boolean;
  jev: { enabled: boolean; reason: string; model: string; warning: string | null };
}
export interface KeySaved { configured: boolean; masked: string; version: number; updated_at: string }

const page = (offset: number, extra: Record<string, string> = {}) =>
  new URLSearchParams({ limit: String(PAGE), offset: String(offset), ...extra }).toString();

// Ghi từ trang admin phải kèm header X-Requested-With: backend coi đó là dấu hiệu CSRF
// (thiếu header ⇒ 403 cho mọi lệnh ghi của /api/admin).
const write = async <T>(method: string, url: string, body?: unknown): Promise<T> => {
  const res = await fetch(url, {
    method,
    headers: { "Content-Type": "application/json", "X-Requested-With": "XMLHttpRequest" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const j = await res.json().catch(() => ({}));
  if (!res.ok) throw new ApiError(res.status, typeof j.detail === "string" ? j.detail : "", null);
  return j as T;
};

export const listAccounts = () => call<AdminAccount[]>("GET", "/api/admin/accounts");
export const usageByAccount = () => call<AdminUsage[]>("GET", "/api/admin/usage");
export const setLocked = (id: number, locked: boolean) => write<unknown>("POST", `/api/admin/accounts/${id}/lock`, { locked });
export const setTempPassword = (id: number, password: string) => write<unknown>("POST", `/api/admin/accounts/${id}/password`, { password });
export const setAdmin = (id: number, is_admin: boolean) => write<unknown>("POST", `/api/admin/accounts/${id}/admin`, { is_admin });
export const deleteAccount = (id: number, purge_questions: boolean) =>
  write<unknown>("DELETE", `/api/admin/accounts/${id}${purge_questions ? "?purge_questions=true" : ""}`);
export const listTraces = (status: string, offset: number) =>
  call<AdminTrace[]>("GET", `/api/admin/traces?${page(offset, status ? { status } : {})}`);
export const getTrace = (id: number) => call<AdminTraceDetail>("GET", `/api/admin/traces/${id}`);
export const listFeedback = (offset: number) => call<AdminFeedback[]>("GET", `/api/admin/feedback?${page(offset)}`);
export const dailyCost = () => call<DailyCost[]>("GET", "/api/admin/cost/daily");

export const getKeyStatus = () => call<KeyStatus>("GET", "/api/admin/settings/openrouter-key");
export const saveKey = (key: string) =>
  write<KeySaved>("PUT", "/api/admin/settings/openrouter-key", { key });
