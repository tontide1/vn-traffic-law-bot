// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { Topbar } from "./Topbar";

const props = { title: null, dark: false, onGuide: () => {}, onTheme: () => {}, onMenu: () => {}, onDocuments: () => {} };

afterEach(cleanup);

describe("topbar của ứng dụng chat", () => {
  it("chỉ hiện nút mở sidebar khi sidebar đang ẩn", () => {
    let opened = false;
    const { rerender } = render(<Topbar {...props} sidebarOpen={false} onSidebar={() => { opened = true; }} />);

    fireEvent.click(screen.getByRole("button", { name: "Hiện thanh bên" }));
    expect(opened).toBe(true);

    rerender(<Topbar {...props} sidebarOpen onSidebar={() => {}} />);
    expect(screen.queryByRole("button", { name: "Hiện thanh bên" })).toBeNull();
  });
});
