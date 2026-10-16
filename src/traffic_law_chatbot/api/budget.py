"""Quản lý trần ngân sách toàn cục theo ngày từ response_cost (spec P4).

Mặc định $1/ngày (DAILY_BUDGET_USD trong env). Vượt thì từ chối, không gọi LLM.
`response_cost` rỗng (model local / không bảng giá) ⇒ cộng 0 và ghi cờ cost_unknown.
"""

from __future__ import annotations

import datetime
import threading

__all__ = ["BudgetManager"]


class BudgetManager:
    """Theo dõi tổng chi phí LLM trong ngày hiện tại."""

    def __init__(self) -> None:
        self._current_date = datetime.date.today()
        self._spent_today = 0.0
        self._lock = threading.Lock()

    def _rollover_if_needed(self) -> None:
        today = datetime.date.today()
        if today != self._current_date:
            self._current_date = today
            self._spent_today = 0.0

    def is_exceeded(self, budget_limit: float = 1.0) -> bool:
        """Kiểm tra ngân sách hôm nay đã đạt hoặc vượt trần chưa."""
        with self._lock:
            self._rollover_if_needed()
            return self._spent_today >= budget_limit

    def record_cost(self, cost: float | None) -> float:
        """Ghi nhận chi phí cho một lượt vừa hoàn thành; trả về tổng chi phí hôm nay."""
        if cost is None or cost <= 0:
            return self.get_spent_today()
        with self._lock:
            self._rollover_if_needed()
            self._spent_today += cost
            return self._spent_today

    def get_spent_today(self) -> float:
        with self._lock:
            self._rollover_if_needed()
            return self._spent_today

    def reset(self, initial_spent: float = 0.0) -> None:
        """Đặt lại chi phí tích luỹ (dùng cho kiểm thử)."""
        with self._lock:
            self._current_date = datetime.date.today()
            self._spent_today = initial_spent

    def sync_from_db(self, conn) -> None:
        """Đồng bộ tổng chi phí trong ngày từ bảng `traces` (nếu có DB)."""
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT coalesce(sum(cost_usd), 0) FROM traces "
                    "WHERE created_at >= CURRENT_DATE"
                )
                row = cur.fetchone()
                if row:
                    with self._lock:
                        self._spent_today = float(row[0])
        except Exception:
            pass
