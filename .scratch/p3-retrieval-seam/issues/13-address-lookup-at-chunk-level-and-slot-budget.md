# 13: Tra theo địa chỉ mức chunk và phân bổ ô cho các bước cấu trúc

**What to build:** Tra theo địa chỉ (S1) hiện chỉ đưa **ID provision** lên đầu (một ô mỗi provision), trong khi Bằng chứng là chunk; địa chỉ mức Điều kéo cả cây con (trung bình 6,7 chunk, p90 13, tối đa 75), đúng lỗi từng làm S1-first hại (R@5 0,786 → 0,357, p = 0,016). Đưa S1 vào bộ truy hồi ở **mức chunk**, dưới Ngân sách bằng chứng N:

- Địa chỉ do **code** nhận diện từ câu thô; chỉ khi câu thô không cho ứng viên **và** có cờ lịch sử hội thoại mới thử thêm câu viết lại (ADR-0004, addendum).
- Địa chỉ mức Điểm hoặc Khoản → chunk chứa nó. Mức Điều → top-c chunk (khởi đầu c = 3) của nhánh theo điểm **BM25** của câu hỏi, không lấy cả Điều. BM25 (không dùng dense) để chạy được cả ở profile `cpu` và ở chế độ hạn chế. Tổng chunk S1 ≤ trần S1 (khởi đầu 4).
- Câu **chỉ nêu văn bản** (không nêu Điều): không sinh ứng viên; ưu tiên (phân hoạch ổn định) chunk thuộc văn bản đó trong danh sách hybrid, **sau rerank**, không thêm chunk.
- Địa chỉ **không kèm số hiệu**: không tra ở v1 (ADR-0004, addendum); vết ghi `resolution` và cả các chuỗi giống địa chỉ mà parser không bắt được, để đo nhu cầu thật.
- Địa chỉ trỏ provision đã bị bãi bỏ: không có chunk (chunk bãi bỏ không nằm trong index); Ghi chú là việc của ticket 14.
- **Phân bổ ô dùng chung:** các bước cấu trúc **thay chỗ** ứng viên điểm thấp nhất, không cộng thêm; tổng ô cấu trúc ≤ ⌊N/2⌋; ưu tiên S1 > S3a > S2; ô một bước không lấp được thì trả lại ứng viên kế tiếp nên danh sách luôn đủ N khi còn ứng viên (ADR-0018). S3a và S2 ở ticket 14, 15 cắm vào cùng bộ phân bổ. Chunk S1 chọn không bị rerank chấm lại.

Giới hạn đã biết, **không sửa ở ticket này**: địa chỉ dạng danh sách điểm ("điểm b c") hiện chỉ lấy Điểm b (HANDOFF §6.8); ghi số câu bị ảnh hưởng nếu gặp.

**Đọc trước:** [spec](../spec.md) (mục Tra theo địa chỉ; Ngân sách bằng chứng và phân bổ ô; Thứ tự các bước), ADR-0004 (các addendum 08/10/2026), ADR-0018, ADR-0019, `CONTEXT.md` (Tra theo địa chỉ, Ngân sách bằng chứng).

**Chạy trên:** Ubuntu (fixture, dense tắt); chỉ chạy test nhắm đích. Không cần Arch.

**Blocked by:** 07 (Sửa Tra theo địa chỉ cho ID `#pN`), 12 (Rerank trong bộ truy hồi; kiểm thứ tự "cấu trúc chạy sau rerank").

**Status:** ready-for-agent

- [ ] Mở rộng fixture của ticket 08 (không dựng fixture riêng): thêm một Điều tách thành nhiều hơn c chunk (ví dụ theo loại xe) và một địa chỉ trên văn bản có ID `#pN`.
- [ ] Địa chỉ mức Điểm/Khoản cho đúng chunk chứa nó; mức Điều cho đúng c chunk có điểm BM25 cao nhất của nhánh (test với Điều có hơn c chunk: đúng c, và chọn theo điểm BM25 chứ không theo thứ tự trong văn bản); tổng S1 ≤ trần.
- [ ] Bằng chứng vẫn đúng N chunk; hybrid giữ ít nhất N − ⌊N/2⌋ ô; tổng ô cấu trúc ≤ ⌊N/2⌋; ô S1 không lấp được trả cho ứng viên kế tiếp (test với địa chỉ trỏ ít chunk hơn trần).
- [ ] Câu chỉ nêu văn bản: không thêm chunk; chunk thuộc văn bản đó được đẩy lên bằng phân hoạch ổn định (thứ tự tương đối trong từng nhóm giữ nguyên); xảy ra **sau** rerank.
- [ ] Câu không nêu địa chỉ cho kết quả **y hệt** biến thể không có S1 (test).
- [ ] Địa chỉ không kèm số hiệu không sinh ứng viên; vết có `resolution` và các chuỗi giống địa chỉ mà parser bỏ sót.
- [ ] Địa chỉ phân giải từ câu thô; câu viết lại chỉ được thử khi câu thô không cho ứng viên **và** cờ lịch sử bật (test hai nhánh: có/không lịch sử).
- [ ] Chunk S1 không bị rerank chấm lại; S1 vẫn chạy khi dense tắt (chế độ hạn chế, ticket 11).
- [ ] Hồi quy: ca dòng 49 của dev set template (VBHN 58, `#pN`) cho chunk đúng ở cấp bộ truy hồi; bộ test tra theo địa chỉ hiện có giữ nguyên xanh, **không sửa**.
- [ ] Chạy trên dữ liệu thật, dense tắt (BM25 + S1, Ubuntu) với các câu **có địa chỉ của dev set** (39 câu L1 của dev set template và 7 câu `L1/llm-addr`; 7 câu `L2/llm-addr` chỉ nêu văn bản cho nhánh "chỉ nêu văn bản"): ghi vào `## Comments` số chunk S1 mỗi câu, ca nào chạm trần, ca Điều nhiều chunk. **Không đọc output của gold set để chọn c hay trần S1** (ADR-0009: c và trần tune trên dev ở ticket 18). Đây là kiểm sanity, **không phải số đo ablation**.
- [ ] `ruff check` sạch.
