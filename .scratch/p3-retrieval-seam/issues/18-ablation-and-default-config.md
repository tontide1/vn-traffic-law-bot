# 18: Đo ablation theo ADR-0019 và chốt cấu hình mặc định

**What to build:** Chạy bảng ablation RQ1/RQ2 trên **dev set** ở **cùng N chunk** cho mọi biến thể, rồi chốt cấu hình mặc định của sản phẩm theo quy tắc đã đăng ký (ADR-0019). Gồm:

1. **Đăng ký trước:** quy tắc bật (ADR-0019, ba điều kiện), lưới tune S2 (m ∈ {1, 2, 3} × e ∈ {2, 3, 5}) và tầng câu hỏi mà mỗi bước nhắm tới (S1: câu nêu địa chỉ; S2: L3; S3b: 0-hit) **đã nằm trong ADR-0019 và spec**. Mốc đăng ký trước là **commit chứa ADR-0018, ADR-0019 và spec** (kiến trúc sư commit bằng pathspec, HANDOFF §8, không agent nào commit); commit này phải có **trước** khi chạy bất kỳ phép đo hybrid nào của ticket 12, 15, 16, vì ADR-0019 đòi đăng ký trước khi có số hybrid của các bước. Ticket này chỉ bổ sung danh sách Biến thể có tên (tên, bước, tham số, trần các bước, N, hạn mức Câu hỏi con) thành một tài liệu riêng, **không được định hình bởi số đo từ ticket 12, 15, 16**; agent soạn rồi **dừng** để kiến trúc sư commit trước khi chạy đo.
2. **Đo:** bảng B0, B1, B2, R1 (R2 khi có trọng số, chưa có thì ghi "chưa đo"), S1, S2, S3a, S3b theo từng tầng dev set, mỗi hàng kèm khoảng tin cậy 95% của hiệu so với bước liền trước (paired bootstrap), độ trễ p50/p95 và chi phí; hàng R1 lấy số đo của ticket 12.
3. **Tune** lưới nhỏ trên dev set (không dùng gold, ADR-0009), chọn **một** cấu hình cho mỗi bước.
4. **Chốt mặc định:** bước nào qua quy tắc thì bật; kết quả âm vẫn nằm trong bảng và được báo cáo; S2 đóng băng thành kết quả âm của RQ1 nếu ở hybrid không tăng có ý nghĩa ở L3; S3a bật theo test tất định của ticket 14 (ADR-0019).

**Không chạy gold chính thức** (gold còn nháp chờ chủ dự án duyệt): ghi cấu hình đã chọn để chạy gold **một lần** sau khi duyệt.

**Đọc trước:** [spec](../spec.md) (toàn bộ; đặc biệt Ngân sách bằng chứng, S2, S3b, Further Notes), ADR-0009, ADR-0018, ADR-0019, PLAN.md (bảng ablation, thứ tự cắt), HANDOFF §4 và §8.

**Chạy trên:** Arch (dense, rerank, đo hybrid). Tài liệu đăng ký viết được ở bất cứ máy nào.

**Blocked by:** 05 (Tầng dev set câu ghép), 06 (Tầng dev set LLM), 09 (Dense và RRF), 12 (Rerank), 13 (Tra theo địa chỉ mức chunk), 14 (Hiệu lực S3a), 15 (Mở rộng tham chiếu S2), 16 (Chuẩn hoá truy vấn), 17 (Câu hỏi con). Nếu 15 hoặc 16 bị cắt theo thứ tự cắt của PLAN thì bỏ khỏi danh sách này và ghi hàng tương ứng là "chưa đo".

**Status:** ready-for-agent

- [ ] Hash commit mốc đăng ký trước (chứa ADR-0018, ADR-0019 và spec) và hash commit của danh sách Biến thể có tên được ghi trong `## Comments`; cả hai **có trước** lần chạy đo đầu tiên của ticket này, và quy tắc, lưới, tầng nhắm tới không đổi sau khi thấy số.
- [ ] Bảng ablation trên dev set ở cùng N cho mọi hàng khả dụng, **theo tầng** (L1, L2, L3, llm, llm-addr, câu ghép, đời thường/0-hit), mỗi hàng có mã Bản corpus, tên Biến thể, mã băm cấu hình, khoảng tin cậy 95%, độ trễ p50/p95 và chi phí.
- [ ] Hàng R1 dùng số đo của ticket 12 (đơn vị mới, text chunk, pool đúng; không đo lại khi cấu hình và Bản corpus không đổi), chỉ bổ sung các tầng mới của ticket 05 và 06 bằng cùng cấu hình; so với kết quả "làm hại" cũ.
- [ ] Mỗi bước có kết luận theo đúng ba điều kiện ADR-0019, kèm số liệu: bật hoặc tắt; kết quả âm được giữ trong bảng.
- [ ] Cấu hình mặc định của sản phẩm là Biến thể gồm đúng các bước đã qua quy tắc; test kiểm cấu hình mặc định không bật bước nào chưa qua (đăng ký liệt kê các bước đã qua).
- [ ] Giới hạn ghi rõ trong báo cáo: S3b không lọc theo nhãn cấu trúc; cỡ mẫu từng tầng (S1 13 câu gold nháp, 0-hit, tầng mới của ticket 05 và 06) và việc không nới quy tắc; S2 đo ở dense lần đầu; gold chưa chạy.
- [ ] Cấu hình đã chọn và lệnh chạy gold một lần được ghi để dùng khi chủ dự án duyệt gold.
- [ ] Mọi bảng tái lập được từ Bản corpus, cấu hình và bộ câu hỏi; lệnh chạy ghi trong `## Comments`.

## Comments

- **14/10/2026 — cấu hình mặc định đã được chủ dự án chốt: xem ADR-0020** (`docs/adr/0020-default-config-and-gpu-profile.md`). Mặc định sản phẩm là `b2s1s3a` (hybrid + S1 + S3a, không rerank); rerank R1 là tuỳ chọn của profile `gpu` (`r1s3a`). Vì vậy ticket 18 **chỉ còn xác nhận số + bảng ablation**, không còn phải chốt mặc định; S1 vẫn phải qua quy tắc ADR-0019 trên tầng câu nêu địa chỉ, nếu không thì quyết định mặc định được mở lại.
