# HANDOFF — 21/10/2026 (Arch, phiên dựng proxy + PG + chạy thật ticket 08)

Phiên trước (19/10) và bảng giá/brainstorm §6 cũ: `git show 6e7eaab:HANDOFF.md`.
Đọc `git status` trước khi làm; **không tự commit** thay chủ dự án. Máy phiên này: **Omarchy/Arch** (được chạy workload nặng).

## 0. Hạ tầng đã thông trên máy Arch (số thật, kiểm 21/10)

| Thành phần | Trạng thái | Cách kiểm |
|---|---|---|
| CLIProxyAPI 8.0.33 (cổng LLM duy nhất, ADR-0027) | `systemctl --user status cliproxyapi.service`, bind `127.0.0.1:8317` | `curl -s -H "Authorization: Bearer $OPENAI_API_KEY" $OPENAI_BASE_URL/models` → 200, 11 alias |
| PostgreSQL 16.15 | container `vn-traffic-law-bot-postgres-1`, role `traffic-law-chatbot`, db `traffic_law`, **32040 provisions** | `pytest tests/test_db_*.py -q` → 11 passed |
| Qdrant | `:6333`, collection `traffic_law_chunks` | `curl -s :6333/collections` |

**Proxy nằm ngoài repo:** `~/cliproxyapi/` (binary + `config.yaml` mode 600), auth `~/.cli-proxy-api/`, unit
`~/.config/systemd/user/cliproxyapi.service`. Đã dọn: `request-log: false`, `logging-to-file: false` (bật lại access log
ra journal), **đã xoá rule tạm `payload.default max_tokens: 700`**. 2 OAuth Antigravity + 1 key AI Studio + 1 key OpenRouter
(đã có credit lại).

Độ trễ đo 21/10 (1 câu, `max_tokens: 16`): `gemini-3-flash` 5,5 s · `gemini-3.5-flash-lite` 6–24 s ·
`gemini-3.1-flash-lite` 12–15 s · `qwen3.7-flash` 1,3 s (`usage.cost=2,59e-06`) · **`gemini-3.8-flash-low` hai đỉnh: 2,5 s /
12,5 s khi warm, 63–131 s khi nguội** · `gemini-3.8-flash-high` 503 `MODEL_CAPACITY_EXHAUSTED` ·
`xing4.0-29b-a4b` 429 rate-limit của bậc `:free`.

3 tiêu chí HANDOFF cũ §4 đều **đạt**: `json_schema` đi xuyên, `resp.model` = slug upstream thật, `usage.cost` đọc được.

**`.env` hiện tại** (không đọc file; đây là các biến khác rỗng): `OPENAI_BASE_URL=http://127.0.0.1:8317/v1`,
`OPENAI_API_KEY` (51 ký tự, khớp `access.api-keys` của proxy), `LLM_MODEL=openai/gemini-3.8-flash-low`,
`LLM_FALLBACK_MODELS=openai/gemini-3.5-flash-lite`, `POSTGRES_USER=traffic-law-chatbot` (**thêm phiên này**),
`POSTGRES_PASSWORD/DB`, `GUEST_IP_SECRET`, `DATABASE_URL` (**biến thừa**: `db/dsn.py` chỉ đọc `POSTGRES_*`).

**Gỡ chặn PG (không mất dữ liệu):** container init với role `traffic-law-chatbot` trong khi `.env` để user `traffic`;
đã `ALTER ROLE "traffic-law-chatbot" WITH PASSWORD <giá trị trong .env>` qua socket (truyền SQL qua stdin) + thêm
`POSTGRES_USER`. Mật khẩu `.env` đã bị đổi giữa phiên nên phải ALTER **2 lần** — đổi `.env` nữa thì phải chạy lại.

**Test:** `pytest -q` (full) **993 passed, 1019,76 s**; `ruff check .` sạch. (Đầu phiên: `1 failed, 981 passed, 9 errors` —
toàn bộ do PG.)

## 1. Ticket 08 — chạy thật: đã làm, CHƯA tick ô "Chạy thật"

Backend `uvicorn --factory traffic_law_chatbot.api:create_app` (:8000) + `npm run dev` (:5173, proxy `/api` → :8000),
thao tác thật bằng Playwright, 2 lượt thật (**không mock SSE**). Ảnh thật trong
`.scratch/p4-answer-product/screenshots/p4-08/`: `27-real-trang-chu` · `28-real-dang-tra-loi` · `29-real-da-tra-loi` ·
`30-real-bang-chung-dang-viet` · `31-real-da-tra-loi-co-trich-dan` · `32-real-panel-nguyen-van` ·
`33-real-sau-reload-lich-su-khach`. Chi tiết + 3 phát hiện: Comments 21/10 của
`.scratch/p4-answer-product/issues/08-frontend-chat.md`.

**Đạt:** SSE tiến trình 5 bước; bằng chứng hiện ngay khi có + "Hiệu lực từ"; `[n]` bấm được → panel "Nguyên văn trích dẫn"
(địa chỉ pháp lý, hiệu lực, 3/10); Căn cứ pháp lý; 👍/👎/sao chép; tooltip `(SẮP CÓ)`; lịch sử khách ở localStorage còn
sau reload; trace ghi **PG thật** (`traces` 4 dòng, `detail.cau_hoi_tho`/`model`/`chi_phi`, `latency_ms=24918`); `messages`
vẫn 0 (lượt khách không gắn account — đúng thiết kế).

**Chưa chụp được** (chưa tick): banner tô vàng số trượt, banner chế độ hạn chế, 429 bận/hết hạn mức, hết ngân sách.

**3 phát hiện, theo thứ tự ưu tiên sửa:**
1. **Luồng chính timeout thật:** `gemini-3.8-flash-low` 57–131 s/lượt > `REQUEST_TIMEOUT_SECONDS=60`
   (`api/config.py:32`); log proxy ghi `499` ở 56 s và 57 s (2 lần), UI hiện "Trợ lý chưa trả lời kịp" + "Gửi lại"
   (bấm lại cũng timeout). Với `gemini-3.5-flash-lite` thì xong ~40 s và có trích dẫn ⇒ vấn đề là **model chính**, không
   phải UI. Chọn model chính (mục 2 dưới) phải tính cả độ trễ này, hoặc nâng timeout.
2. **Truy hồi lấy sai khoản:** hỏi `Điều 7 khoản 7 điểm c` 168/2024 (đúng: `168/2024/NĐ-CP:Điều7.Khoản7.Điểmc`,
   `artifacts/corpus/168-2024-NĐ-CP.md:246`) → bằng chứng toàn `Điều 7.Khoản 6`/`Khoản 13`; câu trả lời trích
   `[3] Khoản 13 Điều 7` (bảng trừ điểm GPLX). Câu "vượt đèn đỏ xe máy" cũng vậy (profile `b2s1s3a` + Qdrant).
   **Ghi chú cũ trong HANDOFF 19/10 ("b0 không lấy được Điều 7") đã SAI** — Điều 7 có, chỉ sai khoản.
3. **Câu gợi ý trang chủ không có căn cứ trong corpus:** "Nộp đủ hồ sơ thì mấy ngày có cà vẹt xe đi Campuchia?" →
   `rrf` trộn `bm25`+`dense` ra `58/VBHN-BXD`, `41/VBHN-BCA`, `71/2025/TT-BXD`…; corpus **không có Thông tư
   24/2023/TT-BCA** (cấp đăng ký xe). "không tìm thấy căn cứ" là đúng theo thiết kế ⇒ hoặc bổ sung văn bản vào corpus,
   hoặc đổi câu gợi ý (`frontend/src/components/Home.tsx:8`).

## 2. Việc tiếp theo, theo thứ tự

1. **Ticket 17 (sửa truy hồi phát hiện 2 + 3) — xong phần Ubuntu 21/10**, chờ chạy thật trên Arch
   (`.scratch/p4-answer-product/issues/17-s1-big-to-small-address-and-home-suggestion.md`). Nguyên nhân thật của phát hiện 2:
   S1 không hiểu thứ tự "Điều → khoản → điểm" và viết tắt "NĐ"; phát hiện 3: câu gợi ý hỏi "cà vẹt" trong khi gold là Giấy phép
   liên vận (corpus **có** 79/2024/TT-BCA, không thiếu TT 24/2023). `REQUEST_TIMEOUT_SECONDS` mặc định đã nâng lên 180 s.
2. **Ticket 18 (gỡ LiteLLM, gọi proxy bằng httpx) — xong phần Ubuntu 21/10**, chờ 1 lượt thật qua proxy trên Arch. Trên Arch
   chạy `uv sync --extra dev --extra embed` trước (lock đã đổi).
3. **Đã chốt 21/10:** model chính `gemini-3.8-flash-low`; `max_tokens` analyzer 2048 / generator 4096; reasoning giữ `low` (Gemini 3.8 không tắt được) — addendum ADR-0027. **Còn chủ dự án chốt** (đang chặn gold, ADR-0009/0022): bộ 3 model RQ3 + `max_tokens`/reasoning + đóng băng **6 tệp
   prompt** (hiện chỉ có `answer_prompt.md`/`generator_prompt.md` chung, `prompts.prompt_for` chưa có tệp riêng theo model)
   + model chính của bản demo (phải chọn model **nhanh**, xem phát hiện 1).
4. **Ticket 06 dev**: `uv run python scripts/eval_answer.py --limit 5 --model <m>` — chỉ sau (1).
5. **Tick ô "Chạy thật" của ticket 08** khi đã chụp đủ banner: cần dữ liệu/lượt gọi đắt (số trượt, hạn chế, 429, ngân sách).
6. **P5-01**: đo p50/p95 10 lượt/model + kiểm fallback tay + số IP egress + demo mô phỏng 150 lượt (việc chủ dự án; hạn mức
   free nên phiên này **dừng** không kiểm fallback).
7. Ticket 13 (bảng chặn lớp 2), 14 (Jev: latency/ngưỡng/prebuilt), 15 (RJ/RQ2).
8. P5: đưa CLIProxyAPI vào compose (ghim digest, bind `127.0.0.1`), chốt `max_tokens` + reasoning trước gold.

## 3. Còn treo (bảo mật / dọn dẹp)

- **2 khoá `access.api-keys` thật đã commit vào `.env.example` ở `6e7eaab` và đã push** (`git log -S` xác nhận): **phải rotate**
  trong `~/cliproxyapi/config.yaml` rồi đổi `.env`; rewrite history chỉ khi chủ dự án yêu cầu.
- `.env.example`: đã revert config bị dán ở `66ce638`.
- `npm ci` đã chạy trong `frontend/` (cần cho `npm run dev`).
- 27 file log cũ trong `~/.cli-proxy-api/logs/` (tạo lúc `request-log: true`) chứa nguyên prompt/response — chủ dự án quyết
  có xoá hay không.
- Dọn được: `.worktrees/p4-{06,07,08,13,14,14b,16,429}`; container/volume `litellm-gateway-160019124_*` (đã bỏ gateway).
- Embedding chưa ghim revision (`embed_index.EMBED_MODEL`); `ask_jev` tạo `httpx.AsyncClient` mỗi lượt (`ponytail:`).
- Phiên này để chạy: `uvicorn` :8000 (khởi động với override `LLM_MODEL=openai/gemini-3.5-flash-lite`, **không sửa `.env`**)
  và `vite` :5173 — dừng bằng `fuser -k -n tcp 8000; fuser -k -n tcp 5173`.

## 4. Quy ước phiên sau

- `.env` **không đọc**; cần biến thì `set -a; . ./.env; set +a`, in ra phải mask `password=***` (phiên này đã lộ mật khẩu PG
  một lần do in DSN — đừng lặp lại).
- Mọi khẳng định về code/test phải có lệnh đã chạy trong phiên; số đo ghi rõ ngày.
- Chủ dự án đang dùng hạn mức free ⇒ hạn chế lượt gọi model thật; đừng chạy full suite/đo nhiều lượt nếu không cần.
- Handoff này xoá sau khi đã tiếp nhận xong (AGENTS.md).
