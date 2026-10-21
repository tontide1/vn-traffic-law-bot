"""JSON giả dạng OpenAI `/chat/completions`, trả từ `llm.chat_completion` giả."""


def llm_json(content, *, model=None, usage=None, cost=None, finish_reason="stop"):
    if cost is not None:
        usage = {**(usage or {}), "cost": cost}
    return {
        "model": model,
        "choices": [
            {
                "message": {"role": "assistant", "content": content},
                "finish_reason": finish_reason,
            }
        ],
        "usage": usage,
    }
