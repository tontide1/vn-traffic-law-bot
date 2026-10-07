"""Corpus có cấu trúc trong PostgreSQL (ticket 20, ADR-0005).

Ba bảng (`documents`, `provisions`, `relations`) dựng từ Bản corpus JSONL +
view `relations_both` cho quan hệ hai chiều. Chưa dùng ORM (P4 mới dùng).
"""

from traffic_law_chatbot.db.dsn import dsn_from_env
from traffic_law_chatbot.db.load import load_artifacts
from traffic_law_chatbot.db.migrate import migrate
from traffic_law_chatbot.db.queries import (
    children_of,
    provision_by_id,
    relations_of,
)

__all__ = [
    "children_of",
    "dsn_from_env",
    "load_artifacts",
    "migrate",
    "provision_by_id",
    "relations_of",
]
