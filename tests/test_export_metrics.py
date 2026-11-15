"""Hợp đồng `scripts/export_metrics.py`: registry 12 nhóm, sinh idempotent (p10-02).

Test ở biên CLI (`main`) + biên dữ liệu (bảng khai `GROUPS`), vì thứ cần đúng là **tệp
sinh ra** và **con trỏ phân giải được**, không phải từng hàm dựng chuỗi.

Điều phải canh: 12 nhóm đúng thứ tự ADR-0032; mỗi ô một con trỏ trỏ tệp **đã commit**;
ô `không đo được` trỏ lý do và không mang số đo; cùng `--date` ⇒ byte-identical;
chạy trên cây **không có** nguồn vẫn sinh tệp có nhãn + lý do (không bịa số).
"""

from __future__ import annotations

import importlib.util
import re
import sys
from dataclasses import replace
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]


def _module():
    spec = importlib.util.spec_from_file_location(
        "export_metrics", REPO / "scripts/export_metrics.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules["export_metrics"] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def module():
    return _module()


def test_muoi_hai_nhom_dung_thu_tu_va_moi_o_co_con_tro_da_commit(module):
    """Đăng ký trước: 12 nhóm đúng tên/thứ tự; mỗi ô (trừ alias) trỏ tệp đã commit."""
    module.validate()
    assert [group.name for group in module.GROUPS] == list(module.CANONICAL_NAMES)
    assert [group.number for group in module.GROUPS] == [
        f"{index:02d}" for index in range(1, 13)
    ]

    cache: dict[Path, list[str] | None] = {}
    for group in module.GROUPS:
        for cell in group.cells:
            if cell.alias:
                continue
            assert cell.sources, f"{group.number} {cell.metric}: thiếu con trỏ"
            for source in cell.sources:
                assert not source.path.startswith("artifacts/"), (
                    "cấm trỏ tệp gitignored"
                )
                assert module.locate(source, REPO, cache), (
                    f"{group.number} {cell.metric}: con trỏ treo "
                    f"{source.path} / {source.anchor}"
                )


def test_anh_xa_8_sang_12_va_alias_da_chot(module):
    """Ánh xạ A6 phủ đủ 8 nhóm cũ; bốn alias bắt buộc (ADR-0032 §5 + A3) đều có mặt."""
    legacy = dict(module.LEGACY_MAP)
    assert set(legacy) == {
        "retrieval",
        "generation",
        "citation",
        "robustness",
        "performance",
        "security",
        "cost",
        "ops",
    }
    assert legacy["robustness"] == legacy["ops"] == "12"

    names = " ".join(name for name, _, _ in module.ALIASES)
    assert "Context Recall" in names
    names03 = [entry for entry in module.ALIASES if entry[0] == "Recall@K (03)"]
    assert names03 and names03[0][1] == "Recall@K (04)"
    assert [entry[1] for entry in module.ALIASES if entry[0] == "Precision@K (05)"] == [
        "Precision@K (04)"
    ]
    citation = [
        entry for entry in module.ALIASES if entry[0].startswith("Citation Accuracy")
    ]
    assert citation and "không đo được" in citation[0][1]

    # Alias trong bảng chi tiết phải trỏ về đúng nhóm: 03→04, 05→04, 06→04.
    aliased = {
        (group.number, cell.metric): cell.alias
        for group in module.GROUPS
        for cell in group.cells
        if cell.alias
    }
    assert aliased[("03", "Recall@K")] == "04"
    assert aliased[("05", "Precision@K")] == "04"
    assert aliased[("06", "Context Recall")] == "04"


def test_hai_lan_chay_cung_ngay_ra_byte_identical(tmp_path, module):
    """Idempotent: cùng `--date` ra byte-identical; ngày sinh có ở cả hai output."""
    first, second = tmp_path / "a.md", tmp_path / "b.md"
    assert (
        module.main(["--date", "2026-11-16", "--out", str(first), "--root", str(REPO)])
        == 0
    )
    assert (
        module.main(["--date", "2026-11-16", "--out", str(second), "--root", str(REPO)])
        == 0
    )
    assert first.read_bytes() == second.read_bytes()

    other = tmp_path / "c.md"
    assert (
        module.main(["--date", "2026-11-17", "--out", str(other), "--root", str(REPO)])
        == 0
    )
    assert other.read_bytes() != first.read_bytes()

    document = first.read_text(encoding="utf-8")
    assert "| Ngày sinh | 2026-11-16 |" in document
    assert "2026-11-16" in module.build(module.Date(2026, 11, 16), REPO)[1]


def test_bang_bon_cot_dung_khuon_p6_09_va_khop_voi_tep(tmp_path, module, capsys):
    """`--table` in khuôn 4 cột, 12 hàng; khối bảng nằm nguyên trong metrics.md."""
    assert module.main(["--date", "2026-11-16", "--table", "--root", str(REPO)]) == 0
    table = capsys.readouterr().out
    lines = table.splitlines()
    header = "| nhóm | nhãn | con trỏ nguồn số | ghi chú |"
    assert header in lines
    assert lines[lines.index(header) + 1] == "|---|---|---|---|"
    rows = [line for line in lines if re.match(r"^\| \d{2} ", line)]
    assert len(rows) == 12
    for row in rows:
        assert row.count(" | ") == 3, row
    assert "Dòng mở rộng (2026-11-16)" in table

    out = tmp_path / "metrics.md"
    assert (
        module.main(["--date", "2026-11-16", "--out", str(out), "--root", str(REPO)])
        == 0
    )
    assert table in out.read_text(encoding="utf-8")


def test_o_khong_do_duoc_tro_ly_do_va_khong_mang_so_do(module):
    """Ô `không đo được` mở đầu bằng `lý do:` và không mang con số kết quả nào."""
    na_cells = [
        (group.number, cell)
        for group in module.GROUPS
        for cell in group.cells
        if cell.status == module.NOT_MEASURABLE
    ]
    assert na_cells, "registry phải còn ô không đo được một cách trung thực"

    cache: dict[Path, list[str] | None] = {}
    for number, cell in na_cells:
        assert cell.note.startswith(module.NOT_MEASURABLE_PREFIX), (
            f"{number} {cell.metric}"
        )
        stripped = module._IDENTIFIER_DIGITS.sub("", cell.note)
        assert not any(char.isdigit() for char in stripped), (
            f"{number} {cell.metric}: ghi chú mang số đo: {cell.note!r}"
        )
        rendered = module.render_cell(cell, REPO, cache)
        assert rendered.status == module.NOT_MEASURABLE
        assert rendered.pointer != "—", (
            f"{number} {cell.metric}: ô lý do phải có con trỏ"
        )


def test_cay_khong_co_nguon_van_sinh_tep_khong_bia_so(tmp_path, module, capsys):
    """Clone sạch (không `artifacts/`, không nguồn) vẫn ra tệp: ô hạ nhãn + lý do."""
    empty = tmp_path / "clone"
    empty.mkdir()
    out = empty / "docs/research/metrics.md"
    assert (
        module.main(["--date", "2026-11-16", "--out", str(out), "--root", str(empty)])
        == 0
    )
    document = out.read_text(encoding="utf-8")
    assert "| Ngày sinh | 2026-11-16 |" in document
    assert "không tìm thấy nguồn đã commit" in document

    # Không nguồn nào phân giải được ⇒ không ô nào được giữ nhãn `đã đo`.
    table = module.build(module.Date(2026, 11, 16), empty)[1]
    rows = [line for line in table.splitlines() if re.match(r"^\| \d{2} ", line)]
    assert len(rows) == 12
    assert all("`không đo được`" in row for row in rows)
    assert "`đã đo`" not in table
    # Bảng chi tiết cũng không được giữ nhãn `đã đo` và không được bịa con trỏ.
    assert "| `đã đo` |" not in document
    assert not re.search(
        r"^\| [^|]+ \| `[^`]+` \| \S+\.(?:md|py|toml|yml):\d+ \|", document, re.M
    )

    # Không có `artifacts/` thì `--table` vẫn chạy, không lỗi.
    assert module.main(["--date", "2026-11-16", "--table", "--root", str(empty)]) == 0
    assert "Dòng mở rộng (2026-11-16)" in capsys.readouterr().out


def test_con_tro_tro_vao_tep_gitignored_bi_tu_choi(module):
    """`artifacts/` là gitignored: ô trỏ vào đó phải làm validate đỏ."""
    group = module.GROUPS[9]
    bad_cell = replace(
        group.cells[0], sources=(module.Source("artifacts/p6-pool/x.json", "x"),)
    )
    bad_group = replace(group, cells=(bad_cell, *group.cells[1:]))
    with pytest.raises(module.RegistryError, match="gitignored"):
        module.validate((*module.GROUPS[:9], bad_group, *module.GROUPS[10:]))


def test_neo_go_sai_bi_tu_choi_thay_vi_ha_nhan_am_tham(tmp_path, module):
    """Tệp có mà không có neo là con trỏ treo ⇒ RegistryError, không hạ nhãn im lặng."""
    source = tmp_path / "nguon.md"
    source.write_text("# mục khác\n", encoding="utf-8")
    cache: dict[Path, list[str] | None] = {}
    with pytest.raises(module.RegistryError, match="con trỏ treo"):
        module.locate(module.Source("nguon.md", "neo không tồn tại"), tmp_path, cache)


def test_bang_trong_p6_09_sinh_tu_registry(module):
    """Bảng ở P6-09 là bảng sinh từ registry, không phải bản chép tay.

    Giữ đúng một bảng trạng thái (ADR-0032 §4): 12 nhóm + nhãn khớp registry,
    ánh xạ 8 → 12, alias khai rõ, và không còn dòng của bảng 8 nhóm cũ. Ngày
    sinh đọc từ chính ticket nên chạy lại registry với ngày mới không đỏ oan.
    """
    path = REPO / ".scratch/p6-measurement/issues/09-eight-group-status-table.md"
    ticket = path.read_text(encoding="utf-8")
    stamp = re.search(r"sinh từ registry ngày (\d{4}-\d{2}-\d{2})", ticket)
    assert stamp, "ticket P6-09 phải có dòng 'sinh từ registry ngày ...'"
    generated = module.build(module.Date.fromisoformat(stamp.group(1)), REPO)[1]

    def labels(text: str) -> dict[str, str]:
        rows: dict[str, str] = {}
        for line in text.splitlines():
            if not re.match(r"^\| \d{2} ", line):
                continue
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            rows[cells[0]] = cells[1]
        return rows

    from_registry = labels(generated)
    assert len(from_registry) == 12
    assert labels(ticket) == from_registry, "bảng P6-09 lệch — chạy lại --table"

    for old, new in module.LEGACY_MAP:
        assert f"| {old} | {new} |" in ticket, f"thiếu ánh xạ 8 → 12 cho {old}"
    assert "không đếm hai lần" in ticket
    for name, _, _ in module.ALIASES:
        assert name.split(" (")[0] in ticket, f"thiếu alias {name}"
    # Bảng 8 nhóm cũ không được để lại dưới dạng dòng trạng thái.
    legacy_row = r"^\| (?:retrieval|generation|citation|robustness|performance"
    legacy_row += r"|security|ops|cost) \| `"
    assert not re.search(legacy_row, ticket, re.M)


def test_tep_registry_da_commit_khop_output_cua_generator(module):
    """`docs/research/metrics.md` đã commit == output generator cùng ngày sinh.

    Test idempotent ở trên chỉ so hai lượt chạy trong tmp, nên một tệp commit lệch
    nguồn vẫn xanh — đúng ca A11 chèn 2 dòng vào ADR-0032 làm hai con trỏ `:49` trỏ
    sang nhóm khác mà 1.159 test không bắt được. Ở đây dựng lại từ chính ngày sinh ghi
    trong tệp: sửa tay bất kỳ con trỏ/dòng nào là đỏ. Chạy lại bằng lệnh trong tệp:

        uv run python scripts/export_metrics.py --date <ngày sinh>
    """
    committed = (REPO / "docs" / "research" / "metrics.md").read_text(encoding="utf-8")
    match = re.search(r"^\| Ngày sinh \| (\d{4}-\d{2}-\d{2}) \|$", committed, re.M)
    assert match, "registry mất dòng `| Ngày sinh | … |`"
    document, _table = module.build(module.Date.fromisoformat(match.group(1)), REPO)
    assert document == committed, (
        "docs/research/metrics.md lệch output của generator — chạy lại: "
        f"uv run python scripts/export_metrics.py --date {match.group(1)}"
    )
