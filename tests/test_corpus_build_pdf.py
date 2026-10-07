"""Nối parser PDF vào bộ dựng (wave 1A): nhánh `vbpl_pdf` của `build._parse`.

Đỏ-trước-xanh-sau: part id đúng cho 4 part của 51/2024 và 2 part của 58,
đơn vị một nguồn giữ doc_id trần, mọi `id` bắt đầu bằng doc_id của part, và
trong `provisions.jsonl` mọi hàng của 58 có `doc_id` gốc trong khi `id` mang
hậu tố part (để `_PAGE_ERRATA` tra được theo part và join `documents.jsonl`
không lọt part id vào `doc_id`).
"""

import functools
from datetime import date

from traffic_law_chatbot.corpus import build, registry

BUILT_AT = date(2026, 10, 7)
COMMIT = "deadbeefcafe"

DOCS = {d.doc_id: d for d in registry.load_documents()}

D58 = "58/VBHN-BXD@2026-07-02"
D51 = "51/2024/TT-BGTVT"
D74 = "74/2026/VBHN-TT-BXD@2026-09-15"
D49 = "49/VBHN-VPQH@2026-03-17"


@functools.lru_cache(maxsize=None)
def _rows(doc_id: str) -> tuple:
    return tuple(build.build_rows(DOCS[doc_id], built_at=BUILT_AT, commit=COMMIT))


@functools.lru_cache(maxsize=None)
def _parsed(doc_id: str) -> tuple:
    log: list = []
    return tuple(build._parse(DOCS[doc_id], log)), tuple(log)


def _part_prefixes(doc_id: str, rows) -> set:
    return {
        row["id"].split(":")[0]
        for row in rows
        if row["id"] is not None and row["id"].startswith(doc_id + "#")
    }


def test_single_source_keeps_bare_doc_id():
    """Một nguồn → doc_id trần (74 chỉ có một PDF 9 trang)."""
    rows = _rows(D74)
    assert rows
    assert {row["doc_id"] for row in rows} == {D74}
    ids = [row["id"] for row in rows if row["id"]]
    assert ids
    assert all(i.startswith(D74 + ":") for i in ids)
    assert not _part_prefixes(D74, rows)


def test_single_source_49_keeps_bare_doc_id_with_errata_page():
    """49 một nguồn, trang 66 từ errata vẫn mang doc_id trần."""
    rows = _rows(D49)
    assert {row["doc_id"] for row in rows} == {D49}
    by_id = {row["id"]: row for row in rows if row["id"]}
    assert f"{D49}:Điều86.Khoản1" in by_id
    assert all(row["id"] is None or row["id"].startswith(D49 + ":") for row in rows)


def test_58_two_parts_share_root_doc_id():
    """58 có 2 part: `id` mang hậu tố part, `doc_id` giữ gốc.

    p2 toàn Phụ lục mẫu/biểu nên không có provision mang ID (chỉ p1 có);
    sự hiện diện của p2 chứng bằng nhật ký parse mang doc_id part.
    """
    rows = _rows(D58)
    assert rows
    assert {row["doc_id"] for row in rows} == {D58}
    assert _part_prefixes(D58, rows) == {D58 + "#p1"}
    assert all(row["id"] is None or row["id"].startswith(D58 + "#p") for row in rows)
    _, log = _parsed(D58)
    assert {D58 + "#p1", D58 + "#p2"} <= {e["doc_id"] for e in log}


def test_51_four_parts_parse_in_source_order():
    """51 có 4 part theo đúng thứ tự `sources`; p1 có Điều, p2–p4 annex."""
    nodes, log = _parsed(D51)
    assert nodes
    part_ids = [entry["doc_id"] for entry in log if entry.get("doc_id")]
    for part in ("#p1", "#p2", "#p3", "#p4"):
        assert any(D51 + part == pid for pid in part_ids), part
    p1_ids = [n["id"] for n in nodes if n.get("id", "").startswith(D51 + "#p1:")]
    assert p1_ids
    assert all(n["id"].startswith(D51 + "#p") for n in nodes if n.get("id"))


def test_58_provisions_file_keeps_root_doc_id(tmp_path):
    """Trong `provisions.jsonl` của 58: `doc_id` gốc, `id` theo part."""
    files = build.build_document(
        DOCS[D58], out_dir=tmp_path, built_at=BUILT_AT, commit=COMMIT
    )
    rows = build.read_jsonl(files["provisions"])
    assert rows
    assert {row["doc_id"] for row in rows} == {D58}
    prefixes = {row["id"].split(":")[0] for row in rows if row["id"] is not None}
    assert prefixes == {D58 + "#p1"}  # p2 annex-only, không có ID (xem test trên)


def test_expected_pages_comes_from_pdfinfo_alive(monkeypatch):
    """Cổng số trang lấy từ `pdfinfo` lúc parse: khai sai là nổ."""

    def fake_pdfinfo(*args, **kwargs):
        class Out:
            stdout = "Pages:           1\n"

        return Out()

    monkeypatch.setattr(build.subprocess, "run", fake_pdfinfo)
    try:
        build.build_rows(DOCS[D74], built_at=BUILT_AT, commit=COMMIT)
    except ValueError as exc:
        assert "trang" in str(exc)
    else:
        raise AssertionError("số trang pdfinfo sai mà không nổ")
