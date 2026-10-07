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

**Status:** done

- [x] Test trên **chuỗi thật** lấy từ NĐ 168, 151, 336 cho từng dạng ở trên (tương đối, "này", tường minh, tên thường gọi, danh sách, khoảng, danh sách nhiều cấp như Khoản 16 Điều 6 NĐ 168), kèm đáp án đúng do agent đối chiếu với nguồn
- [x] Danh sách nhiều cấp của `Điều6.Khoản16.Điểma` tách đủ thành từng đích nguyên tử (đếm và đối chiếu với nguồn)
- [x] Đích trỏ ngoài corpus và đích không phân giải được vẫn được trả về với `target_id = null`
- [x] Bảng tên thường gọi viết tay trong git, có ít nhất các Luật 35/2024/QH15 và 36/2024/QH15 (ánh xạ sang VBHN hiện hành) cùng các Nghị định/Thông tư trong corpus; có test cho ánh xạ một tên ứng với nhiều văn bản
- [x] Số liệu chạy trên toàn bộ văn bản 168, 151, 336: số lượt khớp, số đích nguyên tử, số không phân giải được, ghi vào `## Comments` (kèm danh sách mẫu các lượt "tại điều/khoản…" không sinh đích để đo bỏ sót)
- [x] Không phụ thuộc `relations.jsonl` hay chunk (độc lập, chạy được trên provision do parser hiện có sinh ra; chữ và ID không đổi khi 09 sửa parser)
- [x] `uv run --extra dev pytest` các test mới xanh, `ruff check` sạch; chạy nhẹ trên Ubuntu

## Comments

Thực hiện 07/10/2026 trên nhánh `main` (tại `3e715d5` + thay đổi chưa commit của
ticket 09 do pi giữ — xem lệch (5) bên dưới). Chỉ thêm 3 file mới, không sửa
parser hay parser test nào:
`src/traffic_law_chatbot/corpus/legal_address.py` (seam
`parse_legal_references(text, current, known_docs)` + `CurrentPosition`,
`AtomicTarget`),
`src/traffic_law_chatbot/corpus/common_names.py` (bảng viết tay + `lookup`),
`tests/test_legal_address.py` (19 test).

### Validation (lệnh + output)

- `uv run --extra dev pytest tests/test_legal_address.py -q` → **19 passed**
  (16 test chuỗi thật đối chiếu nguồn + 2 test tổng hợp tối thiểu cho dạng không
  có mẫu thật (khoảng "từ…đến…", `khong_phan_giai`) + 1 test full-run bất biến).
  Hai test hồi quy (`test_nay_scope_beats_later_doc_anchor`,
  `test_paren_group_belongs_to_preceding_article`) đã cho đỏ trước fix
  (đích gán nhầm văn bản / nhầm Điều) và xanh sau fix, không weaken test.
- `uv run ruff check src tests` → **All checks passed**.
- Subset nhẹ: `pytest tests/test_smoke.py tests/test_bm25.py tests/test_tokenizer.py`
  + 103 test `test_vbpl_html_parser.py` (bỏ nhóm 41/amendment nặng) → xanh.
  Full suite KHÔNG chạy trên Ubuntu (quy tắc AGENTS.md: việc nặng chỉ chạy Arch;
  nhóm vision/pdf cần model/service).
- `test_full_run_invariants_on_three_docs`: mọi đích trên 3 văn bản đều giữ
  `text[start:end] == span`, `resolution` thuộc enum, `target_id` đúng dạng
  ADR-0012 hoặc null.

### Số liệu toàn văn (provision do parser hiện có sinh ra, `known_docs` = 3 NĐ)

| Văn bản | Provision có ID | Lượt khớp* | Đích nguyên tử | target_id null |
|---|---|---|---|---|
| 168/2024/NĐ-CP | 1296 | 372 | 1571 | 20 |
| 151/2024/NĐ-CP | 356 | 54 | 131 | 23 |
| 336/2025/NĐ-CP | 442 | 114 | 422 | 3 |
| **Tổng** | **2094** | **540** | **2124** | **46** |

\* lượt khớp = provision có ≥1 đích.

Phân giải: 168 `{cung_van_ban: 919, tuong_doi: 632, ten_thuong_goi: 20}`;
151 `{cung_van_ban: 101, tuong_minh: 14, ten_thuong_goi: 9, tuong_doi: 7}`;
336 `{tuong_doi: 304, cung_van_ban: 115, ten_thuong_goi: 2, tuong_minh: 1}`;
**`khong_phan_giai` = 0** trên cả 3 văn bản (không có tên văn bản lạ kèm con số;
nhánh này vẫn có test tổng hợp).
Null gồm: Luật Xử lý vi phạm hành chính → `15/2012/QH13` (vd 168
Điều4.Khoản2 "khoản 1 Điều 6…", Điều48.Khoản1/2 "…Điều 125…", 336
Điều3.Khoản5 "khoản 2 Điều 28…"); Luật TTATGT đường bộ → VBHN
`55/VBHN-VPQH@2026-03-23` (vd 168 Điều20.Khoản6.Điểmd "khoản 1 Điều 64…", 151
Điều26.Khoản1 "điểm a, b, c, e khoản 2 Điều 34…"); NĐ 10/2020 (151
Điều38.Khoản2.Điểmb/c: "Điều 12, khoản 2 Điều 13… Điều 34…", 8+6 đích);
NĐ 189/2025 (336 Điều20.Khoản1 "Điều 4 Nghị định số 189/2025/NĐ-CP").

Khoản 16 Điều 6 NĐ 168 (đối chiếu từng chữ với nguồn): Điểma **19 đích**
(khoản 3: h,i; khoản 4: a,b,c,d,đ,g; khoản 5: a,b,c,d,đ,e,g,i,k,n,o),
Điểmb **6** (h5, K6, b7, b9, c9, d9), Điểmc **4** (p5, a7, c7, K8),
Điểmd **3** (a9, K10, đ11). Ca 25 đích: 336 Điều22.Khoản4
(điểm đ khoản 4/c khoản 5 Điều 5 … điểm b khoản 3/c,d + đ khoản 4 Điều 12,
gồm chữ trần "điểm b, c", "khoản 9, 10", "và") đối chiếu đúng hết.

Mẫu "tại điều/khoản…" **không sinh đích** (đo bỏ sót, toàn là cụm mơ hồ không
số — đúng ra không có đích): "một số điều, khoản, điểm của Nghị định số
100/2019…" (336 Điều25, 168 Điều52); "quy định tại văn bản quy phạm pháp luật
về xử phạt…" (151 Điều11.Khoản9.Điểmc); "các điểm, khoản, điều của Nghị định
này như sau:" (168 Điều41.Khoản2–5, 336 Điều16.Khoản2–4 — liệt kê theo lực
lượng, không theo provision); "theo quy định của pháp luật về…" (không số,
vd 168 Điều4.Khoản3.Điểma, 336 Điều4.Khoản1).

### Lệch so với ticket (đã ghi rõ, không âm thầm)

1. Test "khoảng" (`từ điểm a đến điểm e`) và nhánh `khong_phan_giai` dùng chuỗi
   tổng hợp tối thiểu: đã grep toàn bộ `docs/corpus/sources/*.html`, **không có
   mẫu "từ điểm/khoản/điều…đến…" thật** trong 168/151/336 và mọi "điểm" thật đều
   suy được khoản.
2. Tham chiếu trong văn bản sửa đổi (336 Điều25.Khoản1–7 → "Điều 12/23/28/74"
   của **100/2019**) prefactor này phân giải theo văn bản hiện tại (336) theo
   đúng định nghĩa đầu vào (text + vị trí hiện tại); việc phân giải lại theo
   provision bị sửa là việc của ticket 15+16 (đã nêu trong spec).
3. Số hiệu tường minh tra thẳng trong corpus, KHÔNG remap số gốc → VBHN
   (vd "36/2024/QH15" tường minh vẫn null khi chỉ index VBHN); chỉ đường tên
   thường gọi mới ánh xạ sang VBHN hiện hành.
4. Ngày VBHN 49 là `@2026-03-17` (tests/test_pdf_only_units.py DOC49, HANDOFF
   mục 6); 55 dùng `@2026-03-23` đã xác minh.
5. Số liệu đo trên working tree đang chứa thay đổi **chưa commit của ticket 09**
   (pi, `provision_parser.py`/`vbpl_*_parser.py`: làm sạch footer ADR-0017).
   Chữ/ID provision 168/151/336 không đổi theo cam kết 09 (suite nhẹ vẫn xanh);
   nếu 09 đổi chữ provision nào thì đối chiếu lại test như ticket đã dặn.
6. Hoàn nguyên 08/10/2026 (review ticket 14): `_ARTICLE_RE` KHÔNG phân biệt hoa
   thường như ban đầu — yêu cầu "chỉ khớp Điều hoa" là lỗi của reviewer. Tôi quét
   toàn bộ 25 file HTML: **13 lượt "điều" thường** (12 kèm số + 1 "điều này" ở
   158/2024 Điều11.Khoản1.Điểmb; review claude đối chiếu: thiếu 1 ở bản liệt kê gốc là
   41-VBHN-BCA Điều33.Khoản6 "các điều 9, 10, 11", nên 13 là đúng), **tất cả đều là tham chiếu thật**, liệt kê:
   13/2025 "các điều 267…281", "các điều 5…15", "các điều 272…281"; 72/2024
   "các điều 260…281", 2× "các điều 8…15"; 79/2024 2× "các điều 10, 11, 12",
   "các điều 9, 10, 11"; 41-VBHN-BCA 2× "các điều 10, 11, 12"; 158/2024
   "tại điều này" (chênh 1 so với con số 13 của review — xin đối chiếu danh sách
   này). Test hồi quy `test_lowercase_dieu_nay_yields_no_target` đã bỏ; thay bằng
   4 test chuỗi thật (đỏ trước trên bản phân biệt hoa thường, xanh sau hoàn
   nguyên): 72/2024 Điều7.Khoản3 → 8 đích Điều 8..15 `cung_van_ban`;
   79/2024 Điều14.Khoản2.Điểma → **5** đích (9, 10, 11, 12, 13 — lệch 4 của
   review vì chuỗi thật còn "Điều 9" ở vế trước); 13/2025 (trích dẫn thuộc
   Điều1.Khoản4) → 6 đích 267…281 null (`100/2015/QH13`); 158/2024
   Điều11.Khoản1.Điểmb → 1 đích Điều 11 hiện tại.

### Review (claude, 07/10/2026): ĐẠT

Tự kiểm: 24 test xanh trên cả parser mới lẫn parser `HEAD` (độc lập với ticket 09), `ruff` sạch; Điểma Khoản 16 Điều 6 NĐ 168 = 19 đích (đếm tay 2+6+11); phạm vi theo từng nhóm đúng; số hiệu trong bảng tên thường gọi có thật trong nguồn. Hai sửa sau review: ID `49/VBHN-VPQH@2026-03-17`; hoàn nguyên `Điều` về không phân biệt hoa thường (13 chỗ viết thường toàn corpus đều là tham chiếu thật). Việc chuyển sang ticket 15: tách bảng tên thường gọi (tên → số hiệu gốc, ID đang index từ registry) và ánh xạ số hiệu tường minh của Luật gốc sang văn bản đang index.
