// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen, within } from "@testing-library/react";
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

const ADMIN = { email: "admin@example.com", is_admin: true, role: "super_admin" as const };
const ACCOUNT_ROW = { id: 1, email: ADMIN.email, is_admin: true, role: "super_admin" as const, locked: false, created_at: "2026-11-01T02:00:00Z" };
const OTHER_ROW = { id: 2, email: "other@example.com", is_admin: false, role: "user" as const, locked: false, created_at: "2026-11-02T02:00:00Z" };

/** Dữ liệu tối thiểu để tab Tài khoản (tab mặc định) render xong. */
const EMPTY_STATS = {
  days: [],
  totals: {
    turns: 0, cost_usd: 0, guests: 0, accounts: 0,
    by_status: { answer: 0, answer_warning: 0, refusal: 0, xa_giao: 0, error: 0, budget: 0 },
    latency_p50_ms: null, latency_p95_ms: null,
    tokens: { prompt: 0, completion: 0, cached: 0, reasoning: 0 },
    cost_unknown: 0, degraded: 0, feedback_up: 0, feedback_down: 0,
  },
};

const emptyTabs = (method: string, url: string): Response | null => {
  if (method === "GET" && url === "/api/admin/accounts") return reply(200, []);
  if (method === "GET" && url === "/api/admin/usage") return reply(200, []);
  // Số liệu biểu đồ: 401 ở đây sẽ bị hiểu là hết phiên và đá về màn đăng nhập.
  if (method === "GET" && url.startsWith("/api/admin/stats/daily")) return reply(200, EMPTY_STATS);
  return null;
};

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
    const sent = stub((method, url) => {
      if (url === "/api/admin/session") return method === "POST" ? reply(200, ADMIN) : reply(401, { detail: "Chưa đăng nhập" });
      return emptyTabs(method, url) ?? reply(401);
    });
    render(<AdminApp />);
    await loginHeading();
    // 401 ở lần đọc phiên đầu = chưa đăng nhập, không phải lý do để báo lỗi.
    expect(screen.queryByRole("alert")).toBeNull();
    fillAndSubmit();

    await nav();
    expect(screen.getByRole("main")).toBeTruthy();
    expect(screen.getByText(ADMIN.email)).toBeTruthy();
    // Tab mặc định (Tài khoản) đã nạp dữ liệu qua phiên quản trị.
    expect(await screen.findByText("Chưa có tài khoản nào.")).toBeTruthy();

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

  it("403 ở lần đọc phiên đầu (bị thu quyền giữa phiên) ⇒ màn đăng nhập kèm lý do", async () => {
    stub((method, url) =>
      url === "/api/admin/session" && method === "GET" ? reply(403, { detail: "Chỉ admin được truy cập" }) : reply(401),
    );
    render(<AdminApp />);
    await loginHeading();

    expect((await screen.findByRole("alert")).textContent).toContain("không có quyền quản trị");
    expect(screen.queryByRole("navigation", { name: "Mục quản trị" })).toBeNull();
  });

  it("bị thu quyền rồi gõ sai mật khẩu ⇒ chỉ còn một thông báo (lỗi đăng nhập)", async () => {
    stub((method, url) =>
      url === "/api/admin/session" && method === "GET"
        ? reply(403, { detail: "Chỉ admin được truy cập" })
        : reply(401, { detail: "Sai email hoặc mật khẩu" }),
    );
    render(<AdminApp />);
    await loginHeading();
    expect((await screen.findByRole("alert")).textContent).toContain("không có quyền quản trị");

    fillAndSubmit();

    // Lượt đăng nhập mới xoá notice cũ: hai role="alert" mâu thuẫn là lỗi a11y. Chờ lỗi đăng
    // nhập xuất hiện rồi mới đếm — `findAllByRole` trả ngay khi có alert đầu tiên.
    await screen.findByText("Email hoặc mật khẩu không đúng.");
    const alerts = screen.getAllByRole("alert");
    expect(alerts).toHaveLength(1);
    expect(alerts[0].textContent).toContain("Email hoặc mật khẩu không đúng.");
  });

  it("đăng xuất gọi DELETE kèm X-Requested-With rồi về màn đăng nhập", async () => {
    const sent = stub((method, url) => {
      if (url !== "/api/admin/session") return emptyTabs(method, url) ?? reply(401);
      return method === "DELETE" ? reply(204) : reply(200, ADMIN);
    });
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
    stub((method, url) => {
      if (url === "/api/admin/session" && method === "GET") return reply(200, ADMIN);
      return emptyTabs(method, url) ?? reply(401);
    });
    render(<AdminApp />);
    await nav();

    await act(async () => {
      await expect(call("GET", "/api/admin/accounts/99")).rejects.toBeInstanceOf(ApiError);
    });
    expect(await loginHeading()).toBeTruthy();
  });

  it("phiên có sẵn (GET 200) ⇒ vào thẳng khung, không hiện màn đăng nhập", async () => {
    stub((method, url) => {
      if (url === "/api/admin/accounts") return reply(200, [ACCOUNT_ROW, OTHER_ROW]);
      return emptyTabs(method, url) ?? reply(200, ADMIN);
    });
    render(<AdminApp />);

    await nav();
    expect(screen.queryByRole("heading", { name: "Đăng nhập quản trị" })).toBeNull();
    expect(screen.getByRole("button", { name: "Đăng xuất" })).toBeTruthy();
    expect((await screen.findAllByText("Hoạt động")).length).toBeGreaterThan(0);
    // Dòng của chính admin đang đăng nhập: ẩn nút không dùng được (đóng R1/K11-6).
    const table = screen.getByRole("table");
    const myRow = within(table).getByText(ADMIN.email).closest("tr") as HTMLTableRowElement;
    expect(within(myRow).queryByRole("button", { name: "Khoá" })).toBeNull();
    expect(within(myRow).queryByRole("button", { name: "Thu quyền" })).toBeNull();
    expect(within(myRow).queryByRole("button", { name: "Xoá" })).toBeNull();

    // Dòng của người khác: menu ⋯ có mục Khoá
    const otherRow = screen.getByText(OTHER_ROW.email).closest("tr") as HTMLTableRowElement;
    fireEvent.click(within(otherRow).getByRole("button", { name: `Thao tác với ${OTHER_ROW.email}` }));
    expect(within(screen.getByRole("menu")).getByRole("menuitem", { name: "Khoá" })).toBeTruthy();
  });

  it("nút theme admin độc lập: sang dark chỉ ghi khóa admin, không đụng khóa chat", async () => {
    localStorage.clear();
    document.documentElement.dataset.theme = "light";
    stub((method, url) => {
      if (url === "/api/admin/session") return method === "POST" ? reply(200, ADMIN) : reply(401, { detail: "Chưa đăng nhập" });
      return emptyTabs(method, url) ?? reply(401);
    });
    render(<AdminApp />);
    await loginHeading();
    fillAndSubmit();
    await nav();

    fireEvent.click(screen.getByRole("button", { name: "Chuyển chế độ giao diện" }));

    expect(document.documentElement.dataset.theme).toBe("dark");
    expect(localStorage.getItem("tlc.admin-theme")).toBe("dark");
    expect(localStorage.getItem("tlc.theme")).toBeNull();
  });

  it("chuyển tab không dựng lại ứng dụng (không đọc lại phiên)", async () => {
    const sent = stub((method, url) => {
      if (url === "/api/admin/accounts") return reply(200, [ACCOUNT_ROW]);
      if (url.startsWith("/api/admin/stats/daily")) {
        const day = {
          day: "2026-11-10", turns: 4, cost_usd: 0.0421, guests: 4, accounts: 0,
          by_status: { answer: 4, answer_warning: 0, refusal: 0, xa_giao: 0, error: 0, budget: 0 },
          latency_p50_ms: 1000, latency_p95_ms: 2000,
          tokens: { prompt: 10, completion: 5, cached: 0, reasoning: 0 },
          cost_unknown: 0, degraded: 0, feedback_up: 0, feedback_down: 0,
        };
        return reply(200, { days: [day], totals: { ...day, day: undefined } });
      }
      return emptyTabs(method, url) ?? reply(200, ADMIN);
    });
    render(<AdminApp />);
    await nav();

    fireEvent.click(screen.getByRole("button", { name: "Chi phí" }));

    expect(await screen.findByText("Tổng chi phí")).toBeTruthy();
    const table = screen.getByText("Bảng 30 ngày").closest("section") as HTMLElement;
    expect(within(table).getByText("10/11/2026")).toBeTruthy();
    expect(sent.filter((c) => c.url === "/api/admin/session")).toHaveLength(1);
  });

  it("nút chuyển chế độ giao diện hiển thị ngay trên màn đăng nhập và đổi theme", async () => {
    localStorage.clear();
    document.documentElement.removeAttribute("data-theme");
    stub(() => reply(401, { detail: "Chưa đăng nhập" }));
    render(<AdminApp />);
    await loginHeading();

    const btn = screen.getByRole("button", { name: "Chuyển chế độ giao diện" });
    expect(document.documentElement.getAttribute("data-theme")).toBe("light");
    fireEvent.click(btn);
    expect(document.documentElement.getAttribute("data-theme")).toBe("dark");
    fireEvent.click(btn);
    expect(document.documentElement.getAttribute("data-theme")).toBe("light");
  });
});
