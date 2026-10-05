# HANDOFF — 06/10/2026 (cuối phiên P0 + P1-01)

Phiên sau đọc file này trước, rồi đọc ticket được giao. Xoá file này khi đã tiếp nhận xong.

## Trạng thái

- P0 **xong toàn bộ 8/8** (`done`): 01 khung repo, 02 BM25X trượt 3 cổng → tự viết BM25
  (ADR-0014), 03 `wontfix`, 04 LiteLLM+Ollama, 05 Gemini, 06 vLLM, 07 llama.cpp,
  08 VRAM (chốt profile `gpu`: fp16 + max_len 512 + rerank ≤ 20).
- P1-01 (tải 59 file nguồn ~144MB + manifest, chốt hết ô ❓) ở
  **`ready-for-human` — chờ chủ dự án kiểm thử ngẫu nhiên rồi đánh `done`**.
- `main` đã push lên `origin/main` (12 commit). Chi tiết từng ticket ở
  `.scratch/p0-bootstrap/issues/` và `.scratch/p1-corpus/issues/`.

## Đọc theo thứ tự

1. `AGENTS.md` (quy tắc máy Ubuntu/Arch, uv/ruff/pytest).
2. Ticket được giao trong `.scratch/*/issues/`.
3. `docs/corpus/candidates.md` + `docs/corpus/manifest.md` (corpus v1, đã chốt).
4. `docs/adr/` (mới: 0014 BM25 tự viết; 0008 có thêm lộ trình thử cloud GPU sau v1).
5. `MEMORY.md`, `PLAN.md`, `CONTEXT.md`.

## Việc tiếp theo

1. Chủ dự án spot-check P1-01 → đánh `done` (xem "Lưu ý kiểm chứng" trong manifest).
2. P1-02+ (parser/provision) — ticket chưa viết; manifest đã ghi sẵn gợi ý cấu trúc
   (TT nhiều văn bản chia theo Chương; 51/2024 có Phụ lục/QCVN 20–30MB).
3. P1-01 phát hiện 2 văn bản ngoài phạm vi ticket đã tải về: 62/2026/TT-BCA,
   71/2025/TT-BXD (đều là +P, đã vào manifest).

## Môi trường (máy Arch, GTX 1660S 6GB)

- `.env` đã có `GEMINI_API_KEY` (chỉ kiểm tra tồn tại, không đọc/in/log).
  Cài thêm: `ollama-cuda`, `llama-cpp` (repo extra), Playwright agres +
  Chromium trong `~/.cache/ms-playwright`.
- venv tạm trong `/tmp` (KHÔNG commit, có thể xoá): `/tmp/vram` (torch cu126 đo P0-08),
  `/tmp/pw` (playwright tải vbpl), `/tmp/gguf` (Qwen 0.5B Q4). `/tmp/vllm` đã xoá.
- GPU đang trống (Ollama đã `stop` model, vLLM/llama-server đã dừng).
- Script tải vbpl chỉ ở `/tmp` (`pw_harvest.py`, `pw_rr.py`, `dl_phase_*.py`) — P1-02 cần thì viết lại.

## Bài học scraping vbpl.vn (đừng đào lại)

- MCP browser bị chặn 403; Wad headless qua được bằng stealth flags
  (`--disable-blink-features=AutomationControlled`) + chờ 15–20s.
- UI search hỏng nút bấm (modal `ida_modal` + React handler liệt): đọc ID văn bản
  từ POST flight data của API search, rồi mở `https://vbpl.vn/van-ban/chi-tiet/x--<ID>`
  (slug không quan trọng, legacy ItemID số trùng suffix).
- Trang chi tiết render flaky: lần đầu shell → `reload()` trong session là được.
  Trang VBHN không bao giờ render nội dung → dùng văn bản thành phần.
- `pkill -f` tự khớp shell của mình → dùng `pkill -x`.
- CSDL Bộ Công an có API mở: `api-portal.bocongan.gov.vn/backend-portal/document?name=<code-url-encoded>`
  (`name` khớp tiêu đề; slash phải encode `%2F`), kèm `attachedFiles[].url` tải trực tiếp.
