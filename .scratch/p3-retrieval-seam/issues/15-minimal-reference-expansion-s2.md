# 15: Mở rộng tham chiếu tối thiểu (S2), mặc định tắt

**What to build:** Khi hai provision cùng cần cho câu trả lời và liên hệ bằng Tham chiếu chéo (hành vi ở Khoản 5, trừ điểm ở Khoản 16), cả hai nên có mặt trong Bằng chứng **nếu** bước này được chứng minh có ích. Dựng bản **tối thiểu**, **mặc định tắt**, cắm vào bộ phân bổ ô của ticket 13 với ưu tiên thấp nhất:

- Hạt giống = top-m (m = 2) sau khi gộp; theo cả cạnh **ra** và cạnh **vào** của Quan hệ tham chiếu (dữ liệu quan hệ nạp từ artifact của Bản corpus).
- Mỗi provision đích lấy **top-1 chunk** trong nhánh theo điểm BM25 của câu hỏi.
- Tối đa e = 3 ô; thay chỗ ứng viên thấp nhất; luôn đủ N; bỏ qua đích bị bãi bỏ (không có chunk).

Ticket **không** quyết định bật hay tắt: số đo hàng S2 ở hybrid, tune lưới nhỏ (m ∈ {1, 2, 3}, e ∈ {2, 3, 5}) và kết luận theo ADR-0019 thuộc ticket 18. Đo sơ bộ (BM25, 08/10/2026) cho +0,3 đến +3,2 điểm Recall@10 với khoảng tin cậy chứa 0, nên rất có thể kết quả là **âm và đóng băng**: đó là kết quả hợp lệ của RQ1. Giữ ticket nhỏ.

Giới hạn dữ liệu đã biết, **không sửa ở ticket này** (HANDOFF §6.6, §6.8): tham chiếu dạng danh sách điểm ("điểm b c") có thể thiếu cạnh, nên trần S2 có thể bị đánh giá thấp; có 1 cạnh sai đã biết (`65/2026` Điều 67). Ghi lại số cạnh nếu gặp.

Nếu trễ có thể **cắt** ticket này theo thứ tự cắt của PLAN (R3, rồi S3b, rồi S2): khi đó bỏ nó khỏi "Blocked by" của ticket 18 và ghi hàng S2 là "chưa đo".

**Đọc trước:** [spec](../spec.md) (mục Mở rộng tham chiếu; Rủi ro số 2 và 4), ADR-0018, ADR-0019, `CONTEXT.md` (Mở rộng tham chiếu, Tham chiếu chéo, Quan hệ).

**Chạy trên:** Ubuntu cho code và test fixture; Arch cho test `integration` có dense. Chỉ chạy test nhắm đích trên Ubuntu. **Điều kiện chạy đo hybrid:** chỉ chạy kịch bản có dense sau khi ADR-0018, ADR-0019 và spec đã nằm trong một commit (mốc đăng ký trước, ADR-0019; xem ticket 18).

**Blocked by:** 13 (Tra theo địa chỉ mức chunk và phân bổ ô).

**Status:** ready-for-agent

- [ ] Mặc định tắt: cấu hình có tên chỉ bật S2 khi được chọn; cấu hình không chọn cho kết quả y hệt trước (test).
- [ ] Mở rộng fixture dùng chung với tham chiếu chéo hai chiều và một đích bị bãi bỏ (không dựng riêng). Test fixture: đúng m hạt giống, đúng hướng cạnh (ra và vào), top-1 chunk mỗi đích theo BM25, tối đa e ô, bỏ đích bị bãi bỏ, Bằng chứng luôn đủ N.
- [ ] Ưu tiên thấp nhất: khi S1 và S3a đã dùng hết trần cấu trúc ⌊N/2⌋ thì S2 không lấy thêm ô (test); trần cấu trúc không bao giờ bị vượt.
- [ ] Kịch bản "phạt kèm trừ điểm" trên Bản corpus chốt (`integration`, Arch, dense bật): câu hỏi do agent soạn từ Khoản 5 điểm a và Khoản 16 điểm a của Điều 6 Nghị định 168/2024/NĐ-CP; với S2 bật, Bằng chứng chứa cả hai provision đó, hoặc nêu rõ vì sao không (chunk nào, cạnh nào thiếu). Ghi vào `## Comments`.
- [ ] `ruff check` sạch.
