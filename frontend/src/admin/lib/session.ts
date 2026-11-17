// Ba endpoint phiên quản trị (ticket p9-01): POST tạo phiên, GET đọc phiên, DELETE xoá phiên.
// POST/DELETE là lệnh ghi nên `call` tự gắn `X-Requested-With`.
import { call } from "./api";

export interface AdminSession {
  email: string;
  is_admin: boolean;
  role: "user" | "admin" | "super_admin";
}

export const startSession = (email: string, password: string) =>
  call<AdminSession>("POST", "/api/admin/session", { email, password });

export const readSession = () => call<AdminSession>("GET", "/api/admin/session");

export const endSession = () => call<unknown>("DELETE", "/api/admin/session");
