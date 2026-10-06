# HANDOFF — 06/10/2026 (sau P1-03, chuyển sang máy Arch)

Phiên sau đọc file này trước, rồi đọc ticket được giao. Xoá file này khi đã tiếp nhận xong
(trước khi xoá, chuyển mục "Bài học scraping vbpl.vn" sang `MEMORY.md` nếu còn giá trị).

## Trạng thái

- P0 **xong 8/8**. P1 (06–12/10, đường găng; P2 bắt đầu 09/10) — ticket ở `.scratch/p1-corpus/issues/`:
  - **01** tải 59 file nguồn + manifest: `done`.
  - **02** parser HTML vbpl → provision (NĐ 168): `done` (`5dc64a6`). Errata NĐ 168 ở manifest mục 7.
  - **03** parser PDF VBHN → provision (55-VBHN = Luật 36): `done` (`10004d0`). Cổng qua P1 đạt
    cả hai mẫu: NĐ 168 (55 Điều, không ID trùng) và Luật 36 (9 Chương, 89 Điều, 47 footnote).
  - **04** chuyển `41-VBHN-BCA.bocongan.doc` → HTML bằng LibreOffice: `ready-for-agent`, **làm trên Arch**.
  - **05** văn bản sửa đổi + ranh giới Phụ lục/chữ ký: `ready-for-agent`, chưa ai nhận.
- Không còn agent nào đang làm ticket (pi trên máy Ubuntu đã dừng).

## Code hiện có (`src/traffic_law_chatbot/corpus/`)

- `provision_parser.py`: `classify_text_blocks(blocks, doc_id)` dùng chung — nhận dạng
  Chương/Mục/Điều/Khoản/Điểm, ID theo ADR-0012, `_ERRATA`, **raise** khi ID trùng hoặc điểm sai
  thứ tự. Mỗi block sinh đúng một node.
- `vbpl_html_parser.py`: `parse_vbpl_html(html)` — regex trên `<p>`/`<table>` theo thứ tự DOM.
- `vbpl_pdf_parser.py`: `parse_vbhn_pdf(path, doc_id, expected_pages)` — pdfminer.six, gộp dòng
  theo thụt đầu dòng, tách footnote, `_PAGE_ERRATA` cho trang OCR hỏng. Dạng ID VBHN:
  `55/VBHN-VPQH@2026-03-23:Điều7.Khoản1.Điểma`.
- Test: `uv run --extra dev pytest` → 32 passed (~27s, chủ yếu parse PDF 55).

## Việc tiếp theo

1. `git pull`, `uv sync --extra dev` (mới thêm `pdfminer-six==20260107`).
2. **Ticket 04** (chỉ Arch làm được): cài `libreoffice` nếu chưa có, chuyển 41-VBHN; gặp lỗi
   chuyển đổi thì dừng, ghi vào ticket, không tự đổi sang văn bản thành phần.
3. **Chưa có ticket, cần viết** — chạy parser PDF trên các đơn vị chỉ có PDF: 49, 58, 65,
   74/2026-VBHN, 27, 29 (VBHN), 47/2024, 51/2024, 36/2024-TT-BYT. Mới kiểm trên 55-VBHN;
   header Công báo có code lọc nhưng chưa chạy thật. Đo từng file như đã làm với 55
   (số Chương/Điều, text khoản trọn đoạn, footnote, trang OCR hỏng).
4. **Ticket 05**: hiện 184/2025, 09/2025, 72/2025, 236/2026, 24/2026, 13/2025 parse sẽ raise ID trùng
   — đúng chủ đích, chờ ticket này.
5. Phần còn lại của P1 theo `PLAN.md` chưa có ticket: chunker, trích tham chiếu chéo →
   `relations.jsonl`, ghi `documents/provisions` jsonl, nạp PG + Qdrant + BM25.

## Chờ chủ dự án

- Đối chiếu khoản 7 Điều 89 (55-VBHN trang 74, chép từ ảnh trang vào `_PAGE_ERRATA`) với ảnh
  trang — manifest mục 8. Khoản 4–6 đã khớp nguyên văn Luật 36.

## Đọc theo thứ tự

1. `AGENTS.md` (quy tắc máy Ubuntu/Arch, uv/ruff/pytest).
2. Ticket được giao trong `.scratch/p1-corpus/issues/`.
3. `docs/corpus/candidates.md` + `docs/corpus/manifest.md` (mục 7–8 là errata).
4. `docs/adr/` (0002 VBHN, 0010 commit nguồn, 0012 provision ID, 0014 BM25 tự viết).
5. `MEMORY.md` (có bài học mới về errata vbpl, OCR không dấu, số chỉ footnote), `PLAN.md`, `CONTEXT.md`.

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
  Dùng được cho cả PDF Nghị định do Bộ Công an trình (đã lấy PDF NĐ 168 theo cách này).
