"""Trích bảng biểu trong văn bản corpus bằng model vision (ticket P1-08).

Một "unit" = toàn bộ các trang mà một bảng vắt qua; gửi cả unit trong một lượt
gọi để model gộp được tiêu đề cột/tên bảng từ trang đầu (đã kiểm chứng ở pilot:
tách trang làm mất header, gộp trang thì không).

Artifact sinh ra (`docs/corpus/extracted/*.md`) mang nhãn `kind: annex_extracted`
kèm `extracted_by`, `source_pages`, prompt nguyên văn và kết quả kiểm tự động —
KHÔNG phải provision gốc, không được trích dẫn như nguyên văn.

CLI:
    uv run python -m traffic_law_chatbot.corpus.vision_extract \\
        --pdf docs/corpus/sources/74-VBHN-TT-BXD.congbao.pdf \\
        --doc-id 74/2026/VBHN-TT-BXD --title "Bảng 1+2 - Điều 6" --pages 4-5
    # đóng gói lại artifact từ output đã có sẵn (không gọi model):
    ... --raw /tmp/p1-08-pilot/out-74-vbhn-4and5.md
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

__all__ = ["PROMPT", "MODEL", "VARIANT", "check_numbers", "build_artifact", "extract"]

MODEL = "opencode-go/muse-spark-1.3-contributor"
VARIANT = "xhigh"

# Prompt nguyên văn, chép vào artifact + manifest để tái tạo (ticket P1-08).
# Ghi thành các literal ngắn để giữ đúng 88 cột của ruff; giá trị chuỗi không đổi.
PROMPT = (
    "Anh la cac trang lien tiep (theo thu tu) cua Cong bao Viet Nam (PDF render), chua "
    "MOT bang bi vat qua nhieu trang.\n"
    "Hay trich NGUYEN VAN bang do thanh MOT Markdown table duy nhat: gop tieu de "
    "cot tu trang dau; giu dung tung so lieu va thu tu hang; khong suy dien, "
    "khong bia, khong bo hang; o nao khong doc duoc thi ghi [?]; bo qua "
    "header/footer Cong bao va moi van ban khong thuoc bang.\n"
    "Xuat: (1) ten bang/dieu neu co, (2) bang Markdown. Khong them van ban nao khac."
)

_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
_NUM_RE = re.compile(r"\d+(?:[.,]\d+)*")
# Dòng đầu do CLI opencode in ra ("> build · <model>"), không thuộc nội dung trích.
_CLI_NOISE_RE = re.compile(r"^>\s*build\s*·.*$", re.M)


def norm_number(token: str) -> str:
    """Chuẩn hoá số để so khớp: 1.050 -> 1050, 3,5 -> 3.5."""
    token = token.strip()
    if re.fullmatch(r"\d{1,3}(\.\d{3})+", token):  # phân cách nghìn kiểu VN
        return token.replace(".", "")
    return token.replace(",", ".")


def check_numbers(extracted: str, source_text: str) -> list[str]:
    """Số trong bản trích nhưng KHÔNG có trong text layer nguồn (nghi bịa/sai).

    Trả về danh sách token thiếu (rỗng = khớp hết).
    """
    have = {norm_number(m.group()) for m in _NUM_RE.finditer(source_text)}
    missing = []
    for m in _NUM_RE.finditer(extracted):
        token = norm_number(m.group())
        if token not in have and token not in missing:
            missing.append(token)
    return missing


def _pages_text(pdf: Path, first: int, last: int) -> str:
    out = subprocess.run(
        ["pdftotext", "-f", str(first), "-l", str(last), "-layout", str(pdf), "-"],
        capture_output=True,
        text=True,
        check=True,
    )
    return out.stdout


def _render(pdf: Path, first: int, last: int, dest: Path) -> list[Path]:
    dest.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "pdftoppm",
            "-r",
            "150",
            "-f",
            str(first),
            "-l",
            str(last),
            "-png",
            str(pdf),
            str(dest / "page"),
        ],
        check=True,
    )
    return sorted(dest.glob("page-*.png"))


def build_artifact(
    *,
    doc_id: str,
    title: str,
    source: Path,
    pages: tuple[int, int],
    body: str,
    missing: list[str],
    when: dt.date,
    raw_path: Path | None = None,
    extra_prompt: str | None = None,
) -> str:
    """Ghép artifact markdown: metadata + prompt + bản trích + kết quả kiểm."""
    first, last = pages
    page_span = f"{first}" if first == last else f"{first}-{last}"
    status = "pass" if not missing else "needs-review"
    lines = [
        "---",
        "kind: annex_extracted",
        f'doc_id: "{doc_id}"',
        f"title: {title}",
        f"source: {source.as_posix()}",
        f"source_pages: {first}" if first == last else f"source_pages: {first}-{last}",
        f"extracted_by: {MODEL}#{VARIANT}",
        f"extracted_at: {when.isoformat()}",
        f"auto_check: {status}",
        "---",
        "",
        "<!-- Bảng do model vision trích từ ảnh trang, KHÔNG phải nguyên văn "
        "provision gốc.",
        "     Kiểm tự động: mọi số trong bản trích phải có trong text layer nguồn. -->",
        "",
        f"## {title} ({source.name}, trang {page_span})",
        "",
        body.strip(),
        "",
        "## Kiểm tự động",
        "",
        f"- Nguồn: `pdftotext -f {first} -l {last} -layout {source}`",
        f"- Số trong bản trích không thấy ở nguồn: {missing or 'không có'}",
    ]
    if raw_path is not None:
        lines.append(f"- Output thô của model: `{raw_path.as_posix()}`")
    lines += [
        "",
        "## Prompt (nguyên văn)",
        "",
        "```text",
        PROMPT,
        "```",
        "",
    ]
    if extra_prompt:
        lines += [
            "## Chỉ dẫn bổ sung của lượt gọi này",
            "",
            "```text",
            extra_prompt.strip(),
            "```",
            "",
        ]
    return "\n".join(lines)


def extract(
    *,
    pdf: Path,
    doc_id: str,
    title: str,
    pages: tuple[int, int],
    out: Path,
    when: dt.date,
    extra_prompt: str | None = None,
) -> Path:
    """Chạy model trên các trang của một bảng rồi ghi artifact + kiểm tự động."""
    if shutil.which("opencode") is None or shutil.which("pdftoppm") is None:
        raise RuntimeError("cần `opencode` và `pdftoppm` trong PATH")
    first, last = pages
    with tempfile.TemporaryDirectory(prefix="p1-08-") as tmp:
        pngs = _render(pdf, first, last, Path(tmp))
        cmd = ["opencode", "run", "--standalone", "-m", f"{MODEL}#{VARIANT}"]
        for png in pngs:
            cmd += ["-f", str(png)]
        full_prompt = PROMPT if not extra_prompt else (
            f"{PROMPT}\n{extra_prompt.strip()}"
        )
        proc = subprocess.run(
            [*cmd, full_prompt], capture_output=True, text=True, timeout=900
        )
        body = _CLI_NOISE_RE.sub("", _ANSI_RE.sub("", proc.stdout)).strip()
    missing = check_numbers(body, _pages_text(pdf, first, last))
    text = build_artifact(
        doc_id=doc_id,
        title=title,
        source=pdf,
        pages=pages,
        body=body,
        missing=missing,
        when=when,
        extra_prompt=extra_prompt,
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    return out


def assemble(
    *,
    pdf: Path,
    doc_id: str,
    title: str,
    pages: tuple[int, int],
    out: Path,
    when: dt.date,
    raw: Path,
    extra_prompt: str | None = None,
) -> Path:
    """Đóng gói artifact từ output model đã chạy tay (tái kiểm, không gọi lại)."""
    raw_text = raw.read_text(encoding="utf-8")
    body = _CLI_NOISE_RE.sub("", _ANSI_RE.sub("", raw_text)).strip()
    first, last = pages
    missing = check_numbers(body, _pages_text(pdf, first, last))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        build_artifact(
            doc_id=doc_id,
            title=title,
            source=pdf,
            pages=pages,
            body=body,
            missing=missing,
            when=when,
            raw_path=raw,
            extra_prompt=extra_prompt,
        ),
        encoding="utf-8",
    )
    return out


def _parse_pages(spec: str) -> tuple[int, int]:
    if "-" in spec:
        first, last = spec.split("-", 1)
        return int(first), int(last)
    return int(spec), int(spec)


def _main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pdf", type=Path, required=True)
    ap.add_argument("--doc-id", required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--pages", required=True, help="vd 4-5 hoặc 21")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument(
        "--raw", type=Path, help="output model đã có (bỏ qua bước gọi model)"
    )
    ap.add_argument(
        "--extra-prompt",
        default=None,
        help="chỉ dẫn gửi kèm prompt chuẩn ở lượt này (được ghi vào artifact)",
    )
    args = ap.parse_args(argv)
    pages = _parse_pages(args.pages)
    when = dt.date.today()
    if args.raw:
        path = assemble(
            pdf=args.pdf,
            doc_id=args.doc_id,
            title=args.title,
            pages=pages,
            out=args.out,
            when=when,
            raw=args.raw,
            extra_prompt=args.extra_prompt,
        )
    else:
        path = extract(
            pdf=args.pdf,
            doc_id=args.doc_id,
            title=args.title,
            pages=pages,
            out=args.out,
            when=when,
            extra_prompt=args.extra_prompt,
        )
    print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
