// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AdminApp } from "./AdminApp";
import { ApiError, call } from "./lib/api";

interface Sent {
  method: string;
  url: string;
  headers: Record<string, string>;
  body: unknown;
}

const reply = (status: number, body: unknown = {}) =>
  new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });

/** Mock `fetch` theo (method, url); ghi lại call để kiểm header CSRF và payload. */
const stub = (handler: (method: string, url: string) => Response) => {
  const sent: Sent[] = [];
  vi.stubGlobal("fetch", (url: string, init: RequestInit = {}) => {
    const method = init.method ?? "GET";
    sent.push({ method, url, headers: (init.headers ?? {}) as Record<string, string>, body: init.body });
    return Promise.resolve(handler(method, url));
  });
  return sent;
};

const ADMIN = { email: "admin@example.com", is_admin: true };
const loginHeading = () => screen.findByRole("heading", { name: "Đăng nhập quản trị" });
const nav = () => screen.findByRole("navigation", { name: "Mục quản trị" });

const fillAndSubmit = () => {
  fireEvent.change(screen.getByLabelText("Email"), { target: { value: ADMIN.email } });
  fireEvent.change(screen.getByLabelText("Mật khẩu"), { target: { value: "matkhau-bi-mat" } });
  fireEvent.click(screen.getByRole("button", { name: "Đăng nhập" }));
};

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("ứng dụng quản trị: phiên riêng ở /api/admin", () => {
  it("đăng nhập admin ⇒ vào khung quản trị, POST mang X-Requested-With", async () => {
    const sent = stub((method, url) =>
      method === "POST" && url === "/api/admin/session" ? reply(200, ADMIN) : reply(401, { detail: "Chưa đăng nhập" }),
    );
    render(<AdminApp />);
    await loginHeading();
    fillAndSubmit();

    await nav();
    expect(screen.getByRole("main")).toBeTruthy();
    expect(screen.getByText(ADMIN.email)).toBeTruthy();
    expect(screen.getByText("Chưa có nội dung.")).toBeTruthy();

    const post = sent.find((c) => c.method === "POST");
    expect(post?.url).toBe("/api/admin/session");
    expect(post?.headers["X-Requested-With"]).toBe("XMLHttpRequest");
    expect(JSON.parse(String(post?.body))).toEqual({ email: ADMIN.email, password: "matkhau-bi-mat" });
    // Danh tính lấy từ /api/admin/session, không gọi /api/auth/me.
    expect(sent.some((c) => c.url.startsWith("/api/auth"))).toBe(false);
  });

  it("sai mật khẩu (401) ⇒ lỗi tại chỗ, không rời màn đăng nhập", async () => {
    stub((method) => (method === "POST" ? reply(401, { detail: "Sai email hoặc mật khẩu" }) : reply(401)));
    render(<AdminApp />);
    await loginHeading();
    fillAndSubmit();

    expect((await screen.findByRole("alert")).textContent).toContain("Email hoặc mật khẩu không đúng.");
    expect(screen.getByRole("heading", { name: "Đăng nhập quản trị" })).toBeTruthy();
    expect(screen.queryByRole("navigation", { name: "Mục quản trị" })).toBeNull();
  });

  it("tài khoản thường (403) ⇒ thông báo không có quyền", async () => {
    stub((method) => (method === "POST" ? reply(403, { detail: "Chỉ admin được truy cập" }) : reply(401)));
    render(<AdminApp />);
    await loginHeading();
    fillAndSubmit();

    expect((await screen.findByRole("alert")).textContent).toContain("không có quyền quản trị");
    expect(screen.getByRole("heading", { name: "Đăng nhập quản trị" })).toBeTruthy();
  });

  it("đăng xuất gọi DELETE kèm X-Requested-With rồi về màn đăng nhập", async () => {
    const sent = stub((method, url) =>
      url !== "/api/admin/session" ? reply(401) : method === "DELETE" ? reply(204) : reply(200, ADMIN),
    );
    render(<AdminApp />);
    await nav();
    fireEvent.click(screen.getByRole("button", { name: "Đăng xuất" }));

    await loginHeading();
    const del = sent.find((c) => c.method === "DELETE");
    expect(del?.url).toBe("/api/admin/session");
    expect(del?.headers["X-Requested-With"]).toBe("XMLHttpRequest");
    expect(screen.queryByRole("navigation", { name: "Mục quản trị" })).toBeNull();
  });

  it("401 ở call sau khi đã đăng nhập ⇒ tự về màn đăng nhập", async () => {
    stub((method, url) => (url === "/api/admin/session" && method === "GET" ? reply(200, ADMIN) : reply(401)));
    render(<AdminApp />);
    await nav();

    await act(async () => {
      await expect(call("GET", "/api/admin/accounts")).rejects.toBeInstanceOf(ApiError);
    });
    expect(await loginHeading()).toBeTruthy();
  });

  it("phiên có sẵn (GET 200) ⇒ vào thẳng khung, không hiện màn đăng nhập", async () => {
    stub(() => reply(200, ADMIN));
    render(<AdminApp />);

    await nav();
    expect(screen.queryByRole("heading", { name: "Đăng nhập quản trị" })).toBeNull();
    expect(screen.getByRole("button", { name: "Đăng xuất" })).toBeTruthy();
  });
});
