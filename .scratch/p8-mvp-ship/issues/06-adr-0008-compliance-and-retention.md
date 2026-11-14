# 06: Đóng deviations ADR-0008 + retention + copy (worktree 4)

**Type:** task · **Status:** resolved (14/11/2026, merge `81dc530`, PR #1) · **Blocked by:** — · **Chạy trên:** Arch · **PR:** `p8/06-adr0008-compliance`

## What to build

Đóng các chỗ code lệch ADR-0008 trước khi public, ở mức rẻ nhất:

- **Job xoá trace 90 ngày**: `scripts/purge_traces.py` (`--days`, `--dry-run`, in số dòng xoá) + ví dụ systemd timer/cron trong docstring; test trên PG thật (seed 2 trace cũ/mới).
- **Giới hạn đăng ký theo IP**: dùng `GuestRateLimiter` sẵn có (bucket riêng, ví dụ 5 tài khoản/giờ/IP), trả 429; test.
- **Giới hạn đăng nhập theo IP** (research 02 chỉ ra `/api/auth/login` chưa có rate limit): ví dụ 10 lần/phút/IP, trả 429; test.
- **Copy sai sự thật**: `frontend/src/App.tsx:154` đang ghi "Câu hỏi được lưu ẩn danh" — với tài khoản, trace gắn `account_id`. Sửa thành câu đúng (nêu rõ lưu để cải thiện chất lượng, tài khoản gắn email, xoá sau bảo vệ).
- **Addendum ADR-0008** (14/11/2026): `SameSite=Lax` thay `Strict` (một origin, điều hướng top-level); **không CORS** vì một origin; Cloudflare Access cho `/api/admin` — trạng thái thực tế (có/không, lý do); retention job đã có; kiểm nghĩa vụ PII vẫn treo ⇒ nhãn chương 8.
- **Sửa chương 8**: `.scratch/p6-measurement/issues/09-eight-group-status-table.md` đang ghi "ngưỡng Q4 chưa chốt" trong khi `jev.py:111` đã là `0.7` mặc định; cập nhật đúng + nhãn lớp 4 (chờ vé 07).

## Vùng file sở hữu

`scripts/purge_traces.py` (mới), `api/auth.py`, `api/rate_limit.py` (nếu cần bucket riêng), `tests/test_auth.py`, `frontend/src/App.tsx`, `docs/adr/0008-*.md`, `.scratch/p6-measurement/issues/09-*.md`.

## Tiêu chí

- [ ] `uv run python scripts/purge_traces.py --days 90 --dry-run` in số dòng sẽ xoá, không xoá; bỏ `--dry-run` xoá đúng.
- [ ] Test: đăng ký lần thứ N+1 trong cùng giờ/IP ⇒ 429; IP khác ⇒ 201; đăng nhập sai lần thứ M+1 ⇒ 429, đúng mật khẩu sau đó vẫn vào được (không khoá vĩnh viễn).
- [ ] Test đỏ-trước cho copy: (không có test UI) — chụp text mới trong `App.tsx` + `npm run build` xanh.
- [ ] Addendum ADR-0008 ghi 4 quyết định trên, có ngày và lý do; không sửa phần lịch sử.
- [ ] `p6/09` khớp code (Q1 tắt/Q2 0,9/Q4 0,7) và ghi rõ lớp 4 chờ `p4/13`.
## Answer

Đã merge `81dc530` (PR #1, rebase, 14/11/2026). Nội dung: `scripts/purge_traces.py` + test PG, giới hạn đăng ký 5/giờ/IP & đăng nhập 10/phút/IP (429, cửa sổ trượt, không khoá vĩnh viễn), copy UI bỏ "ẩn danh" ở 3 chỗ, addendum ADR-0008 (7 mục), `p6/09` khớp code.

Supervisor kiểm lại: `pytest tests/test_auth.py tests/test_purge_traces.py -q` ⇒ **8 passed**; PR mergeable, không đụng file ngoài vé.

**Đính chính report của dev**: test `test_rj_ghi_model_api_tra_ve_va_cach_gui_vao_trace` **pass trên main tree** (14,5 s, venv đủ `--all-extras`), nhưng **fail trong worktree** vì venv chỉ có `--extra dev` ⇒ thiếu `sentence_transformers`, bước dense hạ cấp. Đây là khác biệt **môi trường**, không phải flake thứ tự test và không do vé 06. Vé 08 phải chạy full suite bằng venv có `--extra embed` (hoặc `--all-extras`). `E501 slide-video/scripts/tts.py` đúng là có sẵn (HANDOFF).

Hai điểm cần biết, đã ghi trong addendum: (1) giới hạn đăng nhập đếm **mọi** lượt trong cửa sổ 60 s, kể cả mật khẩu đúng — đánh đổi chống dò mật khẩu, chấp nhận; (2) `injection: float = 0.7` nằm ở `jev.py:108` trên nhánh này (vé ghi 111).
