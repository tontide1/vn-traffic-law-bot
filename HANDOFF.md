# HANDOFF — 21/10/2026 (Ubuntu → Arch)

Phiên Arch sáng 21/10 (dựng proxy + PG, số đo độ trễ model, chạy thật ticket 08 và 3 phát hiện):
`git show 8e4e547:HANDOFF.md`. Phiên 19/10: `git show 6e7eaab:HANDOFF.md`.
Đọc `git status` trước khi làm; **không tự commit** thay chủ dự án. Máy phiên tới: **Omarchy/Arch** (được chạy workload nặng).

## 0. Trạng thái git

Working tree sạch, **14 commit chưa push** lên `origin/main` (repo private `tontide1/vn-traffic-law-bot`):

| Commit | Nội dung |
|---|---|
| `f5ddc9b` | `REQUEST_TIMEOUT_SECONDS` mặc định 60 → 180 s |
| `ba242ff`, `a1e67cf` | Ticket 17: S1 nhận thứ tự Điều→khoản→điểm và viết tắt NĐ/TT |
| `bd9331e`, `8e4e547` | `max_tokens` theo vai + `finish_reason` vào trace; ticket 18: gỡ LiteLLM, gọi proxy bằng httpx |
| `640676a`, `83c4b9f` | PLAN "Để sau v1" (agentic, liên hệ luật sư); AGENTS.md quy tắc comment/test |
| `89abf8b` | Ticket 09: tài khoản JWT cookie httpOnly, lịch sử PG, seed admin |
| `aa9f63b` | P5-02: `.github/workflows/ci.yml` (ruff + `pytest -m "not integration"` với PG 16 + frontend build/vitest) |
| `07e54d8`, `88b7a4d` | Gỡ comment thừa toàn codebase; sửa docstring lặp, ghi nợ kỹ thuật vào PLAN |
| `4690f9c` | Fixture test mở transaction ngoài: trước đó test để sót tài khoản vào DB dev (bài học ở MEMORY.md) |
| `864783e` | Ticket 10: trang admin (tài khoản, trace, feedback, chi phí theo ngày) |
| `ba97402` | Ticket 11: trang "Văn bản pháp luật" (`GET /api/documents`) |

**Push** (chủ dự án quyết) ⇒ CI chạy lần đầu ⇒ ghi thời gian + 15 test chậm nhất vào ticket
`.scratch/p5-deploy/issues/02-ci-minimal.md`, sửa test nào đỏ chỉ vì thiếu dữ liệu cục bộ. Lưu ý: `tests/test_documents.py`
cần bảng `documents` có dữ liệu, dựa vào `test_db_corpus` chạy trước để nạp.

## 1. Việc đầu tiên trên Arch (thiết lập)

1. `git pull` hoặc kéo nhánh từ máy Ubuntu (chưa push thì phải push trước, hoặc chuyển bằng cách khác).
2. `uv sync --extra dev --extra embed` (lock đổi ở ticket 18: bỏ LiteLLM, thêm `pyjwt==2.15.1`); `cd frontend && npm ci`.
3. `.env`: thêm `JWT_SECRET` (tạo bằng `python -c "import secrets; print(secrets.token_urlsafe(48))"`). Thiếu thì app dùng khoá
   ngẫu nhiên theo tiến trình, restart là mất phiên đăng nhập. Tuỳ chọn: `ACCOUNT_DAILY_LIMIT` (mặc định 100), `COOKIE_SECURE`
   (mặc định bật; localhost vẫn chạy). Biến thừa `DATABASE_URL` vẫn còn (`db/dsn.py` chỉ đọc `POSTGRES_*`).
4. `.env`: thêm `OPENROUTER_API_KEY` (một nguồn duy nhất cho mọi model, ADR-0028; đã bỏ CLIProxyAPI) và `JWT_SECRET`
   (tạo bằng `python -c "import secrets; print(secrets.token_urlsafe(48))"`). Thiếu `JWT_SECRET` thì app dùng khoá ngẫu nhiên
   theo tiến trình, restart là mất phiên đăng nhập. `LLM_MODEL` là slug OpenRouter (không còn tiền tố `openai/`); mức
   thinking đặt bằng `LLM_ANALYZER_EFFORT`/`LLM_GENERATOR_EFFORT`, trống = không gửi. Tuỳ chọn: `ACCOUNT_DAILY_LIMIT`
   (mặc định 100), `COOKIE_SECURE` (mặc định bật; localhost vẫn chạy). Biến thừa `DATABASE_URL` vẫn còn (`db/dsn.py` chỉ
   đọc `POSTGRES_*`).
5. Migration `003_message_payload.sql` tự chạy khi app khởi động (lifespan gọi `migrate`).
6. Tạo admin: `uv run python scripts/seed_admin.py --email <email>` (mật khẩu từ `ADMIN_PASSWORD` hoặc hỏi 2 lần).
7. Hạ tầng: PG container `vn-traffic-law-bot-postgres-1` (role `traffic-law-chatbot`), Qdrant `:6333` collection
   `traffic_law_chunks`. Không còn service CLIProxyAPI (29/10/2026).

## 2. Việc tiếp theo trên Arch, theo thứ tự

1. **Full suite một lần** sau `uv sync` (lần cuối trên Arch: 993 passed, ~17 phút, trước 14 commit trên): `uv run pytest -q`
   + `uv run ruff check .`. Trên Ubuntu chỉ chạy test liên quan (`test_auth`, `test_admin`, `test_documents`,
   `test_api_sse`, `test_db_app`: xanh).
2. **Ticket 17 + 18 chạy thật** (Status ready-for-human): một lượt thật qua proxy bằng httpx; hỏi lại
   `Điều 7 khoản 7 điểm c NĐ 168/2024` và câu "vượt đèn đỏ xe máy", kiểm bằng chứng đúng khoản; câu gợi ý trang chủ
   (Giấy phép liên vận) có căn cứ. Tick ô và ghi Comments ở hai ticket.
3. **Ticket 08**: tick ô "Chạy thật" khi chụp đủ banner (số trượt, chế độ hạn chế, 429, hết ngân sách).
4. **Chạy UI thật ticket 09/10/11 với LLM thật** (phiên Ubuntu chỉ chạy với LLM giả): đăng nhập, hỏi, mở lại hội thoại, trang
   admin, trang văn bản.
5. **Chủ dự án chốt** (đang chặn gold, ADR-0009/0022/0028): bộ 3 model RQ3 là **slug OpenRouter** (alias `gemini-3.8-flash-low`
   cũ chỉ có trên kênh OAuth, đã mất khi bỏ proxy) + `max_tokens`/mức thinking + đóng băng 6 tệp prompt + model chính của
   demo (phải nhanh).
6. **Ticket 06 dev**: `uv run python scripts/eval_answer.py --limit 5 --model <m>`, sau mục 5.
7. Ticket 13 (bảng chặn lớp 2), 14 (Jev: latency/ngưỡng/prebuilt), 15 (RJ/RQ2) — cần API thật.
8. P5-01: đo p50/p95 10 lượt/model, kiểm fallback tay, demo mô phỏng 150 lượt.

Freeze **31/10/2026**. P4 trên Ubuntu đã xong hết (02–05, 07, 09–12, 16 done); còn lại cần Arch hoặc API thật.

## 3. Giới hạn đã biết của phiên Ubuntu (không chặn)

- Đổi mật khẩu / đặt mật khẩu tạm không thu hồi phiên JWT đang mở (hết hạn sau 7 ngày); mật khẩu tạm không buộc đổi.
- Admin khoá được admin khác (chỉ chặn tự khoá); danh sách tài khoản không phân trang.
- Trang văn bản sắp theo `doc_id` dạng chuỗi ("09/2025" trước "100/2019"); 12 văn bản `title = ''` hiện nhãn thay tên.
  Không hiện tổng số văn bản (agent viện dẫn ADR-0023, chưa kiểm lại; chủ dự án quyết).
- Nợ kỹ thuật hoãn sau freeze: PLAN "Để sau v1" (gộp helper corpus, `Literal`, tách `retriever.py`).

## 4. Còn treo (bảo mật / dọn dẹp)

- **Khoá từng commit vào `.env.example` ở `6e7eaab` và đã push**: hai khoá đó là khoá của CLIProxyAPI (đã bỏ 29/10/2026),
  nên coi như vô hiệu; nhưng **khoá OpenRouter cũ nếu từng nằm trong lịch sử thì phải rotate trên OpenRouter**. Rewrite
  history chỉ khi chủ dự án yêu cầu.
- 27 file log cũ trong `~/.cli-proxy-api/logs/` chứa nguyên prompt/response: chủ dự án quyết có xoá hay không (máy này không
  còn thư mục đó).
- Dọn được: `.worktrees/p4-*`; container/volume `litellm-gateway-*` (xoá bằng `sudo docker` — máy này chưa dọn). Thư mục
  `litellm-gateway/` cục bộ đã xoá 28/10/2026; LiteLLM đã gỡ hẳn khỏi code và `uv.lock` từ ticket 18, kiểm lại bằng
  `uv pip list` (không còn gói `litellm`).
- Embedding chưa ghim revision (`embed_index.EMBED_MODEL`); `ask_jev` tạo `httpx.AsyncClient` mỗi lượt (`ponytail:`).

## 5. Quy ước phiên sau

- `.env` **không đọc**; cần biến thì `set -a; . ./.env; set +a`, in ra phải mask `password=***`.
- Mọi khẳng định về code/test phải có lệnh đã chạy trong phiên; số đo ghi rõ ngày.
- Hạn mức model free ⇒ hạn chế lượt gọi thật.
- Test PG dùng chung connection: fixture phải `conn.execute("SELECT 1")` sau `migrate` (xem MEMORY.md); kiểm "không để lại
  dữ liệu" bằng đếm trước/sau.
- Subagent chỉ `model: "haiku"` + `effort: "high"`; kết quả subagent phải tự review (phiên này phát hiện 2 lỗi mà build/test
  của subagent không bắt được, chỉ lộ khi chạy UI thật).
- Không xoá HANDOFF.md cho tới khi chủ dự án bảo.
