# 08: Ghi chú tài liệu cho `/admin/` (cf-domain + HANDOFF)

**Status:** done (17/11/2026)
**Blocked by:** 04, 06
**Chạy trên:** không cần máy mạnh.

**What to build:** cập nhật hai tài liệu đang nói sai sau khi tách quản trị: `docs/note/step-by-step-cf-domain.md` §7 (hiện ghi "UI admin
nằm trong SPA ở `/`" ⇒ nay UI ở `/admin/`, có thể đặt Cloudflare Access cho path đó) và `HANDOFF.md` §2.2 (Access `/api/admin*` vẫn
defer). `AGENTS.md` cấm tự sửa `HANDOFF.md`, nên ticket này HITL; `docs/note/…` đang untracked nên phải `git add`.

**Tiêu chí:**

- [x] `cf-domain` §7 nói đúng: UI quản trị ở `/admin/`, API ở `/api/admin*`, Access đặt cho path nào và vì sao (bắt buộc `api/admin*`, tuỳ chọn `admin*`).
- [x] `HANDOFF.md` §2.2 — **mục này không còn** sau bản viết lại 16/11 (HANDOFF chỉ còn §0–§9); chủ dự án chọn **không sửa** `HANDOFF.md` (`AGENTS.md` cấm tự sửa, chỉ viết lại khi “chuyển phiên”). Xem Comments.
- [x] Không đổi quyết định nào khác trong hai tài liệu; §7 có ghi ngày sửa 17/11/2026.
- [x] Chủ dự án duyệt (HITL) ngày **17/11/2026**: chọn (a) không sửa `HANDOFF.md`, và cho phép `git add` tệp `cf-domain` đang untracked.

## Comments

### 17/11/2026 — sửa §7 theo trạng thái sau P9 (K11-5)

**Đã sửa `docs/note/step-by-step-cf-domain.md`** (3 chỗ, không đổi gì khác):

| dòng | sửa |
|---|---|
| 149 | tiêu đề §7 → `Access cho \`/api/admin\` (+ tuỳ chọn \`/admin/\`)` |
| 168-169 | bỏ câu sai “UI admin nằm trong SPA ở `/` … ẩn theo `is_admin`”; thay bằng: UI quản trị là **app riêng ở `/admin/`**; **bắt buộc** Access `api/admin*` (cửa thật), **tuỳ chọn** thêm app `admin*` cho chính màn quản trị; cookie `path=/api/admin` nên chặn `/admin*` không ảnh hưởng phiên |
| 203 | checklist §10 ghi thêm “(tuỳ chọn thêm app `admin*` cho UI `/admin/`)” |

Bằng chứng cho nội dung mới: `deploy/nginx.conf:26-37` (`location /admin/` → `rewrite` bỏ tiền tố → `web-admin`),
`docker-compose.yml:125-136` (`web-admin`, không publish cổng), `frontend/vite.config.ts:41` (`base /admin/`), `frontend/src/admin/` (app riêng),
vé `p9/04` `done` (chat không còn lối vào quản trị), `src/traffic_law_chatbot/api/auth.py:55` (`ADMIN_COOKIE_PATH`).

**Hai điểm đã chốt với chủ dự án:**

1. **Không sửa `HANDOFF.md`** — bản hiện tại (16/11 tối) không còn §2.2; chỗ tương đương là §2 hàng 5 và §9. Theo `AGENTS.md`,
   HANDOFF chỉ được viết lại khi chủ dự án bảo “chuyển phiên”, nên trạng thái `/admin/` sẽ vào đó ở lần chuyển phiên kế tiếp.
2. **Tệp `cf-domain` trước đây untracked** (một trong 4 mục uncommitted của chủ dự án) — chủ dự án cho phép `git add`
   và commit cùng vé này, nên từ commit của vé `08` tệp được track.

Kiểm: `grep -n "SPA ở" docs/note/step-by-step-cf-domain.md` → **trống**; tệp này không phải nguồn của registry
(`scripts/export_metrics.py` không trỏ tới) nên registry không phải sinh lại.
