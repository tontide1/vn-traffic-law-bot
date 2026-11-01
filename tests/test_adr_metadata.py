"""Kiểm metadata supersede của docs/adr/.

Agent đọc ADR để implement; ADR lệch metadata từng làm mất một buổi. Hai chiều:
ADR bị thay khai `status: superseded by ...`, ADR thay thế khai `supersedes: [...]`.
"""

import re
from pathlib import Path

ADR_DIR = Path(__file__).resolve().parent.parent / "docs" / "adr"
FRONTMATTER = re.compile(r"\s*---\n(.*?)\n---", re.DOTALL)
SUPERSEDED_BY = re.compile(r"superseded by ADR-(\d{4})\b")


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
    """ADR thay thế và bị thay phải khai supersedes/status khớp nhau cả hai chiều."""
    adrs = {path.stem.split("-")[0]: path for path in ADR_DIR.glob("*.md")}
    problems: list[str] = []
    for adr_id, path in sorted(adrs.items()):
        fields = _fields(path)
        status = fields.get("status", "")
        if not status:
            problems.append(f"{path.name}: thiếu status trong frontmatter")
            continue
        if status.startswith("superseded") and not SUPERSEDED_BY.match(status):
            problems.append(
                f"{path.name}: status {status!r} sai dạng superseded by ADR-NNNN"
            )
            continue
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
            target_path = adrs.get(target)
            if target_path is None:
                problems.append(f"{path.name}: status trỏ ADR-{target} không tồn tại")
            elif adr_id not in re.findall(
                r"\d{4}", _fields(target_path).get("supersedes", "")
            ):
                problems.append(
                    f"{path.name}: khai 'superseded by ADR-{target}' nhưng "
                    f"{target_path.name} không khai supersedes ADR-{adr_id}"
                )
    assert not problems, "\n".join(problems)
