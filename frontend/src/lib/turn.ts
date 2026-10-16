import { ApiError } from "./sse";
import type { Turn, SseEvent } from "./types";

export function newTurn(question: string): Turn {
  return {
    id: crypto.randomUUID(), question, chunks: [], ghiChu: [], degraded: false, text: "", status: "pending",
    loi: [], refusalReason: null, errorReason: null, errorMessage: null, traceId: null, step: "analyzing", rating: null, errStep: null,
  };
}

/** Áp một sự kiện SSE lên lượt đang chạy (thuần, trả bản mới). */
export function applyEvent(t: Turn, ev: SseEvent): Turn {
  switch (ev.event) {
    case "analyzing": return { ...t, step: "analyzing" };
    case "retrieving": return { ...t, step: "retrieving" };
    case "evidence": return { ...t, step: "evidence", chunks: ev.data.chunks, ghiChu: ev.data.ghi_chu, degraded: ev.data.degraded };
    case "generating": return { ...t, step: "generating" };
    case "checking": return { ...t, step: "checking" };
    case "answer": return { ...t, text: ev.data.text, status: ev.data.status, loi: ev.data.loi, degraded: ev.data.degraded || t.degraded };
    case "refusal": return { ...t, status: ev.data.status, refusalReason: ev.data.reason };
    case "error": return { ...t, status: "error", errorReason: ev.data.reason, errorMessage: ev.data.message, errStep: t.step };
    case "done": return { ...t, status: ev.data.status, traceId: ev.data.trace_id, step: null };
  }
}

/** Stream đứt / người dùng dừng mà chưa có `done`. */
export function abortTurn(t: Turn, reason: "da_dung" | "mat_ket_noi"): Turn {
  if (t.status !== "pending") return { ...t, step: null };
  return { ...t, status: "error", errorReason: reason, errorMessage: null, errStep: t.step, step: null };
}

/** 6 lượt gần nhất có câu trả lời, gửi kèm request (spec: guest gửi lịch sử, server không lưu). */
export function historyPayload(turns: Turn[]): [string, string][] {
  return turns
    .filter((t) => (t.status === "answer" || t.status === "answer_warning") && t.text)
    .slice(-6)
    .map((t) => [t.question, t.text]);
}

/** Lỗi HTTP trước khi mở stream → lý do hiển thị. 429 phân biệt bằng `code` (spec: "Response HTTP trước khi mở stream"). */
export function httpErrorReason(e: unknown): "busy" | "limit" | "mat_ket_noi" {
  if (!(e instanceof ApiError)) return "mat_ket_noi";
  if (e.status !== 429) return "mat_ket_noi";
  return e.code === "vuot_han_muc" ? "limit" : "busy"; // 429 không rõ mã: coi là bận, thử lại sau
}
