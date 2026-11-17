// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AdminTabs } from "./AdminTabs";

const ME = "admin@example.com";

const ACCOUNTS = [
  { id: 1, email: ME, is_admin: true, role: "super_admin" as const, locked: false, created_at: "2026-11-01T02:00:00Z" },
  { id: 2, email: "user@example.com", is_admin: false, role: "user" as const, locked: true, created_at: "2026-11-02T02:00:00Z" },
  { id: 3, email: "subadmin@example.com", is_admin: true, role: "admin" as const, locked: false, created_at: "2026-11-03T02:00:00Z" },
];
const USAGE = [
  { account_id: 2, email: "user@example.com", turns: 12, cost_usd: 0.25, last_active_at: "2026-11-10T03:00:00Z", last_status: "answer" },
];
const TRACES = [
  {
    id: 9, created_at: "2026-11-10T03:00:00Z", account_id: 2, status: "answer", intent: "hoi_luat",
    degraded: false, cost_usd: 0.012, latency_ms: 1500, cau_hoi: "Điều 7?",
  },
];
const FEEDBACK = [
  { id: 3, trace_id: 9, rating: -1, note: "Thiếu căn cứ", created_at: "2026-11-10T04:00:00Z", status: "answer", intent: null, cau_hoi: "Điều 7?" },
];
const DAILY = [{ day: "2026-11-10", turns: 4, cost_usd: 0.0421 }];
const KEY = {
  configured: true, masked: "sk-or-v1-…abcd", source: "db", version: 3,
  updated_at: "2026-11-09T01:00:00Z", updated_by: ME, env_fallback: false,
  settings_ready: false, reason: "Thiếu SETTINGS_KEY nên khoá lưu ở dạng chưa mã hoá.", decrypt_failed: false,
  jev: { enabled: true, reason: "bật theo cấu hình", model: "jev-latest", warning: null },
};

type Sent = { method: string; url: string };
const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });

/** Mock `fetch` theo đường dẫn; ghi lại call để khẳng định endpoint của lệnh ghi. */
const stub = (handler: (method: string, url: string) => unknown) => {
  const sent: Sent[] = [];
  vi.stubGlobal("fetch", (url: string, init: RequestInit = {}) => {
    const method = init.method ?? "GET";
    sent.push({ method, url });
    const out = handler(method, url);
    return Promise.resolve(out instanceof Response ? out : json(out));
  });
  return sent;
};

const adminApi = (fail: Record<string, Response> = {}) => (method: string, url: string) => {
  const path = url.split("?")[0];
  if (fail[path]) return fail[path];
  if (method !== "GET") return {};
  if (path === "/api/admin/accounts") return ACCOUNTS;
  if (path === "/api/admin/usage") return USAGE;
  if (path === "/api/admin/traces") return TRACES;
  if (path === "/api/admin/traces/9") return { ...TRACES[0], detail: { marker: "chi-tiet-json" } };
  if (path === "/api/admin/feedback") return FEEDBACK;
  if (path === "/api/admin/cost/daily") return DAILY;
  if (path === "/api/admin/settings/openrouter-key") return KEY;
  throw new Error(`call lạ: ${method} ${url}`);
};

const row = (email: string) => screen.getByText(email).closest("tr") as HTMLTableRowElement;
const action = (email: string, name: string) =>
  within(row(email)).getByRole<HTMLButtonElement>("button", { name });

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("tab Tài khoản", () => {
  it("dòng của chính admin đang đăng nhập ẩn các nút không dùng được (đóng nợ R1/K11-6)", async () => {
    stub(adminApi());
    render(<AdminTabs tab="accounts" me={ME} role="super_admin" />);
    await screen.findByText("user@example.com");

    // Dòng của chính mình: các nút không dùng được (Thu quyền, Khoá, Xoá) và select Vai bị ẩn hoàn toàn
    const myRow = row(ME);
    expect(within(myRow).queryByRole("button", { name: "Thu quyền" })).toBeNull();
    expect(within(myRow).queryByRole("button", { name: "Khoá" })).toBeNull();
    expect(within(myRow).queryByRole("button", { name: "Xoá" })).toBeNull();
    expect(within(myRow).queryByRole("combobox", { name: "Vai" })).toBeNull();
    // Vẫn có nút đặt mật khẩu tạm
    expect(within(myRow).getByRole("button", { name: "Đặt mật khẩu tạm" })).toBeTruthy();

    // Dòng của người khác (user@example.com): không aria-disabled, bấm được các thao tác
    const other = action("user@example.com", "Xoá");
    expect(other.disabled).toBe(false);
    expect(action("user@example.com", "Cấp quyền").disabled).toBe(false);
    expect(within(row("user@example.com")).getByText("12")).toBeTruthy();
    expect(within(row("user@example.com")).getByText("$0.2500")).toBeTruthy();

    // Mở hàng xác nhận xoá trên dòng người khác
    fireEvent.click(action("user@example.com", "Xoá"));
    expect(screen.getByRole("button", { name: "Xoá tài khoản" })).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Huỷ" }));
    expect(screen.queryByRole("button", { name: "Xoá tài khoản" })).toBeNull();
  });

  it("super_admin thấy select Vai (admin ↔ super_admin) trên tài khoản quản trị khác và đổi vai được", async () => {
    const sent = stub(adminApi());
    render(<AdminTabs tab="accounts" me={ME} role="super_admin" />);
    await screen.findByText("subadmin@example.com");

    const subRow = row("subadmin@example.com");
    const roleSelect = within(subRow).getByRole<HTMLSelectElement>("combobox", { name: "Vai" });
    expect(roleSelect.value).toBe("admin");

    fireEvent.change(roleSelect, { target: { value: "super_admin" } });
    expect(await screen.findByRole("status")).toHaveProperty(
      "textContent",
      "Đã đổi vai trò của subadmin@example.com thành Super Admin."
    );
    expect(sent.filter((c) => c.method === "POST").map((c) => c.url)).toEqual(["/api/admin/accounts/3/admin"]);
  });

  it("admin thường (chỉ đọc) không thấy các nút ghi và không thấy form sửa cấu hình", async () => {
    stub(adminApi());
    render(<AdminTabs tab="accounts" me="subadmin@example.com" role="admin" />);
    await screen.findByText("user@example.com");

    // Không thấy nút ghi nào ở bảng tài khoản
    expect(screen.queryByRole("button", { name: "Thu quyền" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Cấp quyền" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Khoá" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Mở khoá" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Xoá" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Đặt mật khẩu tạm" })).toBeNull();
    expect(screen.queryByRole("combobox", { name: "Vai" })).toBeNull();

    // Tab Cấu hình: không thấy form lưu khoá
    cleanup();
    stub(adminApi());
    render(<AdminTabs tab="settings" me="subadmin@example.com" role="admin" />);
    expect(await screen.findByText("Khoá OpenRouter:")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Lưu" })).toBeNull();
    expect(screen.getByText("Chỉ super_admin mới có quyền thay đổi khoá OpenRouter.")).toBeTruthy();
  });

  it("mở khoá một tài khoản khác ⇒ POST đúng tài khoản đó rồi báo kết quả", async () => {
    const sent = stub(adminApi());
    render(<AdminTabs tab="accounts" me={ME} />);
    await screen.findByText("user@example.com");

    fireEvent.click(action("user@example.com", "Mở khoá"));

    expect(await screen.findByRole("status")).toHaveProperty("textContent", "Đã mở khoá user@example.com.");
    expect(sent.filter((c) => c.method === "POST").map((c) => c.url)).toEqual(["/api/admin/accounts/2/lock"]);
  });
});

describe("các tab đọc dữ liệu của phiên quản trị", () => {
  it("Trace: bấm một dòng mở chi tiết JSON", async () => {
    stub(adminApi());
    render(<AdminTabs tab="traces" me={ME} />);

    fireEvent.click((await screen.findByText("Điều 7?")).closest("tr") as HTMLTableRowElement);

    expect(await screen.findByText(/chi-tiet-json/)).toBeTruthy();
    expect(screen.getByRole("heading", { name: "Trace #9" })).toBeTruthy();
  });

  it("Feedback: hiện ghi chú của người đánh giá", async () => {
    stub(adminApi());
    render(<AdminTabs tab="feedback" me={ME} />);

    expect((await screen.findByText("Thiếu căn cứ")).textContent).toBe("Thiếu căn cứ");
    expect(screen.getByText("#9")).toBeTruthy();
  });

  it("Chi phí: bảng theo ngày, ngày Việt Nam và tiền 4 chữ số thập phân", async () => {
    stub(adminApi());
    render(<AdminTabs tab="cost" me={ME} />);

    expect((await screen.findByText("10/11/2026")).textContent).toBe("10/11/2026");
    expect(screen.getByText("$0.0421")).toBeTruthy();
  });

  it("Cấu hình: role='admin' mặc định không render form lưu khoá mới", async () => {
    stub(adminApi());
    render(<AdminTabs tab="settings" me={ME} role="admin" />);

    expect(await screen.findByText(/sk-or-v1-…abcd/)).toBeTruthy();
    expect(screen.getByText(/cơ sở dữ liệu/)).toBeTruthy();
    expect(screen.getByText(/đang bật/)).toBeTruthy();
    expect(screen.getByRole("alert").textContent).toContain("Thiếu SETTINGS_KEY");
    expect(screen.getByText(/Chỉ super_admin mới có quyền thay đổi khoá OpenRouter/)).toBeTruthy();
    expect(screen.queryByPlaceholderText(/Dán khoá mới/)).toBeNull();
  });

  it("Cấu hình: không truyền prop role ⇒ mặc định an toàn admin, không render form khoá", async () => {
    stub(adminApi());
    render(<AdminTabs tab="settings" me={ME} />);

    expect(await screen.findByText(/Chỉ super_admin mới có quyền thay đổi khoá OpenRouter/)).toBeTruthy();
    expect(screen.queryByPlaceholderText(/Dán khoá mới/)).toBeNull();
  });

  it("Cấu hình: role='super_admin' thấy form nhập và lưu khoá mới", async () => {
    stub(adminApi());
    render(<AdminTabs tab="settings" me={ME} role="super_admin" />);

    expect(await screen.findByPlaceholderText("Dán khoá mới để thay thế")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Lưu" })).toBeTruthy();
  });

  it("403 khi tải tab ⇒ thông báo lý do, không trắng trang", async () => {
    stub(adminApi({ "/api/admin/cost/daily": json({ detail: "Chỉ admin được truy cập" }, 403) }));
    render(<AdminTabs tab="cost" me={ME} />);

    expect((await screen.findByRole("alert")).textContent).toBe("Chỉ admin được truy cập");
    expect(screen.getByText(/30 ngày gần nhất/)).toBeTruthy();
  });
});
