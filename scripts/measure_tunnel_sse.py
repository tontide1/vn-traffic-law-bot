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
    # chứng minh trần 6 slot: lượt thứ 7 phải 429
    python scripts/measure_tunnel_sse.py --probe-busy

Mã thoát 1 khi: request không 200, thiếu `event: done`, khoảng lặng chạm trần edge,
stream dài nhất ngắn hơn `--require-max-seconds`, hoặc `--probe-busy` mà lượt dò không
phải 429 kèm `code: he_thong_ban` (429 của app, không phải của proxy).
"""

import argparse
import asyncio
import json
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
    headers_ms: int = 0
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


# Câu của lượt dò: không bao giờ tới LLM (bị 429 ở cửa semaphore) nên nội dung
# không tốn tiền.
BUSY_PROBE_QUESTION = "Người điều khiển xe máy không đội mũ bảo hiểm bị phạt bao nhiêu?"


@dataclass
class BusyProbe:
    """Lượt thứ N+1 gửi trong lúc N lượt đang giữ slot (đo trần đồng thời)."""

    index: int
    waited_ms: int = 0
    status: int = 0
    first_ms: int = 0
    code: str = ""
    body: str = ""

    @property
    def ok(self) -> bool:
        # 429 phải do app sinh (`api/app.py:320-326`), không phải nginx/Cloudflare:
        # body JSON có `code` riêng của app là dấu hiệu không thể trùng với trang
        # lỗi proxy.
        return self.status == 429 and self.code == "he_thong_ban"


async def _wait_accepted(
    rows: list[TurnMeasure], timeout: float = 60.0
) -> tuple[bool, int]:
    """Chờ mọi lượt nhận header 200; trả `(đủ, thời gian chờ ms)`.

    Chỉ 200 mới chứng minh lượt đã qua `sem.acquire()`. Gặp mã khác (429/5xx) thì điều
    kiện đo đã sai (stack bận sẵn hoặc lỗi) nên dừng chờ thay vì kết luận.
    """
    started = time.monotonic()
    while time.monotonic() - started < timeout:
        if all(row.status == 200 for row in rows):
            return True, int((time.monotonic() - started) * 1000)
        if any(row.status not in (0, 200) for row in rows):
            return False, int((time.monotonic() - started) * 1000)
        await asyncio.sleep(0.02)
    return False, int((time.monotonic() - started) * 1000)


async def probe_busy(
    client: httpx.AsyncClient, origin: str, index: int, waited_ms: int
) -> BusyProbe:
    probe = BusyProbe(index=index, waited_ms=waited_ms)
    started = time.monotonic()
    response = await client.post(
        f"{origin}/api/chat", json={"question": BUSY_PROBE_QUESTION}
    )
    probe.status = response.status_code
    probe.first_ms = int((time.monotonic() - started) * 1000)
    probe.body = response.text[:300]
    try:
        payload = json.loads(response.text)
    except json.JSONDecodeError:
        payload = {}
    code = payload.get("code") if isinstance(payload, dict) else None
    probe.code = code if isinstance(code, str) else ""
    return probe


async def measure(
    client: httpx.AsyncClient,
    origin: str,
    index: int,
    question: str,
    hold_seconds: float = 0.0,
    row: TurnMeasure | None = None,
) -> TurnMeasure:
    """Đo một lượt; `hold_seconds` > 0 thì đọc chậm để kéo dài stream (backpressure).

    `row` cho phép bên gọi giữ sẵn đối tượng để quan sát `status`/`headers_ms` trong lúc
    lượt còn chạy (dùng cho `--probe-busy`); không truyền thì tạo mới.
    """
    row = row or TurnMeasure(index=index, question=question)
    started = time.monotonic()
    deadline = started + hold_seconds
    last_line_at = started
    last_pause = 0.0
    try:
        async with client.stream(
            "POST", f"{origin}/api/chat", json={"question": question}
        ) as response:
            row.status = response.status_code
            # Header 200 = request đã qua `await sem.acquire()`
            # (api/app.py:318-329), tức lượt đang giữ một slot; 429 thì trả trước
            # khi acquire.
            row.headers_ms = int((time.monotonic() - started) * 1000)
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
    parser.add_argument(
        "--probe-busy",
        action="store_true",
        help=(
            "sau khi cả N lượt nhận header 200, gửi thêm một lượt và đòi 429 "
            "(code he_thong_ban) để chứng minh trần N slot, không xếp hàng"
        ),
    )
    args = parser.parse_args()
    if args.concurrency < 1:
        parser.error("--concurrency phải >= 1")

    questions = build_questions(args.concurrency)
    timeout = httpx.Timeout(connect=15.0, read=args.timeout, write=15.0, pool=15.0)

    async def run() -> tuple[list[TurnMeasure], BusyProbe | None]:
        rows = [
            TurnMeasure(index=i + 1, question=question)
            for i, question in enumerate(questions)
        ]
        async with httpx.AsyncClient(timeout=timeout) as client:
            tasks = [
                asyncio.create_task(
                    measure(
                        client,
                        args.origin,
                        row.index,
                        row.question,
                        args.hold_seconds if row.index == 1 else 0.0,
                        row=row,
                    )
                )
                for row in rows
            ]
            probe: BusyProbe | None = None
            if args.probe_busy:
                accepted, waited_ms = await _wait_accepted(rows)
                if accepted:
                    probe = await probe_busy(
                        client, args.origin, len(rows) + 1, waited_ms
                    )
                else:
                    probe = BusyProbe(index=len(rows) + 1, waited_ms=waited_ms)
                    probe.body = "không đủ lượt nhận header 200 trong hạn chờ"
            done = await asyncio.gather(*tasks)
            return list(done), probe

    print(
        f"== origin: {args.origin} · {args.concurrency} câu hỏi đồng thời"
        f"{f' · giữ stream {args.hold_seconds:.0f} s' if args.hold_seconds else ''}"
        f"{f' · dò lượt thứ {args.concurrency + 1}' if args.probe_busy else ''}"
    )
    rows, probe = asyncio.run(run())

    header = (
        f"{'#':>3} {'HTTP':>5} {'hdr':>6} {'đầu':>7} {'tổng':>8} {'lặng max':>9}"
        f" {'ping':>5} {'event':>6} {'done':>5}  câu hỏi"
    )
    print(header)
    for row in rows:
        done = "có" if "done" in row.events else "KHÔNG"
        print(
            f"{row.index:>3} {row.status:>5} {row.headers_ms:>6} {row.first_ms:>7}"
            f" {row.total_ms:>8}"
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
    if probe is not None:
        print(
            f"-- lượt thứ {probe.index} dò khi {args.concurrency} lượt đang giữ slot"
            f" (chờ {probe.waited_ms} ms đủ header 200): HTTP {probe.status}"
            f" · {probe.first_ms} ms · code={probe.code or '—'}"
        )
        print(f"   body: {probe.body}")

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
    if probe is not None and not probe.ok:
        print(
            f"FAIL: lượt dò phải 429 + code he_thong_ban, nhận HTTP {probe.status}"
            f" code={probe.code or '—'} sau {probe.first_ms} ms",
            file=sys.stderr,
        )
        return 1
    print("OK: mọi lượt nhận đủ 'done' qua edge, không có khoảng lặng tới trần 125 s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
