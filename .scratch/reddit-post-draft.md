# Nháp post Reddit — xin review kiến trúc RAG (02/11/2026)

Mục tiêu post: xin lời khuyên về **shape của read path** và việc nên đổi gì trong 3 tuần cuối trước
freeze 20/11/2026, cho một sản phẩm phải chạy được công khai. Không xin micro-tuning.

## Tiêu đề chọn một

1. `Building a Vietnamese traffic-law RAG that has to ship publicly in 3 weeks. Is my pipeline architecture right, or is there a better shape I'm missing?`
2. `Vietnamese legal RAG: deterministic structural retrieval vs agentic loop — what would you ship in 3 weeks?`
3. `RAG over 32k legal provisions: my deterministic chain beats hybrid, but I'm not sure the architecture is right`

---

## Body (copy nguyên khối dưới đây)

I'm finishing a thesis project that is also meant to be a **usable public product**: a Q&A bot over
Vietnamese road-traffic law, running on my home PC (GTX 1660S 6GB) plus a cheap API model for generation,
with a demo freeze in ~3 weeks. I'm at the point where the pipeline works end to end, and I'd rather have
my architecture torn apart now than after the freeze. I'm specifically interested in the "what shape
should this be" question, not micro-tuning.

## Data

50 official documents scraped from the government legal portal: 14 Nghị định (decrees), 22 Thông tư
(circulars), 11 consolidated documents, 3 laws. Parsed from HTML with PDF fallback (tables extracted by a
vision model, then to markdown). The structure is very regular: Chương › Mục › Điều › Khoản › Điểm.

- 32,040 provisions total, 26,439 indexable (repealed ones excluded at index time, not at chunk time)
- 3,190 chunks: provision-tree chunking, 512 tokens, parent lead-in carried into the child chunk
- 4,947 cross-reference relations (provision A cites provision B), extracted at parse time
- effectivity metadata: which provision was amended/superseded by which, and by what document
- 100-question gold set (human-approved, 95 scorable) + 266-question synthetic dev set

## Current pipeline

Write path: `HTML/PDF → provision tree → chunker → {BM25 index, Qdrant (1024-dim), Postgres rows}`.

Read path is a fixed chain of deterministic steps, each pre-registered with an ablation arm:

```
query → analyzer (LLM: intent, vehicle type, sub-questions)
      → BM25 ─┐
      → dense ─┴→ RRF → legal-address lookup → effectivity reordering → top-10 chunks
      → generator (LLM, structured citations [n])
      → deterministic citation check → one regeneration → output gate
```

Embeddings `AITeamVN/Vietnamese_Embedding` (1024-dim, Qdrant, cosine), reranker
`AITeamVN/Vietnamese_Reranker`, generator `deepseek/deepseek-v4.1-flash` via OpenRouter (thinking=low).
FastAPI + SSE, React frontend, Postgres + Qdrant in docker compose.

## What I measured on gold (n=95)

| config | R@5 | R@10 | MRR | p50 |
|---|---|---|---|---|
| BM25 only | 0.454 | 0.561 | 0.381 | 27 ms |
| dense only | 0.630 | 0.700 | 0.534 | 86 ms |
| hybrid RRF | 0.600 | 0.700 | 0.536 | 116 ms |
| + legal-address lookup | 0.716 | 0.805 | 0.659 | 115 ms |
| + reranker (pool 20) | 0.600 | 0.716 | 0.562 | **10,538 ms** |
| shipped (hybrid + address + effectivity) | 0.651 | 0.800 | 0.380 | 128 ms |

Answer stage: 0.583 of legal numbers correct, citation precision 0.486 / recall 0.665, p50 11.3 s,
$0.00086 per question. Citation check drops "number not present in the cited chunk" from 2.5% to 0.0%.

## What I already tried and turned off

- cross-reference expansion (pull cited provisions into the candidate pool): ΔR@5 +0.030, p=0.512,
  **MRR −0.155** — it adds neighbors but pushes the answer down
- query normalization (colloquial → legal terms, abbreviations): ΔR@5 0.000 on the tier it targeted
- hybrid > dense: not true here on gold (dense-only 0.630 vs hybrid 0.600, p=0.370)
- reranker: +0.0625 R@5 on synthetic dev, −0.0000 on gold, 10.5 s — turned off by default

## What I'm actually asking

1. **Shape of the read path.** Mine is a fixed, hand-tuned chain. Would you replace it with an
   agentic/tool-calling retrieval loop (LLM picks tools: address lookup, cross-ref walk, full-text
   search) for a *latency-sensitive public* bot? Or does that only pay off when you have a big eval budget
   to tune it? If you did ship an agentic loop, what guardrails kept p95 acceptable?
2. **Structural retrieval.** Parent-document / small-to-big / RAPTOR-style summaries — for legal text
   with explicit addresses and cross-references, which of these gave you a *real* (measured) gain over a
   well-tuned hybrid? I care more about negative results than blog-post wins.
3. **Do you still need a reranker** when you already apply deterministic structural steps? If yes, what
   pool size and p95 do you accept? Mine costs 10.5 s on a 1660S, which is why it's not shipped.
4. **Citation verification.** I only verify existence + legal numbers deterministically — a chunk that is
   topically unrelated but contains the right number passes. Do you ship an LLM/classifier relevance check
   per citation? Per-citation cost, and how stable was it?
5. **The 3-week question.** If this were yours: what one architectural change would you make in the last
   3 weeks before a public demo, and what would you deliberately not touch?

Harness, prompts and gold set are reproducible and I'm happy to share them (repo goes public after the
defense). I can also share the Vietnamese parsing details — the address grammar is regular enough that
deterministic lookup works, which I suspect doesn't transfer to English legal text.

---

## Ghi chú trước khi đăng

**Nguồn từng con số (đã kiểm, không phải ước):**

| Số trong post | Nguồn |
|---|---|
| 50 văn bản = 14 NĐ + 22 TT + 11 VBHN + 3 Luật | `docs/corpus/artifacts/documents.jsonl`, trường `type` |
| 32.040 provision / 26.439 `index=true` | `docs/corpus/artifacts/provisions.jsonl`, trường `index` |
| 3.190 chunk; 4.947 relation | `chunks.jsonl`, `relations.jsonl` |
| Bảng R@5/R@10/MRR + p50 | `.scratch/p3-retrieval-seam/issues/18-ablation-and-default-config.md:116-127` |
| 0,583 số đúng; cite P 0,486 / R 0,665; p50 11,3 s; $0,00086 | `.scratch/p4-answer-product/gold-100/RESULTS.md` §2, §5 |
| "2,5% → 0,0%" | cùng tệp, §2 cột `ngoài chunk trích` |
| +0,0625 dev, −0,0000 gold | ticket 18, mục Comments 01/11/2026 |
| +0,030 / p=0,512 / MRR −0,155 (S2) | ticket 18, bảng gold dòng `b2s1s2` |
| rerank 10.538 ms | ticket 18, bảng gold dòng `b2r1` |

**Rủi ro phải biết**

- `cite P` 0,486 **đã kiểm trên `raw.json` (02/11/2026) — không phải artefact của khớp chuỗi**: metric
  đã tính trúng theo nhánh gold (cha/con/đúng provision); nếu chỉ khớp đúng provision gold thì P = 0,218.
  Con số thấp vì gold chỉ có 1,35 provision/câu trong khi câu trả lời trích 2,47 provision/câu — 59 % lượt
  trích nằm ngoài nhánh gold (29,6 % khác văn bản, 21,2 % cùng văn bản khác Điều, 8,3 % cùng Điều khác
  Khoản). Nếu người trả lời bắt bẻ, câu trả lời là: **P đo tỷ lệ trích trong nhánh gold, không đo "trích
  dẫn sai"** — chấm nghĩa pháp lý của provision ngoài nhánh thì gold-100 không có nhãn. Chi tiết:
  `.scratch/p4-answer-product/gold-100/RESULTS.md` §8.
- Nếu đăng, nên ghi kèm ngay dưới dòng `citation precision 0.486`: *"precision measured against a
  135-provision gold label; 41 % of citations fall in the gold branch (parent/child included), the rest
  are other provisions pulled into the evidence set"* — để câu hỏi 4 nhận đúng câu trả lời cần thiết.
- Câu hỏi 1 và 3 có thể nhận khuyên **ngược** kế hoạch P6 đang đăng ký (agentic loop = đổi kiến trúc giữa
  lúc freeze). Giá trị thật khi đó là ghi vào *Future work* của báo cáo, không implement trong 3 tuần.
- Không có dữ liệu nhạy cảm trong post: không key, không tên trường, không đường dẫn nội bộ.

**Subreddit gợi ý:** r/Rag (chính), r/LocalLLaMA (phần reranker/1660S), r/MachineLearning nếu muốn phản biện
học thuật nhưng thường bị coi là "project post" và bị xoá.
