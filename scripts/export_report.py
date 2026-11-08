"""Export báo cáo markdown -> docx (đúng format đồ án) -> PDF.

Format áp cho bản xuất:

- A4 (21 x 29,7 cm), lề trên/dưới 2,0 cm, trái/phải 1,5 cm;
- font Arial toàn văn (kể cả tiêu đề — ghi đè cả `styles.xml` và `theme1.xml`);
- bảng viền đầy đủ 0,5 pt (style `Table` của pandoc không có `tblBorders`);
- bỏ đường kẻ ngang sinh từ `---` (pandoc render thành VML `<v:rect o:hr="t"/>`);
- căn đều thân bài, **chừa** ô bảng và tiêu đề;
- mỗi hình đúng 1 caption: tắt `implicit_figures` để alt text không thành caption.

    uv run python scripts/export_report.py \
        docs/reports/weekly-2026-10-10/weekly-2026-10-10.md

Ghi đè `<tên>.docx` và `<tên>.pdf` nằm cạnh file md. Cần `pandoc` (gọi qua
`mise x pandoc@3.12.1` nếu PATH chưa có) và `soffice` (LibreOffice).
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

PANDOC_FALLBACK = ["mise", "x", "pandoc@3.12.1", "--", "pandoc"]

# OOXML dùng twip (1 cm = 566,93 twip): A4 = 11906 x 16838; lề 2,0 / 1,5 cm.
PAGE_SETUP = (
    '<w:pgSz w:w="11906" w:h="16838"/>'
    '<w:pgMar w:top="1134" w:right="850" w:bottom="1134" w:left="850"'
    ' w:header="709" w:footer="709" w:gutter="0"/>'
)
TABLE_BORDERS = (
    "<w:tblBorders>"
    + "".join(
        f'<w:{side} w:val="single" w:sz="4" w:space="0" w:color="auto"/>'
        for side in ("top", "left", "bottom", "right", "insideH", "insideV")
    )
    + "</w:tblBorders>"
)
THEME_FONT_ATTRS = (
    ("asciiTheme", "ascii"),
    ("hAnsiTheme", "hAnsi"),
    ("eastAsiaTheme", "eastAsia"),
    ("cstheme", "cs"),
)
# Paragraph pandoc sinh cho `---`: rỗng, chỉ chứa VML rect gạch ngang.
HORIZONTAL_RULE = re.compile(
    r'<w:p\b(?:(?!</w:p>).)*?o:hr="t"(?:(?!</w:p>).)*?</w:p>', re.S
)
PARAGRAPH = re.compile(r"<w:p\b(?:(?!</w:p>).)*?</w:p>", re.S)
TABLE = re.compile(r"<w:tbl>.*?</w:tbl>", re.S)
JUSTIFY = '<w:jc w:val="both"/>'


def strip_horizontal_rules(document_xml: str) -> tuple[str, int]:
    """Bỏ paragraph đường kẻ ngang; trả về (xml, số paragraph đã bỏ)."""
    return HORIZONTAL_RULE.subn("", document_xml)


def _add_justify(paragraph: str) -> str:
    if "<w:pPr>" in paragraph:
        props = re.search(r"<w:pPr>(.*?)</w:pPr>", paragraph, re.S)
        inner = props.group(1)
        # `w:jc` phải đứng sau spacing/ind, trước rPr/sectPr.
        target = re.search(r"<w:(?:rPr|sectPr)\b", inner)
        if target:
            inner = inner[: target.start()] + JUSTIFY + inner[target.start() :]
        else:
            inner += JUSTIFY
        return paragraph[: props.start(1)] + inner + paragraph[props.end(1) :]
    return re.sub(
        r"(<w:p\b[^>]*>)", r"\1<w:pPr>" + JUSTIFY + "</w:pPr>", paragraph, count=1
    )


def justify_body(document_xml: str) -> tuple[str, int]:
    """Căn đều mọi đoạn thân bài; giữ nguyên ô bảng và tiêu đề."""
    spans = [(m.start(), m.end()) for m in TABLE.finditer(document_xml)]
    out: list[str] = []
    cursor = 0
    count = 0
    for match in PARAGRAPH.finditer(document_xml):
        paragraph = match.group(0)
        in_table = any(start <= match.start() < end for start, end in spans)
        is_heading = re.search(r'<w:pStyle w:val="(?:Heading\d|Title)"', paragraph)
        if in_table or is_heading or "<w:jc " in paragraph:
            continue
        out.append(document_xml[cursor : match.start()])
        out.append(_add_justify(paragraph))
        cursor = match.end()
        count += 1
    out.append(document_xml[cursor:])
    return "".join(out), count


def hardcode_arial(styles_xml: str) -> str:
    """Ép mọi font về Arial: style của pandoc trỏ font qua theme, không ghi tên."""
    for theme_attr, concrete in THEME_FONT_ATTRS:
        styles_xml = re.sub(
            rf'w:{theme_attr}="[^"]*"', f'w:{concrete}="Arial"', styles_xml
        )
    for attr in ("ascii", "hAnsi", "cs", "eastAsia"):
        styles_xml = styles_xml.replace(f'w:{attr}="Consolas"', f'w:{attr}="Arial"')
    return styles_xml


def style_tables(styles_xml: str) -> str:
    """Thêm viền đầy đủ cho style `Table` (áp cho mọi bảng trong tài liệu)."""
    patched, count = re.subn(
        r'(<w:style [^>]*w:styleId="Table"[^>]*>.*?<w:tblPr>)',
        r"\1" + TABLE_BORDERS,
        styles_xml,
        count=1,
        flags=re.S,
    )
    if count != 1:
        raise RuntimeError("không tìm thấy style Table để thêm viền")
    return patched


def patch_docx(src: Path, dst: Path) -> dict[str, int]:
    """Sinh docx đã áp format; trả về số đoạn/đường kẻ đã sửa."""
    stats = {"rules_removed": 0, "paragraphs_justified": 0}
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(
        dst, "w", zipfile.ZIP_DEFLATED
    ) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "word/document.xml":
                xml = data.decode("utf-8")
                assert "<w:pgSz" not in xml, "docx nguồn đã có pgSz"
                xml = re.sub(
                    r"(<w:sectPr[^>]*>)", r"\1" + PAGE_SETUP, xml, count=1
                )
                xml, stats["rules_removed"] = strip_horizontal_rules(xml)
                xml, stats["paragraphs_justified"] = justify_body(xml)
                data = xml.encode("utf-8")
            elif item.filename == "word/styles.xml":
                xml = hardcode_arial(style_tables(data.decode("utf-8")))
                data = xml.encode("utf-8")
            elif item.filename == "word/theme/theme1.xml":
                xml = data.decode("utf-8")
                for part in ("majorFont", "minorFont"):
                    for tag in ("latin", "ea", "cs"):
                        xml = re.sub(
                            rf'(<a:{part}>(?:(?!</a:{part}>).)*?'
                            rf'<a:{tag} typeface=")[^"]*"',
                            r'\1Arial"',
                            xml,
                            flags=re.S,
                        )
                data = xml.encode("utf-8")
            zout.writestr(item, data)
    return stats


def _pandoc_command() -> list[str]:
    """Chọn lệnh pandoc chạy được thật: shim `pandoc` của mise có thể tồn tại
    nhưng lỗi "No version is set" nếu chưa cấu hình phiên bản toàn cục."""
    for cmd in (["pandoc"], PANDOC_FALLBACK):
        if shutil.which(cmd[0]) is None:
            continue
        if subprocess.run([*cmd, "--version"], capture_output=True).returncode == 0:
            return cmd
    raise SystemExit("cần pandoc: `mise install pandoc@3.12.1` hoặc cài qua pacman")


def _md5(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def _run(cmd: list[str], cwd: Path) -> None:
    subprocess.run(cmd, cwd=cwd, check=True)


def export(md: Path) -> tuple[Path, Path, dict[str, int]]:
    md = md.resolve()
    docx = md.with_suffix(".docx")
    pdf = md.with_suffix(".pdf")
    before = _md5(md)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        # Chụp lại md rồi trỏ các thư mục cạnh nó (vd diagrams/) để ảnh tương đối
        # vẫn resolve dù pandoc chạy trong tmp.
        shutil.copy(md, work / md.name)
        for entry in md.parent.iterdir():
            if entry.is_dir():
                os.symlink(entry, work / entry.name)
        raw = work / "report.raw.docx"
        _run(
            [
                *_pandoc_command(),
                "-f",
                "markdown-implicit_figures",
                md.name,
                "-o",
                raw.name,
            ],
            cwd=work,
        )
        stats = patch_docx(raw, docx)
        _run(
            [
                "soffice",
                "--headless",
                "-env:UserInstallation=file://" + str(work / "lo-profile"),
                "--convert-to",
                "pdf",
                "--outdir",
                str(work),
                str(docx),
            ],
            cwd=work,
        )
        shutil.copy(work / pdf.name, pdf)
    if _md5(md) != before:
        print(f"CẢNH BÁO: {md} bị ghi trong lúc export — cần export lại.")
    return docx, pdf, stats


def verify(pdf: Path) -> None:
    info = subprocess.run(
        ["pdfinfo", str(pdf)], capture_output=True, text=True, check=True
    ).stdout
    pages = re.search(r"Pages:\s+(\d+)", info)
    page_size = "A4" if "A4" in info else "KHÔNG PHẢI A4"
    fonts = subprocess.run(
        ["pdffonts", str(pdf)], capture_output=True, text=True, check=True
    ).stdout
    non_arial = [
        line.split()[0]
        for line in fonts.splitlines()[2:]
        if line.strip() and "Arial" not in line and "OpenSymbol" not in line
    ]
    print(f"{pdf}: {pages.group(1) if pages else '?'} trang, {page_size}")
    if non_arial:
        print(f"CẢNH BÁO: font không phải Arial: {non_arial}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "md",
        type=Path,
        nargs="?",
        default=Path("docs/reports/weekly-2026-10-10/weekly-2026-10-10.md"),
        help="file markdown nguồn (mặc định báo cáo tuần)",
    )
    args = parser.parse_args(argv)
    if not args.md.is_file():
        parser.error(f"không thấy file: {args.md}")
    docx, pdf, stats = export(args.md)
    print(
        f"{docx}: bỏ {stats['rules_removed']} đường kẻ, "
        f"căn đều {stats['paragraphs_justified']} đoạn"
    )
    if shutil.which("pdfinfo"):
        verify(pdf)
    return 0


if __name__ == "__main__":
    sys.exit(main())
