# 14: Hiệu lực (S3a): Ghi chú hiệu lực và chunk sửa đổi

**What to build:** Trạng thái hiệu lực và `via` hiện chỉ được ghi vào chunk, không code nào dùng; 38 provision bị bãi bỏ vẫn trả được qua Tra theo địa chỉ mà không có ghi chú gì. Thêm bước **Hiệu lực (S3a)** để người dùng không bị dẫn tới quy định đã hết hiệu lực hoặc đã bị sửa mà không biết:

- **Bị sửa đổi, có văn bản sửa đổi riêng trong index** (nhóm "G2", 209 chunk `bi_sua_doi`): chunk của provision sửa đổi được đặt **ngay trước** chunk cũ (tối đa 2 ô, trần S3a, thay chỗ ứng viên thấp nhất), kèm Ghi chú "đã bị sửa đổi bởi …".
- **Bị sửa đổi, nội dung sửa nằm trong chính bản hợp nhất** (nhóm "G1", 209 chunk, `via` trong bản hợp nhất): chỉ Ghi chú, không thêm chunk. Quy tắc này dựa trên giả định của ticket 03; nếu 03 kết luận khác thì theo kết luận đã chốt.
- **Provision bị bãi bỏ** (38 provision): địa chỉ trỏ tới nó cho Ghi chú "đã bị bãi bỏ bởi …" và không có chunk.
- **Hiệu lực tương lai** (khoảng 6 dòng ở Bản corpus chốt, trạng thái còn "còn hiệu lực" nhưng chỉ có hiệu lực từ 2027–2029): bảng viết tay có nguồn trong git; chunk thuộc bảng kèm Ghi chú "có hiệu lực từ <ngày>" khi ngày đó sau hôm nay. "Hôm nay" là tham số để test tất định.

**Ghi chú hiệu lực** là dữ liệu có cấu trúc do **code** sinh (loại ghi chú, provision liên quan, provision hoặc văn bản nguồn, ngày), không do LLM; đi kèm Bằng chứng; **không chiếm ô** trong N. S3a được kiểm bằng test tất định chứ không bằng Recall (ADR-0019).

**Đọc trước:** [spec](../spec.md) (mục Hiệu lực và Ghi chú hiệu lực; Testing Decisions), ADR-0002, ADR-0018, ADR-0019, `CONTEXT.md` (Ghi chú hiệu lực, Trạng thái hiệu lực, Provision sửa đổi), kết luận của ticket 03 (nhóm G1 giữ "chỉ Ghi chú"; đề xuất phân biệt sửa đổi trực tiếp và gián tiếp, stub "(Được bãi bỏ)", và danh sách dò hiệu lực tương lai ở mục D2 làm điểm xuất phát cho bảng).

**Chạy trên:** Ubuntu (fixture và Bản corpus chốt đều nhẹ); chỉ chạy test nhắm đích.

**Blocked by:** 03 (Kiểm mẫu giả định bản hợp nhất), 13 (Tra theo địa chỉ mức chunk và phân bổ ô).

**Status:** ready-for-agent

- [ ] Mở rộng fixture dùng chung (không dựng riêng) với: provision bãi bỏ, provision bị sửa đổi có văn bản sửa đổi riêng, provision có `via` nằm trong bản hợp nhất, chunk thuộc bảng hiệu lực tương lai.
- [ ] Chunk bị sửa đổi mà văn bản sửa đổi riêng nằm trong index: chunk sửa đổi nằm ngay trước + Ghi chú; tổng ô S3a ≤ 2; thay chỗ ứng viên thấp nhất; Bằng chứng vẫn đúng N.
- [ ] Chunk có `via` nằm trong bản hợp nhất: chỉ có Ghi chú, không thêm chunk.
- [ ] Ghi chú phân biệt sửa đổi **trực tiếp** (provision hoặc provision con trong thân chunk có `via` riêng) và **gián tiếp** (chỉ thừa hưởng `bi_sua_doi` từ cha; khoảng 70/418 chunk, ví dụ `41/VBHN-BCA@2025-09-11:Điều3.Khoản1`); ghi gián tiếp không khẳng định chính chunk bị sửa và không làm chunk sửa đổi được đặt lên trước (kết luận ticket 03).
- [ ] Địa chỉ trỏ provision bị bãi bỏ: không chunk, có Ghi chú nêu provision hoặc văn bản bãi bỏ. Trên Bản corpus chốt cả 38 provision bãi bỏ đều sinh Ghi chú khi được tra.
- [ ] Bảng hiệu lực tương lai nằm trong git, mỗi dòng có nguồn (ID provision và câu nêu ngày); test kiểm ID tồn tại và câu nêu ngày có trong chữ nguồn; chunk thuộc bảng có Ghi chú ngày khi ngày > "hôm nay", và **không** có khi ngày đã qua.
- [ ] Ghi chú là dữ liệu có cấu trúc, không chiếm ô N, đi kèm Bằng chứng (test).
- [ ] Ưu tiên S1 > S3a > S2 và tổng cấu trúc ≤ ⌊N/2⌋ dùng chung bộ phân bổ ở ticket 13 (test kết hợp S1 và S3a).
- [ ] Chạy trên dữ liệu thật và đọc output: liệt kê vào `## Comments` ba ví dụ thật cho mỗi loại Ghi chú (sửa đổi, bãi bỏ, hiệu lực tương lai) kèm chunk và Ghi chú sinh ra. Mặc định bước bật theo test tất định (ADR-0019), chốt ở ticket 18.
- [ ] `ruff check` sạch.
