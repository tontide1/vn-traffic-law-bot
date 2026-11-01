"""Kiểm metadata supersede của docs/adr/.

Agent đọc ADR để implement; ADR lệch metadata từng làm mất một buổi.
"""

import re
from pathlib import Path

ADR_DIR = Path(__file__).resolve().parent.parent / "docs" / "adr"
FRONTMATTER = re.compile(r"---\n(.*?)\n---", re.DOTALL)
SUPERSEDED_BY = re.compile(r"superseded by ADR-(\d{4})")


def _fields(path: Path) -> dict[str, str]:
    match = FRONTMATTER.match(path.read_text(encoding="utf-8"))
    if match is None:
        return {}
    fields: dict[str, str] = {}
    for line in match.group(1).splitlines():
        key, sep, value = line.partition(":")
        if sep:
            fields[key.strip()] = value.strip()
    return fields


def test_adr_supersession_metadata():
    """ADR thay thế và ADR bị thay thế phải khai supersedes/status khớp nhau."""
    adrs = {path.stem.split("-")[0]: path for path in ADR_DIR.glob("*.md")}
    problems: list[str] = []
    for adr_id, path in sorted(adrs.items()):
        fields = _fields(path)
        status = fields.get("status", "")
        if not status:
            problems.append(f"{path.name}: thiếu status trong frontmatter")
        for target in re.findall(r"\d{4}", fields.get("supersedes", "")):
            target_path = adrs.get(target)
            if target_path is None:
                problems.append(f"{path.name}: supersedes ADR-{target} không tồn tại")
                continue
            target_status = _fields(target_path).get("status", "")
            if not target_status.startswith(f"superseded by ADR-{adr_id}"):
                problems.append(
                    f"{path.name}: khai supersedes ADR-{target} nhưng "
                    f"{target_path.name} có status {target_status!r}"
                )
        for target in SUPERSEDED_BY.findall(status):
            if target not in adrs:
                problems.append(f"{path.name}: status trỏ ADR-{target} không tồn tại")
    assert not problems, "\n".join(problems)
