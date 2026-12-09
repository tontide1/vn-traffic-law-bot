"""Bảng chuẩn hoá truy vấn (`docs/corpus/query_normalization.toml`, ticket P3-04).

Kiểm hợp đồng dữ liệu của bảng: mỗi dòng có nguồn tồn tại và còn hiệu lực, cụm luật
nằm nguyên văn trong chữ của ít nhất một nguồn. Không kiểm nghĩa pháp lý (việc đó
thuộc chủ dự án khi duyệt từng dòng).
"""

import json
import re
import tomllib
import unicodedata
from collections import Counter
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
TABLE = REPO / "docs" / "corpus" / "query_normalization.toml"
PROVISIONS = REPO / "docs" / "corpus" / "artifacts" / "provisions.jsonl"
if not PROVISIONS.exists():
    pytest.skip(
        "docs/corpus/artifacts không nằm trong repo (xem README mục Dữ liệu corpus)",
        allow_module_level=True,
    )
GROUPS = {"viet_tat", "zero_hit", "loai_xe"}
STATUSES = {"đề xuất", "đã duyệt", "loại"}
MAX_LEGAL_WORDS = 6


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", text)).casefold().strip()


ROWS = tomllib.loads(TABLE.read_text(encoding="utf-8"))["rows"]
PROVISION_BY_ID = {}
for line in PROVISIONS.read_text(encoding="utf-8").splitlines():
    row = json.loads(line)
    if row["id"]:
        PROVISION_BY_ID[row["id"]] = row


@pytest.mark.parametrize("row", ROWS, ids=lambda r: r["surface"])
def test_row_fields_are_well_formed(row):
    assert row["surface"] and row["surface"] == row["surface"].lower()
    assert row["legal"].strip()
    assert len(row["legal"].split()) <= MAX_LEGAL_WORDS
    assert row["group"] in GROUPS
    assert row["status"] in STATUSES
    assert isinstance(row["ambiguous"], bool)
    assert row["note"].strip()


@pytest.mark.parametrize("row", ROWS, ids=lambda r: r["surface"])
def test_sources_exist_and_are_in_force(row):
    assert row["sources"]
    for provision_id in row["sources"]:
        assert provision_id in PROVISION_BY_ID, provision_id
        assert PROVISION_BY_ID[provision_id]["status"] != "bi_bai_bo", provision_id


@pytest.mark.parametrize("row", ROWS, ids=lambda r: r["surface"])
def test_legal_phrase_is_verbatim_in_a_source(row):
    legal = _norm(row["legal"])
    assert any(
        legal in _norm(PROVISION_BY_ID[pid]["text"]) for pid in row["sources"]
    ), row["legal"]


def test_surfaces_are_unique():
    counts = Counter(row["surface"] for row in ROWS)
    assert all(n == 1 for n in counts.values()), counts


def test_xe_may_does_not_map_to_xe_may_chuyen_dung():
    (row,) = [r for r in ROWS if r["surface"] == "xe máy"]
    assert "chuyên dùng" not in _norm(row["legal"])


def test_loader_chi_tra_dong_da_duyet_cua_bang_that():
    """Chủ sở hữu **nội dung bảng thật**: loader trả đúng tập dòng `đã duyệt`.

    Ticket P3-16: bước S3b chỉ áp dòng `status = "đã duyệt"`; `đề xuất` và `loại`
    vô hiệu (test của bộ truy hồi kiểm phần "vô hiệu"). Tập dòng đã duyệt **suy từ
    tệp** — chủ dự án duyệt thêm dòng chỉ cần đổi `status`, không phải sửa test;
    và không ghim tên dòng ở hai nơi.
    """
    from traffic_law_chatbot.retrieval.retriever import load_query_normalization

    approved = [row for row in ROWS if row["status"] == "đã duyệt"]
    assert approved, "bảng chuẩn hoá phải có ít nhất một dòng đã duyệt"
    assert load_query_normalization(TABLE) == [
        {"surface": row["surface"], "legal": row["legal"]} for row in approved
    ]
