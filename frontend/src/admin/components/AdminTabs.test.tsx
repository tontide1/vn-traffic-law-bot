// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AdminTabs } from "./AdminTabs";

const ME = "admin@example.com";

const ACCOUNTS = [
  { id: 1, email: ME, is_admin: true, locked: false, created_at: "2026-11-01T02:00:00Z" },
  { id: 2, email: "user@example.com", is_admin: false, locked: true, created_at: "2026-11-02T02:00:00Z" },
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
  it("dòng của chính admin đang đăng nhập bị chặn tự thu quyền / tự khoá / tự xoá và nêu rõ lý do", async () => {
    const sent = stub(adminApi());
    render(<AdminTabs tab="accounts" me={ME} />);
    await screen.findByText("user@example.com");

    for (const [name, why] of [
      ["Thu quyền", "Không thể tự thu quyền admin của mình"],
      ["Khoá", "Không thể khoá tài khoản đang đăng nhập"],
      ["Xoá", "Không thể xoá tài khoản đang đăng nhập"],
    ] as const) {
      // Truy vấn theo accessible description thật, không dựa vào attribute `title`.
      const b = within(row(ME)).getByRole<HTMLButtonElement>("button", { name, description: why });
      // `title` cũng được tính làm description fallback ⇒ phải khẳng định riêng quan hệ ngữ nghĩa:
      // lý do phải là text mà `aria-describedby` trỏ tới, không phải chỉ tooltip.
      const describedBy = b.getAttribute("aria-describedby") ?? "";
      expect([name, b.getAttribute("aria-disabled"), b.hasAttribute("disabled"), document.getElementById(describedBy)?.textContent])
        .toEqual([name, "true", false, why]);
    }

    // aria-disabled không tự chặn click: handler phải chặn, nên không có lệnh ghi nào được gửi.
    // Phải bấm lần lượt cả 3 nút: mỗi nút có một guard riêng, canh một nút là bỏ lọt hai nút còn lại.
    for (const name of ["Thu quyền", "Khoá", "Xoá"] as const) fireEvent.click(action(ME, name));
    expect(sent.filter((c) => c.method !== "GET")).toEqual([]);
    // Riêng "Xoá" chỉ mở hàng xác nhận chứ chưa gửi request ⇒ khẳng định trên không phân biệt được;
    // phải canh chính hàng xác nhận không được mở trên dòng của mình.
    expect(screen.queryByRole("button", { name: "Xoá tài khoản" })).toBeNull();

    // Dòng của người khác: không có lý do, không aria-disabled, bấm được.
    const other = action("user@example.com", "Xoá");
    expect([other.getAttribute("aria-disabled"), other.getAttribute("aria-describedby")]).toEqual([null, null]);
    expect(action("user@example.com", "Cấp quyền").disabled).toBe(false);
    expect(other.disabled).toBe(false);
    // Lượt dùng 30 ngày và định dạng tiền giữ nguyên như app chat.
    expect(within(row("user@example.com")).getByText("12")).toBeTruthy();
    expect(within(row("user@example.com")).getByText("$0.2500")).toBeTruthy();

    // Đối chứng dương, để khẳng định "không mở hàng xác nhận" ở trên không rỗng: cùng thao tác
    // trên dòng người khác PHẢI mở hàng xác nhận. Đặt cuối bài vì hàng đó lặp lại email trong cây.
    fireEvent.click(action("user@example.com", "Xoá"));
    expect(screen.getByRole("button", { name: "Xoá tài khoản" })).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Huỷ" }));
    expect(screen.queryByRole("button", { name: "Xoá tài khoản" })).toBeNull();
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

  it("Cấu hình: khoá đã che, nguồn, Jev và cảnh báo thiếu SETTINGS_KEY", async () => {
    stub(adminApi());
    render(<AdminTabs tab="settings" me={ME} />);

    expect(await screen.findByText(/sk-or-v1-…abcd/)).toBeTruthy();
    expect(screen.getByText(/cơ sở dữ liệu/)).toBeTruthy();
    expect(screen.getByText(/đang bật/)).toBeTruthy();
    expect(screen.getByRole("alert").textContent).toContain("Thiếu SETTINGS_KEY");
  });

  it("403 khi tải tab ⇒ thông báo lý do, không trắng trang", async () => {
    stub(adminApi({ "/api/admin/cost/daily": json({ detail: "Chỉ admin được truy cập" }, 403) }));
    render(<AdminTabs tab="cost" me={ME} />);

    expect((await screen.findByRole("alert")).textContent).toBe("Chỉ admin được truy cập");
    expect(screen.getByText(/30 ngày gần nhất/)).toBeTruthy();
  });
});
