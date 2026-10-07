"""Registry tối thiểu (ticket 10): đọc được bằng `tomllib`, khớp dữ liệu đã duyệt.

Registry là dữ liệu do người duy trì (`docs/corpus/units.toml`), không phải file
sinh ra. Ticket 11 mở rộng ra 16 văn bản HTML; ticket này chỉ cần đơn vị 168.
"""

import tomllib
from pathlib import Path

from traffic_law_chatbot.corpus import registry as reg

REPO = Path(__file__).resolve().parent.parent
CANDIDATES = REPO / "docs" / "corpus" / "candidates.md"


def test_registry_readable_and_nd168_declared():
    """Đọc bằng thư viện chuẩn; đơn vị 168 khai báo đủ nguồn → số hiệu → loại →
    ngày → hiệu lực → cờ index."""
    units = reg.load_registry()
    nd168 = next(u for u in units if u.id == "nd168")
    assert len(nd168.documents) == 1
    doc = nd168.documents[0]
    assert doc.doc_id == "168/2024/NĐ-CP"
    assert doc.parser == "vbpl_html"
    assert doc.kind == "Nghị định"
    assert doc.issued.isoformat() == "2024-12-26"
    assert doc.effective.isoformat() == "2025-01-01"
    assert doc.index is True
    assert doc.label == "Nghị định 168/2024/NĐ-CP"


def test_registry_file_is_parsed_by_tomllib_directly():
    """Không có cú pháp riêng: `tomllib` đọc thẳng file, không cần loader."""
    data = tomllib.loads(reg.registry_path().read_text(encoding="utf-8"))
    assert data["version"] == 1
    assert data["unit"][0]["id"] == "nd168"
    assert data["unit"][0]["document"][0]["doc_id"] == "168/2024/NĐ-CP"


def test_declared_sources_exist():
    """Mọi nguồn khai báo phải có thật trong `docs/corpus/sources/`."""
    for unit in reg.load_registry():
        for doc in unit.documents:
            assert doc.source.exists(), doc.source
            assert doc.source.parent == reg.sources_dir()


def test_nd168_is_marked_verified_in_candidates_md():
    """Đối chiếu với bản người duyệt: hàng 168/2024/NĐ-CP trong bảng "Đơn vị index
    v1" phải là ✅ (không ❌). Bảng "Định dạng lấy văn bản" cũng có hàng bắt đầu
    bằng số hiệu nên lọc theo số ô (bảng đơn vị có ≥ 4 cột)."""
    rows = [
        line
        for line in CANDIDATES.read_text(encoding="utf-8").splitlines()
        if line.startswith("| 168/2024/NĐ-CP ") and line.count("|") >= 5
    ]
    assert len(rows) == 1
    assert "✅" in rows[0]
    assert "❌" not in rows[0]


def test_load_registry_is_cached_and_stable():
    """Hai lần gọi cho cùng dữ liệu (dùng cho build tất định)."""
    assert reg.load_registry() == reg.load_registry()
