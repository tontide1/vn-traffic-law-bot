# HANDOFF — 31/10/2026 (Arch/Omarchy, trưa — freeze dời sang 20/11)

Bàn giao cuối phiên 30–31/10. Phiên trước: `git show d1548a5:HANDOFF.md`.
**Freeze feature dời sang 20/11/2026** (chốt 31/10 23:xx: +2 tuần, dùng làm đệm rủi ro, không mở lại việc đã cắt; P6 chạy song song 01–20/11) ⇒ từ 01/11 chỉ còn đóng nốt P4/P5 và chạy đo, `PLAN.md` là bản chuẩn. Đọc `git status`
trước khi làm; **không tự push** (chủ dự án quyết). Máy này là Arch ⇒ được chạy workload nặng.

## 0. Trạng thái git

Working tree **sạch**, `main` hơn `origin/main` **3 commit chưa push**:

| Commit | Nội dung |
|---|---|
| `ad0e803` | `refactor(retrieval)`: đổi tên profile `mac_dinh`/`gpu` → **`none_rerank`**/**`rerank`** (ADR-0020 amendment 30/10; giá trị cũ giờ `ValueError`) |
| `8b8478f` | `feat(db)`: `scripts/load_pg_corpus.py` + `load_artifacts(conn, *, directory)` — xoá nợ "không có CLI nạp PG" trong PLAN |
| `706b719` | `fix(frontend)`: 2/4 câu gợi ý trang chủ hỏng → thay bằng câu đã đo trả lời có trích dẫn (ticket 17 Comments 31/10) |

CI đã xanh lần gần nhất: run `40936727579`, **24m1s**, `1007 passed, 5 deselected` (22m55s pytest). Số 15 test chậm
nhất đã có trong log CI (dẫn đầu `test_two_corpus_builds_are_byte_identical` 278 s, 3 setup corpus 130–141 s) — việc
còn lại chỉ là chép vào `.scratch/p5-deploy/issues/02-ci-minimal.md`.

## 1. Hạ tầng đang chạy (kiểm bằng `docker compose ps`, `ss -ltnp`, `pgrep`)

- PostgreSQL 16.15 + Qdrant 1.19.2 (compose, chỉ bind `127.0.0.1`), healthy. Dữ liệu nguyên từ phiên trước:
  50 văn bản / 32 040 provision / 4 947 quan hệ, Qdrant 3 190 điểm, ba nguồn cùng `2026-10-08@bfc575b04422`.
  Hôm nay còn chạy thật `scripts/load_pg_corpus.py` → in đúng `50 / 32040 / 4947`.
- **Backend đang chạy**: PID 9347 (`uvicorn --factory traffic_law_chatbot.api:create_app`, `:8000`),
  `APP_PROFILE=benchmark` (bộ đệm OpenRouter **tắt**), log `/tmp/app-backend.log`.
- **Frontend đang chạy**: PID 16245 (Vite, `localhost:5173` — bind IPv6 `::1`, **không phải** 127.0.0.1:5173),
  log `/tmp/app-frontend.log`.
- Ngân sách key OpenRouter: `usage=0.0365`, `remaining=2.9635` / limit 3 (kiểm bằng `GET /api/v1/key`, miễn phí).

## 2. Việc đã xong trong phiên 30–31/10

- **Đổi tên profile** (3 commit trên) + ADR-0020 amendment; `.env` không đặt `RETRIEVAL_PROFILE` nên không phải sửa.
- **Review kiến trúc**: báo cáo HTML `/tmp/architecture-review-20261030-2315.html` (6 ứng viên; tệp ở `/tmp` nên
  có thể mất sau reboot — tóm tắt còn lại ở §3.6).
- **C5 xong** (nhờ agy `w5:p2`, tôi kiểm chứng lại): CLI nạp PG + interface `load_artifacts` 3 tham số → 1 thư mục.
  Đã revert phần sửa ngoài phạm vi agy làm trong fixture test (`"Diều"` → `"Điều"`); typo đó vẫn còn, xem §5.
- **Câu gợi ý trang chủ**: đo 8 câu ứng viên trên app thật, 2 câu hỏng đã thay bằng "mũ bảo hiểm" (400–600k) và
  "xem lại hình ảnh phạt nguội". Bảng đầy đủ ở ticket 17 Comments 31/10. Render đã xác nhận bằng Playwright.
- **Phát hiện mới**: câu "giấy phép liên vận Campuchia" hôm nay **không** tái hiện lỗi 29/10 — trả đúng 01 ngày làm
  việc (Điểm c khoản 7 Điều 59 NĐ 158/2024) **kèm cảnh báo provision đã sửa đổi** ⇒ S3a chạy đúng.
- **Số đo độ trễ mới (g1, 10 chunk, `APP_PROFILE=benchmark`)**: p50 ~26 s, p95 **~72 s**, max **118 s**
  (câu "vượt đèn đỏ"). Vẫn dưới `REQUEST_TIMEOUT_SECONDS=180` nhưng sát trần — phải theo dõi ở P5-01.
- Bộ test: 1012 test / 49 tệp / 617 hàm (parametrize ×1,64), 19 min; `ruff check .` sạch sau mọi thay đổi.

## 3. Việc tiếp theo, theo thứ tự

1. **Push 3 commit** (chờ chủ dự án đồng ý) ⇒ CI chạy ⇒ chép job time + 15 test chậm nhất vào
   `.scratch/p5-deploy/issues/02-ci-minimal.md` rồi tick ô cuối.
2. **Ticket 08 — 4 ảnh banner** còn thiếu (số trượt, chế độ hạn chế, 429 bận, hết hạn mức/ngân sách). App đã chạy sẵn
   (§1) nên chỉ cần dựng tình huống + chụp Playwright. Bộ test SSE `tests/test_api_sse.py` đã có các nhánh này.
3. **Chủ dự án chốt** (chặn gold, ADR-0009/0022): model chính cho demo (đang tạm `deepseek/deepseek-v4.1-flash-1017`)
   + 6 tệp prompt theo model (`answer/prompts.py` tự tìm `<vai>_prompt.<slug>.md`) + duyệt 30 câu dựng sẵn (ticket 14).
4. **Gold 100 chạy chính thức** sau bước 3 (~$0.25–0.40; hiện còn $2.96 trong hạn mức).
5. **P5-01**: đo p50/p95 10 lượt/model ở profile benchmark, rồi diễn tập 150 lượt (`APP_PROFILE=demo`). Ưu tiên kiểm
   các lượt > 100 s vì §2 đã thấy một lượt 118 s.
6. **Refactor đã thống nhất làm sau freeze** (thứ tự theo tỉ lệ giá trị/công sức):
   - `db/load.py` + CLI: **xong**.
   - **C3** (~1 h): `answer_turn` 11 → 7 tham số bằng `TurnPolicy(mode, model, fallbacks, pin_providers)`; xoá
     `always_rewrite` (tham số chết ở tầng turn — không call site nào truyền). Gộp cùng lần sửa harness RQ2 (ticket 15).
     Rủi ro chính: quên truyền `pin_providers` ở harness ⇒ so trace `model`/`prompt_sha256` trước–sau.
   - **C1** (~3–4 h): tách module `chat_request` khỏi closure 310 dòng trong `api/app.py:229-540`; SSE là một adapter,
     test dùng adapter in-memory. Đây là chỗ chứa 4 banner của ticket 08 nên làm ngay sau ticket 08.
   - **C2** (~3 h): `build_corpus` trả `BuiltCorpus` trong bộ nhớ, tách `persist()`; thêm `tests/conftest.py` fixture
     `scope="session"` ⇒ suite 19 min xuống ~8–10 min (3 setup corpus hiện tốn 130/130/141 s). Không đổi byte artifact.
   - **C4** (~3 h): tách `retrieval/retriever.py` (1 419 dòng) thành `pipeline.py` + 5 tệp `steps_*.py`; xoá
     `STEPS["dense"]` bị gán hai lần (`retriever.py:438` và `:943`) và gom đăng ký về một chỗ.
7. Ticket 13 (bảng chặn lớp 2), 14 (ngưỡng Jev + 30 câu), 15 (RQ2/RJ) — cần `JEV_API_KEY`; chưa có thì 15 là mục cắt đầu.

## 4. Chạy app / đo lại (đúng lệnh đã dùng trong phiên này)

```bash
# backend (luôn nạp .env trước; code KHÔNG tự đọc .env)
set -a; . ./.env; set +a
export APP_PROFILE=benchmark      # demo: APP_PROFILE=demo (bật bộ đệm; eval_answer.py từ chối chạy)
uv run uvicorn --factory traffic_law_chatbot.api:create_app --host 127.0.0.1 --port 8000
# frontend
cd frontend && npm run dev        # http://localhost:5173
# nạp lại PG từ artifact (mới)
uv run python scripts/load_pg_corpus.py --artifacts docs/corpus/artifacts
# đo trả lời thật
APP_PROFILE=benchmark uv run python scripts/eval_answer.py \
  --gold docs/gold/devset-v1.jsonl,docs/gold/devset-v1-bo-sung.jsonl --limit 5 --model <slug>
# dừng
kill 9347 16245                   # hoặc pkill -f "uvicorn --factory"; pkill -f vite
```

## 5. Giới hạn đã biết / nợ kỹ thuật

- **Truy hồi yếu với câu tự nhiên không kèm loại xe** (`Điều7.Khoản7` không lọt top-10): "vượt đèn đỏ" vẫn trả
  "không tìm thấy căn cứ nêu mức phạt" — đã xác nhận lại 31/10, 118 s. Đây là nội dung **RQ1**, không sửa nhanh.
- Độ trễ: p95 ~72 s, max 118 s ở profile benchmark với model hiện tại (§2). Diễn tập demo phải đo lại.
- Lượt `HIT` bộ đệm ghi `usage` toàn 0 vào trace ⇒ trang admin hiện $0 (đúng sự thật, dễ tưởng lỗi); chưa ghi
  `X-OpenRouter-Cache-Status`/`cached_tokens`.
- Corpus có 1 lỗi chính tả nguồn: `168/2024/NĐ-CP:Điều8.Khoản7` ghi "Phạt **liền** từ" (đúng: "tiền").
- Fixture test `_tiny_corpus` (`tests/test_db_corpus.py`) dùng id `"T/1:Diều 1"` (thiếu chữ Đ) — vô hại, test tự sinh
  và tự assert; sửa thì nên là commit riêng `test(db): sửa typo "Diều" → "Điều"`.
- `.venv` có `--extra embed` (torch 2.14.1+cu130, CUDA OK trên GTX 1660S). Venv bị tạo lại thì
  `uv sync --extra dev --extra embed` (~4 phút) rồi mới chạy dense/rerank.
- `Retriever.build()` **từ chối khởi động** nếu artifact đã commit lệch mã với Qdrant/PG; muốn chạy tạm thì
  `TRAFFIC_LAW_ALLOW_CORPUS_MISMATCH=1` hoặc truyền `sources={}`.
- Chưa seed admin (`uv run python scripts/seed_admin.py --email …`) nên trang admin trống.
- Máy chưa dọn: `.worktrees/*` (8 thư mục, đều đã merge), `.env.example.old` (untracked, tên key cũ),
  `.playwright-mcp/` (đã gitignore).
- Không có `tests/conftest.py`: fixture `scope="module"` nên corpus parse lại theo module (§3.6 C2).

## 6. Quy ước phiên sau

- `.env` **không đọc**; cần biến thì `set -a; . ./.env; set +a`, in ra phải mask.
- Mọi khẳng định về code/test phải có lệnh đã chạy trong phiên; số đo ghi rõ ngày.
- Hạn mức model ⇒ hạn chế lượt gọi thật (còn $2.96); kiểm số dư bằng `GET /api/v1/key` (miễn phí).
- Test PG dùng chung connection: fixture phải `conn.execute("SELECT 1")` sau `migrate` (xem `MEMORY.md`).
- Khi giao việc cho agent khác ở pane Herdr: dùng skill `herdr-orch`, địa chỉ bằng pane ID, và **tự kiểm chứng lại**
  diff + lệnh kiểm của peer trước khi tin (phiên này agy làm đúng phạm vi nhưng có sửa thêm 3 dòng fixture ngoài yêu cầu).
- Không xoá `HANDOFF.md` cho tới khi chủ dự án bảo.
