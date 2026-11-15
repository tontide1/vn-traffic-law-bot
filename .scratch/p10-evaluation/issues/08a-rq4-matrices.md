# 08a: Hai ma trận RQ4 + bảng chẩn đoán biên (AFK)

**Status:** ready-for-agent
**Blocked by:** 01, 03, 04, 05, 06
**Chạy trên:** Arch (chỉ đọc artifact + chạy công cụ; không dựng lại arm).

**What to build:** chạy `pairwise_matrix` trên **hai** ngân sách của lưới 12 cấu hình, rồi xuất: (a) ma trận equal-token **66 cặp**, (b) ma
trận `N = 10` chunk **55 cặp** (A8 vắng theo ADR-0033), (c) bảng chẩn đoán biên 12 hàng (cắt giữa provision, mất lời dẫn Khoản,
`money_kept` so mốc A0 **607/607**), (d) ghi chú tái dùng số: A0–A6 lấy từ `artifacts/p6-rq4` + `artifacts/p6-strategy` (B12), chỉ arm mới
phải chạy.

**Tiêu chí:**

- [ ] Ma trận equal-token: đủ 66 cặp, mỗi cặp Δ + CI thô + p thô + p Holm + nhãn.
- [ ] Ma trận `N=10`: đủ 55 cặp, in `family_size=55`; không dùng `--allow-subset` cho lượt thật.
- [ ] Bảng chẩn đoán biên 12 hàng, `money_kept` so mốc A0; nêu rõ 214/2.863 của ADR-0016 là tham chiếu, không phải mốc.
- [ ] Mọi cặp trong nhiễu ghi đúng `không tách được ở n = 255`; không tuyên bố "A bằng B".
- [ ] Bảng + lệnh + hash công cụ ghi vào Comments.

## Comments
