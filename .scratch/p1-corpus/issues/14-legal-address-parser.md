# 14: Bộ phân tích địa chỉ pháp lý trong văn bản (prefactor dùng chung)

**What to build:** Một mô-đun nhận **một đoạn text của provision** (kèm vị trí hiện tại: văn bản, Điều, Khoản, Điểm) và trả về danh sách **đích nguyên tử**, dùng chung cho ticket 15 (tham chiếu chéo) và 16 (sửa đổi/bãi bỏ). Tất định, không dùng LLM (ADR-0004). Phải xử lý:

- Tham chiếu **tương đối** ("khoản 1", "điểm b" không nêu Điều → phân giải theo vị trí hiện tại).
- "**… này**" ("Điều này", "khoản này", "Nghị định này", "Thông tư này") → cùng văn bản.
- **Số hiệu tường minh** ("Điều 5 Nghị định số 168/2024/NĐ-CP") → tra trong corpus.
- **Tên thường gọi** ("Luật Trật tự, an toàn giao thông đường bộ" → 36/2024/QH15 → VBHN hiện hành) qua bảng viết tay trong git, ánh xạ sang văn bản đang index. Bảng này cũng sẽ được analyzer dùng ở P4 (ADR-0004), nên giữ gọn, một tên có thể ứng với nhiều văn bản.
- **Danh sách và khoảng**: "điểm a, điểm b, điểm c khoản 1", "từ điểm a đến điểm e", "khoản 1 và khoản 2", cùng danh sách nhiều cấp như `Điều6.Khoản16.Điểma` của NĐ 168 ("điểm h, điểm i khoản 3; điểm a, điểm b, điểm c, điểm d, điểm đ, điểm g khoản 4; … Điều này") → tách thành từng đích nguyên tử, giữ đoạn text gốc và vị trí đoạn trong text nguồn.
- Đích **không phân giải được** hoặc **ngoài corpus** (ví dụ Luật Xử lý vi phạm hành chính): trả về `target_id = null` kèm đoạn gốc, **không loại bỏ** (để đo bỏ sót).
- Ghi lại **cách phân giải** của mỗi đích: tương đối, cùng văn bản, tường minh, tên thường gọi, không phân giải được.

Đây là prefactor, không phải lát cắt đầy đủ; kiểm xác được độc lập bằng test trên chuỗi thật.

**Đọc trước:** `.scratch/p1-corpus/spec.md` (mục Quan hệ), ADR-0004, ADR-0012, `CONTEXT.md` (Địa chỉ pháp lý, Tham chiếu chéo).

**Blocked by:** None (can start immediately). Cạnh với 09 đã được nới (chủ dự án duyệt 07/10/2026): ticket này chỉ cần chữ và ID provision, mà 09 giữ nguyên (ID không đổi, ADR-0012); 09 chỉ đổi `parent` của đoạn nối và gắn tiêu đề Chương/Mục, thứ bộ phân tích địa chỉ không đọc. Chạy song song với 09; nếu 09 làm thay đổi chữ provision thì đối chiếu lại test.

**Status:** ready-for-agent

- [ ] Test trên **chuỗi thật** lấy từ NĐ 168, 151, 336 cho từng dạng ở trên (tương đối, "này", tường minh, tên thường gọi, danh sách, khoảng, danh sách nhiều cấp như Khoản 16 Điều 6 NĐ 168), kèm đáp án đúng do agent đối chiếu với nguồn
- [ ] Danh sách nhiều cấp của `Điều6.Khoản16.Điểma` tách đủ thành từng đích nguyên tử (đếm và đối chiếu với nguồn)
- [ ] Đích trỏ ngoài corpus và đích không phân giải được vẫn được trả về với `target_id = null`
- [ ] Bảng tên thường gọi viết tay trong git, có ít nhất các Luật 35/2024/QH15 và 36/2024/QH15 (ánh xạ sang VBHN hiện hành) cùng các Nghị định/Thông tư trong corpus; có test cho ánh xạ một tên ứng với nhiều văn bản
- [ ] Số liệu chạy trên toàn bộ văn bản 168, 151, 336: số lượt khớp, số đích nguyên tử, số không phân giải được, ghi vào `## Comments` (kèm danh sách mẫu các lượt "tại điều/khoản…" không sinh đích để đo bỏ sót)
- [ ] Không phụ thuộc `relations.jsonl` hay chunk (độc lập, chạy được trên provision do parser hiện có sinh ra; chữ và ID không đổi khi 09 sửa parser)
- [ ] `uv run --extra dev pytest` các test mới xanh, `ruff check` sạch; chạy nhẹ trên Ubuntu

## Comments
