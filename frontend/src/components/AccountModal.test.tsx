// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AuthModal } from "./AccountModal";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

const stubFetch = () => {
  const calls: string[] = [];
  vi.stubGlobal("fetch", (url: string) => {
    calls.push(String(url));
    return Promise.resolve(new Response(JSON.stringify({ email: "a@b.co", is_admin: false }), { status: 200, headers: { "Content-Type": "application/json" } }));
  });
  return calls;
};

describe("form tài khoản", () => {
  // Hợp đồng: mật khẩu nhập lại là cổng chặn. Sai mà vẫn gửi thì vừa tạo tài khoản bằng mật khẩu người
  // dùng không gõ đúng, vừa mất luôn phiên đăng nhập vừa tạo.
  it("chặn đăng ký khi mật khẩu nhập lại không khớp, không gọi API", async () => {
    const calls = stubFetch();
    const done = vi.fn();
    render(<AuthModal onClose={() => {}} onDone={done} />);

    fireEvent.click(screen.getByRole("button", { name: "Chưa có tài khoản? Đăng ký" }));
    fireEvent.change(screen.getByLabelText("Email"), { target: { value: "a@b.co" } });
    fireEvent.change(screen.getByLabelText("Mật khẩu"), { target: { value: "matkhau1" } });
    fireEvent.change(screen.getByLabelText("Nhập lại mật khẩu"), { target: { value: "matkhau2" } });
    fireEvent.click(screen.getByRole("button", { name: "Đăng ký" }));

    expect(screen.getByRole("alert").textContent).toContain("không khớp");
    expect(calls).toEqual([]);
    expect(done).not.toHaveBeenCalled();
  });

  it("gửi đăng ký khi hai lần mật khẩu khớp nhau", async () => {
    const calls = stubFetch();
    const done = vi.fn();
    render(<AuthModal onClose={() => {}} onDone={done} />);

    fireEvent.click(screen.getByRole("button", { name: "Chưa có tài khoản? Đăng ký" }));
    fireEvent.change(screen.getByLabelText("Email"), { target: { value: "a@b.co" } });
    fireEvent.change(screen.getByLabelText("Mật khẩu"), { target: { value: "matkhau1" } });
    fireEvent.change(screen.getByLabelText("Nhập lại mật khẩu"), { target: { value: "matkhau1" } });
    fireEvent.click(screen.getByRole("button", { name: "Đăng ký" }));

    await waitFor(() => expect(done).toHaveBeenCalledTimes(1));
    expect(calls).toEqual(["/api/auth/register"]);
  });

  it("ô nhập lại chỉ có ở bước đăng ký", () => {
    render(<AuthModal onClose={() => {}} onDone={() => {}} />);
    expect(screen.queryByLabelText("Nhập lại mật khẩu")).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Chưa có tài khoản? Đăng ký" }));
    expect(screen.getByLabelText("Nhập lại mật khẩu")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Đã có tài khoản? Đăng nhập" }));
    expect(screen.queryByLabelText("Nhập lại mật khẩu")).toBeNull();
  });
});
