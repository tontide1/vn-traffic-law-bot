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
// Chi tiết trace mang đủ hình dạng thật của `detail`: `ms` (waterfall), `analyzer.usage` +
// `generations[].usage` (token), `chi_phi` (chi phí).
const TRACE_DETAIL = {
  ...TRACES[0],
  detail: {
    marker: "chi-tiet-json",
    ms: { analyzer: 120, retrieval: 30, jev: 900, generator: 4000, check: 200, total: 5600 },
    analyzer: { usage: { prompt_tokens: 300, completion_tokens: 30, cost: 0.0001 } },
    generations: [
      {
        usage: {
          prompt_tokens: 5000, completion_tokens: 800, cost: 0.01,
          prompt_tokens_details: { cached_tokens: 1000 },
          completion_tokens_details: { reasoning_tokens: 120 },
        },
      },
    ],
    jev: { cost_usd: 0.0004 },
    chi_phi: { total_usd: 0.0105, cost_unknown: false },
  },
};
/** Hai ngày: một ngày rảnh rỗi và một ngày có refusal + đánh giá chưa tốt. */
const STATS = {
  days: [
    {
      day: "2026-11-09", turns: 2, cost_usd: 0.005, guests: 2, accounts: 0,
      by_status: { answer: 2, answer_warning: 0, refusal: 0, xa_giao: 0, error: 0, budget: 0 },
      latency_p50_ms: 1200, latency_p95_ms: 2400,
      tokens: { prompt: 100, completion: 10, cached: 0, reasoning: 0 },
      cost_unknown: 0, degraded: 0, feedback_up: 0, feedback_down: 0,
    },
    {
      day: "2026-11-10", turns: 4, cost_usd: 0.0421, guests: 3, accounts: 1,
      by_status: { answer: 3, answer_warning: 0, refusal: 1, xa_giao: 0, error: 0, budget: 0 },
      latency_p50_ms: 1500, latency_p95_ms: 3000,
      tokens: { prompt: 900, completion: 90, cached: 400, reasoning: 50 },
      cost_unknown: 1, degraded: 0, feedback_up: 0, feedback_down: 1,
    },
  ],
  totals: {
    turns: 6, cost_usd: 0.0471, guests: 5, accounts: 1,
    by_status: { answer: 5, answer_warning: 0, refusal: 1, xa_giao: 0, error: 0, budget: 0 },
    latency_p50_ms: 1400, latency_p95_ms: 2900,
    tokens: { prompt: 1000, completion: 100, cached: 400, reasoning: 50 },
    cost_unknown: 1, degraded: 0, feedback_up: 0, feedback_down: 1,
  },
};
const FEEDBACK = [
  { id: 3, trace_id: 9, kind: "rating" as const, rating: -1, note: "Thiếu căn cứ", chunk_id: null, reason: null, address: null, created_at: "2026-11-10T04:00:00Z", status: "answer", intent: null, cau_hoi: "Điều 7?" },
  { id: 4, trace_id: 11, kind: "citation" as const, rating: null, note: "Điều này thay thế rồi", chunk_id: "c-9", reason: "het_hieu_luc", address: "Điều 7 Khoản 2", created_at: "2026-11-10T05:00:00Z", status: "answer", intent: null, cau_hoi: "Mức phạt?" },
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
  if (path === "/api/admin/traces/9") return TRACE_DETAIL;
  if (path === "/api/admin/feedback") return FEEDBACK;
  if (path === "/api/admin/cost/daily") return DAILY;
  if (path === "/api/admin/stats/daily") return STATS;
  if (path === "/api/admin/settings/openrouter-key") return KEY;
  throw new Error(`call lạ: ${method} ${url}`);
};

// Bảng tài khoản là bảng duy nhất của tab này; email còn xuất hiện trong xếp hạng (BarList)
// nên phải scope theo bảng mới lấy đúng dòng.
const row = (email: string) =>
  within(screen.getByRole("table")).getByText(email).closest("tr") as HTMLTableRowElement;
// Thao tác ghi nằm trong menu ⋯ của dòng (phương án A): mở menu rồi lấy mục.
const openMenu = async (email: string) => {
  fireEvent.click(within(row(email)).getByRole("button", { name: `Thao tác với ${email}` }));
  return await screen.findByRole("menu");
};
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

    // Dòng của người khác (user@example.com, đang khoá): menu thao tác có các mục ghi
    const menu = await openMenu("user@example.com");
    expect(within(menu).getByRole("menuitem", { name: "Mở khoá" })).toBeTruthy();
    expect(within(menu).getByRole("menuitem", { name: "Cấp quyền admin" })).toBeTruthy();
    expect(within(menu).getByRole("menuitem", { name: "Xoá tài khoản…" })).toBeTruthy();
    expect(within(row("user@example.com")).getByText("12")).toBeTruthy();
    expect(within(row("user@example.com")).getByText("$0.2500")).toBeTruthy();

    // Mở hàng xác nhận xoá trên dòng người khác
    fireEvent.click(within(menu).getByRole("menuitem", { name: "Xoá tài khoản…" }));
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

    const menu = await openMenu("user@example.com");
    fireEvent.click(within(menu).getByRole("menuitem", { name: "Mở khoá" }));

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

  it("Feedback: bấm dòng mở panel, ghi chú của người đánh giá nằm trong panel", async () => {
    stub(adminApi());
    render(<AdminTabs tab="feedback" me={ME} />);

    // Ghi chú đã dời vào panel, bấm theo câu hỏi của dòng rating.
    fireEvent.click((await screen.findByText("Điều 7?")).closest("tr") as HTMLTableRowElement);

    const panel = await screen.findByRole("dialog", { name: "Feedback #3" });
    expect(within(panel).getByText("Thiếu căn cứ")).toBeTruthy();
    expect(within(panel).getByText("#9")).toBeTruthy();
  });

  it("Feedback: bảng hiện loại + nhãn lý do; địa chỉ trích dẫn đầy đủ nằm trong panel", async () => {
    stub(adminApi());
    render(<AdminTabs tab="feedback" me={ME} />);

    const citationRow = (await screen.findByText("Văn bản đã hết hiệu lực")).closest("tr") as HTMLTableRowElement;
    expect(within(citationRow).getByText("Báo lỗi trích dẫn")).toBeTruthy();

    fireEvent.click(citationRow);
    const panel = await screen.findByRole("dialog", { name: "Feedback #4" });
    expect(within(panel).getByText("Điều 7 Khoản 2")).toBeTruthy();
    expect(within(panel).getByText("Văn bản đã hết hiệu lực.")).toBeTruthy();

    // Ghi chú đã dời vào panel; định vị dòng rating theo câu hỏi của nó.
    const ratingRow = row("Điều 7?");
    expect(within(ratingRow).getByText("Đánh giá")).toBeTruthy();
    expect(within(ratingRow).getByText("Chưa tốt")).toBeTruthy();
  });

  it("Chi phí: KPI cả kỳ + hai biểu đồ, bảng theo ngày nằm trong khối gập", async () => {
    stub(adminApi());
    render(<AdminTabs tab="cost" me={ME} />);

    expect(await screen.findByText("Tổng chi phí")).toBeTruthy();
    expect(screen.getByText("$0.0471")).toBeTruthy();
    expect(screen.getByRole("img", { name: "Chi phí theo ngày trong 30 ngày" })).toBeTruthy();
    expect(screen.getByRole("img", { name: "Số lượt hỏi theo ngày trong 30 ngày" })).toBeTruthy();

    // Bảng 30 ngày là thẻ thường, sắp xếp được; thông tin theo ngày vẫn nguyên.
    const table = screen.getByText("Bảng 30 ngày").closest("section") as HTMLElement;
    expect(within(table).getByText("10/11/2026")).toBeTruthy();
    expect(within(table).getByText("$0.0421")).toBeTruthy();
  });

  it("Trace: chỉ số sức khoẻ trước bảng, waterfall + token khi mở một trace", async () => {
    stub(adminApi());
    render(<AdminTabs tab="traces" me={ME} />);

    expect(await screen.findByText("Tỉ lệ trả lời")).toBeTruthy();
    expect(screen.getByRole("img", { name: "Số lượt theo ngày, chia theo trạng thái trả lời" })).toBeTruthy();
    expect(screen.getByRole("img", { name: "Độ trễ trung vị và bách phân vị 95 theo ngày" })).toBeTruthy();

    fireEvent.click(screen.getByText("Điều 7?").closest("tr") as HTMLTableRowElement);

    // 5600 ms tổng − 5250 ms các bước = phần dư hiện thành "Khác".
    expect(await screen.findByText("Khác (ngoài bước đo)")).toBeTruthy();
    expect(screen.getByText("Sinh câu trả lời #1")).toBeTruthy();
    // Jev có mặt ở cả waterfall (một bước) và bảng token (một lần gọi).
    expect(screen.getAllByText("Jev (lọc lại)").length).toBe(2);
  });

  it("Feedback: tỉ lệ hữu ích + biểu đồ đánh giá theo ngày", async () => {
    stub(adminApi());
    render(<AdminTabs tab="feedback" me={ME} />);

    expect(await screen.findByText("Tỉ lệ hữu ích")).toBeTruthy();
    expect(screen.getByText("0 hữu ích / 1 chưa tốt · 30 ngày")).toBeTruthy();
    expect(screen.getByRole("img", { name: "Số đánh giá theo ngày, chia hữu ích và chưa tốt" })).toBeTruthy();
  });

  it("Tài khoản: KPI quy mô + xếp hạng tài khoản dùng nhiều nhất", async () => {
    stub(adminApi());
    render(<AdminTabs tab="accounts" me={ME} role="super_admin" />);

    expect(await screen.findByText("Lượt có tài khoản")).toBeTruthy();
    // Nhãn KPI hiện ngay từ lần paint đầu (giá trị "—"), số đến sau khi `stats` về ⇒ phải chờ.
    expect(await screen.findByText("16,7%")).toBeTruthy();
    expect(screen.getByRole("img", { name: "Số lượt hỏi theo ngày, chia tài khoản và guest" })).toBeTruthy();
    const ranking = screen.getByRole("list", { name: "Xếp hạng tài khoản theo số lượt trong 30 ngày" });
    expect(within(ranking).getByText("user@example.com")).toBeTruthy();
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
    stub(adminApi({ "/api/admin/stats/daily": json({ detail: "Chỉ admin được truy cập" }, 403) }));
    render(<AdminTabs tab="cost" me={ME} />);

    expect((await screen.findByRole("alert")).textContent).toContain("Chỉ admin được truy cập");
    expect(screen.getByText(/30 ngày gần nhất/)).toBeTruthy();
  });
});
