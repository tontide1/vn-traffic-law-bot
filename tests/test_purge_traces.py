"""Job xoá trace quá hạn giữ (ADR-0008, ticket p8/06) trên PG thật — marker `pg`."""

from __future__ import annotations

import importlib.util

import pytest

from test_db_corpus import _connect

pytestmark = pytest.mark.pg


@pytest.fixture
def conn():
    conn = _connect()
    conn.execute("SELECT 1")  # mở transaction ngoài để rollback cuối test dọn sạch
    try:
        yield conn
    finally:
        conn.rollback()
        conn.close()


def _purge_module():
    spec = importlib.util.spec_from_file_location(
        "purge_traces", "scripts/purge_traces.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _count_old(conn, days: int) -> int:
    with conn.cursor() as cur:
        cur.execute(
            "SELECT count(*) FROM traces"
            " WHERE created_at < now() - make_interval(days => %s)",
            (days,),
        )
        return cur.fetchone()[0]


def _exists(conn, trace_id: int) -> bool:
    with conn.cursor() as cur:
        cur.execute("SELECT 1 FROM traces WHERE id = %s", (trace_id,))
        return cur.fetchone() is not None


def test_purge_xoa_dung_trace_qua_han(conn):
    purge = _purge_module()
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO traces (created_at, status, latency_ms) VALUES"
            " (now() - interval '100 days', 'answer', 10),"
            " (now() - interval '2 days', 'answer', 20)"
            " RETURNING id"
        )
        old_id, kept_id = [row[0] for row in cur.fetchall()]
    expected = _count_old(conn, 90)
    assert expected >= 1 and _exists(conn, old_id)

    assert purge.purge(conn, days=90, dry_run=True) == expected
    assert _exists(conn, old_id)  # dry-run chỉ đếm

    assert purge.purge(conn, days=90, dry_run=False) == expected
    assert not _exists(conn, old_id)
    assert _exists(conn, kept_id)
    assert _count_old(conn, 90) == 0


def test_purge_tu_choi_so_ngay_khong_hop_le():
    purge = _purge_module()
    with pytest.raises(ValueError):
        purge.purge(None, days=0)
    with pytest.raises(SystemExit):
        purge.main(["--days", "0"])
