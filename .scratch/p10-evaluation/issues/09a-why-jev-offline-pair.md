# 09a: Cặp hậu định `b2rj` vs `b2r1` + nháp ba bảng quyết định (AFK)

**Status:** ready-for-agent
**Blocked by:** None - can start immediately
**Chạy trên:** không cần GPU (đọc JSON đã có: `artifacts/p6-curve/`, `artifacts/p6-rj/`).

**What to build:** chạy `paired_bootstrap` trực tiếp trên hai tệp rc=20 (`b2rj` và `b2r1`) — không cần công cụ ma trận; dán nhãn "so sánh hậu
định". Rồi nháp ba bảng quyết định sáu cột cho RQ1/RQ2/RQ3 bằng số **đã công bố** (gold-100, p6-04/06/07/10), ghi rõ ô nào là số cũ và ô nào
là phép tính mới, và nêu đủ chuỗi trả lời mẫu "vì sao Jev": độ trễ (12×) → tiền (Jev $0,37/1.000 câu so $0) → không cần GPU rerank → lớp chống
injection thứ 4.

**Tiêu chí:**

- [ ] Cặp `b2rj` vs `b2r1` rc=20: ΔR@5/R@10/MRR/nDCG + CI + p, dán nhãn hậu định; nêu rõ đây không phải phép so đăng ký trước.
- [ ] Ba bảng nháp đủ sáu cột; cột phán quyết để trống hoặc `(chờ duyệt)`.
- [ ] Câu trả lời mẫu "vì sao Jev" đủ bốn tầng, không bỏ tầng tiền; nêu cả ca chất lượng trong nhiễu so R1.
- [ ] Ghi rõ định nghĩa độ trễ dùng trong từng bảng (p50 cả lượt; RQ2 báo thêm p50 bước rerank).

## Comments
