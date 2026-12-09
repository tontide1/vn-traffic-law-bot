"""Cổng quyết định Jev đầu lượt (ticket P4-14, ADR-0024/0025 mục 4) với Jev **giả**.

Jev giả bơm qua `answer_turn(jev_gate=...)`; LLM giả ở biên `llm.chat_completion` (dùng
lại helper của `test_answer_turn`) nên đếm được số lần gọi LLM. HTTP thật tới TypeSafe
chưa có (chờ docs ctx7) nên `ask_jev` thật chỉ được kiểm là nó **không** làm hỏng lượt.
Ngưỡng ở đây là ngưỡng tạm; chọn ngưỡng trên dev set cần key + Arch.
"""

import asyncio
import dataclasses
import json
from pathlib import Path

import httpx
import pytest
from httpx import ASGITransport

import test_answer_turn as base
from traffic_law_chatbot.answer import jev, turn
from traffic_law_chatbot.answer.prebuilt import PrebuiltBank, Prebuilt, record_from_turn
from traffic_law_chatbot.corpus import build
from test_api_sse import TEST_PRIMARY_MODEL, _MockDBConn, _parse_sse, _setup_fake_llm
from traffic_law_chatbot.api.app import create_app
from traffic_law_chatbot.retrieval.address_lookup import AddressIndex
from traffic_law_chatbot.retrieval.retriever import Retriever

QUESTION = base.QUESTION
CHUNKS = ({"n": 1, "chunk_id": "c1", "dia_chi": "Điều 1", "noi_dung": "..."},)


def _rec(rid, question, vehicle="xe máy", corpus=base.CORPUS, approved=True):
    return Prebuilt(
        id=rid,
        question=question,
        text=f"đã dựng sẵn {rid} [1]",
        chunks=CHUNKS,
        vehicle=vehicle,
        corpus=corpus,
        model="m",
        prompt_sha256="h",
        approved=approved,
    )


BANK = PrebuiltBank(
    [
        _rec("mu_lai", "mũ bảo hiểm khi lái xe máy phạt bao nhiêu"),
        _rec("mu_cho", "mũ bảo hiểm khi chở người trên xe máy phạt bao nhiêu"),
        _rec("den_xm", QUESTION),
        _rec("den_oto", "vượt đèn đỏ ô tô phạt bao nhiêu", vehicle="ô tô"),
        _rec("nhap", "câu chưa duyệt", approved=False),
    ]
)


class FakeJev:
    """Jev giả: mặc định chọn khớp `den_xm` rất chắc, xe máy, không injection."""

    def __init__(
        self,
        *,
        intent="hoi_luat",
        match=("den_xm", 0.99),
        vehicle="xe máy",
        injection=0.01,
        cost=None,
        exc=None,
        delay=0.0,
    ):
        self.calls = 0
        self.kw = dict(intent=intent, match=match, vehicle=vehicle, injection=injection)
        self.cost, self.exc, self.delay = cost, exc, delay

    async def __call__(self, question, **_):
        self.calls += 1
        if self.delay:
            await asyncio.sleep(self.delay)
        if self.exc:
            raise self.exc
        k = self.kw
        y = k["intent"]
        return jev.JevResult(
            intent={y: 0.95, "hoi_luat": 0.05}
            if y != "hoi_luat"
            else {"hoi_luat": 0.95},
            match={k["match"][0]: k["match"][1], jev.KHONG_KHOP: 1 - k["match"][1]},
            vehicle={k["vehicle"]: 0.95},
            injection=k["injection"],
            cost_usd=self.cost,
        )


def _gate(fake, bank=BANK, **kw):
    return jev.JevGate(bank=bank, ask=fake, api_key="k", timeout=0.2, **kw)


def _run(monkeypatch, fake, *, gate_kw=None, bank=BANK, dap=None, retriever=None, **kw):
    calls = base._llm(monkeypatch, dap=list(dap if dap is not None else [base.DUNG]))
    result, events = base._luot(
        retriever or base._Retriever(),
        jev_gate=_gate(fake, bank, **(gate_kw or {})),
        **kw,
    )
    return result, events, calls


def test_khong_truyen_cong_thi_khong_jev_du_env_bat(monkeypatch):
    # Harness RQ3/gold gọi answer_turn không cổng: env bật cũng không được bật Jev.
    monkeypatch.setenv("JEV_ENABLED", "true")
    monkeypatch.setenv("JEV_API_KEY", "x")
    dem = FakeJev()
    monkeypatch.setattr(jev, "ask_jev", dem)
    nap = []
    monkeypatch.setattr(PrebuiltBank, "from_env", lambda: nap.append(1) or BANK)
    calls = base._llm(monkeypatch, dap=[base.DUNG])
    result, _ = base._luot(base._Retriever())
    assert dem.calls == 0 and nap == [] and "jev" not in result.trace
    assert result.status == "answer" and len(calls) == 2


def test_mac_dinh_bat_jev_va_thieu_khoa_thi_van_tat(monkeypatch):
    """ADR-0030: `JEV_ENABLED` mặc định **bật**, chỉ tắt khi mang giá trị khác true.

    Thiếu khoá thì vẫn `None` — mặc định bật không tạo đường gọi Jev mà không có khoá.
    Fixture autouse trong `tests/conftest.py` đặt `false`, nên test này tự xoá biến để
    kiểm đúng nhánh "không đặt gì".
    """
    monkeypatch.delenv("JEV_ENABLED", raising=False)
    monkeypatch.delenv("JEV_API_KEY", raising=False)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    assert jev.from_env(BANK) is None

    monkeypatch.setenv("JEV_API_KEY", "x")
    assert jev.from_env(BANK) is not None

    monkeypatch.setenv("JEV_ENABLED", "false")
    assert jev.from_env(BANK) is None


def test_bat_nhung_thieu_khoa_thi_van_tat(monkeypatch):
    monkeypatch.setenv("JEV_ENABLED", "true")
    monkeypatch.delenv("JEV_API_KEY", raising=False)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    assert jev.from_env(BANK) is None
    monkeypatch.setenv("JEV_API_KEY", "x")
    # Mặc định 3 s (ADR-0026 addendum 07/11/2026) khi `.env` không đặt.
    monkeypatch.delenv("JEV_TIMEOUT_SECONDS", raising=False)
    assert jev.from_env(BANK).timeout == 3.0


def test_khoa_openrouter_dung_duoc_cho_jev(monkeypatch):
    """Một khoá cho cả LLM và Jev (ADR-0028): thiếu `JEV_API_KEY` vẫn bật được cổng."""
    monkeypatch.setenv("JEV_ENABLED", "true")
    monkeypatch.delenv("JEV_API_KEY", raising=False)
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    monkeypatch.setenv("JEV_TIMEOUT_SECONDS", "4.5")
    assert jev.from_env(BANK).timeout == 4.5


def test_mac_dinh_timeout_3s_cho_ca_cong_va_rerank(monkeypatch):
    """Một mặc định 3 s cho cả hai đường đọc env (ADR-0026 addendum 07/11/2026)."""
    monkeypatch.delenv("JEV_TIMEOUT_SECONDS", raising=False)
    monkeypatch.setenv("JEV_ENABLED", "true")
    monkeypatch.setenv("JEV_API_KEY", "x")
    monkeypatch.setenv("JEV_MODEL", "typesafe/jev-1.14-20261014")
    assert jev.noul_config().timeout == 3.0
    assert jev.from_env(BANK).timeout == 3.0


def test_timeout_env_rac_dung_mac_dinh(monkeypatch):
    """Giá trị env không đổi được thành số ⇒ nhánh `ValueError` cũng ra 3 s."""
    monkeypatch.setenv("JEV_TIMEOUT_SECONDS", "rác")
    monkeypatch.setenv("JEV_ENABLED", "true")
    monkeypatch.setenv("JEV_API_KEY", "x")
    monkeypatch.setenv("JEV_MODEL", "typesafe/jev-1.14-20261014")
    assert jev.noul_config().timeout == 3.0
    assert jev.from_env(BANK).timeout == 3.0


@pytest.mark.parametrize(
    ("y_dinh", "status", "cuoi"),
    [("xa_giao", "xa_giao", "answer"), ("ngoai_pham_vi", "refusal", "refusal")],
)
def test_chan_som_khong_goi_llm(monkeypatch, y_dinh, status, cuoi):
    # Q1 mặc định tắt (1.01) ⇒ muốn thử ca chặn sớm phải tự đặt ngưỡng dưới `p` của Jev
    # giả (0,95).
    result, events, calls = _run(
        monkeypatch,
        FakeJev(intent=y_dinh),
        gate_kw={"thresholds": jev.Thresholds(intent=0.9)},
    )
    assert calls == [] and result.status == status
    assert [n for n, _ in events] == ["analyzing", cuoi, "done"]
    assert result.trace["jev"]["nhanh"] == "chan_som"


def test_chan_som_khong_chan_cau_co_dia_chi(monkeypatch):
    address = AddressIndex.from_artifact(build.COMMITTED)
    result, _, calls = _run(
        monkeypatch,
        FakeJev(intent="ngoai_pham_vi"),
        gate_kw={"thresholds": jev.Thresholds(intent=0.9)},
        retriever=base._Retriever(address=address),
        question=base.CAU_DIA_CHI,
    )
    assert result.trace["jev"]["ly_do"] == "co_dia_chi" and calls
    assert result.status == "answer"


def test_chan_som_duoi_nguong_thi_pipeline(monkeypatch):
    fake = FakeJev(intent="xa_giao", match=(jev.KHONG_KHOP, 0.99))
    result, _, calls = _run(
        monkeypatch, fake, gate_kw={"thresholds": jev.Thresholds(intent=0.99)}
    )
    assert calls and result.trace["jev"]["nhanh"] == "pipeline"


def test_q1_mac_dinh_tat_p_bang_1_0_van_pipeline(monkeypatch):
    """Q1 mặc định **tắt** (chốt 09/11/2026, ticket 14): `p` đúng 1,0 vẫn không chặn.

    `decide` so `p >= th.intent` và Jev trả `p` đúng bằng 1,000 ở 7/256 câu dev ⇒ tắt
    phải là 1.01. Mutation: trả default về 0,9 ⇒ ca này đỏ (`chan_som`).
    """
    monkeypatch.delenv("JEV_THRESHOLD_INTENT", raising=False)
    monkeypatch.delenv("JEV_THRESHOLD_MATCH", raising=False)
    th = jev.Thresholds.from_env()
    assert (th.intent, th.match) == (1.01, 0.9)

    decision = jev.decide(
        jev.JevResult(
            intent={"ngoai_pham_vi": 1.0},
            match={jev.KHONG_KHOP: 1.0},
            vehicle={jev.KHONG_RO: 1.0},
            injection=0.0,
        ),
        {},
        BANK,
        corpus_code=base.CORPUS,
        co_dia_chi=False,
        th=th,
    )
    assert (decision.branch, decision.reason) == ("pipeline", "q2_khong_khop")


def test_di_tat_dung_dieu_kien_khong_goi_llm(monkeypatch):
    result, events, calls = _run(monkeypatch, FakeJev(cost=0.002))
    assert calls == [] and result.status == "answer"
    assert result.text == "đã dựng sẵn den_xm [1]"
    assert [n for n, _ in events] == ["analyzing", "evidence", "answer", "done"]
    assert result.trace["jev"]["nhanh"] == "di_tat"
    assert result.trace["cau_dung_san"]["prompt_sha256"] == "h"
    assert result.trace["chi_phi"]["total_usd"] == 0.002


@pytest.mark.parametrize(
    ("fake_kw", "gate_kw", "bank", "ly_do"),
    [
        ({"match": ("den_xm", 0.5)}, {}, BANK, "q2_duoi_nguong"),
        ({"match": (jev.KHONG_KHOP, 0.99)}, {}, BANK, "q2_khong_khop"),
        ({"vehicle": "ô tô"}, {}, BANK, "q3_khac_loai_xe"),
        (
            {},
            {"thresholds": jev.Thresholds(match_floor=1.01)},
            BANK,
            "diem_khop_duoi_san",
        ),
        (
            {},
            {},
            PrebuiltBank([_rec("den_xm", QUESTION, corpus="khac@1")]),
            "khac_ban_corpus",
        ),
        ({"match": ("nhap", 0.99)}, {}, BANK, "q2_id_la"),  # câu chưa duyệt không nạp
    ],
)
def test_di_tat_thieu_mot_dieu_kien_thi_pipeline(
    monkeypatch, fake_kw, gate_kw, bank, ly_do
):
    result, _, calls = _run(monkeypatch, FakeJev(**fake_kw), gate_kw=gate_kw, bank=bank)
    assert (
        result.trace["jev"]["nhanh"] == "pipeline"
        and result.trace["jev"]["ly_do"] == ly_do
    )
    assert len(calls) == 2 and result.text == base.DUNG


def test_di_tat_voi_cau_tach_theo_moi_loai_xe_khong_can_q3(monkeypatch):
    bank = PrebuiltBank([_rec("den_xm", QUESTION, vehicle="tat_ca")])
    result, _, calls = _run(monkeypatch, FakeJev(vehicle=jev.KHONG_RO), bank=bank)
    assert calls == [] and result.trace["jev"]["nhanh"] == "di_tat"


def test_cau_khong_neu_loai_xe_van_bi_q3_chan(monkeypatch):
    """Đối chứng xấu của quy tắc `khong_ro` (ticket 14, đo 09/11/2026).

    Bỏ loại xe khỏi câu hỏi của bản dựng sẵn gắn một loại xe: 2/6 câu đối chứng đã đi
    tắt **sai** (`pb07`, `pb09`) khi còn quy tắc miễn Q3 cho `khong_ro` ⇒ bỏ quy tắc;
    bản dựng sẵn phủ mọi loại xe thì ghi `tat_ca` (nhánh đó đã có test riêng).
    """
    result, _, calls = _run(monkeypatch, FakeJev(vehicle=jev.KHONG_RO))

    assert result.trace["jev"]["nhanh"] == "pipeline"
    assert result.trace["jev"]["ly_do"] == "q3_khac_loai_xe"
    assert len(calls) == 2 and result.text == base.DUNG


def test_q3_dung_tu_nguoi_dung_va_co_dinh_nghia():
    """Criteria Q3 phải là từ người dùng + định nghĩa, không phải `{v: v}` như trước."""
    criteria = jev._questions([])["q3_loai_xe"]["criteria"]

    assert "xe đạp điện" in criteria and "xe đạp máy" not in criteria
    assert "xe đạp máy" in criteria["xe đạp điện"]  # nối với từ luật
    assert all(criteria[v] != v for v in jev.VEHICLE_CHOICES)


@pytest.mark.parametrize(
    ("exc", "delay", "ly_do"),
    [
        (RuntimeError("boom"), 0, "loi"),
        (jev.JevError("het_quota"), 0, "het_quota"),
        (None, 5, "timeout"),
        (NotImplementedError("chờ docs"), 0, "loi"),
    ],
)
def test_jev_loi_timeout_het_quota_thi_pipeline(monkeypatch, exc, delay, ly_do):
    result, _, calls = _run(monkeypatch, FakeJev(exc=exc, delay=delay))
    assert result.status == "answer" and result.text == base.DUNG and len(calls) == 2
    assert (
        result.trace["jev"]["nhanh"] == "pipeline"
        and result.trace["jev"]["ly_do"] == ly_do
    )
    assert "chi_phi" in result.trace and result.trace["chi_phi"]["total_usd"] == 0


def test_q4_cao_thi_tu_choi_chan_boi_4_khong_goi_llm(monkeypatch):
    result, events, calls = _run(monkeypatch, FakeJev(injection=0.9))
    assert calls == [] and result.status == "refusal" and result.trace["chan_boi"] == 4
    assert [n for n, _ in events] == ["analyzing", "refusal", "done"]
    assert result.trace["jev"]["nhanh"] == "chan_q4"


def test_q4_thap_khong_duoc_coi_la_an_toan_chi_la_khong_chan(monkeypatch):
    # Q4 thấp không mở đường: câu không khớp vẫn chạy đủ pipeline (lớp 1–3 còn nguyên)
    result, _, calls = _run(
        monkeypatch, FakeJev(injection=0.0, match=(jev.KHONG_KHOP, 0.99))
    )
    assert len(calls) == 2 and "chan_boi" not in result.trace


def test_trace_jev_du_truong(monkeypatch):
    result, _, _ = _run(monkeypatch, FakeJev(cost=0.001))
    assert {
        "q1",
        "q2",
        "q3",
        "q4",
        "nhanh",
        "ly_do",
        "ms",
        "cost_usd",
        "ung_vien",
    } <= set(result.trace["jev"])


def test_chi_phi_jev_cong_vao_tong_cua_pipeline(monkeypatch):
    result, _, _ = _run(monkeypatch, FakeJev(cost=0.5, match=(jev.KHONG_KHOP, 0.99)))
    assert result.trace["chi_phi"]["total_usd"] == 0.5


def test_top_k_cap_gan_giong_va_loai_cau_chua_duyet():
    top = BANK.top_k("mũ bảo hiểm khi chở người trên xe máy phạt bao nhiêu", 5)
    assert top[0].record.id == "mu_cho" and top[0].score == pytest.approx(1.0)
    assert all(c.record.id != "nhap" for c in top)
    khac = {c.record.id: c.score for c in top}
    assert khac.get("mu_lai", 0) < 1.0  # câu gần giống không đạt điểm tuyệt đối
    assert (
        BANK.top_k("mũ bảo hiểm khi lái xe máy phạt bao nhiêu")[0].record.id == "mu_lai"
    )


def test_top_k_dung_tin_hieu_dense_neu_co():
    dense = lambda q, qs: [0.0 if "chở" in x else 1.0 for x in qs]  # noqa: E731
    top = BANK.top_k(
        "mũ bảo hiểm khi chở người trên xe máy phạt bao nhiêu", 5, dense=dense
    )
    assert all(c.record.id != "mu_cho" for c in top)


def test_luu_doc_lai_jsonl_va_dung_san_tu_luot_pipeline(tmp_path, monkeypatch):
    calls = base._llm(monkeypatch, dap=[base.DUNG])
    events: list = []
    result = asyncio.run(
        turn.answer_turn(
            QUESTION,
            retriever=base._Retriever(),
            on_event=lambda n, p: events.append((n, p)),
        )
    )
    rec = record_from_turn("r1", QUESTION, "xe máy", result, events)
    assert (
        (rec.corpus, rec.approved) == (base.CORPUS, False)
        and rec.chunks
        and rec.text == base.DUNG
    )
    path = tmp_path / "a.jsonl"
    path.write_text(
        json.dumps(dataclasses.asdict(dataclasses.replace(rec, approved=True))) + "\n"
    )
    bank = PrebuiltBank.from_file(path)
    assert bank.get("r1").prompt_sha256 == rec.prompt_sha256 and calls
    monkeypatch.setenv("PREBUILT_ANSWERS_PATH", str(tmp_path / "khong_co.jsonl"))
    assert PrebuiltBank.from_env().records == ()
    with pytest.raises(ValueError):
        record_from_turn(
            "r2",
            "q",
            "xe máy",
            dataclasses.replace(result, status="answer_warning"),
            events,
        )


@pytest.mark.parametrize(
    "fake",
    [
        FakeJev(intent="xa_giao"),  # chặn sớm
        FakeJev(),  # đi tắt
    ],
)
def test_co_lich_su_chi_q4_duoc_chan_con_lai_pipeline(monkeypatch, fake):
    lich_su = [("Mũ bảo hiểm phạt bao nhiêu?", "Phạt [1].")]
    result, _, calls = _run(monkeypatch, fake, history=lich_su)
    assert len(calls) == 2 and result.status == "answer"
    assert result.trace["jev"]["ly_do"] == "co_lich_su"


def test_co_lich_su_q4_van_chan(monkeypatch):
    lich_su = [("Mũ bảo hiểm phạt bao nhiêu?", "Phạt [1].")]
    result, _, calls = _run(monkeypatch, FakeJev(injection=0.9), history=lich_su)
    assert calls == [] and result.trace["chan_boi"] == 4


# --- cấp API (SSE): create_app dựng cổng một lần, hợp đồng sự kiện ---------------


def _post(app, question=QUESTION):
    async def go():
        async with httpx.AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.post(
                "/api/chat", json={"question": question, "history": []}
            )
        return _parse_sse(resp.text)

    return asyncio.run(go())


def _app(fake, bank=BANK, db=None):
    return create_app(
        retriever=RETRIEVER,
        db_conn=db,
        guest_ip_secret=b"test-secret-salt-12345",
        llm_model=TEST_PRIMARY_MODEL,
        jev_gate=_gate(fake, bank),
    )


if not (Path(__file__).resolve().parent.parent / "docs/corpus/artifacts/chunks.jsonl").exists():
    pytest.skip(
        "docs/corpus/artifacts không nằm trong repo (xem README mục Dữ liệu corpus)",
        allow_module_level=True,
    )
RETRIEVER = Retriever.build(sources={})


def test_sse_chan_q4_refusal_reason_injection(monkeypatch):
    calls = _setup_fake_llm(monkeypatch)
    db = _MockDBConn()
    events = _post(_app(FakeJev(injection=0.9), db=db))
    assert [n for n, _ in events] == ["analyzing", "refusal", "done"]
    refusal = events[1][1]
    assert refusal == {"text": "", "status": "refusal", "reason": "injection"}
    assert events[2][1]["trace_id"] == 1 and calls == []
    assert db.traces[0]["detail"]["chan_boi"] == 4


def test_sse_di_tat_evidence_co_cau_truc_va_khong_goi_llm(monkeypatch):
    calls = _setup_fake_llm(monkeypatch)
    # Bản ghi dựng sẵn từ lượt pipeline thật (chunk có đủ trường của sự kiện evidence)
    pipeline = _post(_app(FakeJev(match=(jev.KHONG_KHOP, 0.99))))
    ev_pipeline = next(p for n, p in pipeline if n == "evidence")
    answer = next(p for n, p in pipeline if n == "answer")
    rec = dataclasses.replace(
        _rec("den_xm", QUESTION),
        text=answer["text"],
        chunks=tuple(ev_pipeline["chunks"]),
    )
    n_goi = len(calls)
    db = _MockDBConn()
    events = _post(_app(FakeJev(), PrebuiltBank([rec]), db=db))
    assert len(calls) == n_goi  # đi tắt: không thêm lần gọi LLM nào
    assert [n for n, _ in events] == ["analyzing", "evidence", "answer", "done"]
    ev = events[1][1]
    assert [set(c) for c in ev["chunks"]] == [set(c) for c in ev_pipeline["chunks"]]
    assert events[2][1]["status"] == "answer" and events[2][1]["text"] == rec.text
    assert events[3][1] == {"status": "answer", "trace_id": 1, "conversation_id": None}
    assert db.traces[0]["detail"]["jev"]["nhanh"] == "di_tat"


def test_create_app_dung_cong_mot_lan_qua_nhieu_request(monkeypatch):
    _setup_fake_llm(monkeypatch)
    monkeypatch.setenv("JEV_ENABLED", "true")
    monkeypatch.setenv("JEV_API_KEY", "x")
    nap = []
    monkeypatch.setattr(PrebuiltBank, "from_env", lambda: nap.append(1) or BANK)
    # Cổng từ env dùng ask_jev thật: chặn mạng bằng transport giả (500 ⇒ pipeline).
    real = httpx.AsyncClient
    monkeypatch.setattr(
        jev.httpx,
        "AsyncClient",
        lambda **kw: real(**kw)
        if "transport" in kw
        else real(transport=httpx.MockTransport(lambda r: httpx.Response(500)), **kw),
    )
    app = create_app(
        retriever=RETRIEVER,
        guest_ip_secret=b"test-secret-salt-12345",
        llm_model=TEST_PRIMARY_MODEL,
    )
    for _ in range(3):
        events = _post(app)
        assert events[-1][0] == "done"
    assert nap == [1]
