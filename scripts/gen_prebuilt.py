"""Sinh offline Câu trả lời dựng sẵn bằng pipeline mặc định (ADR-0024, ticket P4-14).

    uv run python scripts/gen_prebuilt.py \
        --questions <in.jsonl> --out data/prebuilt/answers.jsonl

`in.jsonl`: mỗi dòng `{"id", "question", "vehicle"}` (`vehicle` = loại xe hoặc
`"tat_ca"`).
Chạy `answer_turn` G1 mặc định (Jev **tắt**, model = `LLM_MODEL`); chỉ ghi lượt `answer`
(Kiểm tra trích dẫn không cảnh báo). Bản ghi ra có `approved=false`: chủ dự án đọc từng
câu rồi tự sửa `approved` thành `true` — chưa duyệt thì `PrebuiltBank` không nạp.
Câu hỏi phải rời gold set (ADR-0009): kiểm tay trước khi duyệt. Cần LLM + Qdrant thật.
"""

import argparse
import asyncio
import dataclasses
import json
import os
from pathlib import Path

os.environ["JEV_ENABLED"] = "false"  # dựng sẵn luôn đi pipeline, không đi tắt

from traffic_law_chatbot.answer import turn  # noqa: E402
from traffic_law_chatbot.answer.prebuilt import record_from_turn  # noqa: E402
from traffic_law_chatbot.corpus import build  # noqa: E402
from traffic_law_chatbot.retrieval.retriever import Retriever  # noqa: E402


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
