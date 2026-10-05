# 04: Spike LiteLLM — pin phiên bản và gọi thử Ollama

**What to build:** LiteLLM SDK được pin an toàn (ADR-0007), và có một spike script gọi mô hình qua `completion` chỉ bằng cấu hình `LLM_MODEL` / `LLM_API_BASE`, kiểm 2 việc: JSON theo schema (`response_format`) và `response_cost` (không kiểm stream vì câu trả lời không stream token, ADR-0011). Ticket này chạy script với Ollama (không cần API key); các ticket 05–07 dùng lại script, chỉ đổi cấu hình.

**Blocked by:** 01

**Status:** done

- [x] LiteLLM pin chính xác phiên bản kèm hash trong `uv.lock`; không phải 1.82.7 hay 1.82.8 (supply-chain attack 24/03/2026); đã đọc changelog của phiên bản chọn
- [x] Tra docs LiteLLM hiện hành qua ctx7 (provider Ollama, `response_format`, `response_cost`), khớp phiên bản đã pin
- [x] Với một model Ollama nhỏ vừa 6 GB VRAM: output JSON parse được và đúng schema mẫu; ghi giá trị `response_cost` trả về
- [x] Bảng kết quả (model, 2 việc đạt/không, ghi chú) ghi vào mục Comments; việc chọn model local cho sản phẩm để sau P2

**Ollama chạy trên máy Arch** (`AGENTS.md`). Không chạy đồng thời với ticket dùng GPU khác (06, 07, 08).

## Comments

- 06/10/2026: xong trên máy Arch. Pin `litellm==1.104.0` (mới nhất PyPI, hash trong `uv.lock`); đã đọc changelog v1.104.0 (chủ yếu proxy/test, không có breaking change ở SDK `completion`/`response_format`). Tra docs qua ctx7 (`/berriai/litellm`: cookbook Ollama `model="ollama/..."` + `api_base`, `completion_cost`). Script `scripts/litellm_spike.py` (env `LLM_MODEL`/`LLM_API_BASE`, ticket 05-07 dùng lại, chỉ đổi env). Chạy `uv run ruff check`, `uv run pytest -q` đều xanh.
- Cài Ollama: máy không có gói tên `ollama-gpu`; dùng `ollama-cuda` từ repo extra (`sudo pacman -S ollama-cuda`, `sudo systemctl enable --now ollama`, `ollama pull llama3.2:3b`). Driver 610.57.04, GTX 1660S 6GB.

  | model | JSON theo schema | response_cost | ghi chú |
  |---|---|---|---|
  | ollama/llama3.2:3b (Q4_K_M, 2.0GB) | đạt (`{"dieu", "muc_phat_tien"}` parse OK) | 0.0 (model local không có giá) | `size_vram` 2.5GB, `nvidia-smi` 3263/6144 MiB → chạy GPU thật |

  Lệnh chạy: `LLM_MODEL=ollama/llama3.2:3b LLM_API_BASE=http://localhost:11434 uv run python scripts/litellm_spike.py` (exit 0).
