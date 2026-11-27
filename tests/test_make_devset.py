"""Dev set v1 (ticket P2): sinh tất định + lọc gần trùng."""

import importlib.util
import json
import re
from pathlib import Path

import pytest

pytestmark = pytest.mark.slow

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
    assert (tmp_path / "a.jsonl").read_bytes() == (tmp_path / "b.jsonl").read_bytes()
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
    assert make_devset.full_address("168/2024/NĐ-CP:Điều6.Khoản1") == "Khoản 1 Điều 6"
    assert (
        make_devset.full_address("58/VBHN-BXD@2026-07-02#p1:Điều23.Khoản5")
        == "Khoản 5 Điều 23"
    )


def test_parse_llm_question_json_and_plain():
    assert (
        make_devset.parse_llm_question('{"question": "Xe này phạt bao nhiêu?"}')
        == "Xe này phạt bao nhiêu?"
    )
    assert make_devset.parse_llm_question("  Câu hỏi trần?  ") == "Câu hỏi trần?"


def test_llm_has_address_flags_provision_numbers():
    assert make_devset.llm_has_address("Theo Điều 6 thì sao?")
    assert make_devset.llm_has_address("khoản 2 quy định gì?")
    # "điểm a" (chữ, không số) được cho qua: cấm cả chữ sẽ nuốt nhầm câu hỏi
    # thật ("điểm mù", "điểm dừng"); ranh giới là SỐ Điều/Khoản/Điểm.
    assert not make_devset.llm_has_address("điểm a có giữ không?")
    assert not make_devset.llm_has_address("Xe tôi bị phạt thì làm sao?")
    assert not make_devset.llm_has_address("Nghị định 168 nói gì?")


def test_filter_llm_rows_order_and_counts():
    rows = [
        {"question": "Theo Điều 6 thì sao?", "tier": "L2/llm"},
        {"question": "Xe tôi bị phạt thì làm sao?"},
        {"question": "Xe tôi bị phạt thì làm sao !"},
    ]
    kept, counts = make_devset.filter_llm_rows(rows, [], None, 0.8)
    assert counts["address"] == 1
    assert len(kept) == 1
    assert counts["self"] == 1


def test_verify_llm_subset_matches_committed_files():
    raw_path = REPO / "docs" / "gold" / "devset-v1-llm-raw.jsonl"
    llm_path = REPO / "docs" / "gold" / "devset-v1-llm.jsonl"
    if not raw_path.exists() or not llm_path.exists():
        pytest.skip("chưa sinh bộ LLM")
    result = make_devset.main(["--verify-llm"])
    assert result["verified"] is True
    assert result["rows"] > 0


def test_parse_llm_question_strips_code_fence():
    assert make_devset.parse_llm_question('```json\n{"question": "X?"}\n```') == "X?"


def test_llm_addr_tier_split_and_require():
    assert make_devset.llm_addr_tier("Nghị định 168 điều 6 phạt ô tô thế nào?") == (
        "L1/llm-addr"
    )
    assert make_devset.llm_addr_tier("khoản 2 điều 64 luật trật tự nói gì?") == (
        "L1/llm-addr"
    )
    assert make_devset.llm_addr_tier(
        "theo thông tư 47/2024 thì xe mới mua có phải kiểm định không?"
    ) == ("L2/llm-addr")
    assert make_devset.llm_addr_tier("Xe tôi bị phạt thì làm sao?") is None
    assert make_devset.llm_has_any_address("theo 47/2024 thì sao?")
    assert not make_devset.llm_has_any_address("Xe tôi bị phạt thì làm sao?")


def test_filter_llm_rows_require_drops_addressless():
    rows = [
        {"question": "Theo Điều 6 thì sao?"},
        {"question": "Theo 168/2024 thì sao?"},
        {"question": "Xe tôi bị phạt thì làm sao?"},
    ]
    kept, counts = make_devset.filter_llm_rows(rows, [], None, 0.8, addr_rule="require")
    assert [r["question"] for r in kept] == [
        "Theo Điều 6 thì sao?",
        "Theo 168/2024 thì sao?",
    ]
    assert counts["address"] == 1


def test_verify_llm_addr_subset_matches_committed_files():
    raw_path = REPO / "docs" / "gold" / "devset-v1-llm-addr-raw.jsonl"
    llm_path = REPO / "docs" / "gold" / "devset-v1-llm-addr.jsonl"
    if not raw_path.exists() or not llm_path.exists():
        pytest.skip("chưa sinh bộ LLM có địa chỉ")
    result = make_devset.main(["--verify-llm-addr"])
    assert result["verified"] is True
    assert result["rows"] > 0


def _compound_source():
    return [
        {
            "question": "Theo Điều 5 Thông tư A, nội dung là gì?",
            "tier": "L1",
            "gold_doc_id": "A",
            "gold_provision_id": "A:Điều5",
            "stratum": "A",
            "seed": 1,
        },
        {
            "question": "Khoản 1 Điều 6 Thông tư A nói gì?",
            "tier": "L1",
            "gold_doc_id": "A",
            "gold_provision_id": "A:Điều6.Khoản1",
            "stratum": "A",
            "seed": 1,
        },
        {
            "question": "Khoản 2 Điều 6 Thông tư A nói gì?",
            "tier": "L1",
            "gold_doc_id": "A",
            "gold_provision_id": "A:Điều6.Khoản2",
            "stratum": "A",
            "seed": 1,
        },
        {
            "question": "Theo Điều 5 Thông tư B, nội dung là gì?",
            "tier": "L1",
            "gold_doc_id": "B",
            "gold_provision_id": "B:Điều5",
            "stratum": "B",
            "seed": 1,
        },
        {
            "question": "Thông tư B quy định thế nào về an toàn?",
            "tier": "L2",
            "gold_doc_id": "B",
            "gold_provision_id": "B:Điều7.Khoản2",
            "stratum": "B",
            "seed": 1,
        },
    ]


def test_compound_chi_ghep_hai_dieu_khac_nhau_va_giu_thanh_phan():
    """Gold ghép ở hai Điều khác nhau (kể cả trùng số Điều khác văn bản),
    giữ hai câu thành phần, câu ghép một dấu ? — cùng seed ra cùng danh sách."""
    rows = make_devset.build_compound_rows(_compound_source(), seed=7)
    assert rows, "nguồn 5 câu phải cho cặp"
    for row in rows:
        assert row["tier"] == "L4/compound"
        gold_a, gold_b = row["gold_provision_ids"]
        assert make_devset.article_key(gold_a) != make_devset.article_key(gold_b)
        assert row["parts"] == [p for p in row["parts"]] and len(row["parts"]) == 2
        assert row["question"].endswith("?")
        assert row["question"].count("?") == 1
        head, tail = row["parts"]
        assert head.endswith("?") and tail.endswith("?")
        assert row["question"].startswith(head[:-1])
        assert row["question"].endswith(tail[0].lower() + tail[1:])
    pair_golds = {tuple(r["gold_provision_ids"]) for r in rows}
    assert ("A:Điều6.Khoản1", "A:Điều6.Khoản2") not in pair_golds
    assert ("A:Điều5", "B:Điều5") in pair_golds or tuple(
        reversed(("A:Điều5", "B:Điều5"))
    ) in pair_golds
    again = make_devset.build_compound_rows(_compound_source(), seed=7)
    assert again == rows
    other = make_devset.build_compound_rows(_compound_source(), seed=8)
    assert {tuple(r["gold_provision_ids"]) for r in other} == pair_golds


def test_compound_main_ghi_tep_tai_chay_giong_nhau_va_loc_dang_hoang():
    """End-to-end trên nguồn nhỏ: đủ số câu, đúng schema, byte-identical khi
    chạy lại, báo cáo có mục tầng."""
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        src = tmp_path / "template.jsonl"
        src.write_text(
            "".join(
                json.dumps(r, ensure_ascii=False) + "\n" for r in _compound_source()
            ),
            encoding="utf-8",
        )
        out_a = tmp_path / "a.jsonl"
        out_b = tmp_path / "b.jsonl"
        rep = tmp_path / "report.md"

        def _run(out: Path) -> dict:
            return make_devset.main(
                [
                    "--out",
                    str(src),
                    "--compound-subset",
                    "--compound-count",
                    "4",
                    "--compound-out",
                    str(out),
                    "--report-path",
                    str(rep),
                ]
            )

        first = _run(out_a)
        second = _run(out_b)
        assert first["rows"] == second["rows"] == 4
        assert out_a.read_bytes() == out_b.read_bytes()
        rows = [
            json.loads(line) for line in out_a.read_text(encoding="utf-8").splitlines()
        ]
        assert all(
            set(r)
            == {
                "question",
                "tier",
                "gold_provision_ids",
                "gold_doc_ids",
                "parts",
                "stratum",
                "seed",
            }
            for r in rows
        )
        assert all(len(r["gold_provision_ids"]) == 2 for r in rows)
        report = rep.read_text(encoding="utf-8")
        assert "L4/compound" in report and "--tier L4" in report


def test_verify_compound_subset_matches_committed_files():
    compound = REPO / "docs" / "gold" / "devset-v1-compound.jsonl"
    if not compound.exists():
        pytest.skip("chưa sinh tầng câu ghép")
    result = make_devset.main(["--verify-compound"])
    assert result["verified"] is True
    assert result["rows"] > 0


# --- Ticket P3-06: tầng L3 liên quan (L3/llm-ref) và đời thường (L2/colloquial) ---

NEW_TIER_NAMES = ("devset-v1-llm-ref.jsonl", "devset-v1-colloquial.jsonl")
EXISTING_DEV_NAMES = (
    "devset-v1.jsonl",
    "devset-v1-llm.jsonl",
    "devset-v1-llm-addr.jsonl",
    "devset-v1-compound.jsonl",
)


def _gold_rows(name: str) -> list[dict]:
    path = REPO / "docs" / "gold" / name
    if not path.exists():
        pytest.skip(f"chưa sinh {name}")
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def _questions(name: str) -> list[str]:
    return [
        row["question"]
        for row in make_devset.read_jsonl_if_exists(REPO / "docs" / "gold" / name)
    ]


def test_llm_ref_rows_have_two_gold_and_real_cross_reference():
    """Mỗi dòng L3/llm-ref: gold gồm hai provision, và cặp đó nối nhau bằng một
    Tham chiếu chéo có thật trong Bản corpus (kiểm trên `relations.jsonl`, không
    tin trường trong tệp dev)."""
    rows = _gold_rows("devset-v1-llm-ref.jsonl")
    links = {
        (rel["source_id"], rel["target_id"])
        for rel in _load()[1]
        if rel["kind"] == "tham_chieu" and rel["level"] == "provision"
    }
    assert rows, "tầng L3 liên quan phải có câu"
    for row in rows:
        assert row["tier"] == "L3/llm-ref"
        golds = row["gold_provision_ids"]
        assert len(golds) == 2 and golds[0] != golds[1]
        assert (golds[0], golds[1]) in links or (golds[1], golds[0]) in links
        assert row["question"].strip()


def test_colloquial_rows_are_zero_hit_and_gold_contains_legal():
    """Mỗi câu L2/colloquial: KHÔNG chứa nguyên cụm luật của gold (còn 0-hit) và
    gold là provision chứa cụm luật đó nguyên văn."""
    rows = _gold_rows("devset-v1-colloquial.jsonl")
    provisions = {row["id"]: row for row in _load()[0] if row["id"]}
    assert rows, "tầng đời thường phải có câu"
    for row in rows:
        assert row["tier"] == "L2/colloquial"
        legal = row["legal"]
        assert row["surface"] and legal
        assert legal.lower() not in row["question"].lower()
        gold = provisions.get(row["gold_provision_id"])
        assert gold is not None, row["gold_provision_id"]
        assert legal.lower() in gold["text"].lower()


def test_new_tiers_khong_gan_trung_cac_bo_dev_hien_co():
    """Hai tầng mới đã qua lọc gần trùng Jaccard 0,8 với các bộ dev cũ và gold
    (ADR-0009): không câu nào vượt ngưỡng."""
    others = [q for name in EXISTING_DEV_NAMES for q in _questions(name)]
    gold = extract_gold_questions(REPO / "docs" / "gold" / "gold-100.md")
    if gold:
        others.extend(gold)
    assert others, "phải có các bộ dev cũ để so"
    for name in NEW_TIER_NAMES:
        for row in _gold_rows(name):
            assert not any(
                jaccard(row["question"], other) >= 0.8 for other in others
            ), row["question"]


def test_verify_llm_ref_subset_matches_committed_files():
    if not (REPO / "docs" / "gold" / "devset-v1-llm-ref.jsonl").exists():
        pytest.skip("chưa sinh tầng L3 liên quan")
    result = make_devset.main(["--verify-llm-ref"])
    assert result["verified"] is True
    assert result["rows"] > 0


def test_verify_llm_colloquial_subset_matches_committed_files():
    if not (REPO / "docs" / "gold" / "devset-v1-colloquial.jsonl").exists():
        pytest.skip("chưa sinh tầng đời thường")
    result = make_devset.main(["--verify-llm-colloquial"])
    assert result["verified"] is True
    assert result["rows"] > 0
