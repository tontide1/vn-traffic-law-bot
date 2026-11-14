# 08: Tích hợp, verify toàn bộ, đóng tài liệu (integrator)

**Type:** task · **Status:** resolved (14/11/2026, merge `p8/08-integration`) · **Blocked by:** 03, 04, 05, 06 · **Chạy trên:** Arch/main tree · **PR:** `p8/08-integration`

## What to build

1. Merge theo thứ tự **03 → 05 → 04 → 06**; xử lý conflict tại `api/app.py` (vé 03 wiring vs vé 05 include health), `frontend/src/lib/admin.ts`, `.env.example`.
2. Chạy toàn bộ verify trên `main`:
   - `uv run --extra dev pytest -m "not integration" -q` (1.075+ test)
   - `uv run --extra dev ruff check .`
   - `cd frontend && npm run build && npm test`
   - `make up` + `make bootstrap` + `make smoke` (một lượt SSE thật qua nginx)
   - một lượt > 120 s qua tunnel (theo vé 02) — nếu tunnel chưa có thì ghi rõ chưa test.
3. Cập nhật tài liệu: `PLAN.md` (P5 + P4 trạng thái), `HANDOFF.md` §2/§10, `TODO.md`, `docs/adr/0008` addendum nếu chưa, `README.md` mục chạy nhanh, `.env.example`.
4. Đóng vé: mỗi vé `## Answer` (làm gì, số đo, chỗ lệch) + `Status: resolved`; cập nhật `map.md` **Decisions so far** + fog.

## Tiêu chí

- [ ] Không còn branch `p8/*` chưa merge; `git status` sạch trên main tree.
- [ ] 4 lệnh verify ở trên xanh, dán output thật (không dán kỳ vọng).
- [ ] `make up` từ volume sạch chạy được sau merge (không chỉ trong worktree của 05).
- [ ] `map.md` có ít nhất 6 dòng Decisions; fog còn lại chỉ là mục thật chưa làm.
- [ ] HANDOFF ghi rõ: cái gì đã chạy thật, cái gì chưa, cổng 20/11 còn gì.


## Answer

Đã ghép xong trên main (`06f25c8`, sau đó 04/09): PR #1/#5 (06/06b), #3 (03), #4 (05), #6 (04), #2 (09). Ticket 07 đo trên main (B2/B3/lớp 4 Jev) đã ghi vào `p5/01`, `p4/13`, `p6/09`, ADR-0008, PLAN.

Verify thật (14/11/2026, env sạch — **không** source `.env` để tránh test gọi API thật):

- `uv run pytest -m "not integration" -q` ⇒ **1112 passed, 5 deselected** (17:06; venv có `--extra embed`; 1 test retriever trước đó fail chỉ vì shell có `.env` thật, chạy env sạch pass).
- `uv run ruff check .` ⇒ **All checks passed** (đã sửa 2 E501 trong `scripts/seed_admin.py` + 1 E501 có sẵn `slide-video/scripts/tts.py`).
- `frontend: npm run build` ⇒ xanh; `npm test -- --run` ⇒ **14 passed**.
- `make up` (main, volume hiện có) ⇒ api/web healthy; `make bootstrap` lần 2 ⇒ exit 0, Qdrant khớp mã + 3190 điểm (bỏ qua nhúng); `make smoke` thật ⇒ `analyzing` +17 ms → `answer` +17,2 s, không buffer, 1 lượt thật qua nginx.
- Mapping: `map.md` 8 dòng Decisions; ticket 03/04/05/06/06b/07/09/08 resolved; 07 có B2 fallback GLM, B3 150 lượt, lớp 4 24/40.

Chưa đo/ghi rõ: `make up` từ **volume sạch** lần nữa (05 đã đo 841 s; không chạy `down -v` để khỏi xoá dữ liệu), một lượt **>120 s qua Cloudflare edge** (heartbeat 09 đã có test; smoke thật 17 s chưa chạm ping 15 s vì các khoảng lặng <15 s), và `scripts/redteam_real.py` vẫn từ chối khi `JEV_ENABLED=1` (dùng client tạm cho lớp 4).
