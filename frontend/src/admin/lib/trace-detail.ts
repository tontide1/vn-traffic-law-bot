// Đọc số liệu chi tiết của một trace từ `detail` (JSONB backend trả nguyên khối). Hàm thuần,
// không React: test được bằng object, và tab Trace không phải biết hình dạng JSONB.

/** Bước đã biết, theo đúng thứ tự thời gian của một lượt trả lời. */
const STEP_ORDER = [
  "analyzer",
  "retrieval",
  "jev",
  "generator",
  "check",
  "generator_retry",
  "check_retry",
] as const;

const STEP_LABEL: Record<string, string> = {
  analyzer: "Phân tích câu hỏi",
  retrieval: "Truy hồi",
  jev: "Jev (lọc lại)",
  generator: "Sinh câu trả lời",
  check: "Kiểm trích dẫn",
  generator_retry: "Sinh lại",
  check_retry: "Kiểm lại",
};

export interface TimingStep {
  label: string;
  ms: number;
}

export interface UsageRow {
  label: string;
  cost_usd: number;
  prompt: number;
  completion: number;
  cached: number;
  reasoning: number;
}

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === "object" && value !== null && !Array.isArray(value);

const num = (value: unknown): number => (typeof value === "number" && Number.isFinite(value) ? value : 0);

const detailOf = (detail: unknown): Record<string, unknown> => (isRecord(detail) ? detail : {});

/** Thời gian từng bước theo thứ tự thời gian; bước lạ (trace mới thêm) xếp sau, vẫn hiện. */
export function timingSteps(detail: unknown): TimingStep[] {
  const timings = detailOf(detailOf(detail)["ms"]);
  const steps: TimingStep[] = STEP_ORDER.filter((key) => typeof timings[key] === "number").map((key) => ({
    label: STEP_LABEL[key],
    ms: num(timings[key]),
  }));
  for (const [key, value] of Object.entries(timings)) {
    if (key === "total" || (STEP_ORDER as readonly string[]).includes(key)) continue;
    if (typeof value === "number") steps.push({ label: key, ms: value });
  }
  return steps;
}

/** Thời gian tổng của lượt (`detail.ms.total`); `null` khi trace không ghi. */
export function timingTotal(detail: unknown): number | null {
  const total = detailOf(detailOf(detail)["ms"])["total"];
  return typeof total === "number" ? total : null;
}

/** Token + chi phí từng lần gọi: analyzer, mỗi lần sinh, và Jev (chỉ có chi phí). */
export function usageRows(detail: unknown): UsageRow[] {
  const d = detailOf(detail);
  const rows: UsageRow[] = [];
  const push = (label: string, usage: unknown, cost?: unknown) => {
    const u = detailOf(usage);
    const promptDetails = detailOf(u["prompt_tokens_details"]);
    const completionDetails = detailOf(u["completion_tokens_details"]);
    rows.push({
      label,
      cost_usd: num(u["cost"]) || num(cost),
      prompt: num(u["prompt_tokens"]),
      completion: num(u["completion_tokens"]),
      cached: num(promptDetails["cached_tokens"]),
      reasoning: num(completionDetails["reasoning_tokens"]),
    });
  };
  if (isRecord(d["analyzer"])) push("Phân tích câu hỏi", d["analyzer"]["usage"]);
  const generations = Array.isArray(d["generations"]) ? d["generations"] : [];
  generations.forEach((generation, index) => {
    if (isRecord(generation)) push(`Sinh câu trả lời #${index + 1}`, generation["usage"]);
  });
  if (isRecord(d["jev"])) push("Jev (lọc lại)", null, d["jev"]["cost_usd"]);
  return rows;
}

/** Chi phí ghi trong trace: `chi_phi.total_usd`, `cost_unknown` nghĩa là số đó KHÔNG đủ. */
export function traceCost(detail: unknown): { total_usd: number; unknown: boolean } {
  const chiPhi = detailOf(detailOf(detail)["chi_phi"]);
  return { total_usd: num(chiPhi["total_usd"]), unknown: chiPhi["cost_unknown"] === true };
}
