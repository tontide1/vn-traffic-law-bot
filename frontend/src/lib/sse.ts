import type { SseEvent } from "./types";

/**
 * Parser SSE tự viết (POST nên không dùng EventSource). Nhận chuỗi tuỳ ý (có thể cắt giữa dòng),
 * gọi onMessage cho mỗi khối `event:` + `data:` kết thúc bằng dòng trống.
 */
export function createSseParser(onMessage: (event: string, data: string) => void) {
  let buf = "";
  let event = "message";
  let data: string[] = [];

  const flush = () => {
    if (data.length) onMessage(event, data.join("\n"));
    event = "message";
    data = [];
  };

  const line = (l: string) => {
    if (l === "") return flush();
    if (l.startsWith(":")) return; // comment / keep-alive
    const i = l.indexOf(":");
    const field = i < 0 ? l : l.slice(0, i);
    let value = i < 0 ? "" : l.slice(i + 1);
    if (value.startsWith(" ")) value = value.slice(1);
    if (field === "event") event = value;
    else if (field === "data") data.push(value);
  };

  return {
    feed(chunk: string) {
      buf += chunk;
      let m: RegExpExecArray | null;
      const re = /\r\n|\n|\r/g;
      let last = 0;
      while ((m = re.exec(buf))) {
        // "\r" ở cuối buffer có thể là nửa của "\r\n": chờ chunk sau.
        if (m[0] === "\r" && m.index + 1 === buf.length) break;
        line(buf.slice(last, m.index));
        last = m.index + m[0].length;
      }
      buf = buf.slice(last);
    },
    /** Hết stream: khối cuối chưa có dòng trống vẫn được phát. */
    end() {
      if (buf) line(buf);
      buf = "";
      flush();
    },
  };
}

/** HTTP lỗi trước khi mở stream (vd. 429 hệ thống bận / vượt hạn mức guest). */
export class ApiError extends Error {
  constructor(public status: number, public detail: string, public code: string | null = null) {
    super(`HTTP ${status}: ${detail}`);
  }
}

const KNOWN = new Set(["analyzing", "retrieving", "evidence", "generating", "checking", "answer", "refusal", "error", "done"]);

/** Giải mã stream byte → sự kiện có kiểu. Sự kiện lạ hoặc JSON hỏng bị bỏ qua. */
export async function* readSse(body: ReadableStream<Uint8Array>): AsyncGenerator<SseEvent> {
  const decoder = new TextDecoder();
  const queue: SseEvent[] = [];
  const parser = createSseParser((event, data) => {
    if (!KNOWN.has(event)) return;
    try {
      queue.push({ event, data: JSON.parse(data) } as SseEvent);
    } catch {}
  });
  const reader = body.getReader();
  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      parser.feed(decoder.decode(value, { stream: true }));
      while (queue.length) yield queue.shift()!;
    }
    parser.feed(decoder.decode());
    parser.end();
    while (queue.length) yield queue.shift()!;
  } finally {
    reader.releaseLock();
  }
}

export interface ChatBody {
  question: string;
  history: [string, string][];
  conversation_id?: number;
}

export async function* postChat(body: ChatBody, signal?: AbortSignal): AsyncGenerator<SseEvent> {
  const res = await fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "text/event-stream" },
    body: JSON.stringify(body),
    signal,
  });
  if (!res.ok || !res.body) {
    let detail = "";
    let code: string | null = null;
    try {
      const j = await res.json();
      detail = typeof j.detail === "string" ? j.detail : "";
      code = typeof j.code === "string" ? j.code : null;
    } catch {
      /* không phải JSON */
    }
    throw new ApiError(res.status, detail, code);
  }
  yield* readSse(res.body);
}

export async function postFeedback(traceId: number, rating: 1 | -1, note?: string): Promise<void> {
  const res = await fetch("/api/feedback", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ trace_id: traceId, rating, note: note || null }),
  });
  if (!res.ok) throw new ApiError(res.status, "feedback");
}

/** Mã lý do trích dẫn sai — phải khớp `CitationReportRequest.reason` của backend. */
export type CitationReason = "sai_so_hieu" | "sai_dieu_khoan" | "noi_dung_lech" | "het_hieu_luc";

/** Báo lỗi một trích dẫn của lượt; 409 = đã báo lỗi trích dẫn này rồi. */
export async function postCitationReport(traceId: number, chunkId: string, reason: CitationReason, note?: string): Promise<void> {
  const res = await fetch("/api/citation-reports", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ trace_id: traceId, chunk_id: chunkId, reason, note: note || null }),
  });
  if (!res.ok) throw new ApiError(res.status, "citation-report");
}
