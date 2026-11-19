// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { Sidebar } from "./Sidebar";

const props = { list: [], activeId: null, account: null, onNew: () => {}, onOpen: () => {}, onClose: () => {}, onAccount: () => {} };

afterEach(cleanup);

describe("thanh bên của ứng dụng chat (ticket p9-04)", () => {
  it("tài khoản admin đăng nhập chat không còn lối vào quản trị, nav chat giữ nguyên", () => {
    render(<Sidebar {...props} account={{ email: "admin@example.com", is_admin: true }} />);

    expect(screen.queryByText("Quản trị")).toBeNull();
    expect(screen.getByText("admin@example.com")).toBeTruthy();
    expect(screen.getByText("Cuộc trò chuyện mới")).toBeTruthy();
    expect(screen.getByText("Cài đặt")).toBeTruthy();
    expect(screen.getByRole("navigation", { name: "Lịch sử hội thoại" })).toBeTruthy();
  });

  it("có nút ẩn thanh bên trên desktop khi được bật", () => {
    let collapsed = false;
    render(<Sidebar {...props} onCollapse={() => { collapsed = true; }} />);

    fireEvent.click(screen.getByRole("button", { name: "Ẩn thanh bên" }));

    expect(collapsed).toBe(true);
  });
});
