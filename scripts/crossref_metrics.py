"""Hai đại lượng khung hoá RQ4 (ticket P7-02): phủ đích tham chiếu + trần cấu trúc.

**A. Phủ đích tham chiếu** — bản *trung thực* của "cross-reference preservation"
(StrucChunk): trong các cặp `tham_chieu` mức provision mà **cả hai đầu còn
`index`**, tỉ lệ cặp có **text của provision đích** thật sự nằm trong một chunk
chứa provision nguồn. Ba cột in cùng nhau:

- `phủ@tautology` — **định nghĩa của paper, cài lại để so**: chunk "phủ" nếu text
  chứa marker `§<số>` / `Section <số>` / `Article <số>` hoặc `title` của đích.
  Augmentation luôn ghi `→ §{ref}` ⇒ true theo cấu trúc; cột này đo phần **tự
  khen**, KHÔNG phải metric của repo.
- `phủ@200` — tiền tố `min(len, 200)` ký tự của text đích nằm trong chunk.
- `phủ@full` — nguyên văn text đích nằm trong chunk.

**B. Trần cấu trúc** — tỉ lệ provision gold có `count_tokens(text) > 512` (trần
cứng arm A2/A3), kèm mốc 768/1024 (trần A1/A0), trên dev và gold-100. Đếm **theo
provision** (cặp câu × provision) và báo cả số provision duy nhất.

Thuần Python: không Qdrant, không GPU, không gọi API. Đọc artifact đã commit
(`provisions.jsonl`, `relations.jsonl`, `chunks.jsonl`); không parse lại nguồn.

    uv run python scripts/crossref_metrics.py
    uv run python scripts/crossref_metrics.py --artifacts <dir> --out /tmp/ref.json
    uv run python scripts/crossref_metrics.py --sample 60   # in cặp cho QA đọc tay
"""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from traffic_law_chatbot.retrieval import eval as E

ROOT = Path(__file__).resolve().parent.parent
ARTIFACTS = ROOT / "docs" / "corpus" / "artifacts"
DEV_GOLD = (
    "devset-v1",
    "devset-v1-colloquial",
    "devset-v1-compound",
    "devset-v1-llm",
    "devset-v1-llm-addr",
    "devset-v1-llm-ref",
)
GOLD100 = "docs/gold/gold-100.md"
MIN_TARGET_CHARS = 40
PREFIX_CHARS = 200
TRUNC = 120
TOKEN_LIMITS = ((512, "A2/A3 (512)"), (768, "A1 (768)"), (1024, "A0 (1024)"))
COLUMNS = (
    ("phu_paper", "`phủ@tautology` (định nghĩa của paper, cài lại để so)"),
    ("phu_200", f"`phủ@{PREFIX_CHARS}` (tiền tố {PREFIX_CHARS} ký tự của đích)"),
    ("phu_full", "`phủ@full` (nguyên văn text đích)"),
)


def read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def normalize(text: str) -> str:
    """Gộp khoảng trắng + NFC — một phép chuẩn hoá cho mọi so sánh."""
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", text or "")).strip()


def chunk_text(chunk: dict) -> str:
    """Text so của chunk: `text` + `ref_text` nếu artifact có (ticket 01, arm A4)."""
    text = chunk.get("text") or ""
    ref = chunk.get("ref_text") or ""
    return normalize(f"{text}\n{ref}" if ref else text)


def article_number(address: str | None) -> str | None:
    match = re.search(r"Điều\s+(\d+)", address or "")
    return match.group(1) if match else None


def paper_covered(text: str, target: dict) -> bool:
    """Định nghĩa **của paper** (cài lại để so): marker số điều hoặc title đích."""
    number = article_number(target.get("address"))
    if number:
        patterns = (
            rf"→\s*§\s*{number}\b",
            rf"(?<!\d){number}\s*§",
            rf"§\s*{number}\b",
        )
        if any(re.search(pattern, text) for pattern in patterns):
            return True
        if re.search(rf"\b(?:Section|Article)\s+{number}\b", text, re.I):
            return True
    title = normalize(target.get("title") or "")
    return bool(title) and title in text


def ancestry(
    provisions: dict[str, dict],
) -> tuple[dict[str, list[str]], dict[str, str]]:
    children: dict[str, list[str]] = defaultdict(list)
    parent: dict[str, str] = {}
    for pid, row in provisions.items():
        up = row.get("parent")
        if up:
            children[up].append(pid)
            parent[pid] = up
    return children, parent


def branch(source_id: str, links: dict[str, list[str]]) -> list[str]:
    out: list[str] = []
    stack = [source_id]
    while stack:
        current = stack.pop()
        out.append(current)
        stack.extend(links.get(current, ()))
    return out


def anchors(source_id: str, children, parent) -> dict[str, list[str]]:
    """Hai cách đọc "chunk chứa provision nguồn".

    `duoi` = đúng chữ ticket 02 (chính nó + hậu duệ, ADR-0013); `ca_nhanh` = thêm
    **tổ tiên**, vì chunker gán `chunk.provision_id` cho nút cha và text của Điểm/
    Khoản con nằm trong chunk đó — không có tổ tiên thì một nửa số cặp vô hình.
    """
    up: list[str] = []
    current = parent.get(source_id)
    while current:
        up.append(current)
        current = parent.get(current)
    return {
        "duoi": branch(source_id, children),
        "ca_nhanh": branch(source_id, children) + up,
    }


def coverage(job: dict[str, Any]) -> dict[str, Any]:
    provisions = {row["id"]: row for row in job["provisions"] if row.get("id")}
    children, parent = ancestry(provisions)
    texts_by_provision: dict[str, list[str]] = defaultdict(list)
    for chunk in job["chunks"]:
        pid = chunk.get("provision_id")
        if pid:
            texts_by_provision[pid].append(chunk_text(chunk))
    has_ref_text = any(chunk.get("ref_text") for chunk in job["chunks"])

    text_counts = Counter(
        normalize(row.get("text") or "") for row in provisions.values()
    )
    candidates = [
        row
        for row in job["relations"]
        if row.get("level") == "provision"
        and row.get("kind") == "tham_chieu"
        and row.get("target_id")
        and row.get("source_id") in provisions
        and row["target_id"] in provisions
    ]
    indexed = [
        row
        for row in candidates
        if provisions[row["source_id"]].get("index")
        and provisions[row["target_id"]].get("index")
    ]
    strict = [row for row in indexed if row["source_id"] != row["target_id"]]

    stats: Counter = Counter()
    kind_counts: Counter = Counter()
    hits: dict[tuple[str, str], int] = Counter()
    for rule in ("duoi", "ca_nhanh"):
        for row in strict:
            target = provisions[row["target_id"]]
            text = normalize(target.get("text") or "")
            if len(text) < MIN_TARGET_CHARS:
                if rule == "duoi":
                    stats["bo_text_ngan"] += 1
                continue
            prefix = text[:PREFIX_CHARS]
            nonunique = text_counts[text] > 1
            source = row["source_id"]
            if rule == "duoi":
                stats["cap_hop_le"] += 1
                stats["cap_text_dich_khong_duy_nhat"] += int(nonunique)
            source_texts = [
                piece
                for pid in anchors(source, children, parent)[rule]
                for piece in texts_by_provision.get(pid, ())
            ]
            if source not in texts_by_provision:
                stats[f"cap_nguon_khong_chunk_rieng_{rule}"] += 1
                if rule == "duoi":
                    kind_counts[provisions[source].get("kind") or "?"] += 1
            if not source_texts:
                stats[f"cap_khong_co_chunk_{rule}"] += 1
                continue
            stats[f"cap_do_duoc_{rule}"] += 1
            if rule == "duoi" and not nonunique:
                stats["cap_do_duoc_duoi_loai_trung"] += 1
            found = {
                "phu_paper": any(
                    paper_covered(piece, target) for piece in source_texts
                ),
                "phu_200": any(prefix in piece for piece in source_texts),
                "phu_full": any(text in piece for piece in source_texts),
            }
            for key, value in found.items():
                hits[(rule, key)] += int(value)
                if not nonunique:
                    hits[(rule, f"{key}_loai_trung")] += int(value)
            if rule == "duoi" and not nonunique:
                stats["cap_tinh_so_chinh"] += 1

    def rate(hit: int, denom: int) -> float | None:
        return round(hit / denom, 4) if denom else None

    def cells(rule: str, uniq: bool) -> list[dict]:
        unique_total = stats["cap_hop_le"] - stats["cap_text_dich_khong_duy_nhat"]
        denom = unique_total if uniq else stats["cap_hop_le"]
        out = []
        for key, label in COLUMNS:
            name = f"{key}_loai_trung" if uniq else key
            value = hits[(rule, name)]
            out.append(
                {"cot": label, "hit": value, "n": denom, "rate": rate(value, denom)}
            )
        return out

    return {
        "artifacts": str(job["artifacts"]),
        "corpus": job.get("corpus"),
        "co_chua_ref_text": bool(has_ref_text),
        "relations_tham_chieu_provision": len(candidates),
        "ca_hai_con_index": len(indexed),
        "bo_tu_tham_chieu": len(indexed) - len(strict),
        "bo_text_ngan": stats["bo_text_ngan"],
        "cap_hop_le": stats["cap_hop_le"],
        "cap_text_dich_khong_duy_nhat": stats["cap_text_dich_khong_duy_nhat"],
        "cap_tinh_so_chinh": stats["cap_hop_le"]
        - stats["cap_text_dich_khong_duy_nhat"],
        "cap_do_duoc_duoi": stats["cap_do_duoc_duoi"],
        "cap_khong_co_chunk_duoi": stats["cap_khong_co_chunk_duoi"],
        "cap_do_duoc_ca_nhanh": stats["cap_do_duoc_ca_nhanh"],
        "cap_do_duoc_duoi_loai_trung": stats["cap_do_duoc_duoi_loai_trung"],
        "cap_nguon_khong_chunk_rieng_duoi": stats["cap_nguon_khong_chunk_rieng_duoi"],
        "cap_nguon_khong_chunk_rieng_ca_nhanh": stats[
            "cap_nguon_khong_chunk_rieng_ca_nhanh"
        ],
        "nguon_khong_chunk_theo_kind": dict(kind_counts.most_common()),
        # "số chính" = nguồn + hậu duệ + **tổ tiên** (chunk nào thật sự chứa text nguồn)
        "so_chinh": cells("ca_nhanh", uniq=False),
        "so_chinh_loai_trung": cells("ca_nhanh", uniq=True),
        # "đối chiếu" = đúng chữ ticket 02 (chỉ nguồn + hậu duệ)
        "doi_chieu": cells("duoi", uniq=False),
        "doi_chieu_loai_trung": cells("duoi", uniq=True),
        "chunk_theo_luat": chunk_counts(provisions, children, job["chunks"], indexed),
        "chunk_tong": len(job["chunks"]),
    }


def chunk_counts(
    provisions: dict[str, dict],
    children: dict[str, list[str]],
    chunks: list[dict],
    indexed: list[dict],
) -> list[dict]:
    """Bốn định nghĩa "chunk có tham chiếu đi ra" — để khớp lại số 569 đã công bố."""
    variants = (
        ("cả hai đầu `index` (giữ tự tham chiếu)", indexed, False),
        (
            "cả hai `index` + đích KHÔNG bị bãi bỏ (số 569 của spec)",
            [
                row
                for row in indexed
                if provisions[row["target_id"]]["status"] != "bi_bai_bo"
            ],
            False,
        ),
        (
            "cả hai `index` + bỏ tự tham chiếu (luật ticket 02)",
            [row for row in indexed if row["source_id"] != row["target_id"]],
            False,
        ),
        (
            "bỏ tự tham chiếu + tính cả hậu duệ",
            [row for row in indexed if row["source_id"] != row["target_id"]],
            True,
        ),
    )
    out = []
    for label, rows, with_branch in variants:
        sources = {row["source_id"] for row in rows}
        if with_branch:
            expanded: set[str] = set()
            for source in sources:
                expanded.update(branch(source, children))
            sources = expanded
        hit = {
            chunk["chunk_id"]
            for chunk in chunks
            if chunk.get("provision_id") in sources
        }
        out.append(
            {
                "dinh_nghia": label,
                "provision_nguon": len(sources),
                "chunk": len(hit),
                "ty_le": round(len(hit) / len(chunks), 4) if chunks else None,
            }
        )
    return out


_TOKEN_CACHE: dict[str, int] = {}


def count_tokens_cached(text: str) -> int:
    """Memo hoá theo text: nhiều câu gold trỏ cùng một provision."""
    if text not in _TOKEN_CACHE:
        from traffic_law_chatbot.corpus.embed_tokenizer import count_tokens

        _TOKEN_CACHE[text] = count_tokens(text)
    return _TOKEN_CACHE[text]


def pct(values: list[int], q: float) -> int:
    ordered = sorted(values)
    position = q * (len(ordered) - 1)
    low = int(position)
    high = min(low + 1, len(ordered) - 1)
    return round(ordered[low] + (ordered[high] - ordered[low]) * (position - low))


def ceiling(job: dict) -> dict[str, Any]:
    tokens = job["token"]
    total = len(tokens)
    row: dict[str, Any] = {
        "bang": job["bang"],
        "gold_files": job["gold_files"],
        "cau": job["cau"],
        "cap_cau_provision": total,
        "provision_duy_nhat": job["provision_duy_nhat"],
        "gold_khong_tim_thay_provision": job["gold_khong_tim_thay_provision"],
        "p50": pct(tokens, 0.5),
        "p90": pct(tokens, 0.9),
        "p99": pct(tokens, 0.99),
        "max": max(tokens),
    }
    for limit, _arm in TOKEN_LIMITS:
        hit = sum(1 for value in tokens if value > limit)
        row[f"> {limit}"] = {
            "count": hit,
            "rate": round(hit / total, 4) if total else None,
        }
    per_doc = []
    for doc, values in sorted(job["theo_van_ban"].items(), key=lambda kv: -len(kv[1])):
        if len(values) < 5:
            continue
        hit = sum(1 for value in values if value > 512)
        per_doc.append(
            {
                "van_ban": doc,
                "cap_cau_provision": len(values),
                "p50": pct(values, 0.5),
                "p90": pct(values, 0.9),
                "gt_512": hit,
                "ty_le_gt_512": round(hit / len(values), 4),
            }
        )
    row["theo_van_ban"] = per_doc
    return row


def gold_jobs(
    prov_text: dict[str, str], dev_paths: list[Path], gold100: Path
) -> list[dict]:
    """Hai bảng B: dev (6 tệp) và gold-100; mỗi gold provision đếm một lần/câu."""
    jobs = []
    for label, paths in (("dev", dev_paths), ("gold-100", [gold100])):
        questions = E.load_gold(",".join(str(p) for p in paths))
        per_doc: dict[str, list[int]] = defaultdict(list)
        tokens: list[int] = []
        missing = 0
        unique: set[str] = set()
        for question in questions:
            for gid in question.golds:
                text = prov_text.get(gid)
                if text is None:
                    missing += 1
                    continue
                tokens.append(count_tokens_cached(text))
                per_doc[gid.split(":")[0]].append(tokens[-1])
                unique.add(gid)
        jobs.append(
            {
                "bang": label,
                "gold_files": [str(p) for p in paths],
                "cau": len(questions),
                "cap_cau_provision": len(tokens),
                "provision_duy_nhat": len(unique),
                "gold_khong_tim_thay_provision": missing,
                "token": tokens,
                "theo_van_ban": per_doc,
            }
        )
    return jobs


def print_coverage(row: dict) -> None:
    print("\n## A. Phủ đích tham chiếu (bản trung thực)")
    print(
        f"artifact: {row['artifacts']} · corpus: {row['corpus']} · "
        f"có `ref_text`: {'có' if row['co_chua_ref_text'] else 'không'}"
    )
    print(
        f"cặp `tham_chieu` mức provision: {row['relations_tham_chieu_provision']} → "
        f"cả hai đầu tồn tại + còn `index`: {row['ca_hai_con_index']} → "
        f"bỏ tự tham chiếu: {row['bo_tu_tham_chieu']} → "
        f"bỏ text đích < {MIN_TARGET_CHARS} ký tự: {row['bo_text_ngan']} ⇒ "
        f"**mẫu số {row['cap_hop_le']}**; trong đó "
        f"{row['cap_text_dich_khong_duy_nhat']} cặp có text đích **không duy nhất** "
        f"trong corpus (bẫy NĐ 168) ⇒ mẫu số **loại trùng "
        f"{row['cap_tinh_so_chinh']}**."
    )
    print()
    print(
        "**SỐ CHÍNH** — nguồn = chính nó + hậu duệ + **tổ tiên** (chunk nào thật sự "
        "*chứa* text nguồn). Chốt SA 06/11/2026: chunker gán `provision_id` cho nút "
        "**cha**, nên luật chỉ-hậu-duệ đo thuộc tính của artifact mình, không đo cái "
        "mình muốn đo."
    )
    print()
    print("| cột | mẫu số đầy đủ | rate | **loại** không-duy-nhất | rate |")
    print("|---|---:|---:|---:|---:|")
    for full, uniq in zip(row["so_chinh"], row["so_chinh_loai_trung"], strict=True):
        print(
            f"| {full['cot']} | {full['hit']}/{full['n']} | {full['rate']} "
            f"| {uniq['hit']}/{uniq['n']} | {uniq['rate']} |"
        )
    print()
    print(
        "**ĐỐI CHIẾU** — nguồn = chính nó + **hậu duệ** (đúng chữ ticket 02); in để "
        "thấy luật cũ bỏ sót bao nhiêu cặp."
    )
    print()
    print("| cột | mẫu số đầy đủ | rate | **loại** không-duy-nhất | rate |")
    print("|---|---:|---:|---:|---:|")
    for full, uniq in zip(row["doi_chieu"], row["doi_chieu_loai_trung"], strict=True):
        print(
            f"| {full['cot']} | {full['hit']}/{full['n']} | {full['rate']} "
            f"| {uniq['hit']}/{uniq['n']} | {uniq['rate']} |"
        )
    kinds = " · ".join(
        f"{kind} {count}" for kind, count in row["nguon_khong_chunk_theo_kind"].items()
    )
    print()
    print(
        f"**Chứng minh cấu trúc (kiểm lại được):** luật chỉ-hậu-duệ chỉ đo được "
        f"{row['cap_do_duoc_duoi']}/{row['cap_hop_le']} cặp — "
        f"**{row['cap_khong_co_chunk_duoi']}/{row['cap_hop_le']}** cặp có "
        "**nhánh nguồn "
        "không chunk nào**. Nguyên nhân: chunker gán `provision_id` cho nút **cha** — "
        f"trong {row['cap_nguon_khong_chunk_rieng_duoi']} cặp mà nguồn không có chunk "
        f"cùng id, nguồn theo kind: {kinds}. Thêm tổ tiên ⇒ đo được "
        f"{row['cap_do_duoc_ca_nhanh']}/{row['cap_hop_le']}."
    )
    print(
        "`phủ@tautology` chỉ để **so với paper**, KHÔNG phải metric của repo: nó = 0 "
        "trên A0 (text luật ghi `Điều N`, không có `§N`/`Section N`), nhưng nếu "
        "augmentation ghi `→ §{số}` cho mỗi ref (ticket 01) thì nó = **100 % theo cấu "
        "trúc** ⇒ số 97,6 % của paper đo chính bộ augment, không đo nội dung đích."
    )
    print()
    print(
        "| định nghĩa 'chunk có tham chiếu đi ra' | provision nguồn | chunk | tỉ lệ |"
    )
    print("|---|---:|---:|---:|")
    for cell in row["chunk_theo_luat"]:
        print(
            f"| {cell['dinh_nghia']} | {cell['provision_nguon']} | {cell['chunk']} "
            f"/ {row['chunk_tong']} | {cell['ty_le']} |"
        )
    print(
        "569/3190 và 568/3190 là **hai luật khác nhau** (giữ tự tham chiếu + loại đích "
        "bị bãi bỏ vs bỏ tự tham chiếu), không phải lỗi số."
    )


def print_ceiling(row: dict) -> None:
    print(f"\n## B. Trần cấu trúc — bảng `{row['bang']}`")
    print("gold: " + ", ".join(row["gold_files"]))
    print(
        f"{row['cau']} câu · **{row['cap_cau_provision']} cặp câu × provision**"
        f" (mẫu số) · {row['provision_duy_nhat']} provision duy nhất · "
        f"gold không tìm thấy provision: {row['gold_khong_tim_thay_provision']}"
    )
    print()
    print("| ngưỡng token | provision | tỉ lệ | trần của arm |")
    print("|---|---:|---:|---|")
    for limit, arm in TOKEN_LIMITS:
        cell = row[f"> {limit}"]
        print(f"| > {limit} | {cell['count']} | {cell['rate']} | {arm} |")
    print()
    print(
        f"p50/p90/p99/max = {row['p50']}/{row['p90']}/{row['p99']}/{row['max']} token"
    )
    if not row["theo_van_ban"]:
        return
    print()
    print("| văn bản | cặp | p50 | p90 | > 512 | tỉ lệ |")
    print("|---|---:|---:|---:|---:|---:|")
    for doc in row["theo_van_ban"]:
        print(
            f"| `{doc['van_ban']}` | {doc['cap_cau_provision']} | {doc['p50']} "
            f"| {doc['p90']} | {doc['gt_512']} | {doc['ty_le_gt_512']} |"
        )


def sample_pairs(job: dict, count: int, seed: int = 20261106) -> None:
    """In cặp để QA đọc tay (spec §9.12: người viết metric không tự đọc mẫu)."""
    provisions = {row["id"]: row for row in job["provisions"] if row.get("id")}
    rows = [
        row
        for row in job["relations"]
        if row.get("level") == "provision"
        and row.get("kind") == "tham_chieu"
        and row.get("target_id") in provisions
        and row.get("source_id") in provisions
        and row["source_id"] != row["target_id"]
    ]
    by_doc: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        by_doc[row["source_id"].split(":")[0]].append(row)
    rng = random.Random(seed)
    picked: list[dict] = []
    docs = sorted(by_doc, key=lambda doc: -len(by_doc[doc]))
    while docs and len(picked) < count:
        for doc in list(docs):
            if len(picked) >= count:
                break
            bucket = by_doc[doc]
            picked.append(bucket.pop(rng.randrange(len(bucket))))
            if not bucket:
                docs.remove(doc)
    print(f"\n## Mẫu {len(picked)} cặp đọc tay (seed {seed})")
    for row in picked:
        target = provisions[row["target_id"]]
        address = target.get("address")
        snippet = normalize(target.get("text") or "")[:TRUNC]
        print(
            f"- `{row['source_id']}` → `{row['target_id']}` ({row.get('resolution')})"
            f" | đích: {address} | {snippet}"
        )


def build_job(artifacts: Path) -> dict[str, Any]:
    provisions = read_jsonl(artifacts / "provisions.jsonl")
    relations = read_jsonl(artifacts / "relations.jsonl")
    chunks = read_jsonl(artifacts / "chunks.jsonl")
    corpus = next((row.get("corpus") for row in chunks if row.get("corpus")), None)
    return {
        "artifacts": artifacts,
        "corpus": corpus,
        "provisions": provisions,
        "relations": relations,
        "chunks": chunks,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Đo phủ đích tham chiếu (A) + trần cấu trúc provision gold (B). "
        "Thuần Python, không Qdrant/GPU/API."
    )
    parser.add_argument(
        "--artifacts",
        default=str(ARTIFACTS),
        help="thư mục artifact (mặc định docs/corpus/artifacts)",
    )
    parser.add_argument(
        "--dev",
        default=None,
        help="danh sách tệp gold dev cách `,` (mặc định 6 tệp devset-v1)",
    )
    parser.add_argument("--gold-100", default=GOLD100, help="gold 100 câu (.md)")
    parser.add_argument(
        "--out",
        default=None,
        help="ghi JSON (mặc định artifacts/p7/crossref-metrics.json)",
    )
    parser.add_argument(
        "--sample",
        type=int,
        default=0,
        help="in thêm N cặp để đọc tay (QA, không vào số)",
    )
    parser.add_argument("--seed", type=int, default=20261106, help="seed lấy mẫu")
    args = parser.parse_args(argv)

    artifacts = Path(args.artifacts)
    dev_paths = (
        [Path(p.strip()) for p in args.dev.split(",") if p.strip()]
        if args.dev
        else [ROOT / "docs" / "gold" / f"{name}.jsonl" for name in DEV_GOLD]
    )
    job = build_job(artifacts)
    row_a = coverage(job)
    print_coverage(row_a)

    prov_text = {
        row["id"]: row.get("text") or "" for row in job["provisions"] if row.get("id")
    }
    rows_b = [
        ceiling(item) for item in gold_jobs(prov_text, dev_paths, Path(args.gold_100))
    ]
    for row in rows_b:
        print_ceiling(row)

    payload = {
        "corpus": row_a["corpus"],
        "artifacts": str(artifacts),
        "A_phu_dich_tham_chieu": row_a,
        "B_tran_cau_truc": rows_b,
        "ngay": "2026-11-06",
    }
    out = (
        Path(args.out)
        if args.out
        else ROOT / "artifacts" / "p7" / "crossref-metrics.json"
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    print(f"\nđã ghi {out}")
    if args.sample:
        sample_pairs(job, args.sample, args.seed)
    return 0


if __name__ == "__main__":
    sys.exit(main())
