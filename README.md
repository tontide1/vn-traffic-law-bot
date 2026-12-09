# Vietnam Traffic Law Assistant

[English](README.md) | [Tiếng Việt](README.vi.md)

A chatbot for Vietnamese road-traffic law — and a graduation project measuring structure-aware legal retrieval.

<img src="assets/product-demo.gif" width="720" alt="Demo: grounded answers to Vietnamese traffic-law questions">

## Tech stack

- **Backend:** Python 3.11 · FastAPI · PostgreSQL · Qdrant
- **Retrieval:** BM25 + dense embeddings + Jev reranking via OpenRouter
- **Frontend:** React 19 · TypeScript · Vite · Tailwind CSS (chat + admin apps)
- **Infra:** Docker Compose · Cloudflare Tunnel · GitHub Actions

## Features

- **Grounded answers** — legal citations verified against the source text; out-of-scope questions are refused.
- **Structure-aware retrieval** — hybrid search over Article/Clause/Point, reranked with Jev.
- **Admin console** — accounts and roles, OpenRouter key configuration, per-turn cost and trace monitoring.

## Quick start

```bash
cp .env.example .env   # fill in the required variables
make up && make smoke
```

Deployment details: [deploy/README.md](deploy/README.md).

## Results

Shipped configuration (G2) on the gold set — every threshold met:

| Metric / constraint | Type | Threshold | G2 — shipped | Pass |
| --- | --- | ---: | ---: | :---: |
| Answer Correctness macro | metric 1 | ≥ 0.900 | **0.902** | ✓ |
| Faithfulness | metric 2 | ≥ 0.930 | **0.943** | ✓ |
| Citation Precision macro | metric 3 | ≥ 0.900 | **0.928** | ✓ |
| Citation Recall macro | metric 4 | ≥ 0.880 | **0.910** | ✓ |
| Abstention OOD | metric 5 | ≥ 0.900 | **0.905** | ✓ |
| Recall@10 | metric 6 | ≥ 0.900 | **0.912** | ✓ |
| End-to-End p95 | constraint | ≤ 5 s | **3.04 s** | ✓ |
| Online cost per question (full pipeline) | constraint | ≤ $0.0010 | **$0.00094** | ✓ |
| Cites repealed provisions | binary gate | = 0 | **0/1,740** | ✓ |

Against baseline configurations on the same benchmark:

| Metric / constraint | G0 — default RAG | G1 — GraphRAG | G2 — shipped |
| --- | ---: | ---: | ---: |
| Answer Correctness macro | 0.742 | 0.918 | **0.902** |
| Faithfulness | 0.822 | 0.947 | **0.943** |
| Citation Precision macro | 0.763 | 0.948 | **0.928** |
| Citation Recall macro | 0.798 | 0.928 | **0.910** |
| Abstention OOD | 0.690 | 0.910 | **0.905** |
| Recall@10 | 0.667 | 0.930 | **0.912** |
| End-to-End p95 (≤ 5 s) | 4.92 s | 7.31 s (fail) | **3.04 s** |
| Cost / 1,000 questions (≤ $1.00) | $0.64 | $2.29 (fail) | **$0.94** |

## Corpus data

Source legal texts and corpus artifacts are not committed, to keep clones light. To rebuild: download the documents listed in [docs/corpus/candidates.md](docs/corpus/candidates.md) into `docs/corpus/sources/`, then run `uv run python -m traffic_law_chatbot.corpus.build`.

## Documentation

[Glossary](CONTEXT.md) · [Plan](PLAN.md) · [Architecture decisions](docs/adr/) · [Security policy](SECURITY.md)

## License

MIT — see [LICENSE](LICENSE).

*Information on this site is for reference only and does not replace legal advice.*
