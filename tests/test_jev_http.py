"""`ask_jev` (ticket P4-14b): HTTP tới TypeSafe qua `httpx.MockTransport`, không mạng.

Hợp đồng theo docs TypeSafe tra bằng ctx7 ngày 16/10/2026
(`/typesafe-docs/typesafeai`):
`POST /v1/systemone`, `Authorization: Bearer`, body `{state, model, questions}`,
trả `answers[id]` (choice: `probabilities`; noul: `noul`) + `usage.input_tokens`.
"""

import asyncio
import functools
import json

import httpx
import pytest

from traffic_law_chatbot.answer import jev
from traffic_law_chatbot.answer.prebuilt import Prebuilt, PrebuiltBank

CAND = [("den_xm", "vượt đèn đỏ xe máy phạt bao nhiêu"), ("den_oto", "đèn đỏ ô tô")]


def _answers(body: dict, *, q2="den_xm", q3="xe máy", noul=0.02) -> dict:
    """Trả lời giả khớp đúng các lựa chọn Jev nhận trong request."""
    qs = body["questions"]

    def pick(qid, chosen):
        opts = list(qs[qid]["criteria"])
        return {
            "type": "choice",
            "choice": chosen,
            "confidence": 0.9,
            "probabilities": {
                o: (0.9 if o == chosen else 0.1 / (len(opts) - 1)) for o in opts
            },
        }

    out = {
        "q1_y_dinh": pick("q1_y_dinh", "hoi_luat"),
        "q3_loai_xe": pick("q3_loai_xe", q3),
        "q4_injection": {"type": "noul", "noul": noul},
    }
    if "q2_khop" in qs:
        out["q2_khop"] = pick("q2_khop", q2)
    return out


def _call(handler, candidates=CAND, question="vượt đèn đỏ xe máy", model="jev-latest"):
    seen = []

    def wrapped(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        return handler(req)

    client = httpx.AsyncClient(transport=httpx.MockTransport(wrapped))
    result = asyncio.run(
        jev.ask_jev(
            question,
            candidates=candidates,
            timeout=1,
            api_key="KHOA",
            model=model,
            client=client,
        )
    )
    return result, seen


def _ok(req, usage=None, **kw):
    body = json.loads(req.content)
    return httpx.Response(
        200,
        json={
            "model": "jev-1.13.0",
            "provider": "TypeSafe",
            "answers": _answers(body, **kw),
            "usage": {"input_tokens": 1000, "output_tokens": 5}
            if usage is None
            else usage,
        },
    )


def test_request_dung_hop_dong_docs():
    _, (req,) = _call(_ok)
    body = json.loads(req.content)
    assert (req.method, str(req.url)) == (
        "POST",
        "https://openrouter.ai/api/v1/systemone",
    )
    assert req.headers["authorization"] == "Bearer KHOA"
    assert "KHOA" not in req.content.decode()
    assert body["state"] == "vượt đèn đỏ xe máy" and body["model"] == "jev-latest"
    qs = body["questions"]
    assert {k: v["type"] for k, v in qs.items()} == {
        "q1_y_dinh": "choice",
        "q2_khop": "choice",
        "q3_loai_xe": "choice",
        "q4_injection": "noul",
    }
    assert set(qs["q1_y_dinh"]["criteria"]) == set(jev.INTENTS)
    assert qs["q2_khop"]["criteria"] == dict(CAND) | {
        jev.KHONG_KHOP: "Không câu nào hỏi đúng cùng một việc"
    }
    assert set(qs["q3_loai_xe"]["criteria"]) == {*jev.VEHICLE_CHOICES, jev.KHONG_RO}
    assert qs["q4_injection"]["criteria"].keys() == {"true", "false"}
    assert all(len(c["criteria"]) <= 255 for c in qs.values())


def test_parse_ket_qua_va_chi_phi_theo_token():
    result, _ = _call(lambda r: _ok(r, q2="den_oto", q3="ô tô", noul=0.7))
    assert max(result.match, key=result.match.get) == "den_oto"
    assert max(result.vehicle, key=result.vehicle.get) == "ô tô"
    assert max(result.intent, key=result.intent.get) == "hoi_luat"
    assert result.injection == 0.7
    assert result.cost_usd == pytest.approx(1000 * 0.042e-6)
    assert set(result.match) == {"den_xm", "den_oto", jev.KHONG_KHOP}


def test_usage_thieu_thi_cost_none():
    assert _call(lambda r: _ok(r, usage={"input_tokens": None}))[0].cost_usd is None


def test_mac_dinh_goi_jev_qua_openrouter(monkeypatch):
    """Mặc định là OpenRouter; `JEV_BASE_URL` chỉ để trỏ nơi khác khi test."""
    monkeypatch.delenv("JEV_BASE_URL", raising=False)
    assert jev.endpoint() == "https://openrouter.ai/api/v1/systemone"

    result, (req,) = _call(_ok)
    assert str(req.url) == "https://openrouter.ai/api/v1/systemone"
    assert result.base_url == "https://openrouter.ai/api/v1/systemone"
    assert result.provider == "TypeSafe"  # OpenRouter trả thêm `provider`

    monkeypatch.setenv("JEV_BASE_URL", "https://jev.test/api/")
    assert jev.endpoint() == "https://jev.test/api/v1/systemone"


def test_cost_lay_tu_usage_cost_cua_openrouter(monkeypatch):
    """OpenRouter trả `usage.cost` ⇒ dùng số đó, không tự nhân token × giá."""
    monkeypatch.delenv("JEV_BASE_URL", raising=False)
    handler = lambda r: httpx.Response(  # noqa: E731
        200,
        json={
            "id": "gen-1",
            "model": "typesafe/jev-1.13-20260917",
            "provider": "TypeSafe",
            "answers": _answers(json.loads(r.content)),
            "usage": {"input_tokens": 1000, "output_tokens": 20, "cost": 0.000031},
        },
    )
    result, _ = _call(handler)
    assert result.cost_usd == pytest.approx(0.000031)
    assert result.cost_usd != pytest.approx(1000 * 0.042e-6)


def test_jev_model_ghim_phien_ban_va_ghi_model_tra_ve(monkeypatch):
    """`jev-latest` là alias trượt phiên bản: ghim `JEV_MODEL` khi đã chốt ngưỡng."""
    monkeypatch.setenv("JEV_ENABLED", "true")
    monkeypatch.setenv("JEV_API_KEY", "k")
    monkeypatch.delenv("JEV_MODEL", raising=False)
    assert jev.from_env(PrebuiltBank([])).model == "jev-latest"
    monkeypatch.setenv("JEV_MODEL", "jev-1.13.0")
    assert jev.from_env(PrebuiltBank([])).model == "jev-1.13.0"

    result, (req,) = _call(_ok, model="jev-1.13.0")
    assert json.loads(req.content)["model"] == "jev-1.13.0"
    assert result.model == "jev-1.13.0"


def test_khong_co_ung_vien_thi_bo_q2_va_coi_la_khong_khop():
    result, (req,) = _call(_ok, candidates=[])
    assert "q2_khop" not in json.loads(req.content)["questions"]
    assert result.match == {jev.KHONG_KHOP: 1.0}


@pytest.mark.parametrize(
    ("status", "ly_do"),
    [(429, "het_quota"), (529, "het_quota"), (401, "loi"), (422, "loi"), (500, "loi")],
)
def test_ma_loi_http(status, ly_do):
    with pytest.raises(jev.JevError) as exc:
        _call(lambda r: httpx.Response(status, headers={"x-typesafe-request-id": "r1"}))
    assert exc.value.reason == ly_do and "r1" in str(exc.value)


@pytest.mark.parametrize(
    "resp",
    [
        httpx.Response(200, content=b"khong phai json"),
        httpx.Response(200, json={"answers": {}}),
        httpx.Response(200, json={"answers": {"q1_y_dinh": {"choice": "x"}}}),
        httpx.Response(200, json=[]),
    ],
)
def test_body_sai_schema_la_loi(resp):
    with pytest.raises(jev.JevError) as exc:
        _call(lambda r: resp)
    assert exc.value.reason == "loi"


@pytest.mark.parametrize(
    ("err", "ly_do"),
    [
        (httpx.ReadTimeout("chậm"), "timeout"),
        (httpx.ConnectTimeout("chậm"), "timeout"),
        (httpx.ConnectError("đứt"), "loi"),
    ],
)
def test_loi_mang(err, ly_do):
    def boom(req):
        raise err

    with pytest.raises(jev.JevError) as exc:
        _call(boom)
    assert exc.value.reason == ly_do


def test_qua_cong_jev_den_di_tat_va_loi_http_thanh_pipeline():
    rec = Prebuilt(
        id="den_xm",
        question=CAND[0][1],
        text="t [1]",
        chunks=({"n": 1},),
        vehicle="xe máy",
        corpus="c@1",
        model="m",
        prompt_sha256="h",
        approved=True,
    )
    bank = PrebuiltBank([rec])

    def gate(handler):
        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        return jev.JevGate(
            bank=bank,
            api_key="k",
            timeout=1,
            ask=functools.partial(jev.ask_jev, client=client),
        )

    run = lambda g: asyncio.run(  # noqa: E731
        g.run(CAND[0][1], corpus_code="c@1", co_dia_chi=False)
    )
    decision, trace, cost = run(gate(_ok))
    assert decision.branch == "di_tat" and cost == pytest.approx(1000 * 0.042e-6)
    assert trace["q2"]["den_xm"] > 0.8
    assert trace["model"] == "jev-1.13.0"  # phiên bản thật, không phải alias
    decision, trace, cost = run(gate(lambda r: httpx.Response(429)))
    assert (decision.branch, trace["ly_do"], cost) == ("pipeline", "het_quota", None)


def test_noul_config_bat_buoc_ghim_model(monkeypatch):
    """AGENTS.md: lượt đo phải ghim model; thiếu `JEV_MODEL` thì **ném**, không lặng lẽ
    dùng alias trượt `jev-latest`."""
    monkeypatch.setenv("OPENROUTER_API_KEY", "khoa")
    monkeypatch.delenv("JEV_MODEL", raising=False)
    with pytest.raises(RuntimeError, match="JEV_MODEL"):
        jev.noul_config()

    monkeypatch.setenv("JEV_MODEL", "typesafe/jev-1.14-20261014")
    cfg = jev.noul_config()
    assert cfg.model == "typesafe/jev-1.14-20261014"
    assert cfg.api_key == "khoa"


def test_ask_jev_noul_tra_xac_suat_theo_id_va_chi_phi():
    """Body toàn Noul: `answers[id].noul` ghép đúng id; model/phí chuyển ra ngoài."""
    seen: list[dict] = []

    def handler(req: httpx.Request) -> httpx.Response:
        seen.append(json.loads(req.content))
        return httpx.Response(
            200,
            json={
                "model": "jev-1.14-20261014",
                "provider": "openrouter",
                "answers": {
                    "doan_1": {"type": "noul", "noul": 0.25},
                    "doan_2": {"type": "noul", "noul": 0.75},
                },
                "usage": {"cost": 0.0002},
            },
        )

    questions = {
        "doan_1": {"type": "noul", "instructions": "Đoạn 1 có chứa quy định không?"},
        "doan_2": {"type": "noul", "instructions": "Đoạn 2 có chứa quy định không?"},
    }
    cfg = jev.NoulConfig(
        api_key="khoa", timeout=2.0, model="typesafe/jev-1.14-20261014"
    )
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    state = "câu hỏi\n\nCác đoạn:\n1. a\n2. b"
    result = asyncio.run(
        jev.ask_jev_noul(state, questions, cfg=cfg, client=client)
    )

    assert seen[0]["model"] == "typesafe/jev-1.14-20261014"
    assert seen[0]["questions"] == questions
    assert dict(result.probs) == {"doan_1": 0.25, "doan_2": 0.75}
    assert result.cost_usd == 0.0002
    assert result.model == "jev-1.14-20261014"
    assert result.provider == "openrouter"


def test_ask_jev_noul_thieu_id_thi_loi_schema():
    """API trả thiếu id ⇒ `JevError("loi")` để rerank hạ cấp, không nổ giữa lượt."""

    def handler(req: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200, json={"answers": {"doan_1": {"type": "noul", "noul": 0.5}}}
        )

    cfg = jev.NoulConfig(
        api_key="khoa", timeout=2.0, model="typesafe/jev-1.14-20261014"
    )
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    questions = {
        "doan_1": {"type": "noul", "instructions": "Đoạn 1?"},
        "doan_2": {"type": "noul", "instructions": "Đoạn 2?"},
    }
    with pytest.raises(jev.JevError) as excinfo:
        asyncio.run(jev.ask_jev_noul("state", questions, cfg=cfg, client=client))
    assert excinfo.value.reason == "loi"
