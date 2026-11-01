# 09: Bảng trạng thái 8 nhóm tiêu chí (chương đánh giá production-ready)

**What to build:** bảng **8 nhóm tiêu chí × ba nhãn trạng thái**, cộng dòng TTFT và bảng injection pass/fail — nguyên liệu để viết
chương đánh giá production-ready (`PLAN.md:13`). **Chưa viết chương**; cổng của P6 là *có bảng trước khi viết chương*.

- **8 nhóm:** retrieval, generation, citation, robustness, performance, security, ops, cost.
- **Ba nhãn:** `đã đo` / `có instrumentation, chưa chạy` / `không đo được (nêu lý do)`. Mỗi ô kèm **con trỏ tới số** (gold-100
  `RESULTS.md`, ticket P3-18, P6-04/06/07) — không chép số vào bảng, chỉ trỏ, để số chỉ có một chủ.
- **Dùng lại số đã có** từ gold-100 (ADR-0009: một lượt) — không chạy lại gold cho bảng này.
- **Dòng TTFT:** nhãn **`không đo được`**, lý do: kiến trúc chưa stream token (P6-08, chốt 01/11/2026) — không chờ số.
- **Bảng injection pass/fail:** dựng từ P4-12 (các lớp chặn) và P4-13 (redteam fixture + tỷ lệ chặn), ghi rõ phần nào chạy bằng
  LLM giả và phần nào chưa chạy thật.
- **Không phải RQ:** checklist không có giả thuyết và phép so — đừng viết như một kết quả nghiên cứu.

**Đọc trước:** `PLAN.md:13`, P4-12, P4-13, ticket 04/06/07/08, `.scratch/p4-answer-product/gold-100/RESULTS.md`.
(Ticket 08 chỉ chốt nhãn TTFT, không sinh số.)

**Tiêu chí:**

- [ ] Bảng 8 nhóm × 3 nhãn, mỗi ô có con trỏ tới nguồn số (đường dẫn + mục)
- [ ] Không ô nào để trống: ô chưa đo phải nêu **lý do** cụ thể
- [ ] Dòng TTFT có nhãn + số hoặc lý do
- [ ] Bảng injection pass/fail, ghi rõ ô nào là LLM giả
- [ ] Chủ dự án đã duyệt nhãn của cả 8 nhóm (đây là lý do ticket là HITL)

**Blocked by:** 04, 06 (số RQ4, lưới pool); 07 chỉ khi có `JEV_API_KEY`; **P4-13** phải chạy xong ô Arch (bảng tỷ lệ
chặn với model thật + chấm tay nhóm (g)) thì cột injection mới có số, nếu không thì gắn nhãn `có instrumentation, chưa chạy`
cho phần lớp 2/4

**Chạy trên:** không cần máy mạnh.

**Status:** needs-triage

## Comments
