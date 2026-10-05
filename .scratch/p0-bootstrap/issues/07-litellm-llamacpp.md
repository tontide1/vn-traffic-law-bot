# 07: Spike LiteLLM — llama.cpp

**What to build:** Biết spike script của ticket 04 có chạy được với server llama.cpp local trên GTX 1660S 6 GB (chỉ đổi `LLM_MODEL` / `LLM_API_BASE`) và đạt 2 việc: JSON theo schema và `response_cost`.

Chỉ là spike: `local-llm` profile trong ADR-0008 hiện dùng Ollama. Muốn đưa llama.cpp vào compose thì phải cập nhật ADR-0008.

**Blocked by:** 04

**Status:** done

- [x] Tra docs llama.cpp server và provider tương ứng của LiteLLM qua ctx7, khớp phiên bản đã pin ở 04
- [x] Với một model GGUF nhỏ vừa 6 GB VRAM: ghi đạt/không cho từng việc trong 2 việc
- [x] Nếu có việc không đạt (ví dụ JSON schema không được server hỗ trợ), ghi lý do kèm log; đây vẫn là kết quả hợp lệ
- [x] Bảng kết quả ghi vào mục Comments, cùng định dạng với ticket 04

**Chạy trên máy Arch** (`AGENTS.md`). Không chạy đồng thời với ticket dùng GPU khác (04, 06, 08).

## Comments

- 06/10/2026: xong — llama.cpp **chạy được**, `response_format: json_object` được server hỗ trợ. Tra docs qua ctx7 (pattern provider `openai/` + `api_base`, khớp 1.104.0). Cài `llama-cpp` từ repo extra (`sudo pacman -S llama-cpp`, có `llama-server` 0.4.0-dev); model `Qwen2.5-0.5B-Instruct Q4_K_M` (~470MB, tải từ HF về `/tmp/gguf`, không commit); serve `llama-server -m ... --port 8080 -ngl 99 -c 2048`. Script P0-04 dùng lại nguyên vẹn, chỉ đổi env (+ `OPENAI_API_KEY=sk-dummy`).

  | model | JSON theo schema | response_cost | ghi chú |
  |---|---|---|---|
  | openai/qwen2.5-0.5b (llama-server local) | đạt (parse OK, đủ 2 key) | N/A (`ModelNotMappedError`, giống vLLM) | Nội dung bịa (số hiệu + mức phạt sai) — spike chỉ kiểm khuôn JSON; `nvidia-smi` ~940MB |

  Lệnh chạy: `OPENAI_API_KEY=sk-dummy LLM_MODEL=openai/qwen2.5-0.5b LLM_API_BASE=http://localhost:8080/v1 uv run python scripts/litellm_spike.py` (exit 0). Xong đã dừng server (`pkill -x llama-server`; lưu ý `pkill -f` tự khớp shell của mình nên phải dùng `-x`). Muốn đưa llama.cpp vào compose thì cập nhật ADR-0008 (chưa làm).
