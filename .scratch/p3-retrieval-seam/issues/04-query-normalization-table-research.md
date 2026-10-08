# 04: Bảng chuẩn hoá truy vấn có nguồn (nghiên cứu)

**What to build:** Đề xuất bảng tất định ánh xạ viết tắt hoặc từ đời thường sang cụm luật, để bước Chuẩn hoá truy vấn (ticket 16) **thêm** cụm luật vào cuối câu hỏi mà không viết lại câu (ADR-0004, addendum 08/10/2026). Phạm vi:

- viết tắt (GPLX, CSGT, …);
- 4 cụm 0-hit ở gold nháp: "vượt đèn đỏ", "phạt nguội", "cà vẹt", "bấm còi";
- từ loại xe đời thường ("xe máy", …).

Mỗi dòng ghi nguồn là ID provision chứa cụm luật. Điểm xuất phát đã đo (audit từ vựng trên đủ 19 đơn vị, Comments ticket P1-17 mục "Mốc (7)"): còn đúng 4 cụm 0 hit ("vượt đèn đỏ", "phạt nguội", "cà vẹt", "bấm còi"); "xe tải" và "xe đạp điện" đã hết 0 hit ("xe đạp điện" có 2 chunk nguồn: `151/2024` Điều 4 Khoản 3 và `55/VBHN` Điều 34 Khoản 2); viết tắt GPLX có 0 lần trong 3.199 chunk trong khi "giấy phép lái xe" có 1.341 lần; câu đời thường ngắn có thể thắng câu viết lại dài nên cụm nối thêm phải ngắn. Vì nghĩa pháp lý có rủi ro (ví dụ "xe máy" ứng với xe mô tô và xe gắn máy nhưng **không** ứng với xe máy chuyên dùng; "xe đạp điện" thuộc loại xe nào), chủ dự án **duyệt từng dòng**. Ticket chỉ đề xuất và kiểm, **chưa nối vào truy hồi**.

**Đọc trước:** [spec](../spec.md) (mục Chuẩn hoá truy vấn; Rủi ro số 6), ADR-0004 (addendum chuẩn hoá truy vấn và loại phương tiện), ADR-0009, `CONTEXT.md` (Loại phương tiện, Chuẩn hoá truy vấn), Comments ticket P1-17 mục "Mốc (7)" và `.scratch/p1-corpus/lexical-audit-16-html.md` (bản 16 văn bản HTML, phương pháp đo).

**Chạy trên:** Ubuntu. Nếu dùng subagent từ Claude Code thì chỉ `haiku` với `effort: high` (CLAUDE.md).

**Blocked by:** None (can start immediately).

**Status:** done (08/10/2026; bảng ở trạng thái `đề xuất`, chờ chủ dự án duyệt từng dòng)

- [x] Bảng gồm ba nhóm trên; mỗi dòng có cụm gốc, cụm luật, ít nhất một ID provision nguồn tồn tại trong Bản corpus chốt và không bị bãi bỏ, ghi chú, và trạng thái duyệt (`đề xuất` / `đã duyệt`).
- [x] Test (không cần GPU): với mọi dòng, cụm luật xuất hiện nguyên văn (không phân biệt hoa thường) trong chữ của provision nguồn; ID nguồn tồn tại và còn hiệu lực.
- [x] Mọi dòng mơ hồ về nghĩa pháp lý được gom thành danh sách riêng, mỗi dòng nêu các phương án và hệ quả nếu chọn sai. **Không tự duyệt**: dòng chưa được chủ dự án duyệt không có hiệu lực ở ticket 16.
- [x] Kiểm nhanh bằng BM25 (tham khảo, không phải số đo chính thức): với mỗi dòng nhóm 4 cụm 0-hit, câu tự soạn có nối cụm luật có đưa provision nguồn vào top-10 hay không; ghi cả dòng không giúp được. **Không dùng gold nháp để chọn hay chỉnh dòng** (ADR-0009).
- [x] Kiến trúc sư kiểm độc lập ngẫu nhiên một số dòng (cụm luật có thật trong provision nguồn, nghĩa đúng) trước khi trình chủ dự án duyệt.

## Comments

### Kết quả (haiku, 2026-10-08)

**Bảng** `docs/corpus/query_normalization.toml`: 11 dòng, tất cả `status = "đề xuất"`, Bản corpus `2026-10-08@bfc575b04422`.
- `viet_tat` (2): `gplx` → "giấy phép lái xe"; `csgt` → "cảnh sát giao thông". Không mơ hồ.
- `zero_hit` (4): "vượt đèn đỏ", "phạt nguội", "cà vẹt", "bấm còi".
- `loai_xe` (5): "xe máy", "xe hơi", "xe con", "xe tải", "xe đạp điện".
- Mơ hồ (`ambiguous = true`): 4 dòng khi subagent nộp, 5 dòng sau kiểm độc lập (thêm xe đạp điện), nêu dưới đây. Không dòng nào ghi "đã duyệt".

**Dòng mơ hồ, chủ dự án cần quyết** (phương án A là bản đề xuất trong bảng):
1. **vượt đèn đỏ** → A: "đèn tín hiệu giao thông" (26 provision có id). Chọn sai kéo điều đào tạo (151/2024 Điều 4.1.b) và điều phá dỡ đèn (168/2024 Điều 3.3.đ). B: "không chấp hành hiệu lệnh" (17 provision, nguyên văn) rộng, kéo lỗi biển báo, vạch kẻ, người điều khiển giao thông. C: "không chấp hành hiệu lệnh của đèn tín hiệu giao thông" chính xác nhưng 9 từ, vượt ngưỡng 6 từ.
2. **phạt nguội** (corpus không có cụm nào đúng nghĩa) → A: "thiết bị kỹ thuật nghiệp vụ" (51 provision có id). Chọn sai kéo quy định thời hạn và quản lý dữ liệu thiết bị. B: "phát hiện thông qua phương tiện" (2 provision, 168/2024 Điều 4.3.b và 336/2025 Điều 4.2) hẹp; không khớp "thông qua sử dụng phương tiện" ở 168/2024 Điều 47.8, nên chọn B là bỏ sót Điều 47.8 (xử lý khi chưa dừng được phương tiện). C: "chủ phương tiện" (74 provision) đúng với việc phạt chủ xe nhưng quá rộng.
3. **bấm còi** → A: "sử dụng còi" (8 provision có id, toàn lỗi có điều kiện: 22h–05h, khu đông dân cư, còi hơi, âm lượng, quy chuẩn). Chọn sai: nếu "bấm còi" là mọi lần nhấn còi thì cụm chỉ bắt các điều có điều kiện. B: bỏ dòng, khi đó câu "bấm còi" không có cụm luật nào.
4. **xe con** → A: "xe ô tô con" (2 provision có id: 41/VBHN-BCA và 79/2024 Điều 37.8; corpus không định nghĩa cụm). Chọn sai kéo chunk phụ lục biển báo (51/2024, không có id). B: "xe ô tô" (nhóm rộng). Chọn sai nhận cả quy định ô tô tải, ô tô khách.

**Dòng không mơ hồ nhưng nên xem:**
- **cà vẹt** → "giấy chứng nhận đăng ký xe" (41 provision có id). Cụm là chuỗi con của "giấy chứng nhận đăng ký xe máy chuyên dùng" (cùng loại giấy, không phải loại xe khác).
- **xe đạp điện** → "xe đạp máy" (17 provision có id). 55/VBHN-VPQH Điều 34.2.b định nghĩa "xe đạp máy, gồm cả xe đạp điện" là xe thô sơ. Không thuộc nhóm 0-hit (đã có 2 chunk nguồn), nên dòng chỉ có lợi nhỏ; chủ dự án có thể bỏ.
- **xe máy** → "xe mô tô, xe gắn máy" (67 provision có id), không ứng với "xe máy chuyên dùng". Ticket 16 phải loại trường hợp "xe máy" nằm trong "xe máy chuyên dùng" khi khớp surface.

**Kiểm nhanh BM25** (tham khảo, không phải số đo chính thức; `ChunkIndex.build(chunks, rows=provisions)`, 3.190 chunk, top-10; "trúng" = `provision_id` của chunk thuộc tập mọi provision có id chứa cụm luật; 3 câu tự soạn mỗi dòng, xe đạp điện 2 câu; không dùng gold):

| Dòng | Câu gốc (rank nguồn) | Câu + cụm luật nối cuối | Nhận xét |
|---|---|---|---|
| vượt đèn đỏ | 1, 1, 2 | 1, 1, 1 | Không giúp rõ: câu gốc đã trúng qua token "đèn" |
| phạt nguội | 3, —, — | 1, 3, 3 | Giúp 2/3 câu |
| cà vẹt | 3, —, — | 1, —, 4 | Giúp 2/3 câu; "cà vẹt xe ô tô ... cấp lại" không trúng cả hai |
| bấm còi | 2, 1, — | 2, 2, 3 | Giúp 1/3, một câu tụt 1→2 |
| xe đạp điện | —, 4 | 10, 2 | Giúp hạn chế (không thuộc 0-hit) |

**Lệnh đã chạy và kết quả:**
- Sinh bảng: `.venv/bin/python -I <scratchpad>/t04/gen2.py --write` (script phụ ở thư mục tạm, không nằm trong repo).
- Kiểm nhanh: `.venv/bin/python -I <scratchpad>/t04/quick.py '<cases>' quick_out.json` (dựng 3.190 chunk ~8 giây, chỉ BM25).
- Test: `.venv/bin/python -m pytest tests/test_query_normalization_table.py -q` → 35 passed.
- Lint: `.venv/bin/ruff check tests/test_query_normalization_table.py` → All checks passed.
- Kiểm trùng ID provision: 0.
- Không chạy pytest toàn bộ, không parse PDF, không Qdrant. Không mở gold; dev set chỉ dùng để đếm viết tắt (0 câu hỏi có GPLX/CSGT/TNGT, dev set chỉ có câu hỏi địa chỉ, nên không dùng để chọn dòng).

**Giả định và hạn chế:**
- `sources` là mẫu tối đa 4 ID con_hieu_luc (ưu tiên), không liệt kê hết (ví dụ "giấy phép lái xe" có 545 provision có id). Test chỉ đòi ít nhất một nguồn nguyên văn.
- Phạm vi viết tắt: chỉ GPLX và CSGT (ticket nêu). Không thêm TNGT, ATGT, BKS: chưa có bằng chứng người dùng gõ. Chủ dự án có thể bổ sung.
- Ticket 04 chưa có heading `## Comments`; mục này được thêm ở cuối file theo quy ước `docs/agents/issue-tracker.md`.
- Các phần khác của ticket (Status, ô checklist) không đổi. Nghĩa pháp lý chỉ kiểm bằng chữ trong corpus, chưa đối chiếu nguồn ngoài.
- Chưa được kiến trúc sư kiểm độc lập.

### Kiểm độc lập của kiến trúc sư (08/10/2026)

- Đếm lại trên `provisions.jsonl`: số provision có id chứa cụm luật khớp ghi chú ở cả 11 dòng (26, 51, 41, 8, 17, 20, 2…); **mọi** ID trong `sources` chứa nguyên văn cụm luật (4/4 hoặc 2/2 mỗi dòng), không chỉ một nguồn như test đòi.
- Dòng "xe đạp điện": đọc nguyên văn `55/VBHN-VPQH@2026-03-23:Điều34.Khoản2` ("Xe thô sơ bao gồm:") và điểm b ("Xe đạp máy, gồm cả xe đạp điện, là xe đạp có trợ lực từ động cơ, nguồn động lực từ động cơ bị ngắt khi người lái xe dừng đạp hoặc khi xe đạt tới tốc độ 25 km/h"): căn cứ pháp lý của dòng **đúng**.
- Hai sửa của kiến trúc sư: (1) ghi chú dòng "vượt đèn đỏ" ghi "ngưỡng 6 từ của ADR-0004", nhưng ADR-0004 không có ngưỡng đó (6 từ là giới hạn đề xuất của ticket này) nên đã sửa; (2) dòng "xe đạp điện" đổi thành `ambiguous = true`: luật gộp xe đạp điện vào xe đạp máy, nhưng xe "điện" chạy trên 25 km/h hoặc không đạp được là xe gắn máy, mà người dùng gọi chung là "xe đạp điện", nên chủ dự án phải quyết (A: nối "xe đạp máy"; B: bỏ dòng vì "xe đạp điện" đã có 2 chunk nguồn). Vậy có **5** dòng mơ hồ (vượt đèn đỏ, phạt nguội, bấm còi, xe con, xe đạp điện).
- Kết quả kiểm nhanh BM25 là hỗn hợp (giúp 2/3 câu ở "phạt nguội" và "cà vẹt", không rõ ở "vượt đèn đỏ", một câu tụt ở "bấm còi"); mẫu 3 câu mỗi dòng nên chỉ là tín hiệu, số đo chính thức là ticket 18 trên tầng 0-hit của dev set (ticket 06).

### Việc còn lại (của chủ dự án)

Duyệt từng dòng: đổi `status` từ `đề xuất` sang `đã duyệt` cho dòng đồng ý; dòng bỏ thì xoá. Ticket 16 chỉ dùng dòng `đã duyệt`. Với 5 dòng mơ hồ, chọn phương án (A là bản đề xuất trong bảng) rồi sửa `legal` nếu chọn B hoặc C.
