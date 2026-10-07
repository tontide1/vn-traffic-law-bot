# 15: Quan hệ tham chiếu chéo trong `relations.jsonl`

**What to build:** Trích **Tham chiếu chéo** (Quan hệ kiểu `tham_chiếu`, mức provision) cho mọi văn bản đang index, ghi vào `relations.jsonl` (đầu ra dựng tất định, không sửa tay), kèm **chiều ngược** dựng khi nạp (không lưu thêm). Dùng bộ phân tích địa chỉ ở ticket 14. Mục đích: cho phép mở rộng bằng chứng theo tham chiếu (S2) và câu hỏi hai vế như phạt và trừ điểm, vì Điểm trừ điểm của NĐ 168 (như `Điều6.Khoản16.Điểmb`) chỉ **liệt kê tham chiếu** tới các hành vi mà không nêu hành vi.

Mỗi dòng gồm: loại, provision nguồn, vị trí đoạn trong text nguồn, `target_id` hoặc `null`, văn bản đích, đoạn text gốc, cách phân giải (tương đối, cùng văn bản, tường minh, tên thường gọi, không phân giải được). Danh sách và khoảng tách thành từng đích nguyên tử. Tham chiếu ngoài corpus ghi `target_id = null` và không dùng để mở rộng bằng chứng.

Đặc biệt: tham chiếu **nằm trong nội dung trích dẫn của văn bản sửa đổi** ("khoản 2 Điều này" trong chỉ thị "… như sau: “b) …”) phân giải theo **provision bị sửa** (do ticket 16 xác định), không theo văn bản sửa đổi. Đó là lý do ticket này đứng sau 16.

Không dùng LLM để trích (ADR-0004). Độ chính xác đo bằng **mẫu chấm tay**, không bằng unit test.

**Ghi chú từ review ticket 14 (07/10/2026), phải xử lý ở đây khi đã có registry (ticket 11):**

- Bảng tên thường gọi của ticket 14 đang cứng ID văn bản đang index kèm ngày VBHN (nguồn của một lỗi đã gặp: `49/VBHN-VPQH@2026-03` thay vì `@2026-03-17`). Tách lại: bảng chỉ ánh xạ **tên → số hiệu gốc**; ID văn bản được index (VBHN kèm ngày) lấy từ **registry**, không cứng trong code.
- Số hiệu **tường minh của Luật gốc** ("Điều 5 Luật số 36/2024/QH15") hiện không được ánh xạ sang VBHN đang index nên ra `target_id = null`. Áp ánh xạ gốc → văn bản đang index từ registry (ADR-0002) trước khi ghi `target_id`; trích dẫn vẫn hiển thị số hiệu gốc.

**Đọc trước:** `.scratch/p1-corpus/spec.md`, ADR-0004, ADR-0002, ticket 14, ticket 16 (sau khi xong).

**Blocked by:** 11, 14, 16.

**Status:** ready-for-agent

- [ ] `relations.jsonl` chứa Quan hệ tham chiếu cho mọi văn bản đang index (gồm các đơn vị PDF khi đã có từ ticket 17; nếu 17 chưa xong thì các văn bản HTML trước, ghi rõ phạm vi)
- [ ] Chiều ngược hoạt động: từ một hành vi vi phạm trong NĐ 168 (chọn ít nhất ba hành vi) tìm được Điểm trừ điểm tham chiếu tới nó, đối chiếu nguồn và ghi vào `## Comments`
- [ ] Tham chiếu trong nội dung trích dẫn của văn bản sửa đổi phân giải theo provision bị sửa (kiểm trên ít nhất 5 ca của 238/2026 hoặc 184/2025)
- [ ] **Chấm mẫu 100 quan hệ** phân tầng theo cách phân giải, do agent đọc nguồn và chấm đúng/sai; đạt ≥95% cho loại đã phân giải; agent còn lại chấm lại cùng mẫu, các ca bất đồng (tối đa 20) gửi chủ dự án duyệt
- [ ] Danh sách tham chiếu có dạng "tại điều/khoản…" mà không sinh Quan hệ (bỏ sót), kèm phân loại nguyên nhân, ghi vào `## Comments`
- [ ] Hai lần dựng cho `relations.jsonl` byte-identical
- [ ] `uv run --extra dev pytest` các test mới xanh, `ruff check` sạch

## Comments
