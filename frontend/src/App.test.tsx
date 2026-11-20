// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App } from "./App";

afterEach(() => {
  cleanup();
  localStorage.clear();
  vi.unstubAllGlobals();
});

/** Khách chưa đăng nhập: `/api/auth/me` 401 là đủ để App render xong. */
const mount = () => {
  vi.stubGlobal("fetch", () => Promise.resolve(new Response("{}", { status: 401 })));
  Element.prototype.scrollIntoView = () => {};
  localStorage.setItem("tlc.sidebar", "1");
  return render(<App />);
};

describe("khung ứng dụng chat", () => {
  it("thanh bên desktop thu gọn thì inert, mở lại thì bỏ inert", () => {
    // jsdom không cài đặt hành vi của `inert` (focus vẫn vào được), nên ca này chỉ
    // canh đúng thuộc tính: đó là cơ chế duy nhất chặn bàn phím khi sidebar co về w-0.
    const { container } = mount();
    const wrapper = () => container.querySelector("main")!.previousElementSibling as HTMLElement;

    expect(wrapper().getAttribute("inert")).toBeNull();

    fireEvent.click(screen.getByRole("button", { name: "Ẩn thanh bên" }));
    expect(wrapper().getAttribute("inert")).toBe("");
    expect(wrapper().getAttribute("aria-hidden")).toBe("true");

    fireEvent.click(screen.getByRole("button", { name: "Hiện thanh bên" }));
    expect(wrapper().getAttribute("inert")).toBeNull();
    expect(wrapper().getAttribute("aria-hidden")).toBe("false");
  });
});
