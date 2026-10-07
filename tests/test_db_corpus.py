"""Nạp corpus vào PostgreSQL (ticket 20): migration + bộ nạp + truy vấn mẫu.

Đánh dấu `pg`: chỉ chạy khi service `postgres` sẵn sàng (máy Arch hoặc CI có
compose); nơi khác tự skip — KHÔNG bao giờ fail vì thiếu service.
"""

from pathlib import Path

import pytest

import psycopg

from traffic_law_chatbot.db import (
    children_of,
    dsn_from_env,
    load_artifacts,
    migrate,
    provision_by_id,
    relations_of,
)
from traffic_law_chatbot.db.dsn import classify_connect_error
from traffic_law_chatbot.db.load import current_corpora

pytestmark = pytest.mark.pg

REPO = Path(__file__).resolve().parent.parent
ARTIFACTS = REPO / "docs" / "corpus" / "artifacts"
DOCS_FILE = ARTIFACTS / "documents.jsonl"
PROVS_FILE = ARTIFACTS / "provisions.jsonl"
RELS_FILE = ARTIFACTS / "relations.jsonl"

# Bản corpus chốt (28da2d9): ghim số để phát hiện nạp thiếu/trùng.
EXPECTED = {
    "corpus": "2026-10-08@bfc575b04422",
    "documents": 50,
    "provisions": 32040,
    "relations": 4947,
}


def _connect():
    try:
        return psycopg.connect(dsn_from_env(), connect_timeout=3)
    except Exception as exc:
        if classify_connect_error(exc) == "fail":
            pytest.fail(
                f"PostgreSQL tới được nhưng cấu hình sai ({exc}); kiểm tra "
                "cách cấp env (`set -a; . ./.env; set +a` hoặc POSTGRES_DSN), "
                "mật khẩu lúc khởi tạo volume, role/db — xem HANDOFF."
            )
        pytest.skip(f"không có PostgreSQL ở {dsn_from_env()}: {exc!r}")


def test_classify_connect_error_without_service():
    """Phân loại lỗi kết nối không cần service thật (chuỗi lỗi thật của PG)."""
    unreachable = [
        "connection to server at 127.0.0.1, port 5432 failed: Connection refused",
        "could not translate host name terjung to address: Name or service not known",
        "connection to server timed out",
    ]
    for message in unreachable:
        assert classify_connect_error(psycopg.OperationalError(message)) == "skip"
    misconfigured = [
        "password authentication failed for user traffic-law-chatbot",
        "no pg_hba.conf entry for host 172.18.0.1, database traffic_law",
        'role "traffic-law-chatbot" does not exist',
        'database "traffic_law" does not exist',
        "permission denied for table provisions",
    ]
    for message in misconfigured:
        assert classify_connect_error(psycopg.OperationalError(message)) == "fail"


@pytest.fixture(scope="module")
def loaded():
    conn = _connect()
    try:
        assert migrate(conn) is not None
        codes = current_corpora(conn)
        if codes - {EXPECTED["corpus"]}:
            pytest.skip(f"DB đang giữ bản khác {sorted(codes)}, không nạp đè")
        counts = load_artifacts(
            conn,
            documents_path=DOCS_FILE,
            provisions_path=PROVS_FILE,
            relations_path=RELS_FILE,
        )
        yield conn, counts
    finally:
        conn.close()


def _table_count(conn, table: str) -> int:
    with conn.cursor() as cur:
        cur.execute(f"SELECT COUNT(*) FROM {table}")
        return cur.fetchone()[0]


def test_row_counts_match_artifact_files(loaded):
    conn, counts = loaded
    assert counts == EXPECTED
    assert _table_count(conn, "documents") == EXPECTED["documents"]
    assert _table_count(conn, "provisions") == EXPECTED["provisions"]
    assert _table_count(conn, "relations") == EXPECTED["relations"]


def test_reload_same_corpus_does_not_duplicate(loaded):
    conn, _ = loaded
    before = {
        t: _table_count(conn, t) for t in ("documents", "provisions", "relations")
    }
    counts = load_artifacts(
        conn,
        documents_path=DOCS_FILE,
        provisions_path=PROVS_FILE,
        relations_path=RELS_FILE,
    )
    assert counts == EXPECTED
    after = {t: _table_count(conn, t) for t in ("documents", "provisions", "relations")}
    assert after == before


def _tiny_corpus(tmp_path: Path, code: str) -> dict:
    import json as _json

    def _prov(pid, kind, address, parent, order, text):
        return {
            "id": pid,
            "doc_id": "T/1",
            "kind": kind,
            "address": address,
            "parent": parent,
            "order": order,
            "text": text,
            "title": None,
            "chapter": None,
            "chapter_title": None,
            "section": None,
            "section_title": None,
            "annex_note": None,
            "index": True,
            "status": "con_hieu_luc",
            "status_via": [],
            "status_inherited_from": None,
            "corpus": code,
        }

    doc = {
        "doc_id": "T/1",
        "number": "T/1",
        "type": "thong-tu",
        "kind": "Th\u00f4ng t\u01b0",
        "label": "T 1",
        "title": "T",
        "issued": None,
        "effective": None,
        "status": "",
        "status_note": "",
        "index": True,
        "loaded": True,
        "source": "s",
        "sources": [],
        "parser": "vbpl_html",
        "units": [],
        "part_of": None,
        "part_of_loaded": False,
        "consolidates": [],
        "filter": None,
        "articles_total": 1,
        "articles_kept": 1,
        "nodes_total": 2,
        "nodes_kept": 2,
        "corpus": code,
    }
    p1 = _prov("T/1:Di\u1ec1u 1", "article", "Di\u1ec1u 1", None, 0, "Di\u1ec1u 1. X")
    p2 = _prov(
        "T/1:Di\u1ec1u 1.Kho\u1ea3n 1",
        "clause",
        "Kho\u1ea3n 1",
        "T/1:Di\u1ec1u 1",
        1,
        "1. Y",
    )
    rel = {
        "level": "provision",
        "kind": "tham_chieu",
        "source_doc": "T/1",
        "target_doc": "T/1",
        "source_id": "T/1:Điều1.Khoản1",
        "target_id": "T/1:Điều1",
        "span": "Điều 1",
        "start": 0,
        "end": 6,
        "resolution": "tuong_doi",
        "detail": None,
        "origin": "binh_thuong",
        "note": "",
        "corpus": code,
    }
    docs = tmp_path / "documents.jsonl"
    provs = tmp_path / "provisions.jsonl"
    rels = tmp_path / "relations.jsonl"
    docs.write_text(_json.dumps(doc, ensure_ascii=False) + "\n", encoding="utf-8")
    provs.write_text(
        _json.dumps(p1, ensure_ascii=False)
        + "\n"
        + _json.dumps(p2, ensure_ascii=False)
        + "\n",
        encoding="utf-8",
    )
    rels.write_text(_json.dumps(rel, ensure_ascii=False) + "\n", encoding="utf-8")
    return {
        "documents_path": docs,
        "provisions_path": provs,
        "relations_path": rels,
    }


def test_new_corpus_replaces_without_orphans(loaded, tmp_path):
    conn, _ = loaded
    counts = load_artifacts(conn, **_tiny_corpus(tmp_path, "test-corpus-replace"))
    assert counts == {
        "corpus": "test-corpus-replace",
        "documents": 1,
        "provisions": 2,
        "relations": 1,
    }
    assert _table_count(conn, "documents") == 1
    assert _table_count(conn, "provisions") == 2
    assert _table_count(conn, "relations") == 1
    assert current_corpora(conn) == {"test-corpus-replace"}
    # Khôi phục bản thật cho DB dùng chung (test khác và máy dev).
    restored = load_artifacts(
        conn,
        documents_path=DOCS_FILE,
        provisions_path=PROVS_FILE,
        relations_path=RELS_FILE,
    )
    assert restored == EXPECTED


def test_provision_by_id(loaded):
    conn, _ = loaded
    row = provision_by_id(conn, "168/2024/NĐ-CP:Điều6.Khoản1")
    assert row["doc_id"] == "168/2024/NĐ-CP"
    assert row["address"] == "Khoản 1"
    assert row["text"].startswith("1. Phạt tiền từ 400.000 đồng đến 600.000 đồng")
    assert row["status"] == "con_hieu_luc"
    assert provision_by_id(conn, "không/tồn-tại:Điều1") is None


def test_children_of_provision(loaded):
    conn, _ = loaded
    kids = children_of(conn, "168/2024/NĐ-CP:Điều6.Khoản1")
    assert [k["id"] for k in kids] == [
        "168/2024/NĐ-CP:Điều6.Khoản1.Điểma",
        "168/2024/NĐ-CP:Điều6.Khoản1.Điểmb",
        "168/2024/NĐ-CP:Điều6.Khoản1.Điểmc",
        "168/2024/NĐ-CP:Điều6.Khoản1.Điểmd",
        "168/2024/NĐ-CP:Điều6.Khoản1.Điểmđ",
    ]
    assert all(k["parent"] == "168/2024/NĐ-CP:Điều6.Khoản1" for k in kids)


def test_relations_both_directions_with_part_id(loaded):
    conn, _ = loaded
    pid = "58/VBHN-BXD@2026-07-02#p1:Điều23.Khoản5"
    rows = relations_of(conn, pid)
    assert rows
    reverse = [r for r in rows if r["direction"] == "reverse"]
    assert {(r["source_id"], r["target_id"]) for r in reverse} >= {
        (pid, "218/2026/NĐ-CP:Điều10.Khoản1")
    }
    hit = next(r for r in reverse if r["target_id"] == "218/2026/NĐ-CP:Điều10.Khoản1")
    assert hit["kind"] == "sua_doi"
    # Hàng ngược đảo hai đầu hiển thị (văn bản, không phải ID part).
    assert hit["source_doc"] == "158/2024/NĐ-CP"
    assert hit["target_doc"] == "218/2026/NĐ-CP"
