"""Đo stream SSE dài qua edge Cloudflare (nợ P8: "một lượt > 120 s qua tunnel").

Vì sao đo kiểu này: edge Cloudflare cắt stream khi origin im lặng > 125 s
(`api/app.py:275-300`), nên hợp đồng cần chứng minh là một stream mở lâu hơn 120 s
vẫn nhận đủ event. Lượt đơn lẻ của sản phẩm không dài thế (p95 diễn tập 17,7 s) và
endpoint trả 429 ngay khi 6 lượt đang chạy (`api/app.py:317-325`), nên hai chế độ:

- `turns` (mặc định): bắn N câu hỏi mới đồng thời, ghi thời gian từng dòng, khoảng
  lặng lớn nhất và số `: ping`. Đây là phép đo thật cho trần im lặng của edge.
- `--hold-seconds S`: đọc chậm phía client để giữ **một** stream mở ít nhất S giây
  rồi kiểm `event: done` và tính toàn vẹn của body. Chỉ chứng minh edge không cắt
  một stream còn dữ liệu chảy về client; nó không chứng minh trần im lặng của origin
  (việc đó do `: ping` 15 s lo, xem `tests/` của vé p8/09).

Cách đọc: mốc thời gian ghi **ngay lúc nhận dòng** (không đọc hết rồi mới đo), nên
`max_gap_ms` là khoảng lặng thật giữa hai dòng liền nhau — chỗ nào vượt ngưỡng 125 s
của edge thì stream đã bị cắt trước đó.

    python scripts/measure_tunnel_sse.py --origin https://vntrafficlawbot.app
    python scripts/measure_tunnel_sse.py --origin https://vntrafficlawbot.app \
        --hold-seconds 135 --require-max-seconds 120

Mã thoát 1 khi: request không 200, thiếu `event: done`, khoảng lặng chạm trần edge,
hoặc stream dài nhất ngắn hơn `--require-max-seconds`.
"""

import argparse
import asyncio
import sys
import time
from dataclasses import dataclass, field

import httpx

# Ngưỡng edge Cloudflare cắt stream khi origin im lặng (`api/config.py:45`).
EDGE_IDLE_LIMIT_MS = 125_000

TOPICS = [
    "không đội mũ bảo hiểm bị phạt bao nhiêu tiền",
    "có nồng độ cồn khi tham gia giao thông bị xử lý thế nào",
    "chạy quá tốc độ 20 km/h bị phạt bao nhiêu",
    "vượt đèn đỏ bị xử phạt ra sao",
    "không mang giấy phép lái xe khi bị kiểm tra bị phạt thế nào",
    "chở quá số người quy định bị phạt bao nhiêu",
    "dừng đỗ sai quy định trên đường bộ bị xử phạt thế nào",
    "đi ngược chiều trên đường một chiều bị phạt bao nhiêu",
    "không nhường đường cho xe ưu tiên bị xử phạt ra sao",
    "bị camera ghi hình vi phạm thì nộp phạt nguội thế nào",
]

VEHICLES = [
    "xe máy",
    "xe ô tô con",
    "xe tải",
    "xe khách",
    "xe container",
    "xe máy điện",
    "xe đạp điện",
    "xe ba gác",
]


def build_questions(count: int) -> list[str]:
    """Sinh `count` câu hỏi phân biệt được, ghép chủ đề × loại phương tiện.

    Câu phải khác nhau để không trúng Câu trả lời dựng sẵn, và phải là câu hỏi thật
    để analyzer không từ chối sớm — lượt bị từ chối ngắn hơn nhiều nên không tạo được
    tải cần đo.
    """
    questions = []
    for i in range(count):
        topic = TOPICS[i % len(TOPICS)]
        vehicle = VEHICLES[(i // len(TOPICS)) % len(VEHICLES)]
        questions.append(f"Người điều khiển {vehicle} {topic}?")
    return questions


@dataclass
class TurnMeasure:
    index: int
    question: str
    status: int = 0
    first_ms: int = 0
    total_ms: int = 0
    max_gap_ms: int = 0
    pings: int = 0
    events: list[str] = field(default_factory=list)
    answer_chars: int = 0
    error: str = ""

    @property
    def ok(self) -> bool:
        return self.status == 200 and "done" in self.events and not self.error


async def measure(
    client: httpx.AsyncClient,
    origin: str,
    index: int,
    question: str,
    hold_seconds: float = 0.0,
) -> TurnMeasure:
    """Đo một lượt; `hold_seconds` > 0 thì đọc chậm để kéo dài stream (backpressure)."""
    row = TurnMeasure(index=index, question=question)
    started = time.monotonic()
    deadline = started + hold_seconds
    last_line_at = started
    last_pause = 0.0
    try:
        async with client.stream(
            "POST", f"{origin}/api/chat", json={"question": question}
        ) as response:
            row.status = response.status_code
            if response.status_code != 200:
                row.error = (await response.aread()).decode("utf-8", "replace")[:200]
                return row
            async for line in response.aiter_lines():
                now = time.monotonic()
                received_ms = int((now - started) * 1000)
                if not row.first_ms and line and not line.startswith("data:"):
                    row.first_ms = received_ms
                # Trừ thời gian client tự ngủ, nếu không `max_gap_ms` chỉ là nhịp
                # đọc của chính script chứ không phải khoảng lặng của edge.
                gap_ms = int((now - last_line_at - last_pause) * 1000)
                row.max_gap_ms = max(row.max_gap_ms, gap_ms)
                last_line_at = now
                last_pause = 0.0
                if line.startswith("event: "):
                    row.events.append(line[len("event: ") :].strip())
                elif line.startswith(": ping"):
                    row.pings += 1
                elif line.startswith("data:") and '"text"' in line:
                    row.answer_chars = len(line)
                remaining = deadline - time.monotonic()
                if remaining > 0:
                    # Giãn dần tới hạn: mỗi dòng ngủ 50% thời gian còn lại ⇒ kể cả
                    # stream chỉ có 4 dòng vẫn vượt `hold_seconds` khá sát.
                    last_pause = remaining * 0.5
                    await asyncio.sleep(last_pause)
    except (httpx.HTTPError, asyncio.TimeoutError) as exc:
        row.error = f"{type(exc).__name__}: {exc}"
    row.total_ms = int((time.monotonic() - started) * 1000)
    return row


def pct(values: list[int], q: float) -> int:
    if not values:
        return 0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, int(round(q * (len(ordered) - 1)))))
    return ordered[idx]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origin", default="http://127.0.0.1:8080")
    parser.add_argument(
        "--concurrency",
        type=int,
        default=6,
        help="số câu hỏi bắn đồng thời (API trả 429 khi quá 6 lượt cùng lúc)",
    )
    parser.add_argument(
        "--hold-seconds",
        type=float,
        default=0.0,
        help="đọc chậm để kéo dài stream của lượt đầu (backpressure phía client)",
    )
    parser.add_argument(
        "--require-max-seconds",
        type=float,
        default=0.0,
        help="fail nếu stream dài nhất ngắn hơn ngưỡng này (dùng 120 để đóng nợ P8)",
    )
    parser.add_argument("--timeout", type=float, default=300.0)
    args = parser.parse_args()
    if args.concurrency < 1:
        parser.error("--concurrency phải >= 1")

    questions = build_questions(args.concurrency)
    timeout = httpx.Timeout(connect=15.0, read=args.timeout, write=15.0, pool=15.0)

    async def run() -> list[TurnMeasure]:
        async with httpx.AsyncClient(timeout=timeout) as client:
            return await asyncio.gather(
                *(
                    measure(
                        client,
                        args.origin,
                        i + 1,
                        question,
                        args.hold_seconds if i == 0 else 0.0,
                    )
                    for i, question in enumerate(questions)
                )
            )

    print(
        f"== origin: {args.origin} · {args.concurrency} câu hỏi đồng thời"
        f"{f' · giữ stream {args.hold_seconds:.0f} s' if args.hold_seconds else ''}"
    )
    rows = asyncio.run(run())

    header = (
        f"{'#':>3} {'HTTP':>5} {'đầu':>7} {'tổng':>8} {'lặng max':>9}"
        f" {'ping':>5} {'event':>6} {'done':>5}  câu hỏi"
    )
    print(header)
    for row in rows:
        done = "có" if "done" in row.events else "KHÔNG"
        print(
            f"{row.index:>3} {row.status:>5} {row.first_ms:>7} {row.total_ms:>8}"
            f" {row.max_gap_ms:>9} {row.pings:>5} {len(row.events):>6} {done:>5}"
            f"  {row.question}"
        )
        if row.error:
            print(f"    lỗi: {row.error}", file=sys.stderr)

    totals = [row.total_ms for row in rows]
    gaps = [row.max_gap_ms for row in rows]
    longest = max(rows, key=lambda r: r.total_ms)
    print(
        f"-- tổng p50 {pct(totals, 0.5)} ms · p95 {pct(totals, 0.95)} ms ·"
        f" max {longest.total_ms} ms (#{longest.index}, {longest.pings} ping,"
        f" lặng tối đa {longest.max_gap_ms} ms)"
    )
    print(
        f"-- khoảng lặng lớn nhất mọi lượt: {max(gaps) if gaps else 0} ms"
        f" (trần edge {EDGE_IDLE_LIMIT_MS} ms)"
    )

    failed = [row for row in rows if not row.ok]
    if failed:
        for row in failed:
            print(
                f"FAIL: lượt #{row.index} HTTP {row.status} thiếu 'done'"
                f" hoặc lỗi: {row.error or 'stream đóng sớm'}",
                file=sys.stderr,
            )
        return 1
    if max(gaps) >= EDGE_IDLE_LIMIT_MS:
        print(
            "FAIL: có khoảng lặng >= trần edge — stream sẽ bị Cloudflare cắt",
            file=sys.stderr,
        )
        return 1
    if args.require_max_seconds and longest.total_ms < args.require_max_seconds * 1000:
        print(
            f"FAIL: stream dài nhất {longest.total_ms} ms <"
            f" {args.require_max_seconds * 1000:.0f} ms",
            file=sys.stderr,
        )
        return 1
    print("OK: mọi lượt nhận đủ 'done' qua edge, không có khoảng lặng tới trần 125 s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
