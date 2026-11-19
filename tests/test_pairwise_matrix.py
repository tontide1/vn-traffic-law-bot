"""Hợp đồng `scripts/pairwise_matrix.py`: ma trận mọi cặp + Holm (ADR-0033 B5/B10).

Test ở biên CLI (`main([...])`, đọc stdout/JSON) như `test_compare_arms.py`: thứ cần
đúng là bảng in ra, JSON ghi ra và mã thoát. Fixture là tệp `--out` giả, không chạy
retriever.
"""

from __future__ import annotations

import importlib.util
import json
import sys

import pytest

EQUAL_TOKEN = (
    "A0",
    "A1",
    "A2",
    "A3",
    "A3b",
    "A4",
    "A5",
    "A6",
    "A7",
    "A8",
    "A9",
    "A10",
)
N10 = tuple(name for name in EQUAL_TOKEN if name != "A8")


def _module():
    spec = importlib.util.spec_from_file_location(
        "pairwise_matrix", "scripts/pairwise_matrix.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules["pairwise_matrix"] = module
    spec.loader.exec_module(module)
    return module


def _pattern(seed: int, questions: int = 8) -> dict[str, float]:
    """Điểm truy hồi tổng hợp, tính tay được: mỗi seed một véc tơ khác nhau."""
    return {
        str(index + 1): ((index * (seed + 2) + seed) % 5) / 4
        for index in range(questions)
    }


def _write(path, scores, *, k=(5, 10), gold_tuples=3, unique=2, scored=None):
    """Một tệp `--out` một arm; metric khác dẫn xuất tất định từ `scores`."""
    top = max(k)
    rows = {}
    for index, (qid, value) in enumerate(scores.items()):
        row = {
            f"recall@{top}": value,
            f"recall@{top}@0.5": min(1.0, value + 0.1),
            # K12-4: họ `hit@<top>`/`hit@<top>@0.5` (bản `hit@k_arm` của equal-token
            # dịch về `hit@<max(k)>` như `recall@k_arm`).
            f"hit@{top}": min(1.0, value + 0.25),
            f"hit@{top}@0.5": min(1.0, value + 0.5),
            "mrr": round(value / 2, 4),
            "ndcg@10": round(value / 4, 4),
        }
        if 5 in k:
            row["recall@5"] = round(min(1.0, value + 0.05 * index), 4)
            row["recall@5@0.5"] = row["recall@5"]
        # Hai họ của addendum ADR-0033 19/11/2026: `R@1`/`R@3` phải có mặt ở mọi
        # lượt chạy mới, nên fixture sinh chúng giảm dần theo `k` cho hợp lý.
        row["recall@3"] = round(value * 0.8, 4)
        row["recall@1"] = round(value * 0.6, 4)
        rows[qid] = row
    payload = {
        "k": list(k),
        "configs": {"b2": f"N={top} hash=fixture"},
        "questions_scored": scored if scored is not None else len(scores),
        "gold_tuples": gold_tuples,
        "unique_gold_provisions": unique,
        "per_question": {"b2": rows},
    }
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return str(path)


def _fixture(tmp_path, labels, *, k=(5, 10), budget="equal-token"):
    """Tạo một tệp cho mỗi nhãn; equal-token dùng `k_arm` khác nhau như lượt thật."""
    specs = []
    for index, label in enumerate(labels):
        # Equal-token: `k_arm` khác nhau giữa các arm như lượt thật, nhưng vẫn giữ 5
        # trong `k` để họ `recall@5` có mặt ở mọi tệp.
        depth = k if budget == "n10" else (5, (7, 10, 12)[index % 3])
        specs.append(
            f"{label}={_write(tmp_path / f'{label}.json', _pattern(index), k=depth)}"
        )
    return specs


def _pairs_of(printed: str) -> int:
    return sum(1 for line in printed.splitlines() if line.startswith("| A"))


def test_equal_token_du_66_cap_va_n10_du_55_cap(tmp_path, capsys):
    """Số học đăng ký trước (ADR-0033 B5 + addendum 19/11): C(12,2) = 66, C(11,2) = 55
    cặp, 9 họ/ngân sách (bảy họ + `recall@1`/`recall@3`; K12-4 thêm `hit@10`/
    `hit@k_arm` và `hit@…@0.5` ⇒ 9 họ)."""
    module = _module()
    assert (
        module.main(
            [
                "--budget",
                "equal-token",
                "--samples",
                "100",
                *_fixture(tmp_path, EQUAL_TOKEN),
            ]
        )
        == 0
    )
    printed = capsys.readouterr().out
    assert "family_size=66" in printed
    assert printed.count("family_size=66") == 9
    assert _pairs_of(printed) == 66 * 9
    assert "subset: true" not in printed

    module.main(
        [
            "--budget",
            "n10",
            "--samples",
            "100",
            *_fixture(tmp_path, N10, budget="n10"),
        ]
    )
    printed = capsys.readouterr().out
    assert "family_size=55" in printed
    assert printed.count("family_size=55") == 9
    assert _pairs_of(printed) == 55 * 9
    # A8 không thuộc họ `N = 10` chunk (ADR-0033 B2) ⇒ đưa vào là lỗi, không lặng lẽ
    # thành họ 66 cặp.
    with pytest.raises(SystemExit) as excinfo:
        module.main(
            [
                "--budget",
                "n10",
                "--allow-subset",
                f"A8={_write(tmp_path / 'a8.json', _pattern(8), k=(5, 12))}",
            ]
        )
    assert "không thuộc họ đăng ký" in str(excinfo.value)


def test_p_holm_khong_nho_hon_p_tho_va_nhan_chi_khi_sig(tmp_path, capsys):
    """Holm hiệu chỉnh p chứ không hiệu chỉnh CI; nhãn chỉ khi p Holm < 0,05."""
    module = _module()
    low = {qid: 0.0 for qid in _pattern(0)}
    high = {qid: 1.0 for qid in _pattern(0)}
    specs = [
        f"A0={_write(tmp_path / 'a0.json', low)}",
        f"A1={_write(tmp_path / 'a1.json', high)}",
        # A1 và A2 trùng điểm ⇒ cặp đó p = 1, phải mang nhãn "không tách được".
        f"A2={_write(tmp_path / 'a2.json', high)}",
    ]
    out = tmp_path / "matrix.json"
    assert (
        module.main(
            ["--budget", "equal-token", "--allow-subset", "--out", str(out), *specs]
        )
        == 0
    )
    printed = capsys.readouterr().out
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["seed"] == 20261008
    assert payload["samples"] == 1000
    assert {f["metric"] for f in payload["families"]} == set(
        module.FAMILIES["equal-token"]
    )

    labels = set()
    for family in payload["families"]:
        assert family["family_size"] == 3
        raw = [pair["p_value"] for pair in family["pairs"]]
        # Dấu vết của Holm: hạng cuối nhân 1 nên p lớn nhất không đổi.
        assert max(pair["p_holm"] for pair in family["pairs"]) == max(raw)
        for pair in family["pairs"]:
            assert pair["p_holm"] >= pair["p_value"]
            assert pair["hi"] >= pair["lo"]
            if pair["p_holm"] < 0.05:
                assert pair["label"] in ("hơn", "kém")
            else:
                assert pair["label"] == "không tách được ở n = 8"
            labels.add(pair["label"])
    # A0 kém cả A1 và A2 ở mọi metric; A1 − A2 trong nhiễu.
    assert {"kém", "không tách được ở n = 8"} <= labels
    assert "| A0 − A1 |" in printed and "không tách được ở n = 8" in printed


def test_nhan_khong_tach_duoc_khi_delta_khac_khong_va_p_holm_lon(tmp_path, capsys):
    """Δ ≠ 0 **nhưng** p Holm ≥ 0,05 ⇒ nhãn `không tách được ở n = <n>` (ADR-0033 B5).

    Fixture: A0 = A2 = 0 ở mọi câu, A1 hơn đúng **một** câu ⇒ lệch trung bình ≠ 0
    nhưng resample câu không đưa p dưới 0,05 với n = 8. Đây là ca canh ngưỡng alpha:
    bỏ `p_holm < ALPHA` khỏi `_label` (chỉ còn `diff != 0.0`) thì mọi cặp này thành
    `hơn` và test đỏ — bản cũ không có cặp nào trong vùng đó nên mutation lọt.
    """
    module = _module()
    qids = [f"q{index}" for index in range(8)]
    base = {qid: 0.0 for qid in qids}
    specs = [
        f"A0={_write(tmp_path / 'a0.json', base, k=(5, 12))}",
        f"A1={_write(tmp_path / 'a1.json', base | {'q0': 1.0}, k=(5, 12))}",
        f"A2={_write(tmp_path / 'a2.json', base, k=(5, 12))}",
    ]
    out = tmp_path / "matrix.json"
    assert (
        module.main(
            ["--budget", "equal-token", "--allow-subset", "--out", str(out), *specs]
        )
        == 0
    )
    payload = json.loads(out.read_text(encoding="utf-8"))
    checked = 0
    for family in payload["families"]:
        for pair in family["pairs"]:
            if pair["a"] != "A1":
                continue
            assert pair["diff"] > 0.0
            assert pair["p_holm"] >= module.ALPHA
            assert pair["label"] == "không tách được ở n = 8"
            checked += 1
    assert checked == len(payload["families"])
    assert "không tách được ở n = 8" in capsys.readouterr().out


def test_holm_hieu_chinh_dung_cong_thuc():
    """Holm: nhân `(m − hạng)` rồi lấy cực đại chạy, kẹp về 1 (ADR-0033 B5).

    Số tính tay; không đi qua bootstrap nên chốt được đúng phép hiệu chỉnh — qua CLI
    thì p thô lượng tử hoá theo số mẫu, không phân biệt được Holm với p thô.
    """
    module = _module()
    assert module.holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])
    # 3 × 0,5 > 1 ⇒ kẹp 1; hạng cuối 1 × 0,9 = 0,9 < 1,0 của hạng trước ⇒ cực đại chạy.
    assert module.holm([0.5, 0.9, 0.2]) == pytest.approx([1.0, 1.0, 0.6])
    assert module.holm([]) == []


def test_thieu_cau_hinh_tu_choi_tru_khi_co_co(tmp_path, capsys):
    """Thiếu cấu hình đăng ký ⇒ exit ≠ 0; có `--allow-subset` ⇒ chạy, tự khai subset."""
    module = _module()
    specs = _fixture(tmp_path, ("A0", "A1"))

    with pytest.raises(SystemExit) as excinfo:
        module.main(["--budget", "equal-token", *_fixture(tmp_path, ("A0", "A1"))])
    message = str(excinfo.value)
    assert "thiếu 10/12 cấu hình đăng ký" in message
    assert "66 cặp" in message and "--allow-subset" in message

    out = tmp_path / "subset.json"
    assert (
        module.main(
            ["--budget", "equal-token", "--allow-subset", "--out", str(out), *specs]
        )
        == 0
    )
    printed = capsys.readouterr().out
    assert "subset: true — thiếu A2, A3, A3b, A4" in printed
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["subset"] is True
    assert payload["missing"][:3] == ["A2", "A3", "A3b"]


def test_mau_so_lech_thi_abort(tmp_path):
    """`gold_tuples`/tập qid khác nhau ⇒ abort kèm tên khoá + hai tệp."""
    module = _module()
    base = {"1": 0.0, "2": 1.0}
    other = {"1": 1.0, "2": 0.0}
    a0 = _write(tmp_path / "a0.json", base)
    a1 = _write(tmp_path / "a1.json", other, gold_tuples=4)
    with pytest.raises(SystemExit) as excinfo:
        module.main(
            ["--budget", "equal-token", "--allow-subset", f"A0={a0}", f"A1={a1}"]
        )
    message = str(excinfo.value)
    assert "mẫu số lệch (gold_tuples)" in message
    assert "a0.json" in message and "a1.json" in message

    shifted = _write(tmp_path / "a2.json", {"1": 1.0, "3": 0.0})
    with pytest.raises(SystemExit) as excinfo:
        module.main(
            ["--budget", "equal-token", "--allow-subset", f"A0={a0}", f"A2={shifted}"]
        )
    assert "tập câu của A2" in str(excinfo.value)


def test_thieu_khoa_mau_so_thi_abort(tmp_path):
    """Tệp không `--drop-gold` (thiếu `gold_tuples`) không được coi là cùng mẫu số."""
    module = _module()
    a0 = _write(tmp_path / "a0.json", {"1": 0.0, "2": 1.0})
    no_drop = tmp_path / "a1.json"
    payload = json.loads((tmp_path / "a0.json").read_text(encoding="utf-8"))
    payload.pop("gold_tuples")
    no_drop.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(SystemExit) as excinfo:
        module.main(
            [
                "--budget",
                "equal-token",
                "--allow-subset",
                f"A0={a0}",
                f"A1={no_drop}",
            ]
        )
    message = str(excinfo.value)
    assert "thiếu khoá mẫu số 'gold_tuples'" in message
    assert "a1.json" in message
