# 18: Index BM25 trên chunk, áp trạng thái hiệu lực

**What to build:** Dựng index BM25 từ chunk của **toàn corpus** và cho phép tìm kiếm, để chạy được dòng **B0** của bảng ablation (PLAN). Dùng BM25 tự viết thuần stdlib (ADR-0014) và tokenizer pháp lý hiện có (giữ nguyên số hiệu và địa chỉ pháp lý); bigram do engine sinh. Index chạy in-process (ADR-0005), không cần PG hay Qdrant.

Áp **trạng thái hiệu lực** ở bước dựng index (ADR-0002 addendum): provision **bị bãi bỏ** không index; provision bị sửa đổi hoặc thay thế vẫn index, kèm Quan hệ tới Provision sửa đổi và retrieval ưu tiên provision mới (ticket 16 sinh trạng thái). Chunk của văn bản `index=false` không vào index. Index là sản phẩm dựng được, không commit; thư mục index đi vào artifact dựng sẵn của ADR-0008.

Cân nhắc tải: kiểm thời gian dựng và dung lượng trên toàn corpus, ghi lại; nếu `BM25` hiện tại không đủ nhanh cho truy vấn (quét mọi chunk), chỉ ghi nhận và đề xuất, không tối ưu sớm ở ticket này.

**Đọc trước:** `.scratch/p1-corpus/spec.md`, ADR-0014, ADR-0002 (addendum), ADR-0016, `tests/test_bm25.py` và `tests/test_tokenizer.py` (tiền lệ).

**Blocked by:** 16, 17.

**Status:** ready-for-agent

- [ ] Dựng index từ chunk của đủ 19 đơn vị; số tài liệu trong index bằng số chunk của các đơn vị `index=true` trừ chunk thuộc provision bị bãi bỏ
- [ ] Provision bị bãi bỏ **không** xuất hiện trong kết quả (test trên một cặp thật, ví dụ một điểm của 168 bị 238/2026 bãi bỏ); provision bị sửa đổi vẫn tìm thấy và kèm liên kết tới provision mới
- [ ] Test xếp hạng trên fixture nhỏ theo tiền lệ `test_bm25`; truy vấn bằng số hiệu văn bản (ví dụ "168/2024/NĐ-CP") ưu tiên chunk của văn bản đó trong corpus nhiều văn bản. **Tra theo địa chỉ pháp lý không phải việc của BM25** (S1, ADR-0004): ở ticket 10 đã đo "Điều 6 Nghị định 168/2024/NĐ-CP" trả các chunk chỉ *tham chiếu* Điều 6 trong thân chứ không phải Điều 6; ghi lại thực đo, không đặt làm tiêu chí
- [ ] Truy vấn thử trên toàn corpus: ít nhất 10 câu hỏi do agent chọn (đa dạng văn bản, kể cả Luật VBHN và Thông tư PDF) trả về chunk đúng trong top 5, đối chiếu nguồn và ghi vào `## Comments`
- [ ] Thời gian dựng index và dung lượng trên toàn corpus ghi vào `## Comments`; chạy đủ trên máy Arch vì cần chunk của 19 đơn vị
- [ ] Hai lần dựng cho cùng thứ hạng với cùng truy vấn (tất định); `ruff check` sạch

## Comments
