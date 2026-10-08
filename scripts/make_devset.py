"""Dev set v1 cho P2 (ADR-0009): ~80 câu L1–L2 từ provision chọn ngẫu nhiên phân
tầng theo văn bản (gold = chính provision đó) + ~20 câu L3 từ cặp provision có
quan hệ tham_chieu/sua_doi khác văn bản.

Tái chạy: `uv run python scripts/make_devset.py --seed 20261009` (seed ghi vào
mọi dòng). Câu hỏi sinh bằng TEMPLATE cố định từ metadata (địa chỉ, nhãn, tên
Chương/Mục) — KHÔNG gọi LLM: đã đo LLM (temperature 0) vẫn diễn đạt lại khác
nhau giữa các lần gọi (bằng chứng trong REPORT), không đạt cổng "cùng seed ⇒
cùng câu". Template không rò chữ provision vào câu hỏi (chỉ dùng metadata) và
luôn byte-tất định; chất lượng máy móc hơn nên dev set chỉ dùng để tune, không
dùng để báo cáo (đúng ADR-0009).
Lọc gần trùng bằng Jaccard trên token của `retrieval.tokenizer` (ngưỡng
`--threshold`, mặc định 0.8): trong dev set với nhau (luôn chạy) và với
`docs/gold/gold-100-draft.md` (bảng Markdown của omp: cột "Câu hỏi"; bỏ qua +
ghi rõ nếu file chưa có).
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import time
from pathlib import Path

from traffic_law_chatbot.retrieval.tokenizer import tokenize

REPO = Path(__file__).resolve().parent.parent
ARTIFACTS = REPO / "docs" / "corpus" / "artifacts"
GOLD_DRAFT = REPO / "docs" / "gold" / "gold-100-draft.md"

DEFAULT_SEED = 20261009
N_L1L2 = 80
N_L3 = 20
THRESHOLD = 0.8
INDEXABLE_KINDS = ("article", "clause", "item")
L3_KINDS = ("tham_chieu", "sua_doi")


def _topic(row: dict) -> str:
    """Chủ đề từ metadata Chương/Mục (không rò chữ provision vào câu hỏi)."""
    title = row.get("section_title") or row.get("chapter_title") or "quy định chung"
    return title.capitalize()


def full_address(provision_id: str) -> str:
    """Địa chỉ đầy đủ đọc được ("…#p1:Điều4.Khoản1" → "Khoản 1 Điều 4")."""
    addr = provision_id.split(":", 1)[1]
    parts = []
    for part in addr.split("."):
        part = part.split("#", 1)[0]
        match = re.fullmatch(r"(Điều|Khoản|Điểm)(.+)", part)
        parts.append(f"{match.group(1)} {match.group(2)}" if match else part)
    return " ".join(reversed(parts))


_L1_FRAMES = (
    "Theo {address} {label}, nội dung quy định là gì?",
    "{address} {label} quy định về vấn đề gì?",
    "Nội dung của {address} {label} là gì?",
    "Cho biết nội dung {address} {label}?",
)
_L2_FRAMES = (
    "Về {topic} theo {label}, quy định cụ thể là gì?",
    "{label} quy định như thế nào về {topic}?",
    "Trường hợp liên quan đến {topic} được {label} quy định ra sao?",
    "Quy định về {topic} trong {label} gồm những gì?",
)
_L3_FRAMES = (
    "Mối liên hệ giữa {address_a} ({label_a}) và {address_b} ({label_b}) là gì?",
    "Để hiểu đầy đủ {address_a} ({label_a}) cần kết hợp thêm quy định nào ở {label_b}?",
    "{address_a} ({label_a}) liên quan như thế nào tới {address_b} ({label_b})?",
    "Vì sao khi đọc {address_a} ({label_a}) còn phải xem {address_b} ({label_b})?",
)


def frame_l1(address: str, label: str, slot: int) -> str:
    return _L1_FRAMES[slot % len(_L1_FRAMES)].format(address=address, label=label)


def frame_l2(topic: str, label: str, slot: int) -> str:
    return _L2_FRAMES[slot % len(_L2_FRAMES)].format(topic=topic, label=label)


def frame_l3(
    address_a: str, label_a: str, address_b: str, label_b: str, slot: int
) -> str:
    return _L3_FRAMES[slot % len(_L3_FRAMES)].format(
        address_a=address_a, label_a=label_a, address_b=address_b, label_b=label_b
    )


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def sample_provisions(
    provisions: list[dict], count: int, rng: random.Random
) -> list[dict]:
    """`count` provision đủ điều kiện (index, có ID, article/clause/item), chia
    đều theo văn bản (số dư cho các văn bản đầu theo thứ tự số hiệu)."""
    by_doc: dict[str, list[dict]] = {}
    for row in provisions:
        if row["index"] and row["id"] and row["kind"] in INDEXABLE_KINDS:
            by_doc.setdefault(row["doc_id"], []).append(row)
    docs = sorted(by_doc)
    base, extra = divmod(count, len(docs))
    jobs = []
    remaining: dict[str, list[dict]] = {}
    for position, doc_id in enumerate(docs):
        quota = base + (1 if position < extra else 0)
        pool = sorted(by_doc[doc_id], key=lambda r: r["id"])
        take = min(quota, len(pool))
        jobs.extend(rng.sample(pool, take))
        leftover = [row for row in pool if row not in jobs]
        if leftover:
            remaining[doc_id] = leftover
    # Văn bản nhỏ không đủ quota: bù round-robin theo thứ tự số hiệu (vẫn
    # tất định theo cùng một RNG).
    while len(jobs) < count and remaining:
        for doc_id in docs:
            if len(jobs) >= count:
                break
            pool = remaining.get(doc_id)
            if pool:
                jobs.append(pool.pop(rng.randrange(len(pool))))
                if not pool:
                    del remaining[doc_id]
    return jobs


def sample_pairs(
    relations: list[dict], provisions: list[dict], count: int, rng: random.Random
) -> list[tuple[dict, dict, dict]]:
    """`count` cặp (source, target, relation) loại tham_chieu/sua_doi giữa hai
    provision KHÁC văn bản, đích có ID thật trong corpus."""
    by_id = {row["id"]: row for row in provisions if row["id"]}
    candidates = []
    for relation in relations:
        if relation["level"] != "provision":
            continue
        if relation["kind"] not in L3_KINDS:
            continue
        if not relation["source_id"] or not relation["target_id"]:
            continue
        source, target = (
            by_id.get(relation["source_id"]),
            by_id.get(relation["target_id"]),
        )
        if source is None or target is None:
            continue
        if source["doc_id"] == target["doc_id"]:
            continue
        if not source["index"]:
            continue
        candidates.append((source, target, relation))
    candidates.sort(key=lambda triple: (triple[0]["id"], triple[2]["kind"]))
    return rng.sample(candidates, min(count, len(candidates)))


def labels_by_doc(documents: list[dict]) -> dict[str, str]:
    return {row["doc_id"]: row["label"] for row in documents}


def jaccard(left: str, right: str) -> float:
    """Tương đồng Jaccard trên token của tokenizer pháp lý (0..1)."""
    tokens_left, tokens_right = set(tokenize(left)), set(tokenize(right))
    if not tokens_left or not tokens_right:
        return 0.0
    return len(tokens_left & tokens_right) / len(tokens_left | tokens_right)


def dedup(
    rows: list[dict], threshold: float
) -> tuple[list[dict], list[tuple[str, str, float]]]:
    """Bỏ câu gần trùng trong dev set (giữ câu đầu theo thứ tự). Trả (giữ lại,
    [(câu bỏ, câu giữ, độ tương đồng)])."""
    kept: list[dict] = []
    dropped: list[tuple[str, str, float]] = []
    for row in rows:
        best: tuple[str, float] | None = None
        for other in kept:
            score = jaccard(row["question"], other["question"])
            if best is None or score > best[1]:
                best = (other["question"], score)
        if best is not None and best[1] >= threshold:
            dropped.append((row["question"], best[0], round(best[1], 3)))
            continue
        kept.append(row)
    return kept, dropped


def extract_gold_questions(path: Path) -> list[str] | None:
    """Câu hỏi trong bản nháp gold của omp (bảng Markdown: cột "Câu hỏi" là ô
    thứ hai; dự phòng dòng thường kết thúc '?'); None khi file chưa có —
    caller bỏ qua lọc + ghi rõ. Heuristic theo format hiện tại, kiểm lại khi
    omp đổi format."""
    if not path.exists():
        return None
    questions = []
    for line in path.read_text(encoding="utf-8").splitlines():
        candidate = None
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) >= 2 and line.lstrip().startswith("|"):
            if not re.fullmatch(r"[-| ]+", line.strip()):
                candidate = cells[1]
        else:
            candidate = re.sub(r"^[\s\d.\->•]+", "", line).strip()
        if candidate and candidate.endswith("?") and len(candidate) > 8:
            if candidate.lower() not in ("câu hỏi",):
                questions.append(candidate)
    return questions


def filter_against_gold(
    rows: list[dict], gold: list[str], threshold: float
) -> tuple[list[dict], list[tuple[str, str, float]]]:
    """Bỏ câu dev gần trùng gold (giữ thứ tự)."""
    kept: list[dict] = []
    dropped: list[tuple[str, str, float]] = []
    for row in rows:
        best: tuple[str, float] | None = None
        for question in gold:
            score = jaccard(row["question"], question)
            if best is None or score > best[1]:
                best = (question, score)
        if best is not None and best[1] >= threshold:
            dropped.append((row["question"], best[0], round(best[1], 3)))
            continue
        kept.append(row)
    return kept, dropped


def build_rows(
    provisions: list[dict],
    documents: list[dict],
    relations: list[dict],
    *,
    n_l1l2: int,
    n_l3: int,
    seed: int,
) -> list[dict]:
    """Lấy mẫu + đặt câu hỏi bằng template (giữ thứ tự lấy mẫu).
    L3 neo gold vào SOURCE (schema một gold)."""
    rng = random.Random(seed)
    labels = labels_by_doc(documents)
    sampled = sample_provisions(provisions, n_l1l2, rng)
    pairs = sample_pairs(relations, provisions, n_l3, rng)
    rows: list[dict] = []
    for position, row in enumerate(sampled):
        tier = "L1" if position % 2 == 0 else "L2"
        address = full_address(row["id"])
        if tier == "L1":
            question = frame_l1(address, labels[row["doc_id"]], position)
        else:
            question = frame_l2(_topic(row), labels[row["doc_id"]], position)
        rows.append(
            {
                "question": question,
                "tier": tier,
                "gold_doc_id": row["doc_id"],
                "gold_provision_id": row["id"],
                "stratum": row["doc_id"],
                "seed": seed,
            }
        )
    for slot, (source, target, _relation) in enumerate(pairs):
        rows.append(
            {
                "question": frame_l3(
                    full_address(source["id"]),
                    labels[source["doc_id"]],
                    full_address(target["id"]),
                    labels[target["doc_id"]],
                    slot,
                ),
                "tier": "L3",
                "gold_doc_id": source["doc_id"],
                "gold_provision_id": source["id"],
                "stratum": source["doc_id"],
                "seed": seed,
            }
        )
    return rows


LLM_SEED = 20261010
N_LLM = 40

PROMPT_USER = (
    "Dựa vào provision pháp luật sau, đặt MỘT câu hỏi ngắn gọn bằng ngôn ngữ "
    "người dùng thật (người dân hỏi về tình huống hoặc nhu cầu của mình). "
    "KHÔNG nêu số Điều, Khoản hay Điểm nào. KHÔNG chép nguyên câu chữ luật "
    "dài. Chỉ hỏi về một tình huống hoặc nhu cầu.\n"
    'Trả về đúng một dòng JSON: {{"question": "<câu hỏi>"}}.\n'
    "Provision: {text}"
)

# Câu có địa chỉ provision là lỗi vi phạm prompt (bỏ, không giữ làm L1/llm).
_ADDRESS_RE = re.compile(r"(Điều|Khoản|Điểm)\s+\d", re.IGNORECASE)


def llm_has_address(question: str) -> bool:
    """Câu hỏi có nêu số Điều/Khoản/Điểm (trái prompt) hay không."""
    return _ADDRESS_RE.search(question) is not None


def generate_llm(prompt: str, model: str, api_base: str | None) -> str:
    """Một lượt gọi LLM (temperature 0), thử lại lùi dần khi nghẽn/quota."""
    import litellm
    from litellm import completion

    kwargs: dict = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
    }
    if api_base:
        kwargs["api_base"] = api_base
    retryable = (
        litellm.RateLimitError,
        litellm.APIConnectionError,
        litellm.InternalServerError,
        litellm.ServiceUnavailableError,
        litellm.Timeout,
    )
    last_error: Exception | None = None
    for wait in (0, 10, 30, 60):
        if wait:
            time.sleep(wait)
        try:
            response = completion(**kwargs)
            return response.choices[0].message.content.strip()
        except retryable as exc:
            last_error = exc
    raise last_error  # type: ignore[misc]


def parse_llm_question(raw: str) -> str:
    """Lấy câu hỏi từ phản hồi thô (JSON một dòng, có thể bọc fence code;
    dự phòng text trần)."""
    cleaned = re.sub(r"^```\w*\s*", "", raw.strip())
    cleaned = re.sub(r"\s*```$", "", cleaned).strip()
    try:
        data = json.loads(cleaned)
        if isinstance(data, dict) and data.get("question"):
            return str(data["question"]).strip()
    except (json.JSONDecodeError, ValueError, AttributeError):
        pass
    return cleaned


def build_llm_subset(
    provisions: list[dict],
    *,
    count: int,
    seed: int,
    model: str,
    api_base: str | None,
    today: str,
) -> tuple[list[dict], list[dict]]:
    """Lấy mẫu 40 provision + gọi LLM từng câu. Trả (hàng đã parse, hàng thô
    làm bằng chứng). Tier luôn L2/llm (prompt cấm địa chỉ provision)."""
    rng = random.Random(seed)
    sampled = sample_provisions(provisions, count, rng)
    rows: list[dict] = []
    raws: list[dict] = []
    for row in sampled:
        prompt = PROMPT_USER.format(text=row["text"])
        raw = generate_llm(prompt, model, api_base)
        raws.append(
            {
                "seed": seed,
                "model": model,
                "date": today,
                "gold_doc_id": row["doc_id"],
                "gold_provision_id": row["id"],
                "prompt": prompt,
                "raw": raw,
            }
        )
        rows.append(
            {
                "question": parse_llm_question(raw),
                "tier": "L2/llm",
                "gold_doc_id": row["doc_id"],
                "gold_provision_id": row["id"],
                "stratum": row["doc_id"],
                "seed": seed,
            }
        )
        time.sleep(2)
    return rows, raws


def filter_llm_rows(
    rows: list[dict],
    template_rows: list[dict],
    gold: list[str] | None,
    threshold: float,
) -> tuple[list[dict], dict[str, int]]:
    """Lọc theo thứ tự: vi phạm địa chỉ → trùng template → trùng gold →
    tự trùng. Trả (giữ lại, đếm từng loại)."""
    counts = {"address": 0, "template": 0, "gold": 0, "self": 0}
    kept = [r for r in rows if not llm_has_address(r["question"])]
    counts["address"] = len(rows) - len(kept)
    template_questions = [r["question"] for r in template_rows]
    if gold is not None:
        kept, dropped = filter_against_gold(kept, template_questions, threshold)
        counts["template"] = len(dropped)
        kept, dropped = filter_against_gold(kept, gold, threshold)
        counts["gold"] = len(dropped)
    else:
        kept, dropped = filter_against_gold(kept, template_questions, threshold)
        counts["template"] = len(dropped)
    kept, dropped = dedup(kept, threshold)
    counts["self"] = len(dropped)
    return kept, counts


def write_report(
    path: Path,
    *,
    rows: list[dict],
    self_dropped: list,
    gold_dropped: list | None,
    seed: int,
    corpus: str,
    threshold: float,
) -> None:
    from collections import Counter

    by_tier = Counter(r["tier"] for r in rows)
    by_stratum = Counter(r["stratum"] for r in rows)
    lines = [
        "# Dev set v1",
        "",
        f"- Bản corpus: `{corpus}`",
        f"- Seed: `{seed}` (ghi trong mọi dòng; chạy lại cùng seed ra cùng file)",
        "- Cách sinh: template cố định từ metadata (địa chỉ/nhãn/Chương-Mục), "
        "không gọi LLM — byte-tất định, không rò chữ provision",
        f"- Ngưỡng gần trùng (Jaccard trên token pháp lý): `{threshold}`",
        f"- Số câu: {len(rows)} "
        + ", ".join(f"{tier}={by_tier.get(tier, 0)}" for tier in ("L1", "L2", "L3")),
        f"- Số đơn vị (doc_id) có câu: {len(by_stratum)}",
        f"- Tự trùng trong dev set: bỏ {len(self_dropped)} câu",
    ]
    if gold_dropped is None:
        lines.append("- Lọc với gold set: CHƯA LỌC (file gold-100-draft.md chưa có)")
    else:
        lines.append(f"- Gần trùng gold set: bỏ {len(gold_dropped)} câu")
    lines += [
        "- L3 neo gold vào provision NGUỒN (câu hỏi cần cả hai nhưng schema một gold).",
        "",
        "## Chạy lại",
        "",
        "```bash",
        f"uv run python scripts/make_devset.py --seed {seed}",
        "```",
        "",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--n-l1l2", type=int, default=N_L1L2)
    parser.add_argument("--n-l3", type=int, default=N_L3)
    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="giới hạn tổng số câu (để test determinism nhanh)",
    )
    parser.add_argument("--threshold", type=float, default=THRESHOLD)
    parser.add_argument(
        "--llm-subset",
        action="store_true",
        help="sinh bộ con LLM (40 provision, seed riêng) thay vì bộ template",
    )
    parser.add_argument("--llm-seed", type=int, default=LLM_SEED)
    parser.add_argument("--llm-count", type=int, default=N_LLM)
    parser.add_argument("--model", default=os.environ.get("LLM_MODEL", ""))
    parser.add_argument("--api-base", default=os.environ.get("LLM_API_BASE") or None)
    parser.add_argument(
        "--verify-llm",
        action="store_true",
        help="kiểm lại từ file đã commit (không gọi model): parse + lọc lại "
        "raw, so byte với file đã lọc",
    )
    parser.add_argument(
        "--out", type=Path, default=REPO / "docs" / "gold" / "devset-v1.jsonl"
    )
    parser.add_argument(
        "--report-path",
        type=Path,
        default=REPO / "docs" / "gold" / "devset-v1-report.md",
    )
    args = parser.parse_args(argv)
    provisions = load_jsonl(ARTIFACTS / "provisions.jsonl")
    documents = load_jsonl(ARTIFACTS / "documents.jsonl")
    relations = load_jsonl(ARTIFACTS / "relations.jsonl")
    corpus = provisions[0]["corpus"] if provisions else "unknown"
    if args.verify_llm:
        return verify_llm_subset(args)
    if args.llm_subset:
        return main_llm_subset(args, corpus, provisions)
    rows = build_rows(
        provisions,
        documents,
        relations,
        n_l1l2=args.n_l1l2,
        n_l3=args.n_l3,
        seed=args.seed,
    )
    if args.limit > 0:
        rows = rows[: args.limit]
    rows, self_dropped = dedup(rows, args.threshold)
    gold = extract_gold_questions(GOLD_DRAFT)
    gold_dropped: list | None = None
    if gold is not None:
        rows, gold_dropped = filter_against_gold(rows, gold, args.threshold)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
        encoding="utf-8",
    )
    write_report(
        args.report_path,
        rows=rows,
        self_dropped=self_dropped,
        gold_dropped=gold_dropped,
        seed=args.seed,
        corpus=corpus,
        threshold=args.threshold,
    )
    result = {
        "rows": len(rows),
        "self_dropped": len(self_dropped),
        "gold_filtered": gold_dropped is not None,
        "gold_dropped": len(gold_dropped) if gold_dropped is not None else 0,
        "out": str(args.out),
    }
    print(json.dumps(result, ensure_ascii=False))
    return result


LLM_RAW_NAME = "devset-v1-llm-raw.jsonl"
LLM_NAME = "devset-v1-llm.jsonl"


def _llm_paths(out: Path) -> tuple[Path, Path]:
    return out.parent / LLM_RAW_NAME, out.parent / LLM_NAME


def main_llm_subset(args, corpus: str, provisions: list[dict]) -> dict:
    """Sinh bộ con LLM: lấy mẫu + gọi model + lọc + ghi raw/filtered + báo cáo."""
    import datetime as _dt

    if not args.model:
        raise SystemExit("thiếu model: đặt LLM_MODEL hoặc --model")
    template_rows = [
        json.loads(line)
        for line in args.out.read_text(encoding="utf-8").splitlines()
        if args.out.exists()
    ]
    rows, raws = build_llm_subset(
        provisions,
        count=args.llm_count,
        seed=args.llm_seed,
        model=args.model,
        api_base=args.api_base,
        today=_dt.date.today().isoformat(),
    )
    gold = extract_gold_questions(GOLD_DRAFT)
    kept, counts = filter_llm_rows(
        rows,
        template_rows,
        gold,
        args.threshold,
    )
    raw_path, llm_path = _llm_paths(args.out)
    raw_path.write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in raws),
        encoding="utf-8",
    )
    llm_path.write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in kept),
        encoding="utf-8",
    )
    append_llm_report(args.report_path, kept, counts, args, corpus)
    result = {"rows": len(kept), **counts, "out": str(llm_path)}
    print(json.dumps(result, ensure_ascii=False))
    return result


def append_llm_report(
    path: Path, kept: list[dict], counts: dict, args, corpus: str
) -> None:
    """Thêm/cập nhật mục "Bổ sung LLM" trong báo cáo devset (giữ phần template)."""
    from collections import Counter

    by_stratum = Counter(r["stratum"] for r in kept)
    section = [
        "",
        "## Bổ sung LLM",
        "",
        f"- Seed lấy mẫu: `{args.llm_seed}` (riêng với seed template)",
        f"- Model: `{args.model}` (temperature 0; ngày sinh trong file raw)",
        f"- Bản corpus: `{corpus}`",
        f"- Lấy mẫu: {args.llm_count} provision → sinh {args.llm_count} câu, "
        f"giữ {len(kept)}",
        f"- Bỏ vi phạm địa chỉ (có số Điều/Khoản/Điểm): {counts['address']}",
        f"- Bỏ gần trùng bộ template: {counts['template']}",
        "- Bỏ gần trùng gold set: "
        + (
            "CHƯA LỌC (thiếu file)"
            if counts.get("gold") is None
            else str(counts["gold"])
        ),
        f"- Bỏ tự trùng trong bộ LLM: {counts['self']}",
        f"- Số đơn vị (doc_id) có câu: {len(by_stratum)}",
        "- Tier bộ này luôn `L2/llm` (prompt cấm địa chỉ provision; câu vi phạm "
        "đã bỏ chứ không giữ làm L1/llm).",
        "- Tune dùng UNION (template + LLM) ở ngân sách bằng chứng cố định "
        "(ADR-0016); báo cáo thêm breakdown theo từng bộ con để phát hiện lệch.",
        "",
    ]
    previous = path.read_text(encoding="utf-8") if path.exists() else "# Dev set v1\n"
    marker = "\n## Bổ sung LLM\n"
    if marker in ("\n" + previous):
        previous = previous.split(marker)[0]
    path.write_text(previous.rstrip("\n") + "\n" + "\n".join(section), encoding="utf-8")


def verify_llm_subset(args) -> dict:
    """Kiểm lại từ file đã commit (không gọi model): parse raw + lọc lại, so
    byte với file đã lọc. Đỏ khi bất kỳ bước nào đổi (prompt, parser, lọc)."""
    raw_path, llm_path = _llm_paths(args.out)
    lines = raw_path.read_text(encoding="utf-8").splitlines()
    raws = [json.loads(line) for line in lines]
    template_rows = [
        json.loads(line) for line in args.out.read_text(encoding="utf-8").splitlines()
    ]
    rows = [
        {
            "question": parse_llm_question(r["raw"]),
            "tier": "L2/llm",
            "gold_doc_id": r["gold_doc_id"],
            "gold_provision_id": r["gold_provision_id"],
            "stratum": r["gold_doc_id"],
            "seed": r["seed"],
        }
        for r in raws
    ]
    gold = extract_gold_questions(GOLD_DRAFT)
    kept, _counts = filter_llm_rows(rows, template_rows, gold, args.threshold)
    expected = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in kept)
    actual = llm_path.read_text(encoding="utf-8")
    assert actual == expected, (
        f"file đã lọc khác với tính lại ({len(actual)} != {len(expected)} byte)"
    )
    result = {"rows": len(kept), "verified": True, "out": str(llm_path)}
    print(json.dumps(result, ensure_ascii=False))
    return result


if __name__ == "__main__":
    main()
