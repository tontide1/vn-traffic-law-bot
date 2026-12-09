"""Sinh offline Câu trả lời dựng sẵn bằng pipeline mặc định (ADR-0024, ticket P4-14).
(ADR-0009)
uv run python scripts/gen_prebuilt.py         --questions <in.jsonl> --out
data/prebuilt/answers.jsonl"""

import argparse
import asyncio
import dataclasses
import json
import os
from pathlib import Path

from traffic_law_chatbot.answer import turn
from traffic_law_chatbot.answer.prebuilt import record_from_turn
from traffic_law_chatbot.corpus import build
from traffic_law_chatbot.retrieval.retriever import Retriever


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--questions", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--artifacts", type=Path, default=build.COMMITTED)
    args = parser.parse_args()

    retriever = Retriever.build(args.artifacts)
    model = os.environ.get("LLM_MODEL") or None
    args.out.parent.mkdir(parents=True, exist_ok=True)
    skipped = 0
    with args.out.open("a", encoding="utf-8") as out:
        for line in args.questions.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            events: list = []
            result = asyncio.run(
                turn.answer_turn(
                    row["question"],
                    retriever=retriever,
                    model=model,
                    on_event=lambda n, p, e=events: e.append((n, p)),
                )
            )
            try:
                rec = record_from_turn(
                    row["id"], row["question"], row["vehicle"], result, events
                )
            except ValueError as exc:
                skipped += 1
                print(f"BỎ {row['id']}: {exc}")
                continue
            out.write(json.dumps(dataclasses.asdict(rec), ensure_ascii=False) + "\n")
    print(f"xong, bỏ {skipped} câu không sạch")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
