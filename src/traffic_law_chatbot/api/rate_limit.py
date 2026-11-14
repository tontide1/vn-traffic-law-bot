"""Quản lý giới hạn request guest theo IP và HMAC IP (spec P4, ADR-0005).

- Mặc định 20 câu/giờ/IP.
- Header `CF-Connecting-IP` CHỈ được tin khi bật cờ `BEHIND_CLOUDFLARE`; `X-Real-IP` CHỈ
  được tin khi bật cờ `BEHIND_PROXY` (nginx của compose, vé p8/05). Tắt cờ thì header bị
  bỏ qua — client tự khai IP là né được hạn mức.
- IP không bao giờ lưu thô vào DB, chỉ lưu dạng HMAC với secret của server.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Mapping
import hashlib
import hmac
import threading
import time

__all__ = ["GuestRateLimiter", "get_client_ip", "hmac_ip"]


def get_client_ip(
    headers: Mapping[str, str],
    client_host: str | None,
    *,
    behind_cloudflare: bool = False,
    behind_proxy: bool = False,
) -> str:
    """Lấy IP của request theo thứ tự: CF-Connecting-IP → X-Real-IP → peer.

    `behind_cloudflare`: sau Cloudflare Tunnel, tin `CF-Connecting-IP`.
    `behind_proxy`: sau nginx của compose (vé p8/05), tin `X-Real-IP` — nginx khai
    `proxy_set_header X-Real-IP $remote_addr` nên client không tự đặt được. Thiếu hai
    cờ thì BỎ QUA cả hai header và lấy peer host, nếu không client tự khai IP để né
    hạn mức và làm sai `traces.ip_hmac`.
    """
    if behind_cloudflare:
        cf_ip = headers.get("cf-connecting-ip")
        if cf_ip and cf_ip.strip():
            return cf_ip.strip()
    if behind_proxy:
        real_ip = headers.get("x-real-ip")
        if real_ip and real_ip.strip():
            return real_ip.strip()
    return client_host or "127.0.0.1"


def hmac_ip(ip: str, secret: bytes) -> bytes:
    """HMAC-SHA256 của IP với server secret để lưu vào cột `traces.ip_hmac`."""
    return hmac.new(secret, ip.encode("utf-8"), hashlib.sha256).digest()


class GuestRateLimiter:
    """Sliding-window in-memory rate limiter theo IP.

    Cửa sổ trượt ⇒ hết cửa sổ là dùng lại được, không khoá vĩnh viễn. `clock` tách
    ra để kiểm thử tua thời gian thay vì `sleep`.
    """

    def __init__(
        self, window_seconds: float = 3600.0, clock: Callable[[], float] = time.time
    ) -> None:
        self.window_seconds = window_seconds
        self._clock = clock
        self._history: dict[str, list[float]] = defaultdict(list)
        self._lock = threading.Lock()

    def check_and_record(self, ip: str, limit: int = 20) -> bool:
        """Kiểm tra và ghi nhận 1 request từ `ip`."""
        now = self._clock()
        cutoff = now - self.window_seconds
        with self._lock:
            history = self._history[ip]
            valid = [ts for ts in history if ts >= cutoff]
            if len(valid) >= limit:
                self._history[ip] = valid
                return False
            valid.append(now)
            self._history[ip] = valid
            return True

    def reset(self) -> None:
        """Xoá lịch sử bộ nhớ đệm (dùng cho kiểm thử)."""
        with self._lock:
            self._history.clear()
