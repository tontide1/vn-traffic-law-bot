# 06: Spike LiteLLM — vLLM

**What to build:** Biết spike script của ticket 04 có chạy được với một server vLLM local trên GTX 1660S 6 GB (chỉ đổi `LLM_MODEL` / `LLM_API_BASE`) và đạt 2 việc: JSON theo schema và `response_cost`.

Chỉ là spike: `local-llm` profile trong ADR-0008 hiện dùng Ollama. Muốn đưa vLLM vào compose thì phải cập nhật ADR-0008.

**Blocked by:** 04

**Status:** done

- [x] Tra docs vLLM và provider tương ứng của LiteLLM qua ctx7, khớp phiên bản đã pin ở 04
- [x] Với một model nhỏ vừa 6 GB VRAM: ghi đạt/không cho từng việc trong 2 việc
- [x] Nếu vLLM không chạy được trên GTX 1660S (VRAM, compute capability, kiểu dữ liệu…), ghi lý do kèm log; đây vẫn là kết quả hợp lệ
- [x] Bảng kết quả ghi vào mục Comments, cùng định dạng với ticket 04

**Chạy trên máy Arch** (`AGENTS.md`). Không chạy đồng thời với ticket dùng GPU khác (04, 07, 08).

## Comments

- 06/10/2026: xong — vLLM **chạy được** trên GTX 1660S. Tra docs qua ctx7 (`/berriai/litellm`: vLLM dùng `model: openai/<tên>`, `api_base: http://...:8000/v1`). vLLM 0.31.0 cài trong venv riêng `/tmp/vllm` (không vào deps project); model `Qwen/Qwen2.5-0.5B-Instruct` (open, ~1GB), serve `--gpu-memory-utilization 0.85 --max-model-len 2048`. Card compute capability 7.5: vLLM tự fallback attention về TRITON_ATTN (log `fa_utils.py:212`, FA2 cần >= 8.0) nhưng chạy bình thường. Script P0-04 dùng lại nguyên vẹn, chỉ đổi env (+ `OPENAI_API_KEY=sk-dummy` vì provider `openai/` đòi key).

  | model | JSON theo schema | response_cost | ghi chú |
  |---|---|---|---|
  | openai/Qwen/Qwen2.5-0.5B-Instruct (vLLM 0.31.0 local) | đạt (parse OK, đủ 2 key) | N/A (`ModelNotMappedError`, model local chưa có giá) | Model 0.5B trả lời sai nội dung ("500 triệu") — spike chỉ kiểm khuôn JSON, chất lượng để sau P2 |

  Lệnh chạy: `OPENAI_API_KEY=sk-dummy LLM_MODEL=openai/Qwen/Qwen2.5-0.5B-Instruct LLM_API_BASE=http://localhost:8000/v1 uv run python scripts/litellm_spike.py` (exit 0). Xong đã dừng server, VRAM về ~700MB baseline. Muốn đưa vLLM vào compose thì cập nhật ADR-0008 (chưa làm, theo ticket).
