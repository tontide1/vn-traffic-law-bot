# 07: Sửa Tra theo địa chỉ cho văn bản có ID mang hậu tố `#pN`

**What to build:** Một câu hỏi nêu địa chỉ pháp lý trên văn bản có ID provision mang hậu tố `#pN` hiện **không phân giải được** (kết quả `provision_khong_co`), nên mọi địa chỉ trên VBHN 58 và 51/2024 bị hụt. Đã kiểm trên Bản corpus chốt (08/10/2026): 947 provision có hậu tố này (943 thuộc `58/VBHN-BXD@2026-07-02#p1`, 4 thuộc `51/2024/TT-BGTVT#p1`; gồm 80 Điều, 365 Khoản, 502 Điểm), và không có địa chỉ nào trùng nhau giữa các phần. Sửa ở ranh giới dùng chung của bước Tra theo địa chỉ để mọi nơi gọi nó đều được sửa, không vá riêng từng đường gọi.

Ca hồi quy đã biết: dòng 49 của dev set template (gold `58/VBHN-BXD@2026-07-02#p1:Điều4.Khoản4.Điểmc`). Tác động lên số đo hiện có rất nhỏ (chỉ câu này bị ảnh hưởng; gold nháp và `llm-addr` có 0 câu), nhưng trong sản phẩm lỗi chặn mọi địa chỉ trên hai văn bản trên.

**Đọc trước:** [spec](../spec.md) (mục Tra theo địa chỉ; Problem Statement), ADR-0004 (addendum địa chỉ pháp lý), ADR-0012, `CONTEXT.md` (Địa chỉ pháp lý, Tra theo địa chỉ).

**Chạy trên:** Ubuntu cho test hồi quy, quét 947 ID và đếm số câu phân giải được (không cần GPU hay Qdrant; chỉ chạy test nhắm đích); Arch cho bảng metric trước/sau, vì biến thể S1 hiện có đi qua b2s1 → dense.

**Blocked by:** 01 (Chuyển phép ghép truy hồi từ script đo vào thư viện; cần ghim parity trước để thấy riêng tác động của lỗi này).

**Status:** ready-for-agent

- [ ] Test hồi quy **đỏ trước khi sửa, xanh sau khi sửa**: câu thứ 49 của dev set template được phân giải về đúng `58/VBHN-BXD@2026-07-02#p1:Điều4.Khoản4.Điểmc`.
- [ ] Quét toàn bộ trên Bản corpus chốt: với mỗi trong 947 provision có hậu tố `#pN`, câu nêu số hiệu văn bản và địa chỉ pháp lý của nó phân giải về đúng ID đó; số provision tra được tăng đúng 947 so với trước.
- [ ] Không đổi gì với văn bản không có `#pN`: các test tra theo địa chỉ hiện có (kể cả 13 câu gold nháp thật, thứ tự lý do, địa chỉ không tồn tại trả rỗng, câu chỉ nêu văn bản không có ứng viên) giữ nguyên xanh **không sửa test**.
- [ ] Ubuntu: số câu phân giải được trước/sau trên dev set hợp nhất (127 câu) và `llm-addr` (14 câu), đếm trực tiếp từ bước Tra theo địa chỉ (không cần dense); kỳ vọng chỉ câu 49 đổi.
- [ ] Arch: bảng metric trước/sau trong `## Comments` cho b2 và b2s1 (biến thể S1 hiện có) trên cùng hai bộ; kỳ vọng chỉ câu 49 đổi, nếu khác thì giải thích.
- [ ] `ruff check` sạch.
