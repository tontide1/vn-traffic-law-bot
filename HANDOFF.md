# HANDOFF — 30/10/2026 (Arch/Omarchy, đêm 29/10)

Bàn giao của phiên chạy thật đầu tiên trên máy Arch sau khi dựng lại toàn bộ dữ liệu.
Phiên trước: `git show a3e230c:HANDOFF.md` (bản 21/10 đã cũ, còn ghi "14 commit chưa push" — đã push xong, CI xanh 24m10s).
Đọc `git status` trước khi làm; **không tự push** (chủ dự án quyết). Máy này là Arch ⇒ được chạy workload nặng (GPU, full test).

**Freeze 31/10/2026 — còn khoảng 1,5 ngày.**

## 0. Trạng thái git

Working tree sạch, **6 commit chưa push**:

| Commit | Nội dung |
|---|---|
| `08d806b` | `.env.example` liệt kê đủ 40 biến code đọc, mô tả + mặc định từng biến, bỏ slug model mẫu chưa chốt |
| `a946fe3` | Bộ đệm phản hồi OpenRouter: **chỉ bật khi `APP_PROFILE=demo`**; `eval_answer.py` từ chối chạy nếu đang bật (lượt HIT trả `usage=0` làm sai số đo) |
| `518a599` | `Retriever.build()` mặc định kiểm **cả ba nguồn** khi dùng artifact đã commit (trước đây quên truyền `sources` là chỉ kiểm artifact) |
| `9c81bcf` | PLAN: ghi nợ "không có CLI nạp PG từ artifact" |
| `4587489` | Dev set bổ sung tay `docs/gold/devset-v1-bo-sung.jsonl` (câu "Xe máy vượt đèn đỏ…") |
| `4c8091c` | Tickets 17/18 cập nhật kết quả chạy thật; ticket 08 bỏ kết luận sai do model cũ |

## 1. Hạ tầng đang chạy (kiểm bằng `docker compose ps`, `ss -ltnp`)

- PostgreSQL 16.15 + Qdrant 1.19.2 (compose, chỉ bind `127.0.0.1`). **Dữ liệu đã dựng lại trong phiên này**:
  `migrate` áp `001_corpus`/`002_app`/`003_message_payload`; nạp PG 50 văn bản / 32 040 provision / 4 947 quan hệ;
  nhúng Qdrant 3 190 điểm (816 s, peak VRAM 1 714 MB). `startup.verify(LIVE_SOURCES)` = `complete: true`,
  ba nguồn cùng `2026-10-08@bfc575b04422`.
- `.venv` đã có `--extra embed` (torch 2.14.1**+cu130**, khác comment cu126 trong `pyproject.toml`; CUDA chạy được trên GTX 1660S).
  Nếu venv bị tạo lại: `uv sync --extra dev --extra embed` (~4 phút) rồi mới chạy được dense/rerank.
- **App demo đang chạy** (nếu phiên mới thấy tắt thì bật lại theo §4):
  backend `uvicorn --factory traffic_law_chatbot.api:create_app` PID 426517 (:8000, log `/tmp/app-backend.log`),
  frontend Vite PID 429327 (**`localhost:5173`, bind IPv6 `::1`** — log `/tmp/app-frontend.log`).

## 2. Việc đã xong trong phiên 29–30/10

- Full suite **1012 passed / 18m59s** (có cả `integration` + `pg` vì hạ tầng thật), `ruff check .` sạch.
- Chạy thật lần đầu với OpenRouter trực tiếp (`deepseek/deepseek-v4.1-flash-1017`, $0.0012–0.0013/câu):
  analyzer/generator `finish_reason=stop`, `usage.cost` khớp `chi_phi`, 0 fallback, p50 10,0 s (g0) / 5,6 s (g1), p95 16,5 s.
- Eval 5 câu devset: cite P 0.75 / R 0.60, 0 con số ngoài chunk được trích, 0 từ chối, 0 sinh lại.
- **Bộ đệm phản hồi OpenRouter đã kiểm end-to-end qua app**: hai lượt cùng câu → 18 858 ms/$0.000592 rồi **732 ms/$0**
  (trace id 8 và 9 trong bảng `traces`).
- Bỏ kết luận "generator trích sai khoản" của 21/10 — đó là lỗi của model cũ; câu `Điều 7 khoản 7 điểm c` giờ trả đúng
  (4–6 triệu, trích khoản 7 + khoản 13 trừ điểm).
- Chi phí cả phiên: **$0.0294** trên hạn mức key $3 (kiểm bằng `GET https://openrouter.ai/api/v1/key`).

## 3. Việc tiếp theo, theo thứ tự

1. **Quyết câu gợi ý #1 trang chủ** (`frontend/src/components/Home.tsx`): "Vượt đèn đỏ thì bị phạt thế nào?" là câu hệ
   **đang hỏng** (trả "không tìm thấy căn cứ" — truy hồi trượt `Điều7.Khoản7`, xem ticket 17 Comments 29/10). Sửa 1 dòng,
   đổi sang câu đã kiểm ("bấm còi liên tục", "phạt nguội"). **Không** đổi `RETRIEVAL_PROFILE` sang `rerank` (tên cũ `gpu`,
   đổi 30/10 — ADR-0020 amendment) để "chữa":
   đã đo, `r1s3a` trả lời tự tin **sai loại xe** (6–8 triệu = xe máy chuyên dùng Điều 8).
2. **Ticket 08** — chụp 4 banner còn thiếu (số trượt, chế độ hạn chế, 429 bận/hết hạn mức, hết ngân sách). Chạy profile
   benchmark khi test hạn mức để bộ đệm không che mất lỗi.
3. **Chủ dự án chốt** (chặn gold, ADR-0009/0022): model chính cho demo (đang tạm `deepseek/deepseek-v4.1-flash-1017`)
   + soạn 6 tệp prompt theo model (`answer/prompts.py` tự tìm `<vai>_prompt.<slug>.md`) + 30 câu dựng sẵn (ticket 14).
4. **Gold 100 chạy chính thức** sau bước 3 (~$0.25–0.40; 100 × 0.00134 + 0.00115).
5. **P5-01**: đo p50/p95 10 lượt/model ở profile benchmark, rồi diễn tập demo 150 lượt (lúc đó mới bật `APP_PROFILE=demo`).
6. Ticket 13 (bảng chặn lớp 2), 14 (ngưỡng Jev + prebuilt), 15 (RJ/RQ2) — cần `JEV_API_KEY`; nếu chưa có thì 15 là mục cắt đầu tiên.
7. Push khi chủ dự án đồng ý ⇒ CI chạy lần đầu ⇒ ghi 15 test chậm nhất vào `.scratch/p5-deploy/issues/02-ci-minimal.md`.

## 4. Chạy app / đo lại (đúng lệnh đã dùng trong phiên này)

```bash
# backend (luôn nạp .env trước; code KHÔNG tự đọc .env)
set -a; . ./.env; set +a
export APP_PROFILE=demo          # demo: bật bộ đệm OpenRouter; bỏ biến = benchmark (đo RQ)
uv run uvicorn --factory traffic_law_chatbot.api:create_app --host 127.0.0.1 --port 8000
# frontend
cd frontend && npm run dev       # mở http://localhost:5173 (không phải 127.0.0.1:5173)
# đo trả lời thật
APP_PROFILE=benchmark uv run python scripts/eval_answer.py \
  --gold docs/gold/devset-v1.jsonl,docs/gold/devset-v1-bo-sung.jsonl --limit 5 --model <slug>
# dừng
kill 426517 429327   # hoặc pkill -f "uvicorn --factory"; pkill -f vite
```

## 5. Giới hạn đã biết / nợ kỹ thuật

- **Không có CLI nạp PG từ artifact** (`db.load_artifacts` chỉ test gọi) — dựng lại máy phải viết one-liner; đã ghi nợ
  vào PLAN. Nhúng lại 3 190 chunk mất ~13,6 phút (batch 32) — cần thì tăng `--batch-size`.
- `Retriever.build()` giờ **từ chối khởi động** nếu artifact đã commit lệch mã với Qdrant/PG; muốn chạy tạm thì
  `TRAFFIC_LAW_ALLOW_CORPUS_MISMATCH=1` hoặc truyền `sources={}`.
- Lượt `HIT` bộ đệm ghi `usage` toàn 0 vào trace ⇒ trang admin hiện $0 cho lượt đó (đúng sự thật nhưng dễ tưởng lỗi);
  chưa ghi `X-OpenRouter-Cache-Status`/`cached_tokens` vào trace (đề xuất nhỏ, chưa làm).
- Corpus có 1 lỗi chính tả nguồn: `168/2024/NĐ-CP:Điều8.Khoản7` ghi "Phạt **liền** từ" (đúng: "tiền").
- Truy hồi yếu với câu diễn đạt tự nhiên không kèm loại xe: `Điều7.Khoản7` không lọt top-10 ở profile sản phẩm; bật S3b
  (dòng "vượt đèn đỏ → đèn tín hiệu giao thông" đã duyệt) **không** cứu được; reranker chỉ cứu một phần và gây lỗi sai
  loại xe. Đây là việc của RQ1, không phải sửa nhanh trước freeze.
- Tài khoản khách dùng `localStorage`; chưa seed admin (`uv run python scripts/seed_admin.py --email …`) nên trang admin trống.
- Máy này chưa dọn: `.worktrees/*` (8 thư mục, đều đã merge), `.env.example.old` (untracked, còn tên key cũ),
  container/volume `litellm-gateway-*` nếu còn.

## 6. Quy ước phiên sau

- `.env` **không đọc**; cần biến thì `set -a; . ./.env; set +a`, in ra phải mask.
- Mọi khẳng định về code/test phải có lệnh đã chạy trong phiên; số đo ghi rõ ngày.
- Hạn mức model ⇒ hạn chế lượt gọi thật; kiểm số dư bằng `GET /api/v1/key` (miễn phí).
- Test PG dùng chung connection: fixture phải `conn.execute("SELECT 1")` sau `migrate` (xem `MEMORY.md`).
- Không xoá `HANDOFF.md` cho tới khi chủ dự án bảo.
