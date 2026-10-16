# HANDOFF — 16/10/2026 (Ubuntu → Arch)

Phiên kiến trúc sư (claude, Ubuntu). `main` = `origin/main` sau commit này. Mọi việc dưới đây đã review, tự chạy lại test
có mục tiêu và merge. **Chưa chạy full suite** sau loạt merge 06/13/14 (Ubuntu không chạy) → việc đầu tiên trên Arch.

## Đã xong trong phiên (đã merge vào `main`)

| Ticket | Merge | Ghi chú |
|---|---|---|
| Tiếp nhận HANDOFF cũ | `6c6f4d2` | Việc mở chuyển sang PLAN ("Việc của chủ dự án"), ticket 06/08/16, MEMORY.md |
| ADR-0021 addendum | `32331fe` | "Con số đúng" = gold + cha + con (cận trên; gold cấp Điều 39/135); không loại gold không thể trúng khỏi RQ3 |
| 06 harness RQ3 | `e717fa7` | `scripts/eval_answer.py`: truy hồi 1 lần/câu dùng chung G0/G1, đếm lớp 3→Từ chối, fallback analyzer (dừng exit 2 khi vượt `--max-fallback-rate`), câu lệch `y_dinh_dung` G0/G1, N ghép cặp bootstrap, in phiên bản embedding/reranker |
| 13 red-team | `9b77fa2` | 40 câu (a–g), `tests/test_injection_redteam.py`, `scripts/check_redteam_overlap.py` (trùng dev/gold = 0). Bảng chặn hiện tại do cột `llm_gia` quyết định (hồi quy lớp tất định), **chưa** phải số model thật |
| 14 cổng Jev + lớp 4 | `01baa41` | `answer/jev.py`, `answer/prebuilt.py`, `scripts/gen_prebuilt.py`. `answer_turn(jev_gate=None)` ⇒ không Jev (harness/gold luôn tắt); `create_app` dựng cổng một lần từ env. Lượt có lịch sử: chỉ Q4 chặn. Q4 ⇒ `refusal.reason="injection"`, `chan_boi=4` |
| 14b client HTTP | `bfb83f3` | `ask_jev` → `POST https://api.typesafe.ai/v1/systemone` (httpx, `jev-latest`), docs ctx7 `/typesafe-docs/typesafeai`; 429/529 ⇒ `het_quota`; chi phí = input_tokens × $0,042/1M |

## Việc tiếp theo trên Arch (theo thứ tự)

1. `uv run --extra dev pytest` **full suite** + `ruff check .` trên `main`. Đỏ thì sửa trước mọi việc khác.
2. Chủ dự án điền `.env` (agent không đọc): key OpenRouter + `LLM_PROVIDER_ORDER`/`LLM_ALLOW_FALLBACKS`; `JEV_API_KEY` (+
   `JEV_ENABLED=true` chỉ khi chạy API).
3. **Ticket 08 chạy thật**: `uvicorn --factory traffic_law_chatbot.api:create_app` (env bắt buộc `LLM_MODEL`,
   `GUEST_IP_SECRET`) + `cd frontend && npm run dev`; kiểm luồng chính + banner, câu gợi ý "cà vẹt xe đi Campuchia"; tick ô
   "Chạy thật" kèm ảnh.
4. **Ticket 06 dev thật**: `uv run python scripts/eval_answer.py --gold docs/gold/devset-v1.jsonl --model <m> --limit 5`
   rồi cả dev; kiểm từng hàng số trước khi báo (MEMORY.md). Trước gold: soạn + đóng băng 6 tệp prompt theo model
   (ADR-0022) — agent soạn/tinh chỉnh trên dev, chủ dự án duyệt. **Gold chỉ chạy một lần khi kiến trúc sư cho phép.**
5. **Ticket 14 với key thật**: gọi thử một lượt TypeSafe (đo độ trễ so với timeout 1 s); chọn ngưỡng Q1/Q2/Q4/sàn trên dev
   có cặp gần giống (mục tiêu khớp nhầm = 0, Q4 không từ chối nhầm câu thật); đối chiếu `VEHICLE_CHOICES` với corpus; sinh
   30 câu dựng sẵn bằng `scripts/gen_prebuilt.py` (rời gold set) → chủ dự án duyệt (`approved=true`).
6. **Ticket 13 model thật**: bảng tỷ lệ chặn với model thật (đo lớp 2) + chấm tay nhóm (g).
7. **Ticket 15** (biến thể rerank RJ, RQ2): dùng `jev.ask_jev`/`JevResult`; số thật chạy dense trên Arch.

## Còn mở (nhỏ)

- Frontend: HTTP 422 hiện như "mất kết nối" (ticket 08 Comments); `refusal.reason="injection"` đang rơi vào câu "ngoài
  phạm vi" mặc định (`frontend/src/components/TurnView.tsx:169-173`) — nên có câu riêng.
- Embedding chưa ghim revision (`embed_index.EMBED_MODEL`); harness in `revision=?`.
- `ask_jev` tạo `httpx.AsyncClient` mỗi lượt (`ponytail:`) — dùng chung theo vòng đời app nếu độ trễ thật cần.
- Ticket còn lại: 09, 10, 11 (sản phẩm, đề xuất làm sau nếu thiếu thời gian), 15. P5 chưa có thư mục ticket.
- Worktree đã merge, dọn được trên Ubuntu: `.worktrees/p4-{06,07,08,13,14,14b,16,429}`.
- Việc chủ dự án: xem PLAN.md mục "Việc của chủ dự án" (rotate key Stitch, S3b "nón bảo hiểm", purge `reference/`, …).
