"""Dev set v1 (ticket P2): sinh tất định + lọc gần trùng."""

import importlib.util
import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ARTIFACTS = REPO / "docs" / "corpus" / "artifacts"


def _script():
    spec = importlib.util.spec_from_file_location(
        "make_devset", REPO / "scripts" / "make_devset.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


make_devset = _script()
dedup = make_devset.dedup
extract_gold_questions = make_devset.extract_gold_questions
filter_against_gold = make_devset.filter_against_gold
jaccard = make_devset.jaccard
sample_pairs = make_devset.sample_pairs
sample_provisions = make_devset.sample_provisions


def _load():
    rows = [
        json.loads(line)
        for line in (ARTIFACTS / "provisions.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    rels = [
        json.loads(line)
        for line in (ARTIFACTS / "relations.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    return rows, rels


def test_jaccard_identical_and_disjoint():
    assert jaccard("Điều 6 phạt tiền", "Điều 6 phạt tiền") == 1.0
    assert jaccard("phạt tiền vượt đèn đỏ", "cấp biển số xe") == 0.0
    assert jaccard("", "câu hỏi") == 0.0


def test_dedup_keeps_first_drops_near_duplicate():
    rows = [
        {"question": "Điều 6 phạt bao nhiêu tiền?"},
        {"question": "Điều 6 phạt bao nhiêu tiền?"},
        {"question": "Biển số xe cấp ở đâu?"},
    ]
    kept, dropped = dedup(rows, 0.8)
    assert [r["question"] for r in kept] == [
        "Điều 6 phạt bao nhiêu tiền?",
        "Biển số xe cấp ở đâu?",
    ]
    assert len(dropped) == 1 and dropped[0][2] >= 0.8


def test_extract_gold_questions_missing_file_returns_none(tmp_path):
    assert extract_gold_questions(tmp_path / "chua-co.md") is None


def test_extract_gold_questions_picks_question_lines(tmp_path):
    path = tmp_path / "gold.md"
    path.write_text(
        "# Nháp\nhành vi vượt đèn đỏ\n1. Vượt đèn đỏ bị phạt bao nhiêu?\n"
        "- Trừ mấy điểm?\n",
        encoding="utf-8",
    )
    assert extract_gold_questions(path) == [
        "Vượt đèn đỏ bị phạt bao nhiêu?",
        "Trừ mấy điểm?",
    ]


def test_extract_gold_questions_reads_markdown_table(tmp_path):
    path = tmp_path / "gold.md"
    path.write_text(
        "| STT | Câu hỏi | Tầng | Gold |\n"
        "|---|---|---|---|\n"
        "| 1 | Vượt đèn đỏ bị phạt bao nhiêu? | L2 | 168 + 168:Điều7 |\n"
        "| 2 | Không phải câu hỏi | L2 | 168 |\n",
        encoding="utf-8",
    )
    assert extract_gold_questions(path) == ["Vượt đèn đỏ bị phạt bao nhiêu?"]


def test_frames_tier_shape_and_no_address_leak_in_l2():
    frames = make_devset
    l1 = frames.frame_l1("Điều 6", "Nghị định 168/2024/NĐ-CP", 0)
    assert "Điều 6" in l1 and l1.endswith("?")
    l2 = frames.frame_l2(
        "Vi phạm quy tắc giao thông đường bộ",
        "Nghị định 168/2024/NĐ-CP",
        1,
    )
    assert not re.search(r"Điều\s+\d+", l2)
    assert l2.endswith("?")
    l3 = frames.frame_l3(
        "Điều 6",
        "Nghị định 168/2024/NĐ-CP",
        "Điều 20",
        "Nghị định 168/2024/NĐ-CP",
        2,
    )
    assert "Điều 6" in l3 and "Điều 20" in l3


def test_rerun_same_seed_gives_identical_file(tmp_path):
    def _run(name: str) -> dict:
        return make_devset.main(
            [
                "--seed",
                "20261009",
                "--n-l1l2",
                "8",
                "--n-l3",
                "4",
                "--out",
                str(tmp_path / f"{name}.jsonl"),
                "--report-path",
                str(tmp_path / f"{name}.md"),
            ]
        )

    first = _run("a")
    second = _run("b")
    assert first["rows"] == second["rows"] > 0
    assert (tmp_path / "a.jsonl").read_bytes() == (
        tmp_path / "b.jsonl"
    ).read_bytes()
    rows = [
        json.loads(line)
        for line in (tmp_path / "a.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    assert {r["tier"] for r in rows} <= {"L1", "L2", "L3"}
    assert all(
        set(r)
        == {
            "question",
            "tier",
            "gold_doc_id",
            "gold_provision_id",
            "stratum",
            "seed",
        }
        for r in rows
    )


def test_full_address_expands_clause_and_item():
    assert make_devset.full_address("168/2024/NĐ-CP:Điều6") == "Điều 6"
    assert (
        make_devset.full_address("168/2024/NĐ-CP:Điều6.Khoản1") == "Khoản 1 Điều 6"
    )
    assert (
        make_devset.full_address("58/VBHN-BXD@2026-07-02#p1:Điều23.Khoản5")
        == "Khoản 5 Điều 23"
    )
