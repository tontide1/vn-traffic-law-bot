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

**Status:** done (08/10/2026; đóng theo HANDOFF §3, xem `## Comments`)

- [x] Mọi chỉ thị của 238/2026 nhắm vào 168/2024 có `target_id` hợp lệ trong 168, hoặc nằm trong danh sách ngoại lệ giải thích được (bổ sung provision mới, thay thế cụm từ); không còn chỉ thị nào bỏ trống mà không giải thích
- [x] Tương tự cho 184/2025 và 236/2026 với 151/2024, 105/2026 với 65/2024, 37/2026 với 79/2024 (đối chiếu với `candidates.md`)
- [x] Trạng thái "bị bãi bỏ" và "bị sửa đổi/thay thế" sinh đúng vào provision bị tác động; provision bị sửa đổi có liên kết tới Provision sửa đổi tương ứng
- [x] Đích ngoài corpus ghi `target_id = null` và không làm đổi trạng thái provision nào trong corpus
- [x] **Chấm mẫu 100 quan hệ** (phân tầng theo loại chỉ thị) do agent đọc nguồn và chấm đúng/sai; đạt ≥95%; agent còn lại chấm lại cùng mẫu, các ca bất đồng (tối đa 20) gửi chủ dự án duyệt
- [x] Test hồi quy trên chuỗi thật cho từng dạng chỉ thị (sửa đổi, bổ sung, thay thế cụm từ, bãi bỏ, tiêu đề Điều nêu mục tiêu + chỉ thị nêu phần còn lại)
- [ ] `relations.jsonl` là đầu ra dựng tất định (hai lần dựng byte-identical), không sửa tay
- [x] `uv run --extra dev pytest` các test mới xanh, `ruff check` sạch; chạy nhẹ trên Ubuntu

## Comments

### Đồng bộ trạng thái (08/10/2026, Ubuntu)

Ticket đã xong theo HANDOFF §3 (kiến trúc sư kiểm độc lập trên Arch); dòng Status cũ `ready-for-agent` là lỗi thời nên đã đổi. Khi đồng bộ chỉ tích ô mà chính `## Comments` (hoặc tài liệu được dẫn) có bằng chứng; `ruff check .` sạch được kiểm lại ngày 08/10/2026 trên Ubuntu (mã nguồn = HEAD `5b75249`). Đã tích: ô 1 đến 6 và ô 8 (số đo từng cặp văn bản ở "Phần trích xuất"; chấm chéo độc lập của omp 99/99 và 66/66; 17 test trong `tests/test_amendments.py`). Còn trống: ô 7 (hai lần dựng `relations.jsonl` byte-identical không có bằng chứng riêng). Hai hạn chế đã biết giữ nguyên (HANDOFF §6.6).

### Phần trích xuất (08/10/2026, opencode) — đã xong, chờ review để commit

Module mới `src/traffic_law_chatbot/corpus/amendments.py` (thuần, tất định):
`extract_amendment_relations` (provision văn bản sửa đổi → quan hệ mức provision:
`sua_doi/bo_sung/thay_the/bai_bo`, nguồn, `target_id`/`null`, văn bản đích, đoạn
gốc + offset, `detail`, `resolution`, `origin`) và `infer_provision_status`
(→ `con_hieu_luc/bi_bai_bo/bi_sua_doi` + `via`). Test mới
`tests/test_amendments.py` (17 test chuỗi thật). Không sửa registry/build/
chunker/parser. Động từ quét toàn bộ 5 văn bản trước khi chốt luật:
Sửa đổi (kể cả "Sửa đổi bổ sung" không phẩy), Bổ sung (kể cả thiếu "vào":
"…'sau khoản 5…"), Thay thế, Bãi bỏ/Bỏ (riêng "Bỏ/Bãi bỏ cụm từ" → thay_thế vì
provision còn tồn tại), Ban hành…thay thế (đích annex), "số:" lỗi gõ (184 Điều5,
fix cả ticket-14 `_EXPLICIT_RE` + test). Danh sách mẫu chỉ thị đầy đủ ở REPORT.

Bằng chứng (`uv run --extra dev pytest tests/test_amendments.py
tests/test_legal_address.py tests/test_smoke.py tests/test_bm25.py
tests/test_tokenizer.py` → 51 passed; `ruff check` 4 file của ticket sạch):
trích được **457 quan hệ** (238: 96 (35/21/36/4); 184: 288 (186/35/63/4); 236: 54 (32/7/6/9); 105: 5; 37: 14) — 238→168: **0 null**;
184→151: 18 hợp lệ (toàn Điều27) + 270 null ngoài corpus (24 NĐ khác);
236→151: 54 (47 hợp lệ, 7 null: 2 nhắm 184/2025, 5 phụ lục);
105→65: 5 (4 hợp lệ, 1 phụ lục); 37→79: 14 (9 hợp lệ, **5 null đích không tồn
tại trong 79** — xem câu hỏi 1). Trạng thái suy ra: 168: 71 bi_sua_doi + 4
bi_bai_bo (Điều32.Khoản17.Điểm d/đ/e/g); 151: từ 236 là 33+7, từ 184-Điều27 là
16+2, hợp nhất 44+9;
65: 4 bi_sua_doi; 79: 9 bi_sua_doi. Chấm mẫu 100 (phân tầng kind, seed 20261008,
lấy hết 105+37): **100/100 ĐÚNG** → `.scratch/p1-corpus/grading-16-amendment-sample.md`
(pi chấm chéo). 2 ca sai lúc chấm đã sửa code ("số:" rơi nhầm 151; neo Bổ sung
lấy nhầm text trích). Kẽ hở ticket 09: kiểm 5 văn bản, mọi content dưới
item-":" đều là quote tiếp nối — không có ca thật.

Câu hỏi cần chủ dự án quyết:
1. 37/2026 nêu 4 đích không tồn tại trong 79 gốc **lẫn** VBHN-41 (khoản 28 Điều 4;
khoản 7 + khoản 3/6 Điều 36; khoản 5 Điều 10; 79-Điều4 có 6 khoản, Điều10 có 4,
Điều36 có Khoản1–2 ở cả hai bản) — giữ null hay đích là văn bản khác (vd điều
khoản do 62/2026/TT-BCA chèn thêm)?
2. "Bổ sung khoản/điểm mới" hiện không đổi trạng thái neo (neo giữ con_hieu_luc)
— giữ nguyên?
3. Chờ ticket 11: sinh relations.jsonl + trạng thái vào provisions.jsonl (tích hợp).

- **Review của kiến trúc sư (08/10/2026) cho vòng 1 phần trích xuất:** test xanh, ruff sạch; độ phủ chỉ thị tốt (mọi chỉ thị có động từ và mọi Điều sửa đổi của cả 5 văn bản đều ra ≥1 quan hệ; không `target_id` ngoài tập đích); 34/36 "thay thế cụm từ" của 238 có cụm cũ nằm trong đích; regex `số:` của ticket 14 an toàn (so trước/sau trên 7.410 node của 24 văn bản: chỉ 1 node đổi, đổi đúng). **Hai lỗi ở `infer_provision_status`, giao opencode sửa ở vòng 2:** (1) trạng thái không lan xuống provision con của đích bị thay thế/bãi bỏ toàn văn (đo: 168 có 88 con còn `con_hieu_luc`, gồm 12 mức phạt của Điều20.Khoản5; 151 có 43 con, gồm con của Điều 18 đã bị bãi bỏ), (2) "Bổ sung cụm từ" bị coi là bổ sung provision mới nên đích vẫn `con_hieu_luc` dù text đã đổi (9 provision của 168, 2 của 151). Trả lời 3 câu hỏi của opencode: bổ sung provision mới giữ neo `con_hieu_luc` (duyệt, vẫn phát quan hệ `bo_sung`); "Bãi bỏ/Bỏ cụm từ" → `thay_the` (duyệt); **câu trả lời này của tôi SAI, đã sửa ở dòng cuối:** 4 đích "không tồn tại" của 37/2026 không phải do 62/2026. **Chấm mẫu 100/100 do chính opencode chấm nên chưa phải kiểm độc lập**; omp (Muse Spark, QA) chấm chéo riêng (`/tmp/omp/ticket16-crossgrade.md`).

- **Sửa lại câu hỏi 1 (08/10/2026, sau khi pi báo 37/2026 có Chương II/III sửa văn bản ngoài corpus và tôi đối chiếu tiêu đề Chương):** 37/2026 gồm Chương I (Điều 1–2) sửa **79/2024**, Chương II (Điều 3–5) sửa **82/2024/TT-BCA**, Chương III (Điều 6) sửa **02/2018/TT-BCA**. Opencode lấy văn bản đích mặc định của cặp (79) cho mọi chỉ thị, nên 12/14 quan hệ của 37/2026 gán sai đích: Điều 5 (thay cụm từ tại Điều 29, 32, 34, 35, 36, 37 của 82/2024) bị gán thành `target_id` hợp lệ của 79 (Điều29.Khoản2, Điều32.Khoản4, …), tức **9 provision của 79 bị đánh `bi_sua_doi` thì chỉ 2 là đúng**. Lỗi lớp tổng quát: văn bản đích phải ưu tiên chỉ thị > tiêu đề Điều > **tiêu đề Chương** > mặc định cặp; đích khác cặp ⇒ `target_id` null kèm `target_doc` thật và note "ngoài corpus". Giao opencode ở vòng 3.

- **Chấm chéo độc lập của omp (QA, Muse Spark), mẫu 62 quan hệ, seed 20261007** (`/tmp/omp/ticket16-crossgrade.md`, không commit): 55 đúng, 6 sai, 1 mơ hồ. Phát hiện thật, tôi đã kiểm lại: `_extract_bosung_new` chỉ lấy neo đầu tiên nên "Bổ sung cụm từ … tại A; B; C" mất B, C: sót khoảng 9 đích (238 Điều19.Khoản2/3/4/6/8, 236 Điều16.Khoản1); các đích bị sót đều tồn tại và chứa cụm neo. Xác nhận bằng ví dụ pháp lý hai lỗi trạng thái (151 Điều 18 bị bãi bỏ nhưng Khoản1–8 còn hiệu lực). **Điểm mù của omp:** chấm 37/2026 đúng vì kiểm địa chỉ theo văn bản đích do phép trích gán sẵn; không kiểm văn bản đích theo tiêu đề Chương (xem mục "Sửa lại câu hỏi 1"). Bài học: phép chấm phải kiểm cả văn bản đích lẫn địa chỉ.

- **Review vòng 2 và 3 (08/10/2026), phần TRÍCH XUẤT đạt, commit riêng; ticket vẫn mở cho phần tích hợp:** tôi tự chạy lại: 466 quan hệ (457 + 9 đa neo), 79 đúng 2 `bi_sua_doi`, 168 còn hiệu lực/sửa đổi/bãi bỏ = 1117/175/4 (88 provision kế thừa, 0 kế thừa sai tiền tố), 238 Điều19 Khoản2/3/4/6/8 ra 4/3/2/2/2 quan hệ, 236 Điều16.Khoản1 ra Điều1.Khoản4 + Điều27; test xanh và ruff sạch (cả trên HEAD sạch chỉ thêm hai file này). **omp chấm lại độc lập, kiểm cả văn bản đích:** 66/66 đúng (37/2026 14/14 theo tiêu đề Chương; "bổ sung cụm từ" 22/22 không sót neo; văn bản đích theo Điều đúng cho 184, 236, 238, 105; 10 provision kế thừa của 168 đúng không lan quá; mẫu ngẫu nhiên 20/20). Báo cáo omp: `/tmp/omp/ticket16-regrade.md` (không commit). Ba bài học đã vào MEMORY (đích theo Chương; trạng thái lan xuống con; tự chấm không độc lập). **Còn lại của ticket:** (1) tích hợp vào bộ dựng: `relations.jsonl` mức provision + trạng thái vào `provisions.jsonl`, **đích phải là văn bản được index** (37/2026 sửa 79/2024 nhưng text index là 41/VBHN-BCA@2025-09-11: VBHN có 401 ID, 350 trùng text với 79 gốc), nhận tập ID theo từng văn bản đích (13/2025 sửa 65, 72, 73), chỉ trích trên provision đã giữ sau bộ lọc, bất biến `source_id`/`target_id` có trong `provisions.jsonl`; (2) note của quan hệ tới văn bản ngoài cặp ghi "đích ngoài corpus (<số hiệu>)", không khẳng định neo không tồn tại; (3) bảng chấm 100 của opencode (`grading-16-amendment-sample.md`, chưa commit) phải dựng lại trên bộ 466 sau tích hợp; hai agent chấm chéo đã cho kết quả riêng.

### Chấm chéo độc lập mẫu 100 quan hệ — omp, 08/10/2026 (kiến trúc sư đã kiểm lại từng ca then chốt)

Nguồn chấm: artifact dựng trên cây sạch (`2026-10-08@5cbf2a0`, 4.947 quan hệ). Mẫu phân tầng
`random.Random(20261008)`: 15 ca mỗi loại `sua_doi/bo_sung/thay_the/bai_bo/tham_chieu` + 8 `ngoài corpus`
+ 8 `đích null có note` + 9 `đích nằm ở văn bản nhiều part (#pN)`. Kết quả: **99/99 ca phán được = ĐÚNG,
0 ca SAI**, 1 ca không đủ thông tin ([54], xem dưới). Kiến trúc sư tự kiểm lại [2154] (đích `58/…#p1:Điều39.Khoản4.Điểmb`
khớp câu chỉ thị), [2487]/[2462] (khối trích thay thế gán đúng cho 168) và [2346] (neo `bo_sung`) — khớp.

**Chốt ngữ nghĩa cần ghi vào tài liệu:** với `bo_sung`, `target_id` là **ĐIỂM NEO** (chỗ chèn), không phải
địa chỉ mới; địa chỉ mới nằm ở `detail` (vd `moi_vao_sau:Điều 25a`). Người đọc `relations.jsonl` cần biết
điều này trước khi dùng để mở rộng truy vấn (S2).

**Hai hạn chế đã ghi nhận, KHÔNG sửa trong bộ đóng băng (cố ý giữ nguyên số để không phá bản chấm chéo):**
1. `[54]`: `09/2025/TT-BXD:Điều1.Khoản2` ("Thay thế cụm từ … tại khoản 1 Mục I") → `target_doc = 19/2005/TT-BXD`
   (ngoài corpus), `target_id = null`, `resolution = khong_phan_giai`, nhưng **`note` rỗng** — thiếu câu
   "đích ngoài corpus (19/2005/TT-BXD)". Nguyên nhân: note chỉ được ghi khi `target.article is not None`.
2. Tham chiếu **tương đối** nằm trong khối văn bản trích thay thế bị gán cho chính văn bản sửa đổi khi văn bản
   bị sửa **ngoài corpus**: `65/2026/VBHN-BXD` Điều 67 Khoản 1 (khối trích của Điều 13 NĐ 56/2019) sinh 4 quan hệ
   `tuong_doi` gán cho `65/2026`, trong đó 1 ca thành `65/2026:Điều1.Khoản2` (SAI, đáng lẽ "đích ngoài corpus").
   Đối chứng đúng: `238/2026 Điều12.Khoản1` → khối trích thuộc 168 (trong corpus) được gán đúng cho 168 ⇒ luật
   đúng phải là "khối trích thuộc **văn bản bị sửa**", và văn bản bị sửa ở đây ngoài corpus.
   → ghi vào `HANDOFF.md` để xử lý sau đóng băng.
