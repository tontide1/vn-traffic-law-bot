import { afterEach, describe, expect, it, vi } from "vitest";
import { applyEvent, historyPayload, httpErrorReason, newTurn } from "./turn";
import { ApiError, postChat } from "./sse";
import { groupByDay } from "./history";
import type { SseEvent, Turn } from "./types";

describe("lượt hỏi–đáp", () => {
  it("trace_id lấy từ done; answer_warning giữ vị trí lỗi", () => {
    const evs: SseEvent[] = [
      { event: "analyzing", data: {} }, { event: "retrieving", data: {} },
      { event: "evidence", data: { chunks: [], ghi_chu: [], degraded: true, degraded_reason: "x" } },
      { event: "answer", data: { text: "t", status: "answer_warning", degraded: true, loi: [{ kind: "k", sentence: 0, start: 0, end: 1, text: "t" }] } },
      { event: "done", data: { status: "answer_warning", trace_id: 7 } },
    ];
    const t = evs.reduce(applyEvent, newTurn("q"));
    expect(t).toMatchObject({ status: "answer_warning", traceId: 7, degraded: true, step: null });
    expect(t.loi).toHaveLength(1);
  });

  it("history gửi 6 lượt gần nhất có câu trả lời, bỏ lượt từ chối/lỗi", () => {
    const mk = (i: number, status: Turn["status"]): Turn => ({ ...newTurn(`q${i}`), status, text: status === "answer" ? `a${i}` : "" });
    const turns = [...Array.from({ length: 8 }, (_, i) => mk(i, "answer")), mk(8, "refusal"), mk(9, "error")];
    const h = historyPayload(turns);
    expect(h).toHaveLength(6);
    expect(h[0]).toEqual(["q2", "a2"]);
    expect(h[5]).toEqual(["q7", "a7"]);
  });

  it("sidebar nhóm theo ngày", () => {
    const now = new Date(2026, 9, 16, 12).getTime();
    const day = 86_400_000;
    const c = (id: string, ago: number) => ({ id, title: id, updatedAt: now - ago * day, turns: [] });
    const g = groupByDay([c("a", 0), c("b", 1), c("c", 3), c("d", 30)], now);
    expect(g.map(([k, v]) => [k, v.map((x) => x.id)])).toEqual([
      ["Hôm nay", ["a"]], ["Hôm qua", ["b"]], ["7 ngày trước", ["c"]], ["Gần đây", ["d"]],
    ]);
  });
});

describe("429 trước khi mở stream", () => {
  afterEach(() => vi.unstubAllGlobals());
  const respond = (status: number, body: unknown) =>
    vi.stubGlobal("fetch", async () => new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } }));

  it.each([
    ["he_thong_ban", "busy"],
    ["vuot_han_muc", "limit"],
  ])("code %s → %s, bất kể câu chữ detail", async (code, reason) => {
    respond(429, { detail: "câu chữ bất kỳ", code });
    const err = await postChat({ question: "q", history: [] }).next().catch((e) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect(httpErrorReason(err)).toBe(reason);
  });

  it("429 không có code → busy; lỗi khác → mất kết nối", async () => {
    expect(httpErrorReason(new ApiError(429, "Vượt quá giới hạn câu hỏi"))).toBe("busy");
    expect(httpErrorReason(new ApiError(500, ""))).toBe("mat_ket_noi");
    expect(httpErrorReason(new TypeError("Failed to fetch"))).toBe("mat_ket_noi");
  });
});
