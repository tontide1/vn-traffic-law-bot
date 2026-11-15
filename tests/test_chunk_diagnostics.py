"""Hợp đồng `scripts/chunk_diagnostics.py`: ba chẩn đoán biên của ADR-0029 §4.

Test ở biên CLI (`main([...])`, đọc stdout/JSON). Hợp đồng cần canh là **luật đếm**:
số tính lại trên artifact đã commit phải trùng số đã công bố (P6-02), nếu không thì
bảng 12 hàng của P10-08a đọc bằng một phép đếm khác mà không ai biết. Test thứ hai
canh cửa thoát: chunk không nhận ra kiểu ⇒ abort, **không** in số.
"""

from __future__ import annotations

import importlib.util
import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
COMMITTED = ROOT / "docs" / "corpus" / "artifacts"


def _module():
    path = ROOT / "scripts" / "chunk_diagnostics.py"
    spec = importlib.util.spec_from_file_location("chunk_diagnostics", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["chunk_diagnostics"] = module
    spec.loader.exec_module(module)
    return module


def test_a0_committed_artifact_reproduces_published_counts(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A0 trên artifact đã commit = đúng số P6-02 (`607/607`, `0,003448`, `0`)."""
    module = _module()
    assert module.main(["--artifacts", str(COMMITTED), "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["style"] == "tree"
    assert data["chunks"] == 3190
    assert data["cat_provision"] == 0.003448
    assert data["missing_lead_in"] == 0.0
    assert (data["money_kept"], data["money_total"]) == (607, 607)
    assert data["corpus"] == "2026-10-08@bfc575b04422"


def test_unknown_chunk_shape_aborts_before_counting(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Kiểu chunk lạ ⇒ abort kèm khoá đã thấy, không in số của phép đếm sai."""
    for name in ("provisions.jsonl", "documents.jsonl"):
        os.symlink(COMMITTED / name, tmp_path / name)
    (tmp_path / "chunks.jsonl").write_text(
        json.dumps(
            {
                "chunk_id": "x:w0-1",
                "text": "a",
                "corpus": "2026-10-08@bfc575b04422",
            },
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    module = _module()
    with pytest.raises(SystemExit) as error:
        module.main(["--artifacts", str(tmp_path)])
    assert "ABORT" in str(error.value)
    assert "chunk_id" in str(error.value)
    assert capsys.readouterr().out == ""
