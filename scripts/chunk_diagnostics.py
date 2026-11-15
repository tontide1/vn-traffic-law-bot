"""Ba chẩn đoán biên của ADR-0029 §4 trên **một** artifact chunk (P10-08a).

Bảng chẩn đoán 12 cấu hình của ADR-0033 §4 cần đúng ba phép đếm đã đăng ký
(`cat_provision`, `missing_lead_in`, `money_kept`). Phép đếm **không** viết lại ở đây:
script nạp `scripts/build_window_artifacts.py` và gọi đúng hàm đã sinh ra
`report.json` của từng arm. Vì vậy arm nào report không có hàng đó (A1, A9, A10)
vẫn ra số bằng cùng một luật đếm, không chép tay từ chỗ khác.

    uv run python scripts/chunk_diagnostics.py --artifacts docs/corpus/artifacts  # A0
    uv run python scripts/chunk_diagnostics.py --artifacts artifacts/p6-a1 --json
    uv run python scripts/chunk_diagnostics.py --artifacts artifacts/p10-strategy/A8

Kiểu chunk được **suy từ tệp**, không từ tên arm: có `provision_spans` ⇒ cửa sổ
(`_diagnose_windows`); thêm `parent_id` ⇒ lá A8 (cộng Parent-Child Coverage); còn lại
⇒ cây provision (`_diagnose_a0`, dùng cho A0/A1/A9). Guard: `provisions.jsonl` phải
đúng sha256 bản `2026-10-08@bfc575b04422` (bất biến ADR-0033 §5) — sai thì abort,
không in số.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

from traffic_law_chatbot.corpus import build

__all__ = ["diagnose", "main", "style_of"]

REPO_ROOT = Path(__file__).resolve().parents[1]
CHUNKS_FILENAME = "chunks.jsonl"


def _load_window_builder():
    """Nạp `scripts/build_window_artifacts.py` (cùng cách `build_a1_artifact.py`)."""
    path = Path(__file__).with_name("build_window_artifacts.py")
    spec = importlib.util.spec_from_file_location("build_window_artifacts", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


_WINDOWS = _load_window_builder()


def style_of(chunks: list[dict]) -> str:
    """Kiểu chunk theo khoá có trong tệp — sai kiểu thì chẩn đoán sai đơn vị."""
    if not chunks:
        raise SystemExit(f"ABORT: {CHUNKS_FILENAME} rỗng, không có gì để chẩn đoán")
    first = chunks[0]
    if "provision_spans" in first:
        return "leaves" if "parent_id" in first else "windows"
    if "provision_id" in first:
        return "tree"
    raise SystemExit(
        f"ABORT: chunk không có `provision_spans` lẫn `provision_id` "
        f"(khoá: {sorted(first)}) — không biết áp phép đếm nào"
    )


def diagnose(artifacts: Path) -> dict[str, Any]:
    """Ba chẩn đoán biên của artifact trong `artifacts` (+ Parent-Child nếu là A8)."""
    _WINDOWS.verify_provisions(artifacts / "provisions.jsonl")
    rows = build.read_jsonl(artifacts / "provisions.jsonl")
    documents = {
        row["doc_id"]: row for row in build.read_jsonl(artifacts / "documents.jsonl")
    }
    chunks, corpus_code = _WINDOWS.read_chunks(artifacts / CHUNKS_FILENAME)
    if corpus_code != _WINDOWS.CORPUS_CODE:
        raise SystemExit(
            f"ABORT: {artifacts / CHUNKS_FILENAME} mang mã Bản corpus "
            f"{corpus_code!r} != {_WINDOWS.CORPUS_CODE!r}"
        )
    style = style_of(chunks)
    prepared = _WINDOWS.build_corpus(rows, documents)
    if style == "tree":
        counts = _WINDOWS._diagnose_a0(chunks, prepared)
    else:
        counts = _WINDOWS._diagnose_windows(chunks, prepared)
        if style == "leaves":
            counts |= _WINDOWS._diagnose_leaves(chunks, prepared)
    return {
        "artifacts": str(artifacts),
        "style": style,
        "chunks": len(chunks),
        "corpus": corpus_code,
        "provisions_sha256": _WINDOWS.sha256_file(artifacts / "provisions.jsonl"),
        **counts,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--artifacts",
        type=Path,
        required=True,
        help="thư mục artifact của **một** cấu hình (provisions/documents/chunks)",
    )
    parser.add_argument("--arm", default="", help="nhãn in ra (mặc định: tên thư mục)")
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)

    data = diagnose(args.artifacts)
    arm = args.arm or args.artifacts.name
    if args.as_json:
        print(json.dumps({"arm": arm, **data}, ensure_ascii=False, indent=2))
        return 0
    ratio = data["money_kept"] / data["money_total"] if data["money_total"] else 0.0
    print(
        f"{arm}: {data['chunks']} chunk ({data['style']}) · "
        f"cat_provision={data['cat_provision']:.6f} · "
        f"missing_lead_in={data['missing_lead_in']:.6f} · "
        f"money_kept={data['money_kept']}/{data['money_total']} ({ratio:.4f})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
