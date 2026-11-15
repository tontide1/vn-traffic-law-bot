# 08: Ghi chú tài liệu cho `/admin/` (cf-domain + HANDOFF)

**Status:** ready-for-human
**Blocked by:** 04, 06
**Chạy trên:** không cần máy mạnh.

**What to build:** cập nhật hai tài liệu đang nói sai sau khi tách quản trị: `docs/note/step-by-step-cf-domain.md` §7 (hiện ghi "UI admin
nằm trong SPA ở `/`" ⇒ nay UI ở `/admin/`, có thể đặt Cloudflare Access cho path đó) và `HANDOFF.md` §2.2 (Access `/api/admin*` vẫn
defer). `AGENTS.md` cấm tự sửa `HANDOFF.md`, nên ticket này HITL; `docs/note/…` đang untracked nên phải `git add`.

**Tiêu chí:**

- [ ] `cf-domain` §7 nói đúng: UI quản trị ở `/admin/`, API ở `/api/admin*`, Access đặt cho path nào và vì sao.
- [ ] `HANDOFF.md` §2.2 cập nhật trạng thái Access + URL admin mới.
- [ ] Không đổi quyết định nào khác trong hai tài liệu; ghi ngày sửa.
- [ ] Chủ dự án duyệt (HITL) và ghi vào Comments.

## Comments
