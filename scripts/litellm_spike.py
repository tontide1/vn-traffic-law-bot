"""Spike LiteLLM (P0-04..P0-07): JSON theo schema mẫu + response_cost.

Cấu hình duy nhất qua env (ADR-0007), mặc định trỏ Ollama local::

    LLM_MODEL=ollama/llama3.2:3b LLM_API_BASE=http://localhost:11434 \\
        uv run python scripts/litellm_spike.py

Ticket 05-07 dùng lại script này, chỉ đổi env (Gemini/vLLM/llama.cpp).
Không kiểm stream (câu trả lời không stream token, ADR-0011).
"""

import json
import os
import sys

from litellm import completion, completion_cost

MODEL = os.environ.get("LLM_MODEL", "ollama/llama3.2:3b")
API_BASE = os.environ.get("LLM_API_BASE") or None  # None = provider mặc định

# Schema mẫu theo khuôn câu trả lời (ADR-0004): địa chỉ pháp lý + con số.
REQUIRED_KEYS = ("dieu", "muc_phat_tien")


def main() -> int:
    kwargs: dict = {
        "model": MODEL,
        "messages": [
            {
                "role": "user",
                "content": (
                    "Trả lời đúng JSON, không thêm chữ nào ngoài JSON. "
                    "Phạt tiền xe ô tô vượt đèn đỏ theo Nghị định 168 bao nhiêu? "
                    'Dạng: {"dieu": "<địa chỉ pháp lý>", '
                    '"muc_phat_tien": "<mức phạt>"}'
                ),
            }
        ],
        "response_format": {"type": "json_object"},
    }
    if API_BASE:
        kwargs["api_base"] = API_BASE
    resp = completion(**kwargs)
    content = resp.choices[0].message.content
    print("model:", MODEL)
    print("raw:", content)
    try:
        parsed = json.loads(content)
    except json.JSONDecodeError as e:
        print("JSON: FAIL (parse lỗi:", e, ")")
        return 1
    missing = [k for k in REQUIRED_KEYS if k not in parsed]
    if missing:
        print("JSON: FAIL (thiếu key:", missing, ")")
        return 1
    print("JSON: OK", parsed)
    try:
        print("response_cost:", completion_cost(resp))
    except Exception as e:  # model local có thể không có giá
        print("response_cost: N/A", type(e).__name__, e)
    return 0


if __name__ == "__main__":
    sys.exit(main())
