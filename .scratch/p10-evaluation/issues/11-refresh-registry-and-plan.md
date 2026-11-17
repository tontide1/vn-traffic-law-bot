# 11: Chạy lại registry sau 08/09/10 + sửa `PLAN.md` (HITL)

**Status:** done (17/11/2026)
**Blocked by:** 08a, 09a, 10a
**Chạy trên:** không cần máy mạnh.

**What to build:** sau khi các bảng có số và nhãn đã duyệt, chạy lại `export_metrics` + bảng hiển thị để registry/bảng khớp trạng thái cuối; đồng
thời sửa `PLAN.md` những chỗ bị ADR-0032/0033 thay nhưng chưa cập nhật: §Mục tiêu 2 ("một chương 8 nhóm tiêu chí"), §RQ4 ("bốn arm A0–A3"),
và dòng mốc đo của RQ4 trong bảng giai đoạn.

**Tiêu chí:**

- [x] Registry + bảng hiển thị sinh lại từ cùng một commit; `--date 2026-11-17` cố định, chạy hai lần byte-identical.
- [x] `PLAN.md` không còn "8 nhóm"/"bốn arm A0–A3"; mọi chỗ sửa có ghi chú trỏ ADR-0032/0033.
- [x] `PLAN.md` vẫn giữ freeze 20/11 (`:3`, `:40`) và các đăng ký khác không đổi.
- [x] Chủ dự án duyệt: cho phép sửa `PLAN.md` ngày **17/11/2026** (theo bảng §5.1 của `.scratch/APPROVAL-2026-11-16.md`).

## Comments

### 17/11/2026 — sửa `PLAN.md` theo bảng §5.1 + sinh lại registry

Đã sửa **8 chỗ** trong `PLAN.md` (bảng §5.1 liệt kê 6, thêm 2 chỗ cùng loại phát hiện khi soát):

| dòng | sửa gì |
|---|---|
| 12 | "Bốn arm A0–A3" → "mười chiến lược — **12 cấu hình đo** (A0–A3b, A4–A10)", trỏ ADR-0029 + ADR-0033 |
| 13 | "chương 8 nhóm tiêu chí (retrieval, …, ops, cost)" → "chương **12 nhóm** (**ADR-0032**: …)", ghi `robustness`/`ops` nay thuộc operational |
| 22 | dòng `Chunk:` thêm A4–A10 (mỗi arm một cụm "đổi cái gì"), trỏ ADR-0029 + ADR-0033 |
| 24 | "Cả 4 arm chạy `b2`" → "**12 cấu hình** chạy `b2`", nêu A8 đổi đơn vị xếp hạng / A9 đổi nội dung / A10 đổi cách tạo vector |
| 39 | P4: 17 không còn `ready-for-human` → `done` 13/11; 06 ghi "harness đã merge, chưa có số" |
| 40 | P5: "còn 01" → 01 `resolved` 14/11 (egress máy thứ 2 chưa đo) |
| 41 | P6: "eval dev 4 arm" → **12 cấu hình**; "bảng trạng thái 8 nhóm" → **12 nhóm**; "9 ticket" → 10; ghi bảng 12 nhóm thay thế ở `p10/10a` |
| 60 | "dựng + index A0–A3/A3b" → **12 cấu hình** A0–A3b và A4–A10 (ADR-0033) |

Kiểm: `grep -nE '8 nhóm|Bốn arm|4 arm|9 ticket' PLAN.md` → **trống**; `freeze ngày 20/11/2026` giữ nguyên (`:3`, `:40`).

Registry: `uv run python scripts/export_metrics.py --date 2026-11-17` — chạy **hai lần byte-identical** và **không đổi** so với bản đã commit ở `K11-1` (ô `Faithfulness` đã nâng ở đó, dòng 124), nên lượt này chỉ xác nhận lại chứ không sinh diff mới.
