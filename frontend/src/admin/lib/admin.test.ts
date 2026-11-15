import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "./api";
import { deleteAccount, setAdmin, setLocked } from "./admin";

type Call = { url: string; init: RequestInit };
const stub = (status = 200, body: unknown = {}) => {
  const calls: Call[] = [];
  vi.stubGlobal("fetch", (url: string, init: RequestInit) => {
    calls.push({ url, init });
    return Promise.resolve(new Response(JSON.stringify(body), { status }));
  });
  return calls;
};

afterEach(() => vi.unstubAllGlobals());

// Backend chặn 403 mọi lệnh ghi của /api/admin thiếu header này (vé p8/04).
describe("client quản trị gửi header CSRF", () => {
  it("khoá / cấp quyền / xoá đều kèm X-Requested-With, xoá mang purge_questions", async () => {
    const calls = stub();
    await setLocked(7, true);
    await setAdmin(7, false);
    await deleteAccount(7, true);

    expect(calls.map((c) => [c.init.method, c.url])).toEqual([
      ["POST", "/api/admin/accounts/7/lock"],
      ["POST", "/api/admin/accounts/7/admin"],
      ["DELETE", "/api/admin/accounts/7?purge_questions=true"],
    ]);
    for (const c of calls) {
      expect((c.init.headers as Record<string, string>)["X-Requested-With"]).toBe("XMLHttpRequest");
    }
    expect(JSON.parse(String(calls[1].init.body))).toEqual({ is_admin: false });
    expect(calls[2].init.body).toBeUndefined();
  });

  it("403 của backend ra ApiError kèm detail để UI hiện lý do", async () => {
    stub(403, { detail: "Thiếu header X-Requested-With: XMLHttpRequest" });
    await expect(setLocked(7, true)).rejects.toMatchObject({
      status: 403,
      detail: "Thiếu header X-Requested-With: XMLHttpRequest",
    });
    await expect(setLocked(7, true)).rejects.toBeInstanceOf(ApiError);
  });
});
