import { describe, expect, it } from "vitest";
import { timingSteps, timingTotal, traceCost, usageRows } from "./trace-detail";

const DETAIL = {
  ms: { analyzer: 120, retrieval: 30, jev: 900, generator: 4000, check: 200, total: 5600 },
  analyzer: {
    usage: {
      prompt_tokens: 300,
      completion_tokens: 30,
      cost: 0.0001,
      prompt_tokens_details: { cached_tokens: 100 },
    },
  },
  generations: [
    {
      usage: {
        prompt_tokens: 5000,
        completion_tokens: 800,
        cost: 0.01,
        prompt_tokens_details: { cached_tokens: 1000 },
        completion_tokens_details: { reasoning_tokens: 120 },
      },
    },
    { usage: { prompt_tokens: 100, completion_tokens: 20, cost: 0.001 } },
  ],
  jev: { cost_usd: 0.0004 },
  chi_phi: { total_usd: 0.0115, cost_unknown: false },
};

describe("thời gian từng bước của một trace", () => {
  it("theo đúng thứ tự thời gian và bỏ `total` khỏi danh sách bước", () => {
    expect(timingSteps(DETAIL).map((s) => [s.label, s.ms])).toEqual([
      ["Phân tích câu hỏi", 120],
      ["Truy hồi", 30],
      ["Jev (lọc lại)", 900],
      ["Sinh câu trả lời", 4000],
      ["Kiểm trích dẫn", 200],
    ]);
    expect(timingTotal(DETAIL)).toBe(5600);
  });

  it("bước lạ do trace đời mới thêm vẫn hiện, xếp sau các bước đã biết", () => {
    const steps = timingSteps({ ms: { analyzer: 5, buoc_moi: 7, total: 12 } });
    expect(steps.map((s) => s.label)).toEqual(["Phân tích câu hỏi", "buoc_moi"]);
  });

  it("trace không ghi `ms` ⇒ không bước nào, tổng null (không bịa số 0)", () => {
    expect(timingSteps({})).toEqual([]);
    expect(timingSteps(null)).toEqual([]);
    expect(timingTotal({ ms: {} })).toBeNull();
    expect(timingTotal("hỏng")).toBeNull();
  });
});

describe("token và chi phí từng lần gọi", () => {
  it("gộp analyzer + từng lần sinh + Jev, đọc token lồng trong `*_details`", () => {
    expect(usageRows(DETAIL)).toEqual([
      { label: "Phân tích câu hỏi", cost_usd: 0.0001, prompt: 300, completion: 30, cached: 100, reasoning: 0 },
      { label: "Sinh câu trả lời #1", cost_usd: 0.01, prompt: 5000, completion: 800, cached: 1000, reasoning: 120 },
      { label: "Sinh câu trả lời #2", cost_usd: 0.001, prompt: 100, completion: 20, cached: 0, reasoning: 0 },
      // Jev (System One) chỉ trả chi phí, không có usage.
      { label: "Jev (lọc lại)", cost_usd: 0.0004, prompt: 0, completion: 0, cached: 0, reasoning: 0 },
    ]);
  });

  it("lượt từ chối trước khi sinh ⇒ chỉ có analyzer", () => {
    const rows = usageRows({ analyzer: DETAIL.analyzer, generations: [] });
    expect(rows.map((r) => r.label)).toEqual(["Phân tích câu hỏi"]);
  });
});

describe("chi phí ghi trong trace", () => {
  it("đọc `chi_phi` và giữ cờ `cost_unknown` (số đó không đủ)", () => {
    expect(traceCost(DETAIL)).toEqual({ total_usd: 0.0115, unknown: false });
    expect(traceCost({ chi_phi: { cost_unknown: true } })).toEqual({ total_usd: 0, unknown: true });
    expect(traceCost(undefined)).toEqual({ total_usd: 0, unknown: false });
  });
});
