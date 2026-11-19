// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { Topbar } from "./Topbar";

const props = { title: null, dark: false, onGuide: () => {}, onTheme: () => {}, onMenu: () => {}, onDocuments: () => {} };

afterEach(cleanup);

describe("topbar của ứng dụng chat", () => {
  it("nút toggle thanh bên cố định trên desktop: chuyển đổi icon và nhãn theo trạng thái mở/ẩn", () => {
    let toggled = false;
    const { rerender } = render(<Topbar {...props} sidebarOpen={false} onSidebar={() => { toggled = true; }} />);

    const expandBtn = screen.getByRole("button", { name: "Hiện thanh bên" });
    expect(expandBtn).toBeTruthy();
    fireEvent.click(expandBtn);
    expect(toggled).toBe(true);

    toggled = false;
    rerender(<Topbar {...props} sidebarOpen={true} onSidebar={() => { toggled = true; }} />);
    const collapseBtn = screen.getByRole("button", { name: "Ẩn thanh bên" });
    expect(collapseBtn).toBeTruthy();
    fireEvent.click(collapseBtn);
    expect(toggled).toBe(true);
  });
});
