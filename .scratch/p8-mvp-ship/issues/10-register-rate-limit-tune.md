# 10: Nâng hạn mức đăng ký 5 → 20/giờ/IP + override env (fix-forward của 06)

**Type:** task · **Status:** resolved (14/11/2026, merge `1d33ebc`, PR #5) · **Blocked by:** — · **Chạy trên:** Arch · **PR:** `p8/06b-rate-limit`

## Vì sao

Vé 06 đã merge đặt `REGISTER_LIMIT = 5 tài khoản/giờ/IP`. Trong phòng demo mọi người đi qua cùng một IP NAT: nếu hội đồng muốn thử đăng ký, **người thứ 6 bị 429 cả tiếng**. Đây là rủi ro demo, không phải yêu cầu bảo mật: chốt chặn tiền vẫn là `DAILY_BUDGET_USD`, còn spam tài khoản bị chặn bởi ngưỡng 20/giờ + giới hạn đăng nhập 10/phút.

## Việc phải làm

1. `src/traffic_law_chatbot/api/auth.py`: `REGISTER_LIMIT = 20` (mặc định), đọc override `REGISTER_HOURLY_LIMIT` (int > 0, giá trị hỏng/<=0 ⇒ mặc định). Giữ nguyên `LOGIN_LIMIT = 10/phút`.
2. `tests/test_auth.py`: cập nhật ngưỡng (20), thêm test override env (đặt 2 ⇒ lượt thứ 3 bị 429), test giá trị hỏng/0 ⇒ về 20.
3. `docs/adr/0008-*.md` addendum 14/11: sửa mục 3 (5 → **20/giờ/IP**, có `REGISTER_HOURLY_LIMIT`), thêm lý do demo NAT và ngưỡng vẫn chặn spam.
4. `.scratch/p8-mvp-ship/spec.md` §4: 5 → 20/giờ/IP + env override.
5. **Không** sửa `.env.example` (vé 05 đang sở hữu); ghi vào report để integrator thêm `REGISTER_HOURLY_LIMIT=20`.

## Acceptance

- [ ] Đăng ký 20 lần/giờ/IP OK, lần 21 ⇒ 429; IP khác ⇒ 201.
- [ ] `REGISTER_HOURLY_LIMIT=2` ⇒ lần 3 ⇒ 429; giá trị `abc`/`0`/`-1` ⇒ dùng 20.
- [ ] Test đăng nhập 10/phút/IP vẫn xanh; không đổi hành vi login.
- [ ] `pytest tests/test_auth.py -q` + `ruff check src tests` xanh.
- [ ] ADR + spec khớp code; report ghi rõ không sửa `.env.example`.

## Ràng buộc

Worktree `.worktrees/p8-06b`, branch `p8/06b-rate-limit`, DB `traffic_law_wt06b`, `.env.dev` fake. Commit + push + PR base `main`; không merge/push `main`.

## Answer

Đã merge `1d33ebc` (PR #5, 14/11/2026). `REGISTER_LIMIT = 20` + `register_limit()` đọc `REGISTER_HOURLY_LIMIT` mỗi lượt (int > 0; thiếu/hỏng/`0`/âm ⇒ 20); login 10/phút không đổi; ADR-0008 addendum mục 3 + spec §4 đã cập nhật. Supervisor chạy lại `pytest tests/test_auth.py -q` ⇒ **14 passed**.

Còn lại cho integrator: thêm `REGISTER_HOURLY_LIMIT=20` vào `.env.example` sau khi vé 05 merge (05 đang sở hữu file đó).

Ghi chú quy trình: dev06b sửa `spec.md` (untracked) ở **main tree** thay vì trong worktree — nội dung đúng, nhưng lần sau agent chỉ được ghi trong worktree của mình.
