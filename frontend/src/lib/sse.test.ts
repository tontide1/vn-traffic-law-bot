import { describe, expect, it } from "vitest";
import { createSseParser, readSse } from "./sse";

const wire =
  'event: analyzing\ndata: {}\n\n' +
  'event: evidence\ndata: {"chunks":[],"ghi_chu":[],"degraded":true,"degraded_reason":"dense_down"}\n\n' +
  ': keep-alive\n\n' +
  'event: mystery\ndata: {"x":1}\n\n' +
  'event: answer\ndata: {"text":"Kết luận: phạt [1]","status":"answer","degraded":false,"loi":[]}\n\n' +
  'event: done\ndata: {"status":"answer","trace_id":42}\n\n';

const streamOf = (parts: Uint8Array[]) =>
  new ReadableStream<Uint8Array>({ start(c) { parts.forEach((p) => c.enqueue(p)); c.close(); } });

describe("parser SSE", () => {
  it("ghép đúng khi chunk cắt giữa dòng, giữa ký tự UTF-8 và giữa CRLF", async () => {
    const bytes = new TextEncoder().encode(wire.replace(/\n/g, "\r\n"));
    // cắt từng 5 byte: chắc chắn rơi vào giữa "Kết" (2 byte) và giữa "\r\n"
    const parts: Uint8Array[] = [];
    for (let i = 0; i < bytes.length; i += 5) parts.push(bytes.slice(i, i + 5));
    const got = [];
    for await (const ev of readSse(streamOf(parts))) got.push(ev);

    expect(got.map((e) => e.event)).toEqual(["analyzing", "evidence", "answer", "done"]); // comment + sự kiện lạ bị bỏ
    expect(got[1]).toMatchObject({ data: { degraded: true, degraded_reason: "dense_down" } });
    expect(got[2]).toMatchObject({ data: { text: "Kết luận: phạt [1]" } });
    expect(got[3]).toEqual({ event: "done", data: { status: "answer", trace_id: 42 } });
  });

  it("phát khối cuối khi stream đóng mà thiếu dòng trống; data nhiều dòng nối bằng \\n", () => {
    const out: [string, string][] = [];
    const p = createSseParser((e, d) => out.push([e, d]));
    p.feed("event: x\ndata: a\ndata: b");
    expect(out).toEqual([]);
    p.end();
    expect(out).toEqual([["x", "a\nb"]]);
  });
});
