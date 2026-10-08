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

**Status:** done (08/10/2026; đóng theo HANDOFF §3, xem `## Comments`)

- [x] `relations.jsonl` chứa Quan hệ tham chiếu cho mọi văn bản đang index (gồm các đơn vị PDF khi đã có từ ticket 17; nếu 17 chưa xong thì các văn bản HTML trước, ghi rõ phạm vi)
- [ ] Chiều ngược hoạt động: từ một hành vi vi phạm trong NĐ 168 (chọn ít nhất ba hành vi) tìm được Điểm trừ điểm tham chiếu tới nó, đối chiếu nguồn và ghi vào `## Comments`
- [ ] Tham chiếu trong nội dung trích dẫn của văn bản sửa đổi phân giải theo provision bị sửa (kiểm trên ít nhất 5 ca của 238/2026 hoặc 184/2025)
- [x] **Chấm mẫu 100 quan hệ** phân tầng theo cách phân giải, do agent đọc nguồn và chấm đúng/sai; đạt ≥95% cho loại đã phân giải; agent còn lại chấm lại cùng mẫu, các ca bất đồng (tối đa 20) gửi chủ dự án duyệt
- [ ] Danh sách tham chiếu có dạng "tại điều/khoản…" mà không sinh Quan hệ (bỏ sót), kèm phân loại nguyên nhân, ghi vào `## Comments`
- [ ] Hai lần dựng cho `relations.jsonl` byte-identical
- [x] `uv run --extra dev pytest` các test mới xanh, `ruff check` sạch

## Comments

### Đồng bộ trạng thái (08/10/2026, Ubuntu)

Ticket đã xong theo HANDOFF §3 (kiến trúc sư kiểm độc lập trên Arch); dòng Status cũ `ready-for-agent` là lỗi thời nên đã đổi. Khi đồng bộ chỉ tích ô mà chính `## Comments` (hoặc tài liệu được dẫn) có bằng chứng; `ruff check .` sạch được kiểm lại ngày 08/10/2026 trên Ubuntu (mã nguồn = HEAD `5b75249`). Đã tích: ô 1 (3.835 `tham_chieu` trên 19 đơn vị, mục "Chấm chéo độc lập"), ô 4 (mẫu chấm chéo độc lập của omp trên artifact cuối: `tham_chieu` 15/15, ngoài corpus 8/8, đích null 8/8), ô 7 (12 test; suite 538 xanh ở ticket 17 wave 1c). Còn trống, không có bằng chứng riêng trong Comments và không chặn việc đóng theo HANDOFF §3: ô 2 (chiều ngược cho ≥3 hành vi NĐ 168 → Điểm trừ điểm; chiều ngược đã chạy ở view `relations_both`, xem ticket 20), ô 3 (≥5 ca tham chiếu trong khối trích dẫn), ô 5 (danh sách tham chiếu bị bỏ sót; hạn chế đã biết: danh sách điểm "điểm b c", HANDOFF §6.8), ô 6 (hai lần dựng byte-identical).

### Phần trích xuất (08/10/2026, opencode) — đã xong, chờ tích hợp build

Module mới `corpus/cross_references.py` + `tests/test_cross_references.py` (12 test),
bảng tên tách số hiệu gốc (`common_names.py`), `build_index_map` từ registry.
Bằng chứng đầy đủ ở REPORT `/tmp/opencode/ticket15-report.md` (số liệu, luật,
miss, chấm mẫu) và bảng chấm `.scratch/p1-corpus/grading-15-crossref-sample.md`
(100/100, omp chấm chéo sau). Tích hợp `relations.jsonl` + chiều ngược chờ báo.

- **Review của kiến trúc sư (08/10/2026) cho phần TRÍCH XUẤT của opencode (chưa commit, chưa đóng ticket):** dựng lại độc lập trên dòng `provisions.jsonl`: 2.628 quan hệ, 2.356 hợp lệ (báo cáo ghi 2.929 vì trích trên văn bản parse đầy đủ, chưa qua bộ lọc ticket 11); 0 `target_id` ngoài tập ID, 0 lệch tiền tố; mẫu chấm tay 37 quan hệ phân tầng gần như đều đúng. **Lỗi thật:** văn bản đích NGẦM ở lời dẫn của Điều: 151 Điều 1 ("Nghị định này quy định chi tiết … Luật Trật tự, an toàn giao thông đường bộ bao gồm:") có 7 Khoản "Điều N về …" là Điều của Luật, bị gán vào chính 151 (2 `target_id` hợp lệ sai: Điều1.Khoản1 → 151:Điều6, Điều1.Khoản4 → 151:Điều35.Khoản5; 5 null note sai). Không phải lỗi nguồn như opencode ghi. **Lưu ý tích hợp:** dòng artifact có `"id": null` làm `extract_cross_references` sập; phải trích trên provision đã giữ sau bộ lọc. Mẫu chấm 100/100 do chính opencode chấm: cần chấm chéo độc lập (omp, ép tầng yếu và kiểm cả văn bản đích). Chốt: 105-Điều6.Khoản3.Điểma ("Điểm a khoản 1 Điều 6" trần) ghi nhận bỏ sót, không làm luật phạm vi tổ tiên mới.

### Chấm chéo độc lập mẫu 100 quan hệ (08/10/2026)

Trong mẫu chấm chéo của omp (xem Comments ticket 16), tầng `tham_chieu`: **15/15 ĐÚNG**; thêm nhóm
"đích ngoài corpus" 8/8 và "đích null có note" 8/8 đúng. Nhóm đích là văn bản `index=false` nhưng phân giải
sang VBHN được kiểm riêng: `72/2025` sửa `36/2024/TT-BGTVT` → đích là provision của `29/VBHN-BXD@2026-06-12`;
tham chiếu Luật `36/2024/QH15` → đích là provision của `55/VBHN-VPQH` — **đúng thiết kế VBHN thay mặt văn bản gốc** (ADR-0002).

Ghi nhận độ phủ: 2.628 quan hệ ở phiên 07/10 → **3.835 `tham_chieu`** sau khi nạp nhóm PDF (văn bản đích nhiều
hơn: 12 đơn vị PDF + 218). Số `target_id` hợp lệ 2.354 → **3.517** (sau khi sửa lỗi phân giải ID mang tiền tố part `#pN`).
