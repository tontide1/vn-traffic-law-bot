"""Hợp đồng `scripts/compare_arms.py`: ghép Δ theo câu + chặn mẫu số lệch.

Test ở biên CLI (main) thay vì từng hàm: thứ cần đúng là bảng in ra và mã thoát.
"""

from __future__ import annotations

import importlib.util
import json
import sys


def _module():
    spec = importlib.util.spec_from_file_location(
        "compare_arms", "scripts/compare_arms.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules["compare_arms"] = module
    spec.loader.exec_module(module)
    return module


def _run(path, scores, *, k, key, gold_tuples=3):
    payload = {
        "k": [k],
        "configs": {"b2": f"N={k} hash=fake"},
        "questions_scored": len(scores),
        "gold_tuples": gold_tuples,
        "unique_gold_provisions": 2,
        "per_question": {"b2": {q: {key: v} for q, v in scores.items()}},
    }
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return str(path)


def test_cli_bao_chenh_lech_va_ci_theo_cau(tmp_path, capsys):
    """`--recall-at-k` in recall của k lớn nhất mỗi tệp dưới tên chung `recall@k_arm`,
    Δ ghép theo câu và mẫu số in ra."""
    a0 = _run(
        tmp_path / "a0.json",
        {"1": 0.0, "2": 0.5, "3": 0.0, "4": 1.0},
        k=12,
        key="recall@12",
    )
    a3 = _run(
        tmp_path / "a3.json",
        {"1": 1.0, "2": 1.0, "3": 0.5, "4": 1.0},
        k=5,
        key="recall@5",
    )
    assert (
        _module().main(
            [f"A0={a0}", f"A3={a3}", "--recall-at-k", "--metric", "recall@k_arm"]
        )
        == 0
    )
    printed = capsys.readouterr().out
    assert "mẫu số: A0=4 câu / 3 gold tuple / 2 provision" in printed
    assert "k: A0=[12], A3=[5]" in printed
    # Bốn câu lệch 1,0/0,5/0,5/0 ⇒ Δ trung bình 0,5 và CI 95% nằm trên 0.
    assert "Δ=+0.5000" in printed and "CI 95% [+0." in printed


def test_cli_tu_choi_khi_mau_so_lech(tmp_path, capsys):
    a0 = _run(tmp_path / "a0.json", {"1": 0.0, "2": 1.0}, k=10, key="recall@10")
    a1 = _run(
        tmp_path / "a1.json",
        {"1": 1.0, "2": 1.0},
        k=10,
        key="recall@10",
        gold_tuples=4,
    )
    assert _module().main([f"A0={a0}", f"A1={a1}", "--metric", "recall@10"]) == 1
    assert "mẫu số lệch (gold_tuples)" in capsys.readouterr().err
