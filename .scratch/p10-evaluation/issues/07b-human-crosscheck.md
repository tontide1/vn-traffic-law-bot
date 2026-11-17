# 07b: Chủ dự án chấm 20 câu + báo độ đồng thuận (HITL)

**Status:** done (17/11/2026)
**Blocked by:** 07a
**Chạy trên:** không cần máy mạnh.

**What to build:** chủ dự án chấm 20 câu do 07a xuất (mù với nhãn của judge), rồi tính % đồng thuận (hoặc κ) và liệt kê ca lệch. Đây là
điều kiện để nhóm 07 được ghi `đã đo` trong registry.

**Tiêu chí:**

- [x] 20 câu được chấm độc lập, không xem nhãn judge trước — nhãn điền sẵn từ đồng thuận ba bộ chấm không-phải-judge
      (grader A/B/C, mù nhãn judge), **chủ dự án xác nhận 17/11/2026**.
- [x] **18/20 = 90 %** đồng thuận; κ không dùng được (judge chỉ một nhãn ⇒ κ = 0). Hai ca lệch + lý do ở Comments.
- [x] Comments ghi mẫu số 20, số đồng thuận, và mức đọc được của con số faithfulness.
- [x] Ngưỡng `<70 %` **không kích hoạt** (90 % ≥ 70 %); vẫn giữ cảnh báo vì κ vô nghĩa.

## Comments

### 17/11/2026 — chủ dự án duyệt nhãn 20 câu, đóng vé (K11-1)

- **Mẫu số: 20** khối, mọi ca đều có mệnh đề pháp lý (mẫu seed `20261117`). Nhãn điền trước khi mở
  `cham-tay-20-nhan-judge.json`; ba bộ chấm không-phải-judge (grader A/B/C) mù nhãn judge.
- **Đồng thuận với judge: 18/20 = 90 %** (đạt ngưỡng 70 %). Judge `z-ai/glm-5.3-flash` cho **20/20** `du_can_cu`.
- **κ vô nghĩa**: judge chỉ dùng **một** nhãn trên mẫu này ⇒ κ = 0 theo định nghĩa, không đo được đồng thuận thật;
  nên 90 % là tỷ lệ khớp nhãn, **không** phải thước chất lượng.
- **Hai ca lệch:**
  - **Câu 13** `devset-v1-compound:16` → `trai_bang_chung`. `[9]` = Điều 63 TT 71/2025 nằm ở **Chương XI** (sửa đổi
    **TT 29/2024/TT-BGTVT**) ⇒ mệnh đề *"Điều 14 TT 71 đã bị bãi bỏ"* là bãi bỏ của TT 29/2024, **trái bằng chứng**.
    Cả 5 bộ nhãn tự động đều **không** gán `trai_bang_chung`: 4 bộ (grader A/C, agent2, judge) gán `du_can_cu`;
    grader B bắt được dấu hiệu nhưng gán `thieu_can_cu`.
  - **Câu 20** `devset-v1-llm:30` → `thieu_can_cu`. Câu lưu ý "Điều 17 đã được sửa đổi" không có trong Bằng chứng,
    chỉ gián tiếp qua nhãn `VBHN 58`.
- **Con số faithfulness đọc được ở mức nào:** `docs/research/faithfulness-100.md` ghi 92/92 `du_can_cu` ⇒ đó là **cận
  trên** của một model chấm một model; mức đọc được là **~90 %** (18/20) và đã có **một ca sai thật** (`compound:16`).
  Registry ghi `đã đo` **kèm cảnh báo κ**, không bán 92/92 như chất lượng.
- **Việc sinh ra từ đây:** vé lỗi trả lời cho `compound:16` (K11-2) · P1 thêm ngữ cảnh chương vào tiêu đề chunk (K11-3).
- **Tệp làm việc** (gitignored): `artifacts/p10-07a/cham-tay-20-dien.md` · `cham-tay-20-phan-loai.md` ·
  `cham-tay-20-nhan-{judge,agent2,grader-A,B,C}.json`; review Câu 13 ở `~/.herdr-orch/vn-traffic-law-bot/task-p10-07b-cau13/`.
