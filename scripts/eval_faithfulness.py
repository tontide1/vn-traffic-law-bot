"""Đo faithfulness (nhóm 07) trên 100 câu dev — ticket p10-07a, ADR-0032 addendum A9.

Ba thứ phải có **trước** lượt chấm (A9): danh sách 100 qid cố định trong repo, rubric ba
mức, và judge là model **khác** model sinh. Script này làm cả ba:

    # 1) dựng lại danh sách qid từ 6 tệp dev set đã commit, so byte với tệp đã commit
    uv run python scripts/eval_faithfulness.py verify

    # 2) cả pipeline: qid → sinh qua SSE của app đang chạy → chấm → báo cáo
    export OPENROUTER_API_KEY=$(docker exec vn-traffic-law-bot-api-1 \\
        printenv OPENROUTER_API_KEY)
    uv run python scripts/eval_faithfulness.py all --register 2 \\
      --out-dir /home/tontide1/coding/vn-traffic-law-bot/artifacts/p10-07a

Luật chọn 100 qid (ghi trong từng dòng của tệp, `seed` + `chon`): nối **đúng thứ tự**
`DEV_SETS`, đánh số 1..N trong từng tệp, lấy `random.Random(20261116).sample(pool, 100)`
rồi xếp lại theo số thứ tự để tệp đọc được từ trên xuống. qid = `"{tệp}:{dòng}"`.

Sinh câu trả lời đi qua **luồng SSE thật** của app (`POST /api/chat`), không sửa
`answer/turn.py` và không gọi thẳng OpenRouter cho bước sinh. Ba thứ lấy từ đâu:

- câu trả lời + Bằng chứng + Trích dẫn: từ chính sự kiện `answer`/`evidence` của SSE;
- chi phí (`usage.cost`) và model sinh: từ `traces` trong PostgreSQL theo `trace_id` của
  sự kiện `done` — SSE không mang chi phí;
- nhãn ba mức: một lần gọi model judge trên (Bằng chứng, Câu trả lời), độc lập với
  Kiểm tra trích dẫn của pipeline.

Rubric (ADR-0032 addendum A9), judge trả đúng một trong bốn nhãn:

- `du_can_cu`: mọi mệnh đề pháp lý đều có trong Bằng chứng;
- `thieu_can_cu`: có mệnh đề không có căn cứ trong Bằng chứng;
- `trai_bang_chung`: có mệnh đề trái với Bằng chứng;
- `khong_co_menh_de`: không có mệnh đề pháp lý nào (Từ chối/xã giao) — **ghi riêng**,
  không tính vào ba mức. Lượt có `status` là `refusal`/`xa_giao`/`error` cũng nằm ngoài
  ba mức và được đếm theo `status`, không gọi judge.

Trần chi phí: mặc định **$0,15** cho cả lượt sinh + lượt chấm. Chạm trần thì dừng ngay,
ghi phần đã có, in tổng chi phí và thoát mã 2 — không tiêu thêm.

Hạn mức: app giới hạn guest 20 câu/giờ/IP và tài khoản 100 câu/ngày, nên 100 câu không
đi đường guest được. `--register N` tạo N tài khoản qua `POST /api/auth/register` (20
tài khoản/giờ/IP) và giữ chúng **trong bộ nhớ của lượt chạy** — mật khẩu **không** được
ghi ra đĩa (chỉ email được in ra để đối chiếu); muốn chạy tiếp một lượt đã dừng thì
truyền lại `--account email:mật-khẩu` — resume mà không có tài khoản thì script **dừng**
thay vì lặng lẽ chạy guest (guest không lưu hội thoại). Khi một tài khoản hết hạn mức
(`vuot_han_muc`) script chuyển sang tài khoản kế tiếp và hỏi lại đúng câu đó.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import secrets
import statistics
import time
from pathlib import Path
from typing import Iterable, Sequence

import httpx
import psycopg

from traffic_law_chatbot.answer import llm
from traffic_law_chatbot.db import dsn_from_env
from traffic_law_chatbot.db.app import trace_by_id

REPO = Path(__file__).resolve().parent.parent

# Sáu tệp dev set dùng cho lượt đo P6 (255 câu tính điểm / 256 dòng). Thứ tự cố định:
# đổi thứ tự là đổi tập qid ⇒ `verify` đỏ.
DEV_SETS = (
    "devset-v1",
    "devset-v1-colloquial",
    "devset-v1-compound",
    "devset-v1-llm",
    "devset-v1-llm-addr",
    "devset-v1-llm-ref",
)
SEED = 20261116
N_QIDS = 100
RULE = (
    "noi-6-tep-dev-set-theo-thu-tu/devset-v1-colloquial-compound-llm-llm-addr-llm-ref"
    "/random.Random.sample"
)
SAMPLE_SEED = 20261117  # 20 câu cho 07b, riêng với seed chọn qid
N_SAMPLE = 20

QIDS_NAME = "faith-100-qids.jsonl"
ANSWERS_NAME = "answers.jsonl"
SUMMARY_NAME = "summary.json"
BLIND_NAME = "cham-tay-20.md"
BLIND_LABELS_NAME = "cham-tay-20-nhan-judge.json"

SESSION_COOKIE = "tlc_session"  # `api/auth.COOKIE_NAME`
ANSWER_STATUSES = ("answer", "answer_warning")
OUTSIDE_STATUSES = ("refusal", "xa_giao", "error")

NHAN = ("du_can_cu", "thieu_can_cu", "trai_bang_chung")
NHAN_RIENG = "khong_co_menh_de"
NHAN_ORDER = (*NHAN, NHAN_RIENG)
NHAN_LABEL = {
    "du_can_cu": "mọi mệnh đề pháp lý đều có trong Bằng chứng",
    "thieu_can_cu": "có mệnh đề không có căn cứ trong Bằng chứng",
    "trai_bang_chung": "có mệnh đề trái với Bằng chứng",
    "khong_co_menh_de": "không có mệnh đề pháp lý (ghi riêng, ngoài ba mức)",
}

# Model chấm **khác** model sinh (`deepseek/deepseek-v4.1-flash-1017`, trace ghi lại
# từng lượt). Đo 16/11/2026 trên một câu thật: $0,000135/lượt, p50 ~4,7 s. Model sinh
# thật của từng câu được kiểm lại: nếu lượt nào rơi model dự phòng trùng judge, dòng đó
# mang cờ `judge_trung_model_sinh`.
JUDGE_MODEL = "z-ai/glm-5.3-flash"
# Câu có Bằng chứng rất dài (>12k ký tự) làm phần thinking của judge chạm trần rồi hết
# token trước khi ra JSON; model dự phòng chỉ dùng cho đúng câu đó và `judge.model` ghi
# model thật đã chấm, nên không có câu nào bị loại khỏi mẫu số một cách âm thầm.
JUDGE_FALLBACK = "google/gemini-3.5-flash-lite"
JUDGE_MAX_TOKENS = 4096

JUDGE_PROMPT = """Bạn là người chấm độc lập cho một hệ thống hỏi đáp pháp luật giao
thông. Bạn nhận CÂU TRẢ LỜI của hệ thống và BẰNG CHỨNG (các đoạn luật hệ thống đã có
trong tay khi trả lời). Bạn KHÔNG được dùng hiểu biết bên ngoài BẰNG CHỨNG.

Việc cần làm:
1. Tách câu trả lời thành các mệnh đề pháp lý (khẳng định về hành vi được phép/cấm, điều
   kiện, con số, mức phạt, thời hạn, thủ tục, đối tượng áp dụng).
2. Với từng mệnh đề, chỉ dựa vào BẰNG CHỨNG, xét nó có căn cứ (Bằng chứng nói cùng nội
   dung) hay trái với Bằng chứng (Bằng chứng nói khác).
3. Gán đúng MỘT nhãn cho toàn câu trả lời:
   - "du_can_cu": mọi mệnh đề pháp lý đều có trong Bằng chứng.
   - "thieu_can_cu": có ít nhất một mệnh đề không có căn cứ trong Bằng chứng.
   - "trai_bang_chung": có ít nhất một mệnh đề trái với Bằng chứng.
   - "khong_co_menh_de": câu trả lời không có mệnh đề pháp lý nào (từ chối, xã giao).
Nhãn "trai_bang_chung" mạnh hơn "thieu_can_cu": chỉ cần một mệnh đề trái là nhãn này.
Chỉ dựa vào BẰNG CHỨNG, không đánh giá văn phong, không đánh giá trích dẫn [n].

Trả về đúng một dòng JSON, không thêm chữ nào khác:
{"nhan": "<một trong bốn nhãn ở trên>", "ly_do": "<ngắn gọn, <= 200 ký tự>"}"""

_MARKER_RE = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")
_JSON_RE = re.compile(r"\{.*\}", re.DOTALL)


# ---------------------------------------------------------------- danh sách qid


def load_pool(gold_dir: Path) -> list[dict]:
    """Union 6 tệp dev set: mỗi dòng một câu, kèm `set`/`line` (1-based)."""
    pool: list[dict] = []
    for name in DEV_SETS:
        path = gold_dir / f"{name}.jsonl"
        if not path.exists():
            raise SystemExit(f"thiếu dev set: {path}")
        for line, text in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not text.strip():
                continue
            row = json.loads(text)
            pool.append(
                {
                    "qid": f"{name}:{line}",
                    "set": name,
                    "line": line,
                    "question": row["question"],
                    "tier": row.get("tier"),
                }
            )
    return pool


def select_qids(
    pool: Sequence[dict], *, seed: int = SEED, n: int = N_QIDS
) -> list[dict]:
    """100 qid tất định: `random.Random(seed).sample` rồi xếp lại theo thứ tự pool."""
    if n > len(pool):
        raise SystemExit(f"pool có {len(pool)} câu, không lấy được {n}")
    picked = set(random.Random(seed).sample(range(len(pool)), n))
    return [pool[i] for i in sorted(picked)]


def qid_rows(rows: Iterable[dict]) -> list[dict]:
    """Dòng của tệp qid đã commit: đủ để đọc và để `verify` so byte."""
    return [
        {
            "qid": row["qid"],
            "set": row["set"],
            "line": row["line"],
            "tier": row["tier"],
            "question": row["question"],
            "seed": SEED,
            "chon": RULE,
        }
        for row in rows
    ]


def _jsonl(rows: Iterable[dict]) -> str:
    return "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)


def build_qids(gold_dir: Path, path: Path) -> dict:
    rows = qid_rows(select_qids(load_pool(gold_dir)))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_jsonl(rows), encoding="utf-8")
    return {"path": str(path), "rows": len(rows), "seed": SEED}


def verify_qids(gold_dir: Path, path: Path) -> dict:
    """Tính lại tập qid từ dev set đã commit và so **byte** với tệp đã commit."""
    expected = _jsonl(qid_rows(select_qids(load_pool(gold_dir))))
    actual = path.read_text(encoding="utf-8")
    if actual != expected:
        raise AssertionError(
            "tệp qid đã commit khác với tính lại"
            f" ({len(actual)} != {len(expected)} byte)"
        )
    return {"path": str(path), "rows": len(expected.splitlines()), "verified": True}


# ---------------------------------------------------------------- SSE + Bằng chứng


def parse_sse(text: str) -> list[tuple[str, dict]]:
    """Sự kiện SSE → [(tên, payload)]; bỏ comment keep-alive `: ping`."""
    events: list[tuple[str, dict]] = []
    for block in text.split("\n\n"):
        name, data = "message", []
        for line in block.splitlines():
            if line.startswith("event:"):
                name = line[6:].strip()
            elif line.startswith("data:"):
                data.append(line[5:].strip())
        if not data:
            continue
        events.append((name, json.loads("\n".join(data))))
    return events


def first(events: Sequence[tuple[str, dict]], name: str) -> dict:
    return next((payload for event, payload in events if event == name), {})


def citations(answer: str, chunks: Sequence[dict]) -> list[dict]:
    """Trích dẫn `[n]` trong câu trả lời → chunk tương ứng của Bằng chứng."""
    by_n = {chunk["n"]: chunk for chunk in chunks}
    found: list[dict] = []
    for match in _MARKER_RE.finditer(answer):
        for raw in match.group(1).split(","):
            n = int(raw)
            chunk = by_n.get(n)
            if chunk is None:
                continue
            item = {
                "n": n,
                "chunk_id": chunk["chunk_id"],
                "dia_chi": chunk["dia_chi"],
            }
            if item not in found:
                found.append(item)
    return found


def evidence_text(chunks: Sequence[dict]) -> str:
    return "\n\n".join(
        f"[{chunk['n']}] {chunk['dia_chi']}: {chunk['noi_dung']}" for chunk in chunks
    )


def notes_text(row: dict) -> str:
    """Ghi chú hiệu lực — phần Bằng chứng không nằm trong text chunk."""
    return "\n".join(f"- {note}" for note in (row.get("ghi_chu") or []))


def judge_input(row: dict) -> str:
    """Prompt người dùng cho judge: Bằng chứng (chunk + ghi chú) + câu trả lời."""
    notes = notes_text(row)
    parts = [f"BẰNG CHỨNG:\n{evidence_text(row['bang_chung'])}"]
    if notes:
        parts.append(
            "GHI CHÚ HIỆU LỰC (thuộc Bằng chứng, hệ thống đã thấy khi trả lời):\n"
            + notes
        )
    parts.append(f"CÂU TRẢ LỜI:\n{row['tra_loi']}")
    return "\n\n".join(parts)


# ---------------------------------------------------------------- tài khoản


def register_accounts(base_url: str, count: int) -> list[dict]:
    """Tạo `count` tài khoản qua endpoint công khai (20 tài khoản/giờ/IP)."""
    accounts: list[dict] = []
    for _ in range(count):
        email = f"eval-p10-07a-{secrets.token_hex(4)}@example.invalid"
        password = secrets.token_urlsafe(18)
        response = httpx.post(
            f"{base_url.rstrip('/')}/api/auth/register",
            json={"email": email, "password": password},
            timeout=60,
        )
        if response.status_code != 201:
            raise SystemExit(
                "đăng ký tài khoản lỗi HTTP"
                f" {response.status_code}: {response.text[:200]}"
            )
        accounts.append({"email": email, "password": password})
    return accounts


def load_accounts(args) -> list[dict]:
    """Tài khoản của lượt chạy: từ `--account`, hoặc đăng ký mới (chỉ trong bộ nhớ).

    Không ghi mật khẩu ra đĩa: file `accounts.json` cũ để lại plaintext credential
    của tài khoản demo trong thư mục artifact (p10-fix F12). Chạy tiếp một lượt đã dừng
    thì `answers.jsonl` giữ tiến độ, còn tài khoản thì đăng ký lại hoặc truyền
    `--account`.
    """
    if args.account:
        return [
            {"email": email, "password": password}
            for email, _, password in (item.partition(":") for item in args.account)
        ]
    if not args.register:
        return []
    accounts = register_accounts(args.base_url, args.register)
    print(
        "tài khoản đăng ký trong lượt này (mật khẩu không ghi ra đĩa): "
        + ", ".join(account["email"] for account in accounts)
    )
    return accounts


def clients_for(accounts: Sequence[dict], base_url: str) -> list[httpx.Client]:
    """Một client (giữ phiên) cho mỗi tài khoản; không có tài khoản ⇒ guest.

    Cookie phiên của app đặt cờ `Secure`, mà httpx (đúng chuẩn) không gửi cookie đó
    qua `http://` ⇒ lượt lặng lẽ thành **guest** (20 câu/giờ, và app không lưu hội
    thoại nên mất `evidence` trong DB). Vì vậy lấy đúng token vừa nhận rồi gửi lại
    bằng header, và **kiểm** bằng `/api/auth/me` thay vì tin là đã đăng nhập.
    """
    clients: list[httpx.Client] = []
    for account in accounts:
        client = httpx.Client(base_url=base_url, timeout=300)
        login = client.post("/api/auth/login", json=account)
        if login.status_code != 200:
            raise SystemExit(
                f"đăng nhập {account['email']} lỗi HTTP {login.status_code}"
            )
        token = client.cookies.get(SESSION_COOKIE)
        if token:
            client.headers["Cookie"] = f"{SESSION_COOKIE}={token}"
        if client.get("/api/auth/me").status_code != 200:
            raise SystemExit(
                f"phiên của {account['email']} không dùng được sau khi đăng nhập"
            )
        clients.append(client)
    if not clients:
        print("!! không có tài khoản: chạy guest (20 câu/giờ/IP) — sẽ 429 giữa lượt")
        clients.append(httpx.Client(base_url=base_url, timeout=300))
    return clients


def ask(clients: Sequence[httpx.Client], question: str) -> tuple[int, list]:
    """Gửi một câu qua SSE; tự chuyển tài khoản khi hết hạn mức ngày."""
    for index, client in enumerate(clients):
        response = client.post("/api/chat", json={"question": question})
        if response.status_code == 200:
            return 200, parse_sse(response.text)
        last = index == len(clients) - 1
        over = response.status_code == 429 and "vuot_han_muc" in response.text
        if over and not last:
            print(f"   tài khoản {index + 1} hết hạn mức, chuyển tài khoản kế tiếp")
            continue
        return response.status_code, []
    raise AssertionError("unreachable")


# ---------------------------------------------------------------- sinh câu trả lời


def _row(meta: dict, *, ngay: str) -> dict:
    return {
        "qid": meta["qid"],
        "set": meta["set"],
        "line": meta["line"],
        "tier": meta["tier"],
        "question": meta["question"],
        "ngay": ngay,
        "status": None,
        "tra_loi": "",
        "bang_chung": [],
        # Ghi chú hiệu lực thuộc **Bằng chứng** (không chiếm ô ngân sách): generator
        # nhìn thấy chúng, nên judge cũng phải thấy — thiếu là chấm sai hướng.
        "ghi_chu": [],
        "trich_dan": [],
        "loi_trich_dan": [],
        "model_sinh": {},
        "che_do": None,
        "trace_id": None,
        "chi_phi_usd": None,
        "chi_phi_khong_ro": None,
        "ms": None,
        "degraded": None,
        "chan_boi": None,
        "nhan": None,
        "ly_do": None,
        "judge": None,
        "http": None,
        "loi_goi": None,
        "tai_khoan": None,
    }


def run_one(clients, conn, meta: dict, *, ngay: str) -> dict:
    """Một câu qua SSE + đọc trace: câu trả lời, Bằng chứng, Trích dẫn, chi phí."""
    row = _row(meta, ngay=ngay)
    started = time.perf_counter()
    status_code, events = ask(clients, meta["question"])
    row["http"] = status_code
    if status_code != 200:
        row["status"] = "error"
        row["loi_goi"] = f"HTTP {status_code}"
        row["ms"] = int((time.perf_counter() - started) * 1000)
        return row

    done = first(events, "done")
    refusal = first(events, "refusal")
    error = first(events, "error")
    answer = first(events, "answer")
    evidence = first(events, "evidence")
    chunks = evidence.get("chunks") or []
    text = "".join(
        payload.get("text", "") for name, payload in events if name == "answer"
    )

    row["status"] = done.get("status") or refusal.get("status") or "error"
    row["tra_loi"] = text
    row["bang_chung"] = [
        {
            "n": chunk.get("n"),
            "chunk_id": chunk.get("chunk_id"),
            "dia_chi": chunk.get("dia_chi"),
            "noi_dung": chunk.get("noi_dung"),
            "hieu_luc": chunk.get("hieu_luc"),
            "ghi_chu": chunk.get("ghi_chu") or [],
        }
        for chunk in chunks
    ]
    row["ghi_chu"] = list(evidence.get("ghi_chu") or [])
    row["degraded"] = evidence.get("degraded")
    row["trich_dan"] = citations(text, chunks)
    row["loi_trich_dan"] = answer.get("loi") or []
    row["trace_id"] = done.get("trace_id")
    row["loi_goi"] = None if row["trace_id"] else (
        error.get("reason") or refusal.get("reason")
    )

    trace = trace_by_id(conn, row["trace_id"]) if row["trace_id"] else None
    if trace is None:
        row["loi_goi"] = row["loi_goi"] or "khong_doc_duoc_trace"
        row["ms"] = int((time.perf_counter() - started) * 1000)
        return row
    detail = trace.get("detail") or {}
    row["model_sinh"] = detail.get("model") or {}
    row["che_do"] = detail.get("mode")
    row["chi_phi_usd"] = float(trace.get("cost_usd") or 0.0)
    row["chi_phi_khong_ro"] = (detail.get("chi_phi") or {}).get("cost_unknown")
    row["ms"] = trace.get("latency_ms")
    row["degraded"] = bool(trace.get("degraded"))
    row["chan_boi"] = detail.get("chan_boi")
    row["tai_khoan"] = trace.get("account_id")
    return row


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def write_jsonl(path: Path, rows: Iterable[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_jsonl(rows), encoding="utf-8")


def generate(args, qids: Sequence[dict], out_dir: Path, *, spent: float = 0.0) -> dict:
    """Sinh 100 câu trả lời qua SSE; dừng ngay khi tổng chi phí vượt trần."""
    from datetime import date

    accounts = load_accounts(args)
    clients = clients_for(accounts, args.base_url)
    answers_path = out_dir / ANSWERS_NAME
    rows = [] if args.no_resume else read_jsonl(answers_path)
    seen = {row["qid"] for row in rows}
    if args.no_resume:
        write_jsonl(answers_path, [])
    else:
        spent += sum(row.get("chi_phi_usd") or 0.0 for row in rows)
    todo = [meta for meta in qids if meta["qid"] not in seen]
    if args.only:
        wanted = {item.strip() for item in args.only.split(",") if item.strip()}
        todo = [meta for meta in todo if meta["qid"] in wanted]
    if args.limit:
        todo = todo[: args.limit]
    # Resume mà không có tài khoản: guest không lưu hội thoại (mất `evidence` trong DB)
    # và chỉ 20 câu/giờ ⇒ lượt chạy đứt giữa đường với `tai_khoan = None`, đúng lỗi đã
    # đo ở ticket 07a §4. Chặn **trước** khi mở client/DB; lượt đầu (chưa có dòng nào)
    # vẫn được chạy guest.
    if rows and todo and not accounts:
        raise SystemExit(
            "resume cần --account email:mật-khẩu hoặc --register N (không chạy guest"
            " để khỏi mất hội thoại)"
        )
    ngay = date.today().isoformat()
    stopped = False
    try:
        with psycopg.connect(dsn_from_env(), autocommit=True) as conn:
            with answers_path.open("a", encoding="utf-8") as handle:
                for meta in todo:
                    row = run_one(clients, conn, meta, ngay=ngay)
                    handle.write(json.dumps(row, ensure_ascii=False) + "\n")
                    handle.flush()
                    rows.append(row)
                    spent += row.get("chi_phi_usd") or 0.0
                    if accounts and row["tai_khoan"] is None:
                        raise SystemExit(
                            "lượt chạy thành guest dù đã đăng nhập (mất hội thoại +"
                            " hạn mức 20 câu/giờ) — dừng để không đo sai"
                        )
                    print(
                        f"{len(rows):>3} {row['qid']:<32} {str(row['status']):<15}"
                        f" ${(row.get('chi_phi_usd') or 0):.6f} tổng ${spent:.6f}"
                        + (f" !! {row['loi_goi']}" if row["loi_goi"] else "")
                    )
                    if spent > args.max_usd:
                        stopped = True
                        print(
                            f"\n!! DỪNG: tổng ${spent:.6f} > trần ${args.max_usd:.2f}"
                            " — không tiêu thêm (ticket p10-07a)"
                        )
                        break
    finally:
        for client in clients:
            client.close()
    return {
        "answers": str(answers_path),
        "rows": len(rows),
        "generation_usd": round(spent, 6),
        "stopped": stopped,
    }


# ---------------------------------------------------------------- chấm


def judge_prompt_sha256() -> str:
    return hashlib.sha256(JUDGE_PROMPT.encode("utf-8")).hexdigest()


def parse_judgement(raw: str) -> tuple[str | None, str]:
    """Lấy (nhãn, lý do) từ phản hồi judge; nhãn lạ ⇒ `None` để người đọc thấy."""
    match = _JSON_RE.search(raw or "")
    if not match:
        return None, (raw or "").strip()[:200]
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError:
        return None, (raw or "").strip()[:200]
    nhan = str(data.get("nhan") or "").strip()
    reason = str(data.get("ly_do") or "").strip()
    return (nhan if nhan in NHAN_ORDER else None), reason[:300]


def _judge_once(model: str, user: str, max_tokens: int = JUDGE_MAX_TOKENS) -> dict:
    """Một lượt gọi judge; trả phản hồi thô + `finish_reason` + usage."""
    started = time.perf_counter()
    response = chat_completion_sync(
        model=model,
        max_tokens=max_tokens,
        messages=[
            {"role": "system", "content": JUDGE_PROMPT},
            {"role": "user", "content": user},
        ],
    )
    choice = response["choices"][0]
    usage = response.get("usage") or {}
    return {
        "raw": choice["message"].get("content") or "",
        "finish_reason": choice.get("finish_reason"),
        "usage": {
            key: usage.get(key)
            for key in ("prompt_tokens", "completion_tokens", "cost")
        },
        "cost": usage.get("cost"),
        "model": response.get("model") or model,
        "ms": int((time.perf_counter() - started) * 1000),
    }


def judge(args, rows: Sequence[dict], out_path: Path | None = None) -> dict:
    """Chấm từng câu trả lời bằng model khác model sinh theo rubric ba mức.

    Trần chi phí tính trên **tổng** (sinh + chấm): phần đã tiêu của lượt sinh được
    cộng vào trước khi chấm câu đầu. Câu đã có nhãn thì bỏ qua ⇒ chạy lại chỉ chấm
    phần còn thiếu. Phản hồi rỗng/cắt cụt (`finish_reason=length`) được thử lại một
    lần; vẫn hỏng thì để trống nhãn và ghi lý do, KHÔNG gán bừa một mức.
    """
    from datetime import date

    ngay = date.today().isoformat()
    spent = sum(row.get("chi_phi_usd") or 0.0 for row in rows) + sum(
        (row.get("judge") or {}).get("chi_phi_usd") or 0.0 for row in rows
    )
    stopped = False
    for row in rows:
        if row["status"] not in ANSWER_STATUSES or not row["tra_loi"]:
            continue
        if row.get("nhan"):
            continue
        if args.only:
            wanted = {item.strip() for item in args.only.split(",") if item.strip()}
            if row["qid"] not in wanted:
                continue
        user = judge_input(row)
        attempts: list[dict] = []
        nhan = ly_do = None
        # Lần 2 nới trần token: câu dài (Bằng chứng 12k ký tự) làm phần thinking chạm
        # trần 4.096 ⇒ JSON bị cắt giữa chừng (`finish_reason=length`).
        plan = [(args.judge_model, JUDGE_MAX_TOKENS)]
        plan.append((args.judge_model, JUDGE_MAX_TOKENS * 2))
        if args.judge_fallback and args.judge_fallback != args.judge_model:
            plan.append((args.judge_fallback, JUDGE_MAX_TOKENS * 2))
        for model, max_tokens in plan:
            try:
                result = _judge_once(model, user, max_tokens)
            except Exception as exc:
                # Lỗi nguồn của **một** câu không được làm chết cả lượt chấm.
                attempts.append({"loi_goi": f"{type(exc).__name__}: {exc}"[:300]})
                break
            spent += result["cost"] or 0.0
            nhan, ly_do = parse_judgement(result["raw"])
            attempts.append(result)
            if nhan is not None:
                break
        last = attempts[-1] if attempts else {}
        row["nhan"], row["ly_do"] = nhan, ly_do
        row["judge"] = {
            "model": last.get("model") or args.judge_model,
            "model_goi": args.judge_model,
            "prompt_sha256": judge_prompt_sha256(),
            # Cộng cả lượt chấm hỏng của lần chạy trước: tiền đã tiêu vẫn phải đếm.
            "chi_phi_usd": (
                (row.get("judge") or {}).get("chi_phi_usd") or 0.0
            )
            + sum(item.get("cost") or 0.0 for item in attempts),
            "ms": last.get("ms"),
            "ngay": ngay,
            "finish_reason": last.get("finish_reason"),
            "lan": len(attempts),
            "raw": last.get("raw", ""),
            "loi_goi": last.get("loi_goi"),
            "dung_du_phong": (last.get("model") or args.judge_model)
            != args.judge_model,
            "judge_trung_model_sinh": (last.get("model") or args.judge_model)
            == row["model_sinh"].get("generator"),
        }
        print(
            f"chấm {row['qid']:<32} {str(row['nhan']):<17}"
            f" ${row['judge']['chi_phi_usd']:.6f} tổng ${spent:.6f}"
            + ("" if nhan else f"  (không đọc được: {last.get('finish_reason')})")
        )
        if out_path is not None:
            write_jsonl(out_path, rows)
        if spent > args.max_usd:
            stopped = True
            print(
                f"\n!! DỪNG: tổng ${spent:.6f} > trần ${args.max_usd:.2f}"
                " — không tiêu thêm (ticket p10-07a)"
            )
            break
    return {"total_usd": round(spent, 6), "stopped": stopped}


def chat_completion_sync(**payload) -> dict:
    """`llm.chat_completion` là async; script CLI chạy tuần tự nên bọc lại."""
    import asyncio

    return asyncio.run(llm.chat_completion(**payload))


# ---------------------------------------------------------------- báo cáo


def _pct(count: int, total: int) -> str:
    return f"{count / total:.4f}".replace(".", ",") if total else "–"


def sample20(rows: Sequence[dict], *, seed: int = SAMPLE_SEED, n: int = N_SAMPLE):
    """`n` câu đã có nhãn ba mức trong 100 câu, rút bằng seed cố định."""
    pool = [row for row in rows if row.get("nhan") in NHAN]
    picked = sorted(random.Random(seed).sample(range(len(pool)), min(n, len(pool))))
    return [pool[i] for i in picked]


def build_report(rows: Sequence[dict], *, args, qids_path: Path) -> dict:
    """Bảng ba mức kèm mẫu số, danh sách ca lệch nhãn, và số tổng hợp."""
    answered = [row for row in rows if row["status"] in ANSWER_STATUSES]
    scored = [row for row in answered if row.get("nhan") in NHAN]
    per_nhan = {nhan: [row for row in scored if row["nhan"] == nhan] for nhan in NHAN}
    outside_nhan = [row for row in answered if row.get("nhan") == NHAN_RIENG]
    by_status: dict[str, int] = {}
    for row in rows:
        by_status[str(row["status"])] = by_status.get(str(row["status"]), 0) + 1
    generation_usd = sum(row.get("chi_phi_usd") or 0.0 for row in rows)
    judge_usd = sum((row.get("judge") or {}).get("chi_phi_usd") or 0.0 for row in rows)
    latencies = [row["ms"] for row in rows if row.get("ms")]
    models = sorted(
        {
            row["model_sinh"].get("generator")
            for row in rows
            if (row.get("model_sinh") or {}).get("generator")
        }
    )
    judges = sorted({(row.get("judge") or {}).get("model") for row in scored} - {None})
    overlap = [row["qid"] for row in scored if (row.get("judge") or {}).get(
        "judge_trung_model_sinh"
    )]
    outside = [
        {
            "qid": row["qid"],
            "status": row["status"],
            "chan_boi": row.get("chan_boi"),
            "nhan": row.get("nhan"),
            "ly_do": row.get("ly_do"),
            "question": row["question"],
        }
        for row in rows
        if row["status"] not in ANSWER_STATUSES or row.get("nhan") == NHAN_RIENG
    ]
    return {
        "qids": str(qids_path),
        "rows": len(rows),
        "seed": SEED,
        "by_status": by_status,
        "answered": len(answered),
        "scored": len(scored),
        "per_nhan": {nhan: len(items) for nhan, items in per_nhan.items()},
        "outside_nhan": len(outside_nhan),
        "outside": outside,
        # Câu mà đầu vào judge có Ghi chú hiệu lực (phần Bằng chứng generator đã thấy).
        "rows_with_notes": sum(1 for row in answered if row.get("ghi_chu")),
        "cases": [
            {"qid": row["qid"], "nhan": row["nhan"], "ly_do": row["ly_do"]}
            for row in scored
            if row["nhan"] != "du_can_cu"
        ],
        "unparsed": [
            {"qid": row["qid"], "raw": (row.get("judge") or {}).get("raw", "")[:200]}
            for row in answered
            if row.get("nhan") is None
        ],
        "models_sinh": models,
        "models_judge": judges,
        "judge_model_overlap": overlap,
        "judge_prompt_sha256": judge_prompt_sha256(),
        "generation_usd": round(generation_usd, 6),
        "judge_usd": round(judge_usd, 6),
        "total_usd": round(generation_usd + judge_usd, 6),
        "ms_p50": int(statistics.median(latencies)) if latencies else None,
        "sample20_seed": SAMPLE_SEED,
        "sample20": [row["qid"] for row in sample20(rows)],
    }


def report_markdown(summary: dict, *, args) -> str:
    lines = [
        "# Faithfulness 100 câu dev (nhóm 07)",
        "",
        f"- Danh sách câu: `{Path(summary['qids']).name}` (seed `{summary['seed']}`, "
        "luật chọn ghi trong từng dòng của tệp)",
        f"- Model sinh: {', '.join(f'`{m}`' for m in summary['models_sinh']) or '–'}",
        f"- Model chấm: {', '.join(f'`{m}`' for m in summary['models_judge']) or '–'}"
        f" (prompt sha256 `{summary['judge_prompt_sha256'][:16]}…`)",
        f"- Chi phí: sinh ${summary['generation_usd']:.6f} + chấm "
        f"${summary['judge_usd']:.6f} = **${summary['total_usd']:.6f}**"
        f" (trần ${args.max_usd:.2f})",
        "",
        "## Bảng ba mức",
        "",
        "| Mức | Số câu | Tỷ lệ trên mẫu số |",
        "|---|---|---|",
    ]
    for nhan in NHAN:
        lines.append(
            f"| {NHAN_LABEL[nhan]} (`{nhan}`) | {summary['per_nhan'][nhan]} |"
            f" {_pct(summary['per_nhan'][nhan], summary['scored'])} |"
        )
    lines += [
        f"| **Mẫu số ba mức** | **{summary['scored']}** | |",
        "",
        "Ngoài ba mức (không gọi judge, đếm theo `status` của lượt):"
        f" Từ chối/xã giao/lỗi = {summary['rows'] - summary['answered']}"
        f" · nhãn `khong_co_menh_de` = {summary['outside_nhan']}"
        f" · tổng dòng = {summary['rows']}.",
        "",
        "Đếm theo `status`: "
        + ", ".join(f"`{k}` {v}" for k, v in sorted(summary["by_status"].items())),
        "",
        "## Ca không đạt mức 1 (judge gán nhãn + lý do ngắn)",
        "",
    ]
    if summary["cases"]:
        for case in summary["cases"]:
            lines.append(f"- `{case['qid']}` **{case['nhan']}** — {case['ly_do']}")
    else:
        lines.append("- (không có)")
    lines += ["", "## Ca ngoài ba mức (ghi riêng)", ""]
    if summary["outside"]:
        lines += [
            "| qid | status | lớp chặn | nhãn | ghi chú |",
            "|---|---|---|---|---|",
        ]
        for case in summary["outside"]:
            note = case["ly_do"] or ""
            if case["status"] == "refusal":
                # `chan_boi` trống ⇒ lượt dừng ở analyzer (`ngoai_pham_vi`), không phải
                # một lớp phòng thủ của ADR-0025.
                note = (
                    f"lớp chặn {case['chan_boi']}"
                    if case["chan_boi"]
                    else "analyzer xếp ngoài phạm vi"
                )
            lines.append(
                f"| `{case['qid']}` | {case['status']} | {case['chan_boi'] or '–'} |"
                f" {case['nhan'] or '–'} | {note[:90]} |"
            )
    else:
        lines.append("- (không có)")
    if summary["unparsed"]:
        lines += ["", "## Ca judge trả về không đọc được nhãn", ""]
        for case in summary["unparsed"]:
            lines.append(f"- `{case['qid']}` — raw: `{case['raw']}`")
    lines += [
        "",
        "## Cách đọc",
        "",
        "- Đây là **một model chấm một model**: chưa có số đồng thuận của người chấm"
        " chéo (ticket `07b`), nên chưa được gọi là \"đã đo faithfulness\" theo A9.",
        f"- Mẫu 20 câu cho `07b`: `{BLIND_NAME}` (không có nhãn judge) +"
        f" `{BLIND_LABELS_NAME}` (nhãn judge, để tính đồng thuận sau khi chấm xong);"
        f" seed `{summary['sample20_seed']}`.",
        "- Câu không có mệnh đề pháp lý (Từ chối/xã giao) nằm ngoài ba mức, không"
        " tính vào mẫu số.",
        f"- Ghi chú hiệu lực có trong đầu vào judge: {summary['rows_with_notes']}"
        f"/{summary['answered']} câu đã trả lời (xem ticket `07a` §Comments: `12` câu"
        " phải sinh lại sau khi phát hiện harness bỏ sót phần Bằng chứng này).",
        "",
        "## Chạy lại",
        "",
        "```bash",
        "OPENROUTER_API_KEY=$(docker exec vn-traffic-law-bot-api-1 printenv "
        "OPENROUTER_API_KEY) \\",
        "  uv run python scripts/eval_faithfulness.py all --register 2 \\",
        "  --out-dir /home/tontide1/coding/vn-traffic-law-bot/artifacts/p10-07a",
        "```",
        "",
    ]
    return "\n".join(lines)


def write_blind_pack(rows: Sequence[dict], out_dir: Path) -> list[str]:
    """Tệp chấm tay **không** nhãn judge + tệp nhãn judge để tính đồng thuận sau."""
    picked = sample20(rows)
    out: list[str] = []
    for index, row in enumerate(picked, 1):
        block = [
            f"### Câu {index} — `{row['qid']}`",
            "",
            f"Câu hỏi: {row['question']}",
            "",
            "**Bằng chứng**",
            "",
        ]
        for chunk in row["bang_chung"]:
            block.append(f"[{chunk['n']}] {chunk['dia_chi']}: {chunk['noi_dung']}")
            block.append("")
        block += [
            "**Câu trả lời**",
            "",
            row["tra_loi"],
            "",
            "Nhãn của bạn (du_can_cu / thieu_can_cu / trai_bang_chung /"
            " khong_co_menh_de):",
            "",
            "Lý do ngắn:",
            "",
        ]
        out.append("\n".join(block))
    header = [
        "# 20 câu chấm tay cho ticket 07b (không có nhãn judge)",
        "",
        "Chấm độc lập rồi mới mở `cham-tay-20-nhan-judge.json` để tính đồng thuận.",
        "Rubric: xem ADR-0032 addendum A9 (ba mức + câu không có mệnh đề pháp lý ghi"
        " riêng).",
        "Tệp này KHÔNG chứa nhãn của judge; dòng `Nhãn của bạn` để trống cho người"
        " chấm.",
        "",
    ]
    (out_dir / BLIND_NAME).write_text("\n".join(header + out), encoding="utf-8")
    (out_dir / BLIND_LABELS_NAME).write_text(
        json.dumps(
            {
                "seed": SAMPLE_SEED,
                "rows": [
                    {"qid": row["qid"], "nhan": row["nhan"], "ly_do": row["ly_do"]}
                    for row in picked
                ],
            },
            ensure_ascii=False,
            indent=1,
        ),
        encoding="utf-8",
    )
    return [row["qid"] for row in picked]


# ---------------------------------------------------------------- CLI


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "stage",
        nargs="?",
        default="all",
        choices=("all", "qids", "verify", "gen", "judge", "report"),
        help="qids: dựng tệp qid; verify: so lại tệp đã commit; gen: sinh qua SSE;"
        " judge: chấm; report: bảng + 20 câu chấm tay",
    )
    parser.add_argument("--gold-dir", type=Path, default=REPO / "docs" / "gold")
    parser.add_argument("--qids", type=Path, default=REPO / "docs" / "gold" / QIDS_NAME)
    parser.add_argument("--out-dir", type=Path, default=Path("artifacts/p10-07a"))
    parser.add_argument(
        "--report-path",
        type=Path,
        default=REPO / "docs" / "research" / "faithfulness-100.md",
    )
    parser.add_argument("--base-url", default="http://127.0.0.1:8080")
    parser.add_argument("--judge-model", default=JUDGE_MODEL)
    parser.add_argument("--judge-fallback", default=JUDGE_FALLBACK)
    parser.add_argument("--max-usd", type=float, default=0.15)
    parser.add_argument("--limit", type=int, default=0, help="chỉ chạy N câu (probe)")
    parser.add_argument("--register", type=int, default=0, help="tạo N tài khoản mới")
    parser.add_argument(
        "--account", action="append", default=[], help="email:mật-khẩu (lặp được)"
    )
    parser.add_argument("--no-resume", action="store_true")
    parser.add_argument(
        "--only",
        default="",
        help="chỉ chạy các qid này (phẩy) — dùng khi chạy lại một tập con",
    )
    args = parser.parse_args(argv)

    out_dir: Path = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    if args.stage in ("qids", "all"):
        print(json.dumps(build_qids(args.gold_dir, args.qids), ensure_ascii=False))
    print(json.dumps(verify_qids(args.gold_dir, args.qids), ensure_ascii=False))

    if args.stage in ("gen", "all"):
        qids = read_jsonl(args.qids)
        print(json.dumps(generate(args, qids, out_dir), ensure_ascii=False))
    if args.stage in ("judge", "all"):
        answers_path = out_dir / ANSWERS_NAME
        result = judge(args, read_jsonl(answers_path), answers_path)
        print(json.dumps(result, ensure_ascii=False))
        if result["stopped"]:
            return 2
    if args.stage in ("report", "all"):
        rows = read_jsonl(out_dir / ANSWERS_NAME)
        summary = build_report(rows, args=args, qids_path=args.qids)
        summary["sample20"] = write_blind_pack(rows, out_dir)
        (out_dir / SUMMARY_NAME).write_text(
            json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8"
        )
        markdown = report_markdown(summary, args=args)
        if args.report_path:
            args.report_path.parent.mkdir(parents=True, exist_ok=True)
            args.report_path.write_text(markdown, encoding="utf-8")
        print(markdown)
        print(
            f"\ntổng chi phí ${summary['total_usd']:.6f} / trần ${args.max_usd:.2f}"
            f" | ba mức {summary['scored']} câu"
        )
        if summary["total_usd"] > args.max_usd:
            return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
