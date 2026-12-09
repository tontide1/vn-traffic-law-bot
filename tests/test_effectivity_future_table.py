"""Bảng hiệu lực tương lai (`docs/corpus/effectivity_future.toml`, ticket P3-14).

Kiểm hợp đồng dữ liệu của bảng: mỗi dòng có provision tồn tại trong Bản corpus chốt
và **chưa bị bãi bỏ**, ngày hiệu lực đọc được, và câu nêu ngày nằm **nguyên văn**
trong chữ của provision nguồn. Không kiểm nghĩa pháp lý (việc đó thuộc chủ dự án).
"""

import json
import re
import tomllib
import unicodedata
from collections import Counter
from datetime import date
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
TABLE = REPO / "docs" / "corpus" / "effectivity_future.toml"
PROVISIONS = REPO / "docs" / "corpus" / "artifacts" / "provisions.jsonl"
if not PROVISIONS.exists():
    pytest.skip(
        "docs/corpus/artifacts không nằm trong repo (xem README mục Dữ liệu corpus)",
        allow_module_level=True,
    )


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", text)).strip()


ROWS = tomllib.loads(TABLE.read_text(encoding="utf-8"))["rows"]
PROVISION_BY_ID = {}
DOC_IDS = set()
for line in PROVISIONS.read_text(encoding="utf-8").splitlines():
    row = json.loads(line)
    if row["id"]:
        PROVISION_BY_ID[row["id"]] = row
    DOC_IDS.add(row["doc_id"])
# Ngày mint Bản corpus (tiền tố mã `YYYY-MM-DD@…`): mốc để coi một ngày là tương lai.
CORPUS_DATE = date.fromisoformat(next(iter(PROVISION_BY_ID.values()))["corpus"][:10])


@pytest.mark.parametrize("row", ROWS, ids=lambda r: r["provision_id"])
def test_row_fields_are_well_formed(row):
    assert row["provision_id"]
    assert date.fromisoformat(row["effective_from"])  # ISO, đọc được
    assert row["source_doc"].strip()
    assert row["source_quote"].strip()
    assert row["note"].strip()


@pytest.mark.parametrize("row", ROWS, ids=lambda r: r["provision_id"])
def test_provision_exists_and_is_not_repealed(row):
    provision = PROVISION_BY_ID[row["provision_id"]]
    assert provision["status"] != "bi_bai_bo"
    # `source_doc`: văn bản nêu/gốc của câu nêu ngày (với VBHN có thể là văn bản sửa
    # đổi đã bổ sung điều khoản đó), luôn là một văn bản của Bản corpus.
    assert row["source_doc"] in DOC_IDS


@pytest.mark.parametrize("row", ROWS, ids=lambda r: r["provision_id"])
def test_source_quote_is_verbatim_in_provision_text(row):
    text = _norm(PROVISION_BY_ID[row["provision_id"]]["text"])
    assert _norm(row["source_quote"]) in text, row["source_quote"]


@pytest.mark.parametrize("row", ROWS, ids=lambda r: r["provision_id"])
def test_effective_from_is_after_corpus_mint(row):
    assert date.fromisoformat(row["effective_from"]) > CORPUS_DATE, row["provision_id"]


def test_table_is_not_empty_and_ids_unique():
    assert ROWS
    counts = Counter(row["provision_id"] for row in ROWS)
    assert all(n == 1 for n in counts.values()), counts
