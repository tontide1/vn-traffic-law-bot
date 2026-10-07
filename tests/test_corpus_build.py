"""Test dựng corpus cho đơn vị 168 (ticket 10): provisions.jsonl + markdown xem.

Artifact là sản phẩm dựng được (không commit ở ticket này; ticket 11 mới commit
cho 16 văn bản HTML). Cổng ở đây: tái lập byte-identical, ID không trùng, metadata
Chương/Mục gắn đúng, markdown sinh từ chính JSONL.
"""

from datetime import date
from pathlib import Path

from traffic_law_chatbot.corpus import build, registry

BUILT_AT = date(2026, 10, 7)
COMMIT = "deadbeefcafe"
CODE = "2026-10-07@deadbeefcafe"


def _rows() -> list[dict]:
    return build.build_rows(build.nd168_document(), built_at=BUILT_AT, commit=COMMIT)


def test_rows_cover_every_node_with_corpus_code():
    rows = _rows()
    assert len(rows) == 1340
    assert {row["corpus"] for row in rows} == {CODE}
    assert all(row["doc_id"] == "168/2024/NĐ-CP" for row in rows)
    ids = [row["id"] for row in rows if row["id"]]
    assert len(ids) == 1296
    assert len(set(ids)) == len(ids)
    assert [row["order"] for row in rows] == list(range(len(rows)))


def test_chapter_section_metadata_attached_to_every_row():
    rows = {row["id"]: row for row in _rows() if row["id"]}
    dieu6 = rows["168/2024/NĐ-CP:Điều6"]
    assert dieu6["chapter"] == "Chương II"
    assert dieu6["chapter_title"].startswith("HÀNH VI VI PHẠM, HÌNH THỨC")
    assert dieu6["section"] == "Mục 1"
    assert dieu6["section_title"] == "VI PHẠM QUY TẮC GIAO THÔNG ĐƯỜNG BỘ"
    dieu55 = rows["168/2024/NĐ-CP:Điều55"]
    assert dieu55["chapter"] == "Chương IV"
    assert dieu55["section"] is None


def test_unnumbered_rows_keep_parent_and_null_id():
    rows = _rows()
    content = [
        row
        for row in rows
        if row["parent"] == "168/2024/NĐ-CP:Điều55" and row["kind"] == "content"
    ]
    assert len(content) == 1
    assert content[0]["id"] is None
    assert content[0]["text"].startswith("Các Bộ trưởng, Thủ trưởng cơ quan ngang bộ")


def test_two_builds_are_byte_identical(tmp_path: Path):
    doc = build.nd168_document()
    first = build.build_document(
        doc, out_dir=tmp_path / "a", built_at=BUILT_AT, commit=COMMIT
    )
    second = build.build_document(
        doc, out_dir=tmp_path / "b", built_at=BUILT_AT, commit=COMMIT
    )
    assert first["provisions"].read_bytes() == second["provisions"].read_bytes()
    assert first["markdown"].read_bytes() == second["markdown"].read_bytes()
    assert first["log"].read_bytes() == second["log"].read_bytes()


def test_markdown_view_has_id_per_provision(tmp_path: Path):
    files = build.build_document(
        build.nd168_document(), out_dir=tmp_path, built_at=BUILT_AT, commit=COMMIT
    )
    text = files["markdown"].read_text(encoding="utf-8")
    assert text.startswith("# Nghị định 168/2024/NĐ-CP")
    assert CODE in text
    assert "`168/2024/NĐ-CP:Điều6.Khoản1`" in text
    assert "Phạt tiền từ 400.000 đồng đến 600.000 đồng" in text
    rows = build.read_jsonl(files["provisions"])
    assert len(rows) == 1340
    # mọi provision có ID đều là một mục markdown (thụt theo độ sâu cây)
    bullets = [
        line.lstrip() for line in text.splitlines() if line.lstrip().startswith("- ")
    ]
    assert len(bullets) == 1340 - 12  # 12 node chapter/section là tiêu đề markdown
    assert sum(1 for line in bullets if "`" in line) == 1296


def test_two_build_identifiers_do_not_depend_on_out_dir(tmp_path: Path):
    """Mã Bản corpus chỉ phụ thuộc ngày build + commit (không phụ thuộc thư mục
    hay thời điểm gọi)."""
    assert build.corpus_code(BUILT_AT, COMMIT) == CODE
    assert build.corpus_code(BUILT_AT, COMMIT + "0123456789") == CODE


def test_nd168_registry_document_is_the_one_used():
    docs = [d for unit in registry.load_registry() for d in unit.documents if d.index]
    assert [d.doc_id for d in docs] == ["168/2024/NĐ-CP"]
    assert build.nd168_document().source == docs[0].source
