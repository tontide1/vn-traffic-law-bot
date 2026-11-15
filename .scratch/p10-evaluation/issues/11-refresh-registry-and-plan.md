# 11: Chạy lại registry sau 08/09/10 + sửa `PLAN.md` (HITL)

**Status:** ready-for-human
**Blocked by:** 08a, 09a, 10a
**Chạy trên:** không cần máy mạnh.

**What to build:** sau khi các bảng có số và nhãn đã duyệt, chạy lại `export_metrics` + bảng hiển thị để registry/bảng khớp trạng thái cuối; đồng
thời sửa `PLAN.md` những chỗ bị ADR-0032/0033 thay nhưng chưa cập nhật: §Mục tiêu 2 ("một chương 8 nhóm tiêu chí"), §RQ4 ("bốn arm A0–A3"),
và dòng mốc đo của RQ4 trong bảng giai đoạn.

**Tiêu chí:**

- [ ] Registry + bảng P6-09 sinh lại từ cùng một commit; `--date` cố định, hai lần chạy byte-identical.
- [ ] `PLAN.md` không còn "8 nhóm"/"bốn arm A0–A3"; mỗi chỗ sửa có ghi chú trỏ ADR-0032/0033.
- [ ] `PLAN.md` vẫn giữ mốc freeze và các đăng ký khác không đổi.
- [ ] Chủ dự án duyệt (tài liệu đã đăng ký) + ghi ngày.

## Comments
