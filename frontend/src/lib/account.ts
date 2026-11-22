// Tài khoản (P4-09): phiên nằm trong cookie httpOnly, JS không đọc được token.
import { ApiError } from "./sse";
import { abortTurn, applyEvent, newTurn } from "./turn";
import type { Conversation, SseEvent, Turn } from "./types";

export interface Account {
  email: string;
  is_admin: boolean;
  role?: "user" | "admin" | "super_admin";
  /** Tên người dùng tự đặt trong hồ sơ; null = chưa đặt, UI rơi về email. */
  display_name?: string | null;
  created_at?: string | null;
}

export async function call<T>(method: string, url: string, body?: unknown): Promise<T> {
  const res = await fetch(url, {
    method,
    headers: body === undefined ? undefined : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const j = await res.json().catch(() => ({}));
  if (!res.ok) throw new ApiError(res.status, typeof j.detail === "string" ? j.detail : "", null);
  return j as T;
}

export const fetchMe = () => call<Account>("GET", "/api/auth/me").catch(() => null);
export const login = (email: string, password: string) => call<Account>("POST", "/api/auth/login", { email, password });
export const register = (email: string, password: string) => call<Account>("POST", "/api/auth/register", { email, password });
export const logout = () => call<unknown>("POST", "/api/auth/logout");
/** Cập nhật hồ sơ; chuỗi rỗng = xoá tên hiển thị. Email không đổi được ở đây. */
export const updateProfile = (display_name: string) => call<Account>("PATCH", "/api/auth/me", { display_name });
export const changePassword = (old_password: string, new_password: string) =>
  call<unknown>("POST", "/api/auth/password", { old_password, new_password });

export async function fetchConversations(): Promise<Conversation[]> {
  const list = await call<{ id: number; title: string; updated_at: string }[]>("GET", "/api/conversations");
  return list.map((c) => ({ id: String(c.id), serverId: c.id, title: c.title, updatedAt: Date.parse(c.updated_at), turns: [] }));
}

/** Kết quả tìm kiếm hội thoại; `match.field` cho biết khớp ở đâu, `trace_id` để cuộn tới lượt. */
export interface ConversationMatch { field: "title" | "question" | "answer"; content: string; trace_id: number | null }
export interface ConversationSearchHit { id: number; title: string | null; updated_at: string; match: ConversationMatch | null }

/** Tìm trong tiêu đề + nội dung tin nhắn, không phân biệt dấu; cần đăng nhập. */
export const searchConversations = (q: string) =>
  call<ConversationSearchHit[]>("GET", `/api/conversations?q=${encodeURIComponent(q)}`);

interface ServerTurn { question: string; payload: { events: [SseEvent["event"], unknown][] } | null }

/** Dựng lại lượt bằng cách phát lại các sự kiện SSE đã lưu. */
export async function fetchTurns(serverId: number): Promise<Turn[]> {
  const turns = await call<ServerTurn[]>("GET", `/api/conversations/${serverId}`);
  return turns.map((t) => {
    const replay = (t.payload?.events ?? []).reduce((acc, [event, data]) => applyEvent(acc, { event, data } as SseEvent), newTurn(t.question));
    return abortTurn(replay, "mat_ket_noi");
  });
}
