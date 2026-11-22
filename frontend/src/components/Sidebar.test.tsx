// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { newTurn } from "../lib/turn";
import type { Conversation } from "../lib/types";
import { Sidebar } from "./Sidebar";

const props = { list: [], activeId: null, account: null, onNew: () => {}, onOpen: () => {}, onOpenAt: () => {}, onClose: () => {}, onLogin: () => {}, onProfile: () => {}, onSettings: () => {}, onHelp: () => {}, onLogout: () => {} };
const ACCOUNT = { email: "user@example.com", is_admin: false };

const HITS = [{
  id: 7, title: "Mức phạt nồng độ cồn", updated_at: "2026-11-01T00:00:00Z",
  match: { field: "answer", content: "Người điều khiển xe máy vượt nồng độ cồn bị phạt 6-8 triệu đồng", trace_id: 42 },
}];

/** Fetch giả lập trả ngay; ghi lại URL để canh việc chặn gọi khi chưa đủ 2 ký tự. */
const stubFetch = (body: unknown) => {
  const sent: string[] = [];
  vi.stubGlobal("fetch", (url: string) => {
    sent.push(url);
    return Promise.resolve(new Response(JSON.stringify(body), { status: 200, headers: { "Content-Type": "application/json" } }));
  });
  return sent;
};

/** Debounce 250ms dùng fake timers; fetch giả lập resolve bằng microtask nên phải flush tay (không dùng waitFor). */
const settle = async () => {
  await act(async () => { vi.advanceTimersByTime(250); });
  await act(async () => { for (let i = 0; i < 5; i += 1) await Promise.resolve(); });
};

const openSearch = () => {
  fireEvent.click(screen.getByRole("button", { name: "Tìm kiếm hội thoại" }));
  return screen.getByLabelText("Từ khoá tìm hội thoại");
};

afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

describe("thanh bên của ứng dụng chat (ticket p9-04)", () => {
  it("tài khoản admin đăng nhập chat không còn lối vào quản trị, nav chat giữ nguyên", () => {
    render(<Sidebar {...props} account={{ email: "admin@example.com", is_admin: true }} />);

    expect(screen.queryByText("Quản trị")).toBeNull();
    expect(screen.getByText("admin@example.com")).toBeTruthy();
    expect(screen.getByText("Cuộc trò chuyện mới")).toBeTruthy();
    expect(screen.getByRole("navigation", { name: "Lịch sử hội thoại" })).toBeTruthy();
    // Hàng "Cài đặt" riêng đã bỏ: chỉ còn trong menu tài khoản.
    expect(screen.queryByText("Cài đặt")).toBeNull();
    // Đã đăng nhập thì khối tài khoản chỉ hiện email, không lặp nhãn "Lịch sử lưu trên máy chủ".
    expect(screen.queryByText("Lịch sử lưu trên máy chủ")).toBeNull();
  });

  // Trước đây cả khối tài khoản và hàng "Cài đặt" đều mở hộp đổi mật khẩu, người dùng tưởng email là
  // lối vào cài đặt. Hợp đồng mới: khối tài khoản mở menu, mỗi mục gọi đúng một việc.
  it("bấm khối tài khoản mở menu Hồ sơ / Cài đặt / Trợ giúp / Đăng xuất, mỗi mục gọi đúng handler", () => {
    const calls: string[] = [];
    render(<Sidebar {...props} account={ACCOUNT}
      onProfile={() => calls.push("profile")} onSettings={() => calls.push("settings")}
      onHelp={() => calls.push("help")} onLogout={() => calls.push("logout")} onLogin={() => calls.push("login")} />);

    const trigger = screen.getByRole("button", { name: /user@example\.com/ });
    expect(trigger.getAttribute("aria-expanded")).toBe("false");
    fireEvent.click(trigger);
    expect(screen.getByRole("menu", { name: "Tài khoản" })).toBeTruthy();
    expect(trigger.getAttribute("aria-expanded")).toBe("true");

    for (const [label, expected] of [["Hồ sơ", "profile"], ["Cài đặt", "settings"], ["Trợ giúp", "help"], ["Đăng xuất", "logout"]] as const) {
      fireEvent.click(screen.getByRole("menuitem", { name: label }));
      expect(calls.at(-1)).toBe(expected);
      fireEvent.click(trigger); // mở lại cho mục kế tiếp
    }
    expect(calls).toEqual(["profile", "settings", "help", "logout"]);
  });

  it("menu tài khoản đóng bằng Escape", () => {
    render(<Sidebar {...props} account={ACCOUNT} />);
    fireEvent.click(screen.getByRole("button", { name: /user@example\.com/ }));
    expect(screen.getByRole("menu")).toBeTruthy();
    fireEvent.keyDown(document, { key: "Escape" });
    expect(screen.queryByRole("menu")).toBeNull();
  });

  it("khách bấm khối tài khoản thì mở đăng nhập, không có menu", () => {
    const onLogin = vi.fn();
    render(<Sidebar {...props} onLogin={onLogin} />);
    // Khách mới cần lời mời đăng nhập.
    expect(screen.getByText("Đăng nhập để lưu lịch sử")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: /Khách/ }));
    expect(onLogin).toHaveBeenCalledTimes(1);
    expect(screen.queryByRole("menu")).toBeNull();
  });

  it("có nút đóng thanh bên khi ở mobile drawer", () => {
    let closed = false;
    render(<Sidebar {...props} onClose={() => { closed = true; }} />);

    fireEvent.click(screen.getByRole("button", { name: "Đóng thanh bên" }));

    expect(closed).toBe(true);
  });

  it("bấm logo trên thanh bên thì về cuộc trò chuyện mới", () => {
    const onNew = vi.fn();
    render(<Sidebar {...props} onNew={onNew} />);

    fireEvent.click(screen.getByRole("button", { name: "Về cuộc trò chuyện mới" }));

    expect(onNew).toHaveBeenCalledTimes(1);
  });
});

describe("tìm kiếm hội thoại trong thanh bên", () => {
  it("tài khoản: 1 ký tự không gọi API, từ 2 ký tự gọi /api/conversations?q= rồi render snippet và mở đúng lượt", async () => {
    vi.useFakeTimers();
    const sent = stubFetch(HITS);
    const opened: [string, number | null][] = [];
    render(<Sidebar {...props} account={ACCOUNT} onOpenAt={(id, traceId) => { opened.push([id, traceId]); }} />);

    const input = openSearch();
    fireEvent.change(input, { target: { value: "n" } });
    await settle();

    expect(sent).toEqual([]);
    expect(screen.getByText("Gõ ít nhất 2 ký tự.")).toBeTruthy();

    // Gõ không dấu vẫn phải khớp nội dung có dấu (server bỏ dấu; snippet dựng theo `q` người dùng gõ).
    fireEvent.change(input, { target: { value: "nong do" } });
    await settle();

    expect(sent).toEqual(["/api/conversations?q=nong%20do"]);
    expect(screen.getByText("Mức phạt nồng độ cồn")).toBeTruthy();
    expect(screen.getByText("nồng độ")).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: /Mức phạt nồng độ cồn/ }));
    expect(opened).toEqual([["7", 42]]);
  });

  it("khách: không gọi API, lọc theo nội dung lượt không dấu và mở đúng trace của lượt khớp", async () => {
    vi.useFakeTimers();
    const sent = stubFetch([]);
    const list: Conversation[] = [
      { id: "c1", title: "Hỏi về cồn", updatedAt: Date.now(), turns: [{ ...newTurn("Mức phạt nồng độ cồn là bao nhiêu?"), traceId: 42 }] },
      { id: "c2", title: "Hỏi về mũ bảo hiểm", updatedAt: Date.now(), turns: [{ ...newTurn("Không đội mũ bảo hiểm bị phạt sao?"), traceId: 43 }] },
    ];
    const opened: [string, number | null][] = [];
    render(<Sidebar {...props} list={list} onOpenAt={(id, traceId) => { opened.push([id, traceId]); }} />);

    const input = openSearch();
    fireEvent.change(input, { target: { value: "nong do" } });
    await settle();

    expect(sent).toEqual([]);
    expect(screen.queryByText("Hỏi về mũ bảo hiểm")).toBeNull();
    expect(screen.getByText("nồng độ")).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: /Hỏi về cồn/ }));
    expect(opened).toEqual([["c1", 42]]);
  });
});
