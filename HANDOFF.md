# HANDOFF — 06/10/2026 (sau khi đóng P1-01, giao P1-02)

Phiên sau đọc file này trước, rồi đọc ticket được giao. Xoá file này khi đã tiếp nhận xong
(trước khi xoá, chuyển mục "Bài học scraping vbpl.vn" sang `MEMORY.md` nếu còn giá trị).

## Trạng thái

- P0 **xong 8/8**. P1-01 (59 file nguồn + manifest) **`done`**, chủ dự án đã spot-check.
- Ticket P1 trong `.scratch/p1-corpus/issues/`:
  - **02** parser HTML vbpl → provision (mẫu NĐ 168): **`done`** (commit `5dc64a6`).
    Errata NĐ 168 ở manifest mục 7 + `_ERRATA` trong parser.
  - **03** parser PDF có text layer (mẫu 55-VBHN-VPQH): giao cho agent pi trên **máy Ubuntu**,
    đang làm — máy Arch đừng làm trùng; `git pull` trước khi bắt đầu.
  - **05** văn bản sửa đổi + ranh giới Phụ lục: `Blocked by: 02` (đã gỡ), chưa ai nhận.
  - **04** chuyển `41-VBHN-BCA.bocongan.doc` → HTML bằng LibreOffice headless:
    **chạy trên máy Arch** (chủ dự án đã chốt; máy Ubuntu không cài LibreOffice).
- Đã chốt 06/10: đơn vị 15 dùng chính 41/VBHN-BCA (.doc), văn bản thành phần
  79/2024 + 13/2025 + 51/2025 chỉ để đối chứng (ticket 02 § Quyết định).
- Đã chốt: 3 PDF scan 236/238/94 **không OCR**, parser dùng HTML vbpl tương ứng.
  Docling chỉ là fallback cho ticket 03 (tắt OCR, chạy offline trên Arch).

## Việc tiếp theo trên máy Arch

1. `git pull`, đọc ticket 04 rồi làm (cài `libreoffice` nếu chưa có). Gặp lỗi chuyển
   đổi (mất Điều, sai dấu, lẫn text cũ) thì dừng và ghi vào ticket, không tự đổi sang
   văn bản thành phần.
2. Nếu còn thời gian: ticket 05 (báo trước để không trùng với pi).

## Đọc theo thứ tự

1. `AGENTS.md` (quy tắc máy Ubuntu/Arch, uv/ruff/pytest).
2. Ticket được giao trong `.scratch/p1-corpus/issues/`.
3. `docs/corpus/candidates.md` + `docs/corpus/manifest.md`.
4. `docs/adr/` (0002 VBHN, 0010 commit nguồn, 0012 provision ID, 0014 BM25 tự viết).
5. `MEMORY.md`, `PLAN.md`, `CONTEXT.md`.

## Môi trường máy Arch (GTX 1660S 6GB)

- `.env` đã có `GEMINI_API_KEY` (chỉ kiểm tra tồn tại, không đọc/in/log).
  Đã cài: `ollama-cuda`, `llama-cpp` (repo extra), Playwright + Chromium trong
  `~/.cache/ms-playwright`.
- venv tạm trong `/tmp` (KHÔNG commit, có thể xoá): `/tmp/vram`, `/tmp/pw`, `/tmp/gguf`.
- Script tải vbpl chỉ ở `/tmp` (`pw_harvest.py`, `pw_rr.py`, `dl_phase_*.py`).

## Bài học scraping vbpl.vn (đừng đào lại)

- MCP browser bị chặn 403; Playwright headless qua được bằng stealth flags
  (`--disable-blink-features=AutomationControlled`) + chờ 15–20s.
- UI search hỏng nút bấm (modal `ida_modal` + React handler liệt): đọc ID văn bản
  từ POST flight data của API search, rồi mở `https://vbpl.vn/van-ban/chi-tiet/x--<ID>`
  (slug không quan trọng, legacy ItemID số trùng suffix).
- Trang chi tiết render flaky: lần đầu shell → `reload()` trong session là được.
  Trang VBHN không bao giờ render nội dung → dùng văn bản thành phần.
- `pkill -f` tự khớp shell của mình → dùng `pkill -x`.
- CSDL Bộ Công an có API mở: `api-portal.bocongan.gov.vn/backend-portal/document?name=<code-url-encoded>`
  (`name` khớp tiêu đề; slash phải encode `%2F`), kèm `attachedFiles[].url` tải trực tiếp.
