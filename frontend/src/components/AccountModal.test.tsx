// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AuthModal, ProfileModal } from "./AccountModal";
import type { Account } from "../lib/account";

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

const stubProfile = (saved: Account) => {
  const sent: { url: string; method: string; body: unknown }[] = [];
  vi.stubGlobal("fetch", (url: string, init?: RequestInit) => {
    sent.push({ url: String(url), method: init?.method ?? "GET", body: init?.body ? JSON.parse(String(init.body)) : null });
    return Promise.resolve(new Response(JSON.stringify(saved), { status: 200, headers: { "Content-Type": "application/json" } }));
  });
  return sent;
};

const account: Account = { email: "a@b.co", is_admin: false, display_name: "Tài cũ" };

describe("hồ sơ", () => {
  // Hợp đồng: hồ sơ chỉ gửi tên hiển thị (email là định danh đăng nhập) và trả tài khoản đã lưu
  // ngược lên App, để khối tài khoản ở sidebar đổi tên ngay mà không phải tải lại trang.
  it("lưu tên hiển thị mới và báo tài khoản đã lưu lên trên", async () => {
    const sent = stubProfile({ ...account, display_name: "Tài mới" });
    const onSaved = vi.fn();
    render(<ProfileModal account={account} onClose={() => {}} onSaved={onSaved} />);

    fireEvent.change(screen.getByLabelText(/Tên hiển thị/), { target: { value: "  Tài mới  " } });
    fireEvent.click(screen.getByRole("button", { name: "Lưu" }));

    await waitFor(() => expect(onSaved).toHaveBeenCalledTimes(1));
    expect(sent).toEqual([{ url: "/api/auth/me", method: "PATCH", body: { display_name: "Tài mới" } }]);
    expect(onSaved.mock.calls[0][0]).toMatchObject({ email: "a@b.co", display_name: "Tài mới" });
  });

  // Xoá trống = trả về email, nên phải gửi được chuỗi rỗng chứ không chặn ở client.
  it("xoá trống tên hiển thị vẫn gửi lên", async () => {
    const sent = stubProfile({ ...account, display_name: null });
    const onSaved = vi.fn();
    render(<ProfileModal account={account} onClose={() => {}} onSaved={onSaved} />);

    fireEvent.change(screen.getByLabelText(/Tên hiển thị/), { target: { value: "   " } });
    fireEvent.click(screen.getByRole("button", { name: "Lưu" }));

    await waitFor(() => expect(onSaved).toHaveBeenCalledTimes(1));
    expect(sent[0].body).toEqual({ display_name: "" });
    expect(onSaved.mock.calls[0][0].display_name).toBeNull();
  });

  // Bấm Lưu khi chưa sửa gì là một lượt ghi vô nghĩa; nút phải khoá.
  it("chưa sửa gì thì nút Lưu khoá", () => {
    stubProfile(account);
    render(<ProfileModal account={account} onClose={() => {}} onSaved={() => {}} />);
    expect((screen.getByRole("button", { name: "Lưu" }) as HTMLButtonElement).disabled).toBe(true);
  });
});
