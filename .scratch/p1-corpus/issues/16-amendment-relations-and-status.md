# 16: Quan hệ sửa đổi/bãi bỏ và trạng thái hiệu lực theo provision

**What to build:** Trích Quan hệ **sửa đổi, bổ sung, thay thế, bãi bỏ** ở mức provision từ chỉ thị của các văn bản sửa đổi, rồi suy ra **trạng thái hiệu lực theo provision** để áp ADR-0002 addendum. Không có điều này chatbot sẽ trích dẫn mức phạt đã hết hiệu lực (168 là văn bản người dùng hỏi nhiều nhất).

Ghép địa chỉ đích từ **hai nơi**: tiêu đề Điều của văn bản sửa đổi nêu mục tiêu chung (ví dụ "Điều 1. Sửa đổi, bổ sung một số điểm của khoản 3 Điều 3") và chỉ thị nêu phần còn lại ("Sửa đổi, bổ sung điểm i như sau"); văn bản đích nêu trong tiêu đề hoặc lấy từ registry. Dùng bộ phân tích địa chỉ ticket 14. Đã đo trên 238/2026: 52 chỉ thị trong 21 Điều.

- **Đích trong corpus** có `target_id`; đích ngoài corpus (như 184/2025 sửa NĐ 05/2003 và các Nghị định khác) ghi `target_id = null`.
- **Bổ sung** điều/khoản/điểm mới (ví dụ "Bổ sung khoản 1a vào trước khoản 1"): đích là provision cha hoặc provision liền kề, ghi rõ loại là bổ sung (không có `target_id` cho provision mới chưa tồn tại).
- **Thay thế cụm từ** ("Thay thế cụm từ “…” bằng cụm từ “…”") ở mức provision, giữ đoạn gốc.
- **Bãi bỏ** điểm/khoản/Điều.
- Nội dung trích dẫn của chỉ thị (các node `content` phẳng) **không** được parse thành provision con có ID; provision bị sửa vẫn do chỉ thị mang địa chỉ (ADR-0012).

**Trạng thái** (sinh vào `provisions.jsonl` bởi bước dựng, tất định từ quan hệ): còn hiệu lực; **bị bãi bỏ** (không index); **bị sửa đổi hoặc thay thế** (vẫn index, gắn Quan hệ tới Provision sửa đổi, truy hồi ưu tiên provision mới). Áp cho 4 cặp (candidates.md, mục "Đơn vị index v1"): 168 với 238/2026; 151 với 184/2025 và 236/2026; 65/2024 với 105/2026; 79/2024 với 37/2026. Chunker (ticket 12) không đọc trạng thái; áp ở bước dựng index (ticket 18/19).

**Ghi chú từ cross-review ticket 09 (08/10/2026), cần để ý ở đây:** ticket 09 đã gắn nội dung trích dẫn của chỉ thị sửa đổi vào **provision sâu nhất mở chỉ thị** (khoảng 270 node đổi `parent` từ Khoản sang Điểm, ví dụ 184/2025 Điều 4 Khoản 3: 53 node); đây là cấu trúc đúng cho ticket này. Hai kẽ hở cơ chế chưa có ca thật trên 25 file: (1) `item_open` (Điểm kết thúc ":") không reset khi vùng trích dẫn đóng, chỉ reset ở provision cấu trúc kế tiếp; (2) nhìn trước của luật đoạn nối bỏ qua mọi block thuộc vùng trích dẫn kể cả dòng trông như đầu cấu trúc. Khi duyệt `parent` của node thuộc vùng trích dẫn (đối chiếu chỉ thị với đích), kiểm hai ca này và báo nếu gặp ca thật.

**Đọc trước:** `.scratch/p1-corpus/spec.md`, ADR-0002 (kể cả addendum 05/10/2026), ADR-0012, ADR-0004, ticket 14, `docs/corpus/candidates.md`.

**Blocked by:** 14 (phần trích xuất chỉ thị, bắt đầu được ngay). 11 chỉ chặn **phần tích hợp** vào bộ dựng corpus (sinh `relations.jsonl`, trạng thái vào `provisions.jsonl`); nới cạnh 08/10/2026 với sự đồng ý của chủ dự án. Phần trích xuất là hàm thuần trên provision do parser sinh, ở module mới, **không sửa `registry.py` / `build.py`** cho tới khi 11 xong (ticket 11 đang sửa hai file đó).

**Status:** ready-for-agent

- [ ] Mọi chỉ thị của 238/2026 nhắm vào 168/2024 có `target_id` hợp lệ trong 168, hoặc nằm trong danh sách ngoại lệ giải thích được (bổ sung provision mới, thay thế cụm từ); không còn chỉ thị nào bỏ trống mà không giải thích
- [ ] Tương tự cho 184/2025 và 236/2026 với 151/2024, 105/2026 với 65/2024, 37/2026 với 79/2024 (đối chiếu với `candidates.md`)
- [ ] Trạng thái "bị bãi bỏ" và "bị sửa đổi/thay thế" sinh đúng vào provision bị tác động; provision bị sửa đổi có liên kết tới Provision sửa đổi tương ứng
- [ ] Đích ngoài corpus ghi `target_id = null` và không làm đổi trạng thái provision nào trong corpus
- [ ] **Chấm mẫu 100 quan hệ** (phân tầng theo loại chỉ thị) do agent đọc nguồn và chấm đúng/sai; đạt ≥95%; agent còn lại chấm lại cùng mẫu, các ca bất đồng (tối đa 20) gửi chủ dự án duyệt
- [ ] Test hồi quy trên chuỗi thật cho từng dạng chỉ thị (sửa đổi, bổ sung, thay thế cụm từ, bãi bỏ, tiêu đề Điều nêu mục tiêu + chỉ thị nêu phần còn lại)
- [ ] `relations.jsonl` là đầu ra dựng tất định (hai lần dựng byte-identical), không sửa tay
- [ ] `uv run --extra dev pytest` các test mới xanh, `ruff check` sạch; chạy nhẹ trên Ubuntu

## Comments
