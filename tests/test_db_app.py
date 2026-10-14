"""App DB (migration 002, ticket P4-03): tài khoản, trace, feedback.

Đánh dấu `pg` như `test_db_corpus.py`. Mọi ghi đều rollback, DB dev không giữ
dữ liệu test.
"""

import psycopg
import pytest

from traffic_law_chatbot.db import migrate
from traffic_law_chatbot.db.app import (
    add_feedback,
    create_account,
    feedback_of,
    insert_trace,
    trace_by_id,
)
from test_db_corpus import _connect

pytestmark = pytest.mark.pg

CORPUS_TABLES = ("documents", "provisions", "relations")
APP_TABLES = ("accounts", "conversations", "messages", "traces", "feedback")


@pytest.fixture
def conn():
    conn = _connect()
    migrate(conn)
    try:
        yield conn
    finally:
        conn.rollback()
        conn.close()


def _counts(conn) -> dict:
    with conn.cursor() as cur:
        out = {}
        for table in CORPUS_TABLES:
            cur.execute(f"SELECT COUNT(*) FROM {table}")
            out[table] = cur.fetchone()[0]
        return out


def test_migration_keeps_corpus_and_rerun_is_noop():
    conn = _connect()
    try:
        before = _counts(conn)
        migrate(conn)
        assert migrate(conn) == []
        assert _counts(conn) == before
        with conn.cursor() as cur:
            cur.execute("SELECT version FROM schema_migrations")
            assert {"001_corpus", "002_app"} <= {r[0] for r in cur.fetchall()}
    finally:
        conn.close()


def test_no_raw_ip_column(conn):
    with conn.cursor() as cur:
        cur.execute(
            "SELECT table_name, column_name, data_type"
            " FROM information_schema.columns WHERE table_name = ANY(%s)",
            (list(APP_TABLES),),
        )
        cols = cur.fetchall()
    assert {(t, c) for t, c, _ in cols if "ip" in c.split("_")} == {
        ("traces", "ip_hmac")
    }
    assert not [c for c in cols if c[2] in ("inet", "cidr")]


def test_trace_roundtrip_with_feedback(conn):
    detail = {
        "corpus": "2026-10-08@bfc575b04422",
        "variant": "b2s1s3a",
        "raw": "Vượt đèn đỏ phạt bao nhiêu?",
        "chunks": [{"id": "x", "step": "s1", "rank": 1}],
    }
    tid = insert_trace(
        conn,
        status="answer_warning",
        latency_ms=4321,
        intent="hoi_luat",
        ip_hmac=b"\x01" * 32,
        degraded=True,
        cost_usd=0.000125,
        detail=detail,
    )
    row = trace_by_id(conn, tid)
    assert row["status"] == "answer_warning"
    assert row["intent"] == "hoi_luat"
    assert row["account_id"] is None
    assert bytes(row["ip_hmac"]) == b"\x01" * 32
    assert row["degraded"] is True
    assert float(row["cost_usd"]) == 0.000125
    assert row["latency_ms"] == 4321
    assert row["detail"] == detail
    assert row["created_at"] is not None

    add_feedback(conn, tid, -1, "sai mức phạt")
    [fb] = feedback_of(conn, tid)
    assert (fb["rating"], fb["note"]) == (-1, "sai mức phạt")

    with pytest.raises(psycopg.errors.CheckViolation):
        insert_trace(conn, status="ok", latency_ms=1)


def test_duplicate_email_rejected_case_insensitive(conn):
    create_account(conn, "a@example.vn", "hash")
    with pytest.raises(psycopg.errors.UniqueViolation):
        create_account(conn, "A@Example.vn", "hash2")
