"""Đối chiếu HTML vbpl ↔ PDF Công báo cho mọi văn bản có đủ hai nguồn (ticket 13).

    uv run python scripts/crosscheck_html_pdf.py
    uv run python scripts/crosscheck_html_pdf.py --doc 168/2024/NĐ-CP
    uv run python scripts/crosscheck_html_pdf.py --out /tmp/t13/crosscheck.md \\
        --json-out /tmp/t13/crosscheck.json --full

Cổng mặc định là **so từng provision theo ID** (ADR-0017 mục 3), so HTML với **từng
part** PDF (part đầu thường là thân, part sau là Phụ lục/biểu mẫu). Văn bản mà parser
PDF không parse được part nào (vùng trích `prov-content`, biểu mẫu Phụ lục, lớp OCR
hỏng, PDF scan không lớp text) được **hạ cổng** xuống so cấp văn bản: tập số Điều +
đa tập con số trên text thô đã lọc nhiễu; lý do hạ ghi trong báo cáo.
"""

import argparse
import json
import sys
from pathlib import Path

from traffic_law_chatbot.corpus import crosscheck


def collect(doc_ids: list[str] | None = None, limit: int | None = 20) -> list[dict]:
    """Chạy cả hai cổng trên mọi cặp nguồn; trả dữ liệu cho báo cáo."""
    results = []
    for pair in crosscheck.discover_pairs():
        if doc_ids and pair.doc_id not in doc_ids:
            continue
        row: dict = {
            "doc_id": pair.doc_id,
            "number": pair.number,
            "html": str(pair.html),
            "pdf": [str(path) for path in pair.pdfs],
            "provision": None,
        }
        units_html = crosscheck.html_units(pair.html.read_text(encoding="utf-8"))
        units_pdf: list[tuple[int, str]] = []
        bad_pages: list[int] = []
        for index, path in enumerate(pair.pdfs, start=1):
            part_id = f"{pair.doc_id}#p{index}" if len(pair.pdfs) > 1 else pair.doc_id
            part_units, part_bad = crosscheck.pdf_units(path, part_id)
            units_pdf.extend(part_units)
            bad_pages.extend(part_bad)
        coarse = crosscheck.compare_coarse(units_html, units_pdf, bad_pages)
        row["coarse"] = _coarse_row(coarse, limit)
        html_nodes, parts = crosscheck.parse_parts(pair)
        row["nodes"] = {
            "html": len(html_nodes),
            "parts": {part.part_id: len(part.nodes) for part in parts},
        }
        ok = [part for part in parts if part.error is None]
        row["errors"] = {part.part_id: part.error for part in parts if part.error}
        if ok:
            comparison = crosscheck.compare_parts(html_nodes, parts)
            row["provision"] = _provision_row(comparison, limit)
        row["downgrade"] = None if ok else "; ".join(
            part.error or "" for part in parts
        )
        results.append(row)
    return results


def _coarse_row(diff: crosscheck.CoarseDiff, limit: int | None) -> dict:
    return {
        "articles_only_html": diff.articles_only_html,
        "articles_only_pdf": diff.articles_only_pdf,
        "numbers_common": diff.numbers_common,
        "numbers_html_total": diff.numbers_html_total,
        "numbers_only_html": _head(diff.numbers_only_html, limit),
        "numbers_only_pdf": _head(diff.numbers_only_pdf, limit),
        "numbers_only_html_count": len(diff.numbers_only_html),
        "numbers_only_pdf_count": len(diff.numbers_only_pdf),
        "contexts": diff.contexts,
        "spaced_digits": diff.spaced_digits,
        "bad_pages": diff.bad_pages,
        "empty_side": diff.empty_side,
    }


def _provision_row(comparison: crosscheck.PartsComparison, limit: int | None) -> dict:
    parts = {}
    for part_id, diff, error in comparison.parts:
        if diff is None:
            parts[part_id] = {"error": error}
            continue
        parts[part_id] = {
            "only_html": len(diff.only_html),
            "only_pdf": len(diff.only_pdf),
            "reclassified": len(diff.reclassified),
            "text_differs": len(diff.text_differs),
            "number_differs": len(diff.number_differs),
        }
    return {
        "primary": comparison.primary,
        "parts": parts,
        "only_html_union": _head(comparison.only_html_union, limit),
        "only_html_union_count": len(comparison.only_html_union),
        "only_pdf_union": _head(comparison.only_pdf_union, limit),
        "only_pdf_union_count": len(comparison.only_pdf_union),
        "reclassified": _head(comparison.reclassified, limit),
        "reclassified_count": len(comparison.reclassified),
        "text_differs": _head(comparison.text_differs, limit),
        "text_differs_count": len(comparison.text_differs),
        "number_differs": _head(comparison.number_differs, limit),
        "number_differs_count": len(comparison.number_differs),
    }


def _head(rows: list, limit: int | None) -> list:
    return rows if limit is None else rows[:limit]


def _short(path: str) -> str:
    return path.split("docs/corpus/sources/")[-1]


def render(rows: list[dict], limit: int | None) -> str:
    lines = ["# Đối chiếu HTML vbpl ↔ PDF (ticket 13)", ""]
    lines.append(
        "Cổng provision: so từng provision theo ID với **từng part** PDF (ADR-0017 "
        "mục 3). Khi không part nào parse được, hạ cổng xuống tập số Điều + đa tập "
        "con số trên text thô."
    )
    lines.append("")
    lines.append(
        "| Văn bản | Cổng | Part | Chỉ HTML (hợp) | Chỉ PDF (hợp) | Phân loại lại "
        "| Khác chữ | Khác số | Điều lệch | Số lệch H/P |"
    )
    lines.append("|---|---|---|---|---|---|---|---|---|---|")
    for row in rows:
        coarse = row["coarse"]
        gate = "provision" if row["provision"] else "hạ"
        prov = row.get("provision") or {}
        counts = (
            (str(prov.get("only_html_union_count", "—")),)
            + tuple(
                str(prov.get(key, "—"))
                for key in (
                    "only_pdf_union_count",
                    "reclassified_count",
                    "text_differs_count",
                    "number_differs_count",
                )
            )
            if prov
            else ("—",) * 5
        )
        lines.append(
            "| {doc} | {gate} | {parts} | {c0} | {c1} | {c2} | {c3} | {c4} "
            "| {al} | {nl} |".format(
                doc=row["doc_id"],
                gate=gate,
                parts=len(row["pdf"]),
                c0=counts[0],
                c1=counts[1],
                c2=counts[2],
                c3=counts[3],
                c4=counts[4],
                al=", ".join(coarse["articles_only_html"] + coarse["articles_only_pdf"])
                or "0",
                nl=f"{coarse['numbers_only_html_count']}/"
                f"{coarse['numbers_only_pdf_count']}",
            )
        )
    lines.append("")
    for row in rows:
        lines += _render_document(row, limit)
    return "\n".join(lines) + "\n"


def _render_document(row: dict, limit: int | None) -> list[str]:
    out = [f"## {row['doc_id']}", ""]
    out.append(f"- HTML: `{_short(row['html'])}`")
    out.append(f"- PDF: {', '.join('`' + _short(p) + '`' for p in row['pdf'])}")
    out.append(
        f"- Node parse: HTML {row['nodes']['html']}; PDF "
        + ", ".join(f"{pid} {count}" for pid, count in row["nodes"]["parts"].items())
    )
    more = "" if limit is None else " (in một phần; dùng `--full` cho đủ)"
    if row["downgrade"]:
        out.append(f"- **Hạ cổng** (không part nào parse được): {row['downgrade']}")
    for part_id, error in row["errors"].items():
        out.append(f"- Part lỗi: `{part_id}` — {error}")
    coarse = row["coarse"]
    if coarse["empty_side"]:
        out.append(
            "- **Không đối chiếu được ở mức chữ**: PDF không có lớp text (scan) "
            "— cần OCR/vision ở ticket riêng."
        )
    out.append(
        f"- Cổng hạ: Điều chỉ HTML {coarse['articles_only_html']}, "
        f"chỉ PDF {coarse['articles_only_pdf']}; "
        f"con số chung {coarse['numbers_common']}/{coarse['numbers_html_total']}, "
        f"chỉ HTML {coarse['numbers_only_html_count']}, "
        f"chỉ PDF {coarse['numbers_only_pdf_count']}{more}"
    )
    if coarse["bad_pages"]:
        out.append(f"- Trang lớp text hỏng: {coarse['bad_pages']}")
    if coarse["spaced_digits"]:
        out.append(
            "- Con số chỉ HTML mà PDF viết tách ký tự (lỗi lớp OCR): "
            f"{coarse['spaced_digits']}"
        )
    _dump(out, "Con số chỉ HTML", coarse["numbers_only_html"])
    _dump(out, "Con số chỉ PDF", coarse["numbers_only_pdf"])
    _dump_context(out, coarse["contexts"], coarse)
    prov = row.get("provision")
    if prov:
        out.append(f"- Part thân (khớp nhiều ID nhất): `{prov['primary']}`")
        for part_id, stats in prov["parts"].items():
            if "error" in stats:
                out.append(f"  - `{part_id}`: lỗi — {stats['error']}")
            else:
                out.append(
                    f"  - `{part_id}`: chỉ HTML {stats['only_html']}, "
                    f"chỉ PDF {stats['only_pdf']}, phân loại lại "
                    f"{stats['reclassified']}, khác chữ {stats['text_differs']}, "
                    f"khác số {stats['number_differs']}"
                )
        _dump(out, "Provision HTML không có ở part nào", prov["only_html_union"])
        _dump(out, "Provision chỉ PDF (kèm part)", prov["only_pdf_union"])
        _dump(out, "Provision khác chữ (part thân)", prov["text_differs"])
        _dump(out, "Provision khác số (part thân)", prov["number_differs"])
        _dump(out, "Phân loại lại (chữ có ở nguồn kia)", prov["reclassified"])
    out.append("")
    return out


def _dump(out: list[str], title: str, rows: list) -> None:
    if not rows:
        return
    out.append(f"- {title}: {len(rows)}")
    for entry in rows:
        out.append(f"  - {entry}")
    out.append("")


def _dump_context(out: list[str], contexts: dict, coarse: dict) -> None:
    tokens = [t for t, _ in coarse["numbers_only_html"]] + [
        t for t, _ in coarse["numbers_only_pdf"]
    ]
    shown = [t for t in tokens if contexts.get(t)]
    if not shown:
        return
    out.append("- Ngữ cảnh con số lệch (tối đa 3 lần xuất hiện đầu mỗi số):")
    for token in shown:
        out.append(f"  - `{token}`")
        for occurrence in contexts[token]:
            out.append(f"    - {occurrence}")
    out.append("")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--doc", action="append", default=[], help="chỉ chạy văn bản này"
    )
    parser.add_argument("--out", type=Path, help="ghi markdown (mặc định stdout)")
    parser.add_argument("--json-out", type=Path, help="ghi JSON đầy đủ")
    parser.add_argument(
        "--full", action="store_true", help="in mọi khác biệt, không cắt"
    )
    args = parser.parse_args()
    limit = None if args.full else 20
    rows = collect(args.doc or None, limit)
    markdown = render(rows, limit)
    if args.out:
        args.out.write_text(markdown, encoding="utf-8")
        print(f"đã ghi {args.out} ({len(rows)} văn bản)", file=sys.stderr)
    else:
        sys.stdout.write(markdown)
    if args.json_out:
        args.json_out.write_text(
            json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8"
        )
        print(f"đã ghi {args.json_out}", file=sys.stderr)


if __name__ == "__main__":
    main()
