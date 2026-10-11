"""Hai phép biến đổi XML của pipeline export báo cáo (scripts/export_report.py).

Kiểm trên chuỗi OOXML tối thiểu: đường kẻ ngang của `---` bị bỏ, căn đều chỉ áp
cho đoạn thân bài — ô bảng và tiêu đề phải giữ nguyên (căn đều trong cột hẹp làm
chữ giãn ra rất xấu).
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

RULE_PARAGRAPH = (
    "<w:p><w:r><w:pict>"
    '<v:rect style="width:0;height:1.5pt" o:hralign="center" o:hr="t" />'
    "</w:pict></w:r></w:p>"
)
BODY_PARAGRAPH = (
    '<w:p><w:pPr><w:pStyle w:val="BodyText" /></w:pPr><w:r><w:t>x</w:t></w:r></w:p>'
)
JUSTIFIED_BODY_PARAGRAPH = BODY_PARAGRAPH.replace(
    "</w:pPr>", '<w:jc w:val="both"/></w:pPr>'
)
HEADING_PARAGRAPH = (
    '<w:p><w:pPr><w:pStyle w:val="Heading2" /></w:pPr><w:r><w:t>01</w:t></w:r></w:p>'
)
TABLE_WITH_CELL = "<w:tbl><w:tr><w:tc>" + BODY_PARAGRAPH + "</w:tc></w:tr></w:tbl>"


@pytest.fixture(scope="module")
def module():
    spec = importlib.util.spec_from_file_location(
        "export_report", Path("scripts/export_report.py")
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules["export_report"] = mod
    spec.loader.exec_module(mod)
    return mod


def test_strip_horizontal_rules_drops_only_rule_paragraphs(module):
    xml = BODY_PARAGRAPH + RULE_PARAGRAPH + RULE_PARAGRAPH + HEADING_PARAGRAPH
    stripped, removed = module.strip_horizontal_rules(xml)
    assert removed == 2
    assert "o:hr" not in stripped
    assert stripped == BODY_PARAGRAPH + HEADING_PARAGRAPH


def test_justify_body_skips_table_cells_and_headings(module):
    xml = BODY_PARAGRAPH + HEADING_PARAGRAPH + TABLE_WITH_CELL
    justified, count = module.justify_body(xml)
    assert count == 1
    assert justified.count('<w:jc w:val="both"/>') == 1
    assert justified.startswith(JUSTIFIED_BODY_PARAGRAPH)
    assert HEADING_PARAGRAPH in justified and TABLE_WITH_CELL in justified
