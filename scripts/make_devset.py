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


COMPOUND_SEED = 20261012
N_COMPOUND = 40
COMPOUND_TIER = "L4/compound"
COMPOUND_NAME = "devset-v1-compound.jsonl"
COMPOUND_SOURCE_TIERS = ("L1", "L2")

_COMPOUND_JOINS = ("; đồng thời, ", "; ngoài ra, ")


def article_key(provision_id: str) -> tuple[str, str]:
    """Khoá (văn bản, Điều) của provision ("…:Điều6.Khoản5" → ("…", "Điều6"))
    để ghép hai câu ở hai Điều khác nhau (kể cả trùng số Điều khác văn bản)."""
    doc, _, addr = provision_id.partition(":")
    first = addr.split(".", 1)[0].split("#", 1)[0]
    return (doc, first)


def join_compound(question_a: str, question_b: str, slot: int) -> str:
    """Nối hai câu thành một câu ghép (một dấu "?" cuối; câu sau viết thường
    chữ đầu). Tất định theo slot."""
    head = question_a[:-1] if question_a.endswith("?") else question_a
    tail = question_b[:1].lower() + question_b[1:] if question_b else question_b
    return head + _COMPOUND_JOINS[slot % len(_COMPOUND_JOINS)] + tail


def build_compound_rows(source_rows: list[dict], *, seed: int) -> list[dict]:
    """Mọi cặp câu L1/L2 có gold ở hai Điều khác nhau (xáo theo seed). Mỗi dòng
    mang gold hợp + hai câu thành phần (`parts`) cho ticket 17; không dùng gold
    set để chọn cặp (chỉ lọc sau)."""
    pool = [
        row
        for row in source_rows
        if row.get("tier") in COMPOUND_SOURCE_TIERS
        and row.get("gold_provision_id")
    ]
    candidates = []
    for i in range(len(pool)):
        for j in range(i + 1, len(pool)):
            left, right = pool[i], pool[j]
            if left["gold_provision_id"] == right["gold_provision_id"]:
                continue
            if article_key(left["gold_provision_id"]) == article_key(
                right["gold_provision_id"]
            ):
                continue
            if left["question"] == right["question"]:
                continue
            candidates.append((i, j))
    rng = random.Random(seed)
    rng.shuffle(candidates)
    rows = []
    for slot, (i, j) in enumerate(candidates):
        left, right = pool[i], pool[j]
        docs = sorted({left["gold_doc_id"], right["gold_doc_id"]})
        rows.append(
            {
                "question": join_compound(
                    left["question"], right["question"], slot
                ),
                "tier": COMPOUND_TIER,
                "gold_provision_ids": [
                    left["gold_provision_id"],
                    right["gold_provision_id"],
                ],
                "gold_doc_ids": docs,
                "parts": [left["question"], right["question"]],
                "stratum": "+".join(docs),
                "seed": seed,
            }
        )
    return rows


def filter_compound_rows(
    candidates: list[dict], template_rows: list[dict], threshold: float
) -> tuple[list[dict], dict[str, int | None]]:
    """Lọc theo thứ tự: tự trùng → trùng template → trùng gold nháp."""
    counts: dict[str, int | None] = {
        "candidates": len(candidates),
        "self": 0,
        "template": 0,
        "gold": None,
    }
    rows, dropped = dedup(candidates, threshold)
    counts["self"] = len(dropped)
    template_questions = [row["question"] for row in template_rows]
    rows, dropped = filter_against_gold(rows, template_questions, threshold)
    counts["template"] = len(dropped)
    gold = extract_gold_questions(GOLD_DRAFT)
    if gold is not None:
        rows, dropped = filter_against_gold(rows, gold, threshold)
        counts["gold"] = len(dropped)
    return rows, counts


def append_compound_report(
    path: Path,
    kept: list[dict],
    *,
    seed: int,
    count: int,
    counts: dict,
    corpus: str,
    template_name: str,
    out_name: str,
) -> None:
    """Thêm/cập nhật mục câu ghép trong báo cáo devset (giữ các phần trước)."""
    docs = {doc for row in kept for doc in row["gold_doc_ids"]}
    title = "Bổ sung câu ghép (L4/compound)"
    body = [
        "",
        f"## {title}",
        "",
        f"- Seed xáo cặp: `{seed}` (riêng với seed template; chạy lại cùng seed "
        "ra cùng file)",
        f"- Bản corpus: `{corpus}`",
        f"- Nguồn: `{template_name}` (câu L1/L2) → {counts['candidates']} cặp "
        "khác Điều (khác khoá văn bản+Điều; không dùng gold set để chọn cặp)",
        f"- Số câu: giữ {len(kept)} (tham số {count}; gold mỗi câu là HỢP hai "
        "gold, cả hai bắt buộc)",
    ]
    if len(kept) < count:
        body.append(
            f"- LÝ DO THIẾU: lọc loại {counts['self']} tự trùng + "
            f"{counts['template']} trùng template + {counts['gold']} trùng gold, "
            "không đủ cặp cho tham số"
        )
    body += [
        f"- Bỏ tự trùng trong tầng: {counts['self']}",
        f"- Bỏ trùng bộ template: {counts['template']}",
        "- Bỏ trùng gold set: "
        + (
            "CHƯA LỌC (thiếu file)"
            if counts["gold"] is None
            else str(counts["gold"])
        ),
        f"- Số đơn vị (doc_id) phủ (hợp hai gold): {len(docs)}",
        "- Mỗi dòng giữ hai câu thành phần ở `parts` cho ticket 17 (harness "
        "truyền làm Câu hỏi con); câu ghép chưa tách (một phần) là baseline.",
        "- Chạy harness (hợp nhiều tệp, in số theo tầng):",
        "```bash",
        "uv run python scripts/eval_retrieval.py \\",
        "  --gold docs/gold/devset-v1.jsonl,"
        f"docs/gold/{out_name} --tier L4 --variant b0",
        "```",
        "",
    ]
    previous = path.read_text(encoding="utf-8") if path.exists() else "# Dev set v1\n"
    head = "\n## " + title
    if head in ("\n" + previous):
        previous = previous.split(head)[0]
    path.write_text(previous.rstrip("\n") + "\n" + "\n".join(body), encoding="utf-8")


def main_compound_subset(args, corpus: str) -> dict:
    """Sinh tầng câu ghép từ tệp template: cặp khác Điều → lọc → ghi tệp."""
    if not args.out.exists():
        raise SystemExit(f"thiếu nguồn template: {args.out} (chạy bộ template trước)")
    template_rows = [
        json.loads(line)
        for line in args.out.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    candidates = build_compound_rows(template_rows, seed=args.compound_seed)
    rows, counts = filter_compound_rows(
        candidates, template_rows, args.threshold
    )
    kept = rows[: args.compound_count]
    args.compound_out.parent.mkdir(parents=True, exist_ok=True)
    args.compound_out.write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in kept),
        encoding="utf-8",
    )
    append_compound_report(
        args.report_path,
        kept,
        seed=args.compound_seed,
        count=args.compound_count,
        counts=counts,
        corpus=corpus,
        template_name=args.out.name,
        out_name=args.compound_out.name,
    )
    result = {
        "rows": len(kept),
        "candidates": counts["candidates"],
        "self_dropped": counts["self"],
        "template_dropped": counts["template"],
        "gold_dropped": counts["gold"],
        "out": str(args.compound_out),
    }
    print(json.dumps(result, ensure_ascii=False))
    return result


def verify_compound_subset(args) -> dict:
    """Tính lại tầng câu ghép từ tệp đã commit, so byte (đỏ khi đổi logic)."""
    template_rows = [
        json.loads(line)
        for line in args.out.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    candidates = build_compound_rows(template_rows, seed=args.compound_seed)
    rows, _counts = filter_compound_rows(
        candidates, template_rows, args.threshold
    )
    kept = rows[: args.compound_count]
    expected = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in kept)
    actual = args.compound_out.read_text(encoding="utf-8")
    assert actual == expected, (
        f"file đã lọc khác với tính lại ({len(actual)} != {len(expected)} byte)"
    )
    result = {"rows": len(kept), "verified": True, "out": str(args.compound_out)}
    print(json.dumps(result, ensure_ascii=False))
    return result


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

LLM_ADDR_SEED = 20261011
N_LLM_ADDR = 15

PROMPT_ADDR = (
    "Dựa vào provision pháp luật sau (thuộc văn bản {label}), đặt MỘT câu hỏi "
    "ngắn gọn bằng ngôn ngữ người dùng thật, CÓ nêu số hiệu văn bản và/hoặc "
    'số Điều/Khoản như người dân thường hỏi (ví dụ "Nghị định 168 điều 6 phạt '
    'ô tô thế nào?", "theo thông tư 47/2024 thì xe mới mua có phải kiểm '
    'định không?", "khoản 2 điều 64 luật trật tự an toàn giao thông nói '
    'gì?"). KHÔNG chép nguyên câu chữ luật dài.\n'
    'Trả về đúng một dòng JSON: {{"question": "<câu hỏi>"}}.\n'
    "Provision: {text}"
)

# Số hiệu văn bản (có gạch chéo) — phân biệt L2/llm-addr với câu không địa chỉ.
_DOCNUM_RE = re.compile(r"\d{2,4}/\d{4}")


def llm_addr_tier(question: str) -> str | None:
    """Tier cho bộ LLM có địa chỉ: nêu số Điều/Khoản/Điểm → L1/llm-addr; chỉ
    nêu số hiệu văn bản → L2/llm-addr; không địa chỉ nào → None (bỏ)."""
    if _ADDRESS_RE.search(question):
        return "L1/llm-addr"
    if _DOCNUM_RE.search(question):
        return "L2/llm-addr"
    return None


def llm_has_any_address(question: str) -> bool:
    """Câu hỏi có địa chỉ (provision hoặc văn bản) hay không."""
    return llm_addr_tier(question) is not None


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
    documents: list[dict],
    *,
    count: int,
    seed: int,
    model: str,
    api_base: str | None,
    today: str,
    prompt_template: str = PROMPT_USER,
    tier_fn=None,
) -> tuple[list[dict], list[dict]]:
    """Lấy mẫu provision + gọi LLM từng câu. Trả (hàng đã parse, hàng thô làm
    bằng chứng). Mặc định tier L2/llm; `tier_fn(câu hỏi)` cho phép gán tier
    khác (trả None để giữ câu cho bước lọc quyết)."""
    rng = random.Random(seed)
    labels = labels_by_doc(documents)
    sampled = sample_provisions(provisions, count, rng)
    rows: list[dict] = []
    raws: list[dict] = []
    for row in sampled:
        prompt = prompt_template.format(text=row["text"], label=labels[row["doc_id"]])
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
        tier = tier_fn(parse_llm_question(raw)) if tier_fn else "L2/llm"
        rows.append(
            {
                "question": parse_llm_question(raw),
                "tier": tier,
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
    addr_rule: str = "forbid",
) -> tuple[list[dict], dict[str, int]]:
    """Lọc theo thứ tự: địa chỉ → trùng template → trùng gold → tự trùng.
    `addr_rule`: "forbid" bỏ câu có địa chỉ provision; "require" bỏ câu KHÔNG
    có địa chỉ nào. Trả (giữ lại, đếm từng loại)."""
    counts = {"address": 0, "template": 0, "gold": 0, "self": 0}
    if addr_rule == "require":
        kept = [r for r in rows if llm_has_any_address(r["question"])]
    else:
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
    parser.add_argument(
        "--llm-addr-subset",
        action="store_true",
        help="sinh bộ LLM có địa chỉ (seed riêng) thay vì các bộ trên",
    )
    parser.add_argument("--llm-addr-seed", type=int, default=LLM_ADDR_SEED)
    parser.add_argument("--llm-addr-count", type=int, default=N_LLM_ADDR)
    parser.add_argument(
        "--compound-subset",
        action="store_true",
        help="sinh tầng câu ghép L4/compound từ tệp template (không LLM)",
    )
    parser.add_argument("--compound-seed", type=int, default=COMPOUND_SEED)
    parser.add_argument("--compound-count", type=int, default=N_COMPOUND)
    parser.add_argument(
        "--compound-out",
        type=Path,
        default=REPO / "docs" / "gold" / COMPOUND_NAME,
    )
    parser.add_argument(
        "--verify-compound",
        action="store_true",
        help="kiểm lại tầng câu ghép từ file đã commit (không sinh mới)",
    )
    parser.add_argument(
        "--verify-llm-addr",
        action="store_true",
        help="kiểm lại bộ LLM có địa chỉ từ file đã commit (không gọi model)",
    )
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
    if args.verify_llm_addr:
        return verify_llm_subset(
            args,
            raw_name=LLM_ADDR_RAW_NAME,
            llm_name=LLM_ADDR_NAME,
            tier_fn=llm_addr_tier,
            addr_rule="require",
        )
    if args.verify_compound:
        return verify_compound_subset(args)
    if args.compound_subset:
        return main_compound_subset(args, corpus)
    if args.llm_addr_subset:
        return main_llm_subset(
            args,
            corpus,
            provisions,
            documents,
            raw_name=LLM_ADDR_RAW_NAME,
            llm_name=LLM_ADDR_NAME,
            prompt=PROMPT_ADDR,
            tier_fn=llm_addr_tier,
            addr_rule="require",
            section="Bổ sung LLM có địa chỉ",
            seed=args.llm_addr_seed,
            count=args.llm_addr_count,
            addr_line="Bỏ câu thiếu địa chỉ",
            tier_line="Tier theo địa chỉ: L1/llm-addr (số Điều/Khoản/Điểm), "
            "L2/llm-addr (chỉ số hiệu văn bản).",
        )
    if args.llm_subset:
        return main_llm_subset(args, corpus, provisions, documents)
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
LLM_ADDR_RAW_NAME = "devset-v1-llm-addr-raw.jsonl"
LLM_ADDR_NAME = "devset-v1-llm-addr.jsonl"


def _llm_paths(
    out: Path, raw_name: str = LLM_RAW_NAME, llm_name: str = LLM_NAME
) -> tuple[Path, Path]:
    return out.parent / raw_name, out.parent / llm_name


def main_llm_subset(
    args,
    corpus: str,
    provisions: list[dict],
    documents: list[dict],
    *,
    raw_name: str = LLM_RAW_NAME,
    llm_name: str = LLM_NAME,
    prompt: str = PROMPT_USER,
    tier_fn=None,
    addr_rule: str = "forbid",
    section: str = "Bổ sung LLM",
    seed: int | None = None,
    count: int | None = None,
    addr_line: str = ("Bỏ vi phạm địa chỉ (có số Điều/Khoản/Điểm)"),
    tier_line: str = (
        "Tier bộ này luôn `L2/llm` (prompt cấm địa chỉ provision; "
        "câu vi phạm đã bỏ chứ không giữ làm L1/llm)."
    ),
) -> dict:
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
        documents,
        count=args.llm_count if count is None else count,
        seed=args.llm_seed if seed is None else seed,
        model=args.model,
        api_base=args.api_base,
        today=_dt.date.today().isoformat(),
        prompt_template=prompt,
        tier_fn=tier_fn,
    )
    gold = extract_gold_questions(GOLD_DRAFT)
    kept, counts = filter_llm_rows(
        rows,
        template_rows,
        gold,
        args.threshold,
        addr_rule=addr_rule,
    )
    raw_path, llm_path = _llm_paths(args.out, raw_name, llm_name)
    raw_path.write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in raws),
        encoding="utf-8",
    )
    llm_path.write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in kept),
        encoding="utf-8",
    )
    append_llm_report(
        args.report_path,
        kept,
        counts,
        args,
        corpus,
        section=section,
        seed=seed,
        count=count,
        addr_line=addr_line,
        tier_line=tier_line,
    )
    result = {"rows": len(kept), **counts, "out": str(llm_path)}
    print(json.dumps(result, ensure_ascii=False))
    return result


def append_llm_report(
    path: Path,
    kept: list[dict],
    counts: dict,
    args,
    corpus: str,
    *,
    section: str = "Bổ sung LLM",
    seed: int | None = None,
    count: int | None = None,
    addr_line: str = "Bỏ vi phạm địa chỉ (có số Điều/Khoản/Điểm)",
    tier_line: str = "Tier luôn L2/llm.",
) -> None:
    """Thêm/cập nhật mục "Bổ sung LLM" trong báo cáo devset (giữ phần template)."""
    from collections import Counter

    by_stratum = Counter(r["stratum"] for r in kept)
    title = section.removeprefix("## ").strip()
    body = [
        "",
        f"## {title}",
        "",
        f"- Seed lấy mẫu: `{args.llm_seed if seed is None else seed}` "
        "(riêng với seed template)",
        f"- Model: `{args.model}` (temperature 0; ngày sinh trong file raw)",
        f"- Bản corpus: `{corpus}`",
        f"- Lấy mẫu: {args.llm_count if count is None else count} provision → "
        f"sinh {args.llm_count if count is None else count} câu, giữ {len(kept)}",
        f"- {addr_line}: {counts['address']}",
        f"- Bỏ gần trùng bộ template: {counts['template']}",
        "- Bỏ gần trùng gold set: "
        + (
            "CHƯA LỌC (thiếu file)"
            if counts.get("gold") is None
            else str(counts["gold"])
        ),
        f"- Bỏ tự trùng trong bộ LLM: {counts['self']}",
        f"- Số đơn vị (doc_id) có câu: {len(by_stratum)}",
        tier_line,
        "- Tune dùng UNION (template + LLM) ở ngân sách bằng chứng cố định "
        "(ADR-0016); báo cáo thêm breakdown theo từng bộ con để phát hiện lệch.",
        "",
    ]
    previous = path.read_text(encoding="utf-8") if path.exists() else "# Dev set v1\n"
    head = "\n## " + title
    if head in ("\n" + previous):
        previous = previous.split(head)[0]
    path.write_text(previous.rstrip("\n") + "\n" + "\n".join(body), encoding="utf-8")


def verify_llm_subset(
    args,
    *,
    raw_name: str = LLM_RAW_NAME,
    llm_name: str = LLM_NAME,
    tier_fn=None,
    addr_rule: str = "forbid",
) -> dict:
    """Kiểm lại từ file đã commit (không gọi model): parse raw + lọc lại, so
    byte với file đã lọc. Đỏ khi bất kỳ bước nào đổi (prompt, parser, lọc)."""
    raw_path, llm_path = _llm_paths(args.out, raw_name, llm_name)
    lines = raw_path.read_text(encoding="utf-8").splitlines()
    raws = [json.loads(line) for line in lines]
    template_rows = [
        json.loads(line) for line in args.out.read_text(encoding="utf-8").splitlines()
    ]
    rows = [
        {
            "question": parse_llm_question(r["raw"]),
            "tier": tier_fn(parse_llm_question(r["raw"])) if tier_fn else "L2/llm",
            "gold_doc_id": r["gold_doc_id"],
            "gold_provision_id": r["gold_provision_id"],
            "stratum": r["gold_doc_id"],
            "seed": r["seed"],
        }
        for r in raws
    ]
    gold = extract_gold_questions(GOLD_DRAFT)
    kept, _counts = filter_llm_rows(
        rows, template_rows, gold, args.threshold, addr_rule=addr_rule
    )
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
