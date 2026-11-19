# 10b: Duyệt nhãn bảng 12 nhóm (HITL)

**Status:** done (19/11/2026 — chủ dự án ký `APPROVAL-2026-11-16.md` §4)
**Blocked by:** 10a
**Chạy trên:** không cần máy mạnh.

**What to build:** chủ dự án duyệt nhãn của 12 nhóm (đặc biệt nhóm 07 sau 07b, nhóm 09 các ô chỉ là cận dưới, nhóm 12). Bảng P6-09 cũ đã được
duyệt 07/11 với 8 nhóm; mở lên 12 nhóm cần duyệt lại để không mâu thuẫn bảng cũ.

**Tiêu chí:**

- [x] Chủ dự án duyệt từng nhóm (hoặc nêu nhóm cần đổi nhãn + lý do).
- [x] Ghi "duyệt" + ngày + tên người duyệt vào Comments của ticket này và của P6-09.
- [x] Nếu đổi nhãn, ghi rõ lý do và cập nhật registry. — **không áp dụng**: chủ dự án duyệt bảng **không đổi nhãn** nào (biên bản 19/11/2026), nên không có lý do phải ghi; registry vẫn được sinh lại ngày 19/11/2026 khi thêm ô `Hit@K` của K12-4.

## Comments

### 19/11/2026 — chủ dự án duyệt (tontide1)

Duyệt nhãn **12 nhóm** đúng như bản duyệt §4: nhóm 01–11 = `đã đo`, nhóm **12 Operational Quality = `có instrumentation, chưa
chạy`** (chưa có số vận hành thật: lượt/ngày, uptime).

Đối chiếu registry `docs/research/metrics.md` sau khi duyệt:

- `07 Generation Quality` = `đã đo`, ô chưa đo còn `Relevance`, `Completeness`.
- `Faithfulness` = `đã đo` — nâng ngày 17/11/2026 sau `07b` (đúng điều kiện nêu trong bản duyệt: chỉ nâng khi có % đồng thuận
  người chấm chéo), kèm cảnh báo **κ vô nghĩa** và 1 ca `trai_bang_chung` thật (`compound:16`).
- `12 Operational Quality` = `có instrumentation, chưa chạy` — **không đổi**, đúng như đã duyệt 07/11.

Không đổi nhãn nào so với bản duyệt ⇒ không phải sinh lại registry cho vé này (registry đã sinh lại ở `K11-1`).
