"""Đo từ `docker compose restart api` tới khi API dùng được (nhóm D, HANDOFF.md:95–107).

Vì sao: `start_period: 120s` (`docker-compose.yml:72`) là phỏng đoán, và chưa có
số thật cho gián đoạn khi phải restart `api` giữa demo. Script chỉ restart
**một** service `api`, không đụng postgres/qdrant/web/tunnel, không đọc `.env`,
không in biến môi trường.

Bốn mốc, đo từ host:

- `restart_cmd_ms` — thời gian `docker compose restart api` trả về (container đã
  start lại).
- `startup_complete_ms` — từ `State.StartedAt` tới dòng log
  `Application startup complete` (app thật sự phục vụ được, không chỉ process
  còn sống).
- `client_200_ms` — từ trước lệnh restart tới `/api/health` đầu tiên trả 200
  **qua nginx** (`--origin`), tức gián đoạn mà người dùng thấy; `failed_polls`
  là số lần nhận mã khác 200.
- `healthy_ms` — từ `State.StartedAt` tới `Health.Status == healthy`; độ phân giải bằng
  `interval` healthcheck (15 s), nên đây là cận trên của "app sẵn sàng".

`--first-turn` gửi thêm một câu hỏi mới ngay sau khi healthy để kiểm
"healthy ≠ trả lời được" (lượt này gọi LLM thật, tốn khoảng $0,001). Script không
tự retry lượt đó.

    python scripts/measure_cold_start.py --attempts 2 --first-turn
    python scripts/measure_cold_start.py --origin http://127.0.0.1:8080

Mã thoát 1 khi `/api/health` không xanh trước khi đo, restart lỗi, hoặc quá `--timeout`
mà chưa có `/api/health` 200 (hoặc lượt `--first-turn` không có `event: done`).
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import httpx

REPO_ROOT = Path(__file__).resolve().parents[1]
FIRST_TURN_QUESTION = "Người điều khiển xe máy vượt đèn đỏ bị xử phạt bao nhiêu tiền?"

_ISO_RE = re.compile(
    r"^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(?:\.(\d+))?(Z|[+-]\d{2}:\d{2})$"
)


@dataclass
class ColdStart:
    attempt: int
    restart_cmd_ms: int = 0
    client_200_ms: int = 0
    failed_polls: int = 0
    startup_complete_ms: int = 0
    healthy_ms: int = 0
    first_turn_status: int = 0
    first_turn_ms: int = 0
    first_turn_done: bool = False
    error: str = ""

    @property
    def ok(self) -> bool:
        return (
            not self.error
            and self.client_200_ms > 0
            and self.healthy_ms > 0
            and (self.first_turn_status in (0, 200))
            and (not self.first_turn_done or self.first_turn_status == 200)
        )


def parse_iso(text: str) -> datetime | None:
    """Đọc mốc RFC3339 của Docker (phần lẻ giây có thể 9 chữ số) về `datetime`."""
    match = _ISO_RE.match(text.strip())
    if match is None:
        return None
    base, fraction, zone = match.groups()
    micro = int((fraction or "0")[:6].ljust(6, "0"))
    suffix = "+00:00" if zone == "Z" else zone
    return datetime.fromisoformat(f"{base}.{micro:06d}{suffix}")


def docker(args: list[str], cwd: Path) -> str:
    completed = subprocess.run(
        ["docker", *args], cwd=cwd, capture_output=True, text=True, check=False
    )
    if completed.returncode != 0:
        raise RuntimeError(completed.stderr.strip()[:300] or "docker lỗi")
    return completed.stdout.strip()


def inspect_state(container: str, cwd: Path) -> tuple[str, str]:
    """`(StartedAt, Health.Status)` của container `api`."""
    template = (
        "{{.State.StartedAt}}|"
        "{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}"
    )
    raw = docker(
        [
            "inspect",
            "--format",
            template,
            container,
        ],
        cwd,
    )
    started_at, _, health = raw.partition("|")
    return started_at, health


def startup_complete_ms(since: datetime, started_at: datetime | None, cwd: Path) -> int:
    """Từ `StartedAt` tới dòng `Application startup complete` trong log `api`."""
    if started_at is None:
        return 0
    raw = docker(
        [
            "compose",
            "logs",
            "api",
            "--since",
            since.strftime("%Y-%m-%dT%H:%M:%S"),
            "--timestamps",
        ],
        cwd,
    )
    marker = None
    for line in raw.splitlines():
        if "Application startup complete" not in line:
            continue
        found = re.search(r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\S*Z)", line)
        if found is not None:
            marker = parse_iso(found.group(1))
    if marker is None:
        return 0
    return max(0, int((marker - started_at).total_seconds() * 1000))


def first_turn(
    client: httpx.Client, origin: str, timeout: float
) -> tuple[int, int, bool]:
    """`(HTTP, ms, có event done)` cho một lượt `/api/chat` thật ngay sau
    khi healthy."""
    started = time.monotonic()
    done = False
    with client.stream(
        "POST", f"{origin}/api/chat", json={"question": FIRST_TURN_QUESTION}
    ) as response:
        status = response.status_code
        if status == 200:
            for line in response.iter_lines():
                if line.startswith("event: done"):
                    done = True
        else:
            response.read()
    return status, int((time.monotonic() - started) * 1000), done


def measure_attempt(args: argparse.Namespace, attempt: int) -> ColdStart:
    out = ColdStart(attempt=attempt)
    client = httpx.Client(
        timeout=httpx.Timeout(connect=3.0, read=15.0, write=5.0, pool=3.0)
    )
    try:
        before = client.get(f"{args.origin}/api/health")
        if before.status_code != 200:
            out.error = (
                f"/api/health trước khi restart trả {before.status_code};"
                " không đo từ trạng thái hỏng"
            )
            return out

        started_wall = datetime.now()
        t0 = time.monotonic()
        try:
            docker(["compose", "restart", "api"], args.compose_dir)
        finally:
            out.restart_cmd_ms = int((time.monotonic() - t0) * 1000)

        container = docker(["compose", "ps", "-q", "api"], args.compose_dir)
        if not container:
            out.error = "không tìm thấy container `api`"
            return out

        started_at: datetime | None = None
        first_200 = 0
        healthy = 0
        deadline = time.monotonic() + args.timeout
        while time.monotonic() < deadline:
            if not first_200:
                try:
                    resp = client.get(f"{args.origin}/api/health")
                except httpx.HTTPError:
                    out.failed_polls += 1
                else:
                    if resp.status_code == 200:
                        first_200 = int((time.monotonic() - t0) * 1000)
                    else:
                        out.failed_polls += 1
            state_at, health = inspect_state(container, args.compose_dir)
            if started_at is None:
                started_at = parse_iso(state_at)
            if not healthy and health == "healthy" and started_at is not None:
                # So hai mốc thời gian tường (wall clock của host), không trộn
                # `monotonic` với timestamp của Docker.
                healthy = max(
                    0,
                    int(
                        (datetime.now(timezone.utc) - started_at).total_seconds() * 1000
                    ),
                )
            if first_200 and healthy:
                break
            time.sleep(args.poll_ms / 1000)

        out.client_200_ms = first_200
        out.healthy_ms = healthy
        out.startup_complete_ms = startup_complete_ms(
            started_wall, started_at, args.compose_dir
        )
        if not first_200:
            out.error = f"quá {args.timeout:.0f} s mà /api/health chưa trả 200"
            return out
        if args.first_turn:
            out.first_turn_status, out.first_turn_ms, out.first_turn_done = first_turn(
                client, args.origin, args.turn_timeout
            )
            if out.first_turn_status != 200 or not out.first_turn_done:
                out.error = (
                    f"lượt đầu sau restart: HTTP {out.first_turn_status},"
                    f" done={out.first_turn_done}"
                )
        return out
    finally:
        client.close()


def report(rows: list[ColdStart]) -> int:
    for out in rows:
        print(
            f"== lần {out.attempt}: restart_cmd {out.restart_cmd_ms} ms ·"
            f" startup_complete {out.startup_complete_ms} ms ·"
            f" healthy (từ StartedAt) {out.healthy_ms} ms ·"
            f" client thấy 200 đầu tiên sau {out.client_200_ms} ms ·"
            f" {out.failed_polls} lần chưa 200"
        )
        if out.first_turn_status:
            print(
                f"   lượt chat đầu sau restart: HTTP {out.first_turn_status} ·"
                f" {out.first_turn_ms} ms · done={out.first_turn_done}"
            )
        if out.error:
            print(f"   lỗi: {out.error}", file=sys.stderr)
    failed = [out for out in rows if not out.ok]
    if failed:
        print(
            f"FAIL: {len(failed)}/{len(rows)} lần đo không đạt (xem lỗi ở trên)",
            file=sys.stderr,
        )
        return 1
    slowest = max(rows, key=lambda r: r.client_200_ms)
    print(
        f"-- chậm nhất: /api/health 200 sau {slowest.client_200_ms} ms"
        f" (lần {slowest.attempt}), healthy {slowest.healthy_ms} ms,"
        f" gián đoạn người dùng thấy ~{slowest.client_200_ms / 1000:.1f} s"
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origin", default="http://127.0.0.1:8080")
    parser.add_argument("--attempts", type=int, default=1)
    parser.add_argument("--timeout", type=float, default=180.0)
    parser.add_argument("--poll-ms", type=float, default=100.0)
    parser.add_argument(
        "--compose-dir",
        type=Path,
        default=REPO_ROOT,
        help="thư mục có docker-compose.yml",
    )
    parser.add_argument(
        "--first-turn",
        action="store_true",
        help="gửi một lượt /api/chat thật sau khi healthy (tốn khoảng $0,001)",
    )
    parser.add_argument("--turn-timeout", type=float, default=240.0)
    args = parser.parse_args()
    if args.attempts < 1:
        parser.error("--attempts phải >= 1")
    if not (args.compose_dir / "docker-compose.yml").is_file():
        parser.error(f"{args.compose_dir} không có docker-compose.yml")

    rows = []
    for attempt in range(1, args.attempts + 1):
        print(f"-- lần {attempt}/{args.attempts}: docker compose restart api")
        rows.append(measure_attempt(args, attempt))
        if attempt < args.attempts:
            time.sleep(3.0)
    return report(rows)


if __name__ == "__main__":
    raise SystemExit(main())
