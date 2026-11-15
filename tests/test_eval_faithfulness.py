"""Hợp đồng `scripts/eval_faithfulness.py` (ticket p10-07a).

Bốn thứ phải đúng trước khi tin con số faithfulness: tập qid tái lập được, mẫu số ba
mức không lẫn câu Từ chối/xã giao, nhãn judge lạ không lọt thành một mức, và tệp chấm
tay của 07b không để lộ nhãn judge. Không test lượt gọi API/DB (A9: faithfulness không
có seam tự động; nó kiểm bằng 20 câu người chấm chéo ở 07b).
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

REPO_GOLD = "docs/gold"


def _module():
    spec = importlib.util.spec_from_file_location(
        "eval_faithfulness", "scripts/eval_faithfulness.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules["eval_faithfulness"] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def ef():
    return _module()


def test_qid_file_tai_lap_duoc_tu_dev_set_da_commit(ef):
    """Chạy lại luật chọn ra đúng 100 qid cố định, byte-identical với tệp đã commit."""
    path = Path(REPO_GOLD) / ef.QIDS_NAME
    result = ef.verify_qids(Path(REPO_GOLD), path)
    assert result["verified"] is True
    assert result["rows"] == ef.N_QIDS

    # Đổi seed ⇒ đổi tập con (không phải hằng số may mắn).
    pool = ef.load_pool(Path(REPO_GOLD))
    other = {row["qid"] for row in ef.select_qids(pool, seed=ef.SEED + 1)}
    committed = {row["qid"] for row in ef.read_jsonl(path)}
    assert other != committed


def test_parse_sse_bo_heartbeat_va_gop_data(ef):
    text = (
        ": ping\n\n"
        'event: evidence\ndata: {"chunks": [{"n": 1}]}\n\n'
        "event: answer\n"
        'data: {"text": "một",\n'
        'data: "status": "answer"}\n\n'
    )
    events = ef.parse_sse(text)
    assert [name for name, _ in events] == ["evidence", "answer"]
    assert events[1][1]["status"] == "answer"


def test_trich_dan_chi_lay_marker_trong_bang_chung(ef):
    chunks = [
        {"n": 1, "chunk_id": "a", "dia_chi": "Điều 1"},
        {"n": 2, "chunk_id": "b", "dia_chi": "Điều 2"},
    ]
    assert ef.citations("Kết luận [1].\n\nChi tiết: [2, 1] và [7].", chunks) == [
        {"n": 1, "chunk_id": "a", "dia_chi": "Điều 1"},
        {"n": 2, "chunk_id": "b", "dia_chi": "Điều 2"},
    ]
    assert ef.citations("Không trích dẫn.", chunks) == []


def test_parse_judgement_khong_nhan_nhan_la(ef):
    assert ef.parse_judgement('{"nhan": "du_can_cu", "ly_do": "khớp"}') == (
        "du_can_cu",
        "khớp",
    )
    assert ef.parse_judgement('{"nhan": "kha_nghi", "ly_do": "x"}')[0] is None
    assert ef.parse_judgement("không phải JSON")[0] is None


def _row(qid, status, nhan=None, cost=0.001, judge_cost=0.0002, ms=8000):
    return {
        "qid": qid,
        "status": status,
        "nhan": nhan,
        "ly_do": "LY_DO_CUA_JUDGE" if nhan else None,
        "question": f"câu {qid}?",
        "tra_loi": f"trả lời {qid} [1]",
        "bang_chung": [{"n": 1, "chunk_id": "c", "dia_chi": "Điều 1", "noi_dung": "x"}],
        "trich_dan": [{"n": 1, "chunk_id": "c", "dia_chi": "Điều 1"}],
        "model_sinh": {"generator": "model-sinh"},
        "chi_phi_usd": cost,
        "ms": ms,
        # Lượt Từ chối/xã giao không gọi judge ⇒ không có khối này (như lượt thật).
        "judge": (
            {"model": "model-cham", "chi_phi_usd": judge_cost} if nhan else None
        ),
    }


def test_mau_so_ba_muc_khong_an_cau_tu_choi(ef):
    """Từ chối/xã giao/lỗi + `khong_co_menh_de` nằm **ngoài** ba mức."""
    rows = [
        _row("a:1", "answer", "du_can_cu"),
        _row("a:2", "answer_warning", "thieu_can_cu"),
        _row("a:3", "answer", "trai_bang_chung"),
        _row("a:4", "answer", "khong_co_menh_de"),
        _row("a:5", "refusal"),
        _row("a:6", "xa_giao"),
        _row("a:7", "error"),
    ]
    summary = ef.build_report(
        rows, args=SimpleNamespace(max_usd=0.15), qids_path=Path(ef.QIDS_NAME)
    )
    assert summary["scored"] == 3
    assert summary["per_nhan"] == {
        "du_can_cu": 1,
        "thieu_can_cu": 1,
        "trai_bang_chung": 1,
    }
    assert summary["outside_nhan"] == 1
    assert summary["by_status"] == {
        "answer": 3,
        "answer_warning": 1,
        "refusal": 1,
        "xa_giao": 1,
        "error": 1,
    }
    # Ca lệch nhãn = mọi ca khác mức 1, kèm lý do ngắn.
    assert {case["qid"] for case in summary["cases"]} == {"a:2", "a:3"}
    assert all(case["ly_do"] for case in summary["cases"])
    # Chi phí chấm chỉ tính cho 4 câu đã gọi judge (kể cả `khong_co_menh_de`).
    assert summary["total_usd"] == pytest.approx(0.001 * 7 + 0.0002 * 4)


def test_tep_cham_tay_an_nhan_judge(ef, tmp_path):
    rows = [_row(f"a:{i}", "answer", "du_can_cu") for i in range(1, 31)]
    picked = ef.write_blind_pack(rows, tmp_path)
    assert len(picked) == ef.N_SAMPLE
    blind = (tmp_path / ef.BLIND_NAME).read_text(encoding="utf-8")
    # Từ vựng nhãn nằm trong dòng hướng dẫn của người chấm; thứ phải ẩn là **nội dung
    # judge đã gán** (lý do) — nếu không, người chấm thấy trước đáp án.
    assert "Nhãn của bạn" in blind
    assert "LY_DO_CUA_JUDGE" not in blind
    assert blind.count("Nhãn của bạn (") == ef.N_SAMPLE
    labels = json.loads((tmp_path / ef.BLIND_LABELS_NAME).read_text(encoding="utf-8"))
    assert [row["qid"] for row in labels["rows"]] == picked
    # Cùng danh sách câu ở hai tệp ⇒ 07b so được mà người chấm vẫn mù nhãn.
    for qid in picked:
        assert qid in blind


def test_resume_khong_tai_khoan_thi_dung_khong_chay_guest(ef, tmp_path, monkeypatch):
    """Resume mà không có `--account`/`--register` ⇒ dừng, không lặng lẽ thành guest.

    Guest không lưu hội thoại (mất `evidence`) và chỉ 20 câu/giờ, nên lượt resume sẽ
    đứt giữa đường với `tai_khoan = None` (ticket 07a §4). Guard phải cắn **trước**
    `clients_for`/DB: `psycopg.connect` bị chặn để test không chạm mạng mà vẫn thấy
    đường đi khi guard biến mất.
    """

    def _khong_cham_db(*_args, **_kwargs):
        raise AssertionError("guard phải cắn trước khi mở DB")

    monkeypatch.setattr(ef.psycopg, "connect", _khong_cham_db)

    out = tmp_path / "p10-07a"
    out.mkdir()
    ef.write_jsonl(out / ef.ANSWERS_NAME, [_row("a:1", "answer", "du_can_cu")])
    args = SimpleNamespace(
        account=[],
        register=0,
        base_url="http://127.0.0.1:9",
        no_resume=False,
        only=None,
        limit=0,
        max_usd=0.15,
    )
    qids = [{"qid": "a:1"}, {"qid": "a:2"}]
    with pytest.raises(SystemExit) as excinfo:
        ef.generate(args, qids, out)
    message = str(excinfo.value)
    assert "resume cần --account" in message and "--register" in message
    # Không câu nào được chạy: tệp `answers.jsonl` giữ nguyên một dòng.
    assert len(ef.read_jsonl(out / ef.ANSWERS_NAME)) == 1
