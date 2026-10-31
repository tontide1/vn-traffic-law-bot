"""Nạp Bản corpus JSONL vào PostgreSQL (migration + nạp artifacts).

    set -a; . ./.env; set +a
    uv run python scripts/load_pg_corpus.py
    uv run python scripts/load_pg_corpus.py --artifacts docs/corpus/artifacts
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import psycopg

from traffic_law_chatbot.corpus import build
from traffic_law_chatbot.db import dsn_from_env, load_artifacts, migrate


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--artifacts", type=Path, default=build.COMMITTED)
    args = parser.parse_args(argv)

    try:
        with psycopg.connect(dsn_from_env(), autocommit=True) as conn:
            migrate(conn)
            counts = load_artifacts(conn, directory=args.artifacts)
            print(
                f"Corpus {counts['corpus']}: "
                f"{counts['documents']} documents, "
                f"{counts['provisions']} provisions, "
                f"{counts['relations']} relations"
            )
    except Exception as exc:
        print(f"Lỗi: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
