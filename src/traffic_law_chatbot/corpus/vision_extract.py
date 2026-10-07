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

__all__ = [
    "PROMPT",
    "MODEL",
    "VARIANT",
    "build_artifact",
    "check_numbers",
    "check_table_labels",
    "extract",
    "extracted_table_labels",
    "source_table_labels",
]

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


# Nhãn bảng phải đứng ở **vị trí nhãn**: đầu dòng, hoặc ngay sau mục "a)"/"b)"…
# (có thể có số footnote xen giữa: "c)6 Bảng số 3:"). Neo như vậy để không bắt nhầm
# câu dẫn chiếu trong văn xuôi ("quy định tại Bảng số 1 của Thông tư này"). Nhận cả
# cách viết "Bảng số N" (Bộ Xây dựng — 27/VBHN-BXD tr.8–12) lẫn "Bảng N".
_LABEL_RE = re.compile(
    r"(?:^[ \t]*|[a-zđ]\)[ \t]*)\d*[a-z]?[ \t]*"
    r"B[ảa]ng[ \t]*(?:số[ \t]*)?(\d+[a-zA-Z]?)",
    re.IGNORECASE | re.MULTILINE,
)
# Bản trích: chỉ quét **đúng dòng nhãn đứng ngay trước bảng** nên không cần neo —
# nhãn có thể nằm giữa dòng văn xuôi của dòng đó ("… (trừ đường cao tốc) - Bảng 1
# (khoản 1, trong khu vực đông dân cư)", ca thật 74-VBHN Điều 6).
_BODY_LABEL_RE = re.compile(r"B[ảa]ng[ \t]*(?:số[ \t]*)?(\d+[a-zA-Z]?)", re.IGNORECASE)


def source_table_labels(source_text: str) -> list[str]:
    """Nhãn "Bảng N" có trong text layer nguồn (theo thứ tự, đã bỏ trùng)."""
    labels: list[str] = []
    for match in _LABEL_RE.finditer(source_text):
        label = match.group(1)
        if label not in labels:
            labels.append(label)
    return labels


def extracted_table_labels(body: str) -> list[str]:
    """Nhãn "Bảng N" của **phần thân** bản trích: dòng nhãn đứng ngay trước mỗi bảng.

    Bẫy đã gặp ở ticket 08: bản trích thiếu hẳn một bảng vẫn có "Bảng 1" trong
    tiêu đề (`title:` ở front-matter và dòng `## …`), nên phép kiểm chỉ đếm nhãn ở
    phần thân, ngay trước dòng bắt đầu bảng Markdown (`| … |`), bỏ qua dòng tiêu
    đề `#` và dòng trống.
    """
    labels: list[str] = []
    lines = body.splitlines()
    for index, line in enumerate(lines):
        if not line.lstrip().startswith("|"):
            continue
        previous = index - 1
        if previous >= 0 and lines[previous].lstrip().startswith("|"):
            continue  # đang trong bảng, không phải dòng đầu bảng
        while previous >= 0 and not lines[previous].strip():
            previous -= 1
        if previous < 0:
            continue
        candidate = lines[previous].strip()
        if candidate.startswith("#"):
            continue  # dòng tiêu đề, không phải nhãn bảng
        for match in _BODY_LABEL_RE.finditer(candidate):
            if match.group(1) not in labels:
                labels.append(match.group(1))
    return labels


def check_table_labels(extracted_body: str, source_text: str) -> list[str]:
    """Nhãn "Bảng N" có ở nguồn nhưng **không** có trong phần thân bản trích.

    Ca thật (ticket 08): `74-VBHN-TT-BXD.congbao.dieu6-p4-5.md` thiếu hẳn Bảng 1 mà
    `auto_check` vẫn `pass` vì 60/50 cũng có ở Bảng 2 — `check_numbers` chỉ chứng
    minh không bịa số, không chứng minh đủ bảng.
    """
    present = set(extracted_table_labels(extracted_body))
    return [label for label in source_table_labels(source_text) if label not in present]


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
    missing_labels: list[str] | None = None,
    raw_path: Path | None = None,
    extra_prompt: str | None = None,
) -> str:
    """Ghép artifact markdown: metadata + prompt + bản trích + kết quả kiểm."""
    first, last = pages
    page_span = f"{first}" if first == last else f"{first}-{last}"
    missing_labels = missing_labels or []
    status = "pass" if not missing and not missing_labels else "needs-review"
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
        "- Nhãn Bảng có ở nguồn nhưng thiếu trong phần thân bản trích: "
        f"{missing_labels or 'không có'}",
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
    source_text = _pages_text(pdf, first, last)
    missing = check_numbers(body, source_text)
    missing_labels = check_table_labels(body, source_text)
    text = build_artifact(
        doc_id=doc_id,
        title=title,
        source=pdf,
        pages=pages,
        body=body,
        missing=missing,
        when=when,
        missing_labels=missing_labels,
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
    source_text = _pages_text(pdf, first, last)
    missing = check_numbers(body, source_text)
    missing_labels = check_table_labels(body, source_text)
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
            missing_labels=missing_labels,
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
