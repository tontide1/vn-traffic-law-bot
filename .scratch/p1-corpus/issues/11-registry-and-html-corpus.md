# 11: Registry đầy đủ và corpus cho mọi văn bản HTML trong phạm vi index

**What to build:** Mở rộng đường ống của ticket 10 ra **16 văn bản HTML thuộc phạm vi index v1** và commit artifact corpus. Phạm vi (theo "Đơn vị index v1" trong `docs/corpus/candidates.md`): 151/2024, 184/2025 (chỉ các Điều sửa đổi 151/2024), 236/2026, 94/2026, 168/2024, 238/2026, 336/2025, 12/2025/TT-BCA, 41/VBHN-BCA@2025-09-11 (HTML do LibreOffice chuyển từ .doc), 37/2026/TT-BCA, 105/2026/TT-BCA, 65/2024/TT-BCA, 13/2025/TT-BCA (các Điều nhắm vào văn bản trong corpus), 72/2024/TT-BCA, 73/2024/TT-BCA, 24/2026/TT-BXD (chỉ Chương III, +P của 47/2024/TT-BGTVT).

Điểm cần biểu diễn được trong registry:

- Một đơn vị gồm **nhiều văn bản nguồn** kèm **bộ lọc theo Điều** (184/2025, 13/2025, 24/2026).
- Đơn vị 13, 16, 17 (14, 18, 19-VBHN-BCA) **không có file VBHN** (manifest lưu ý 3): dựng từ văn bản gốc 65/2024, 73/2024, 72/2024 cộng 13/2025.
- Văn bản **chỉ lưu, không index** (văn bản gốc và văn bản sửa đổi đã nằm trong VBHN, ADR-0002) vẫn được khai báo với cờ `index=false` để parse tái lập được; chunker và index bỏ qua chúng.
- Nhãn của VBHN ghi số hiệu gốc: ví dụ "Luật 36/2024/QH15 (VBHN 55/VBHN-VPQH, 23/03/2026)" (ADR-0002); `doc_id` theo quy ước hiện có (VBHN kèm ngày; hậu tố `#p` cho PDF nhiều phần).
- Quan hệ **cấp văn bản** (VBHN và gốc, các cặp +P, hướng dẫn) lấy từ registry, không trích từ text; emit vào `relations.jsonl` với `kind` cấp văn bản.

Artifact commit: `documents.jsonl`, `provisions.jsonl`, `relations.jsonl` (chỉ hàng cấp văn bản ở ticket này), kèm manifest SHA256 của file nguồn và mã Bản corpus (ngày build + commit; ADR-0009). Bản markdown xem sinh được cho mọi văn bản (không commit). Nhật ký làm sạch toàn bộ.

**Đọc trước:** `.scratch/p1-corpus/spec.md`, ADR-0002, ADR-0009, ADR-0010, ADR-0012, ADR-0017, `docs/corpus/candidates.md`, `docs/corpus/manifest.md`.

**Blocked by:** 10.

**Status:** done (08/10/2026)

- [x] Trường `status` của registry (ticket 10 chép nguyên chữ của vbpl cho 168, gồm "336/2025/NĐ-CP bãi bỏ một phần") đổi thành giá trị máy đọc được + ghi chú riêng; `candidates.md` dòng 36 nói 336 không sửa nội dung 168 (Điều 25 chỉ bãi bỏ một phần NĐ 100/2019), nên không để câu vbpl làm dữ liệu
- [x] Registry khai báo đủ 16 văn bản HTML (và các văn bản chỉ lưu liên quan); test đối chiếu registry với dấu ✅ trong `candidates.md` và với danh sách file nguồn: lệch thì test đỏ
- [x] Bộ lọc theo Điều hoạt động: 184/2025 chỉ còn các Điều nêu "151/2024"; 24/2026 chỉ còn Chương III; 13/2025 chỉ còn các Điều nhắm vào văn bản trong corpus; số Điều giữ lại được ghi vào manifest để rà soát
- [x] Unit 13/16/17 dựng đúng từ văn bản gốc cộng 13/2025; `documents.jsonl` ghi rõ không có VBHN-BCA
- [x] `documents.jsonl` có số hiệu, loại, tên, ngày ban hành, ngày hiệu lực, trạng thái, nhãn hiển thị (VBHN ghi số hiệu gốc), cờ index
- [x] `provisions.jsonl` 0 ID trùng (ngoại trừ ngoại lệ đã ghi `#n` của 09/2025 theo ADR-0012), mọi provision mang mã Bản corpus; provision của văn bản `index=false` mang cờ kế thừa
- [x] Hai lần dựng liên tiếp cho artifact byte-identical; manifest SHA256 khớp file nguồn
- [x] Nhật ký làm sạch tổng hợp theo văn bản được commit hoặc sinh được; **bất biến không mất chữ** xanh trên cả 16 văn bản
- [x] Bản markdown xem sinh được cho cả 16 văn bản; agent đọc mẫu và báo bất thường (mảnh rời, Điểm tách sai, header sót) vào `## Comments`
- [x] Việc parse HTML chạy được trên Ubuntu (đã đo: vài giây cho 25 file); `uv run --extra dev pytest` xanh, `ruff check` sạch

## Comments

### Đã làm

- **Registry v2** `docs/corpus/units.toml` (50 văn bản, 19 đơn vị, 53 quan hệ): 25 văn
  bản HTML đã nạp (16 `index = true`, 9 `index = false` để parse tái lập), 25 văn bản
  chưa nạp (`loaded = false`: VBHN/gốc PDF của ticket 17 + vài văn bản chỉ để nối quan
  hệ), 19 đơn vị id `1`..`19` khớp bảng "Đơn vị index v1". `status` là giá trị máy đọc
  được (`in-force` / `in-force-amended` / `repealed` / `superseded`), câu chữ của vbpl
  chỉ nằm trong `status_note`; NĐ 168 ghi rõ bản sửa nội dung là 238/2026 còn 336/2025
  chỉ bãi bỏ một phần NĐ 100/2019 (gián tiếp qua Điều 52) — không chép câu "Hết hiệu
  lực một phần" vào dữ liệu.
- **Trích metadata từ chính văn bản** `corpus/document_meta.py`: tiêu đề thật (sau dòng
  NGHỊ ĐỊNH/THÔNG TƯ, dừng ở "Căn cứ"), ngày ban hành (dòng "Hà Nội, ngày …"), ngày
  hiệu lực (câu hiệu lực của Điều hiệu lực; VBHN lấy ngày hiệu lực của văn bản gốc),
  số Chương chịu được dòng dán liền tiêu đề. Test đối chiếu lại toàn bộ 25 văn bản nên
  dữ liệu người khai không lệch âm thầm.
- **Bộ lọc theo Điều** `corpus/filters.py`: `chapters = ["III"]` (24/2026) và
  `targets_in_corpus` (184/2025, 13/2025, 37/2026) — khớp **số hiệu đầy đủ** của văn
  bản đã nạp, không khớp phần số trần. Mọi node bị bỏ có dòng nhật ký `action="filter"`
  (pattern, địa chỉ, text, tiêu đề Chương/Mục) để cổng "không mất chữ" giải thích được.
- **Dựng corpus** `corpus/build.py`: `documents.jsonl` (50 hàng), `provisions.jsonl`
  (8.656 hàng), `relations.jsonl` (53 hàng cấp văn bản), `cleaning_log.jsonl` (1.013
  hàng), `sources.sha256` (cả 65 file nguồn) vào `docs/corpus/artifacts/`; bản markdown
  xem cho 25 văn bản vào `artifacts/corpus/` (không commit).
- Thêm mục "Bộ lọc theo Điều và corpus dựng được (ticket 11)" vào `docs/corpus/manifest.md`
  (số Điều giữ lại/tổng của 4 văn bản + số liệu artifact). Sửa `.gitignore`:
  `artifacts/` → `/artifacts/` vì mẫu cũ chặn luôn `docs/corpus/artifacts/`
  (đúng bài học `.gitignore` trong MEMORY).

### Bằng chứng

```
$ uv run python -m traffic_law_chatbot.corpus.build
2026-10-07@91366248e592: 8656 provision, 50 văn bản, 53 quan hệ, 1013 dòng nhật ký
# chạy 2 lần: sha256sum -c khớp cả 5 file (test_two_corpus_builds_are_byte_identical)
$ uv run --extra dev pytest tests/ -q --ignore=tests/test_pdf_only_units.py --ignore=tests/test_vbpl_pdf_parser.py
325 passed in 41.91s        # 110 test mới/đổi của ticket 11 (registry 93, build 17)
$ uv run --extra dev ruff check .
All checks passed!
$ uv run --extra dev pytest tests/test_pdf_only_units.py tests/test_vbpl_pdf_parser.py --collect-only -q
26 tests collected in 0.29s # chưa chạy PDF (Ubuntu); không lỗi import
$ git diff --check
(sạch)
$ sha256sum -c docs/corpus/artifacts/sources.sha256 | grep -c OK
65
```

Số liệu: provisions 8.656 (5.037 thuộc văn bản `index = true`), 6.643 ID, **0 ID
trùng** ngoài hai ngoại lệ `09/2025/TT-BXD:Điều2.Khoản5#2` và `:Điều16.Khoản11#2`;
log 36 `drop` + 3 `annex` + 974 `filter`; parse + lọc + hash 146 MB nguồn mất **1,5 s**
trên Ubuntu (nhẹ, đúng AGENTS.md).

Bộ lọc (`documents.jsonl` ghi số giữ lại/tổng): 184/2025 → 1/28 Điều (Điều 27 của
151/2024); 13/2025 → 4/14 (Điều 6, 10, 11, 12); 37/2026 → 2/8 (Điều 1, 2 = Chương I sửa
79/2024); 24/2026 → 2/26 (Điều 8, 9 = Chương III sửa 47/2024) + bỏ mẫu biểu/phụ lục.
9 văn bản `index = false` và 12 văn bản không có bộ lọc giữ nguyên 100% số Điều.

### Đọc bản markdown: bất thường

1. **Khối "Nơi nhận"/chữ ký còn nằm trong provision dạng `annex`** (không index, vì
   chunker bỏ `annex`): 236/2026 (Nơi nhận + chữ ký trước PHỤ LỤC I), 336/2025
   ("TM. CHÍNH PHỦ … (đã ký) Trần Hồng Hà"), 72/2024 ("BỘ TRƯỞNG (Đã ký) Đại tướng
   Lương Tam Quang"). Luật ticket 09 chỉ bắt khối ký **dạng bảng ở block cuối**; hai ca
   sau là node text (không phải bảng), ca 236 nằm giữa văn bản (trước phụ lục). Đề xuất
   mở rộng ở ticket 05/17: sau Điều cuối, bỏ `annex` khớp danh sách `(Đã ký)`/`(đã ký)`
   và khối "Nơi nhận:" (có nhật ký như ADR-0017).
2. **41/VBHN-BCA Điều 31**: nguồn LibreOffice viết "1.Các trường hợp đóng lại số máy…"
   (thiếu dấu cách) nên không nhận ra Khoản 1; các Điểm a–d gắn vào Điều 31 thay vì
   `Điều31.Khoản1`. Đo toàn 25 văn bản: **chỉ 1 ca** kiểu này (đã grep). Hệ quả: không
   có ID `41/VBHN-BCA@2025-09-11:Điều31.Khoản1` nên tham chiếu "khoản 1 Điều 31" sẽ
   không phân giải — ghi lại cho ticket 15/xử lý errata.
3. **24/2026: mẫu biểu phải bỏ theo vị trí, không chỉ theo cây**. 60 node `annex` (Phụ
   lục I–III) có `parent = None` nên ban đầu lọt qua bộ lọc Chương III; đã sửa luật lọc
   thành "node không thuộc Điều nào thì theo **Chương đang mở tại vị trí của nó**" →
   24/2026 còn 20/237 node. Bản markdown của 24/2026 từ đó sạch.
4. **Không còn footer vbpl** trong cả 16 văn bản (`grep "CƠ SỞ DỮ LIỆU QUỐC GIA VỀ
   PHÁP LUẬT" artifacts/corpus/*.md` → không file nào khớp). Cảnh báo "Bộ Tư pháp" của
   script QA là **dương tính giả**: đó là "Cục Kiểm soát TTHC (Bộ Tư pháp)" trong khối
   Nơi nhận hợp lệ của 24/2026 (nay đã bị bộ lọc bỏ).
5. Bản xem giờ ghi rõ footnote là `chú thích → <địa chỉ>` để người đọc không lẫn với
   provision (41/VBHN có 28 footnote; một footnote gắn vào Chương IV nên không có
   provision cha).
6. `documents.jsonl` ghi rõ văn bản nào chưa có file VBHN: 65/2024, 72/2024, 73/2024
   có `part_of = 1x/VBHN-BCA@2025-04-26` + `part_of_loaded = false`, và dòng của VBHN
   14/18/19 ghi "không lấy được file VBHN (manifest lưu ý 3)" trong `status_note`.

### Lệch so với ticket / cần chủ dự án quyết

1. **Đường dẫn artifact commit**: chọn `docs/corpus/artifacts/` (tiền lệ
   `docs/corpus/extracted/` của ticket 08). Kèm sửa `.gitignore` `artifacts/` →
   `/artifacts/`; nếu chủ dự án muốn chỗ khác (ví dụ `corpus/`) thì đổi một hằng số.
2. **Mã Bản corpus trong artifact là commit trước khi commit ticket này**
   (`2026-10-07@91366248e592`). Nếu muốn mã trỏ đúng commit chứa artifact thì dựng lại
   sau khi commit (một lệnh) — ADR-0009 chỉ yêu cầu mã có trong artifact.
3. **37/2026 được áp cùng luật `targets_in_corpus` như 13/2025** (Chương II sửa
   82/2024, Chương III sửa 02/2018 — ngoài corpus). Ticket không nêu tên văn bản này
   trong ô "bộ lọc"; đây là quyết định của agent, bỏ một dòng `filter` là giữ nguyên.
4. **Bộ lọc bỏ luôn các Điều "hiệu lực thi hành"** của văn bản +P (184/2025 Điều 28,
   37/2026 Chương IV, 24/2026 Điều 24–26). Ngày hiệu lực đã có ở metadata; muốn giữ
   nguyên văn thì khai thêm luật trong `units.toml`.
5. **336/2025 chỉ nối `repeal → 100/2019/NĐ-CP`**, không nối vào 168 (đúng
   `candidates.md` dòng 36 và addendum ADR-0002).
6. **`superseded` chưa dùng**: 94/2026 → 160/2024 đang là `repeal` + ghi chú "văn bản
   thay thế"; nếu muốn tách `replace` thì thêm một giá trị enum.
7. **25 hàng `loaded = false`** trong `documents.jsonl` là metadata cho ticket 17 (điền
   `source`/`parser`/ngày); cờ `index` đã chốt sẵn: 12 văn bản sẽ là text được index
   (49/55/58/65-2026/74/27/29-VBHN, 51/2024, 36-BYT, 62/2026, 47/2024, 71/2025), 13
   văn bản chỉ để nối quan hệ (trong đó 14/18/19-VBHN-BCA vì đơn vị 13/16/17 dựng từ
   văn bản thành phần).
8. **`title` của 41/VBHN-BCA lấy từ văn bản gốc 79/2024**: HTML LibreOffice có dòng loại
   văn bản hỏng ("T HÔNG TƯ") và cả một chữ trong tiêu đề ("b iển"); test ghi rõ ngoại lệ
   này thay vì nới lỏng phép so.

### Vòng 2 (sửa theo review của chủ dự án)

Hai bản sửa; **các số liệu ở mục "Bằng chứng" trên là của vòng 1**, số hiện hành ở đây.

**SỬA 1 — phạm vi của `targets_in_corpus`.** Mốc lọc cũ là "mọi văn bản đã nạp", nên
13/2025 giữ cả Điều 12 (sửa 79/2024/TT-BCA) — trái ADR-0002 vì 79/2024 thuộc đơn vị 15
và nội dung của nó đã nằm trong 41/VBHN-BCA được index. Mốc mới
(`build.article_scope_numbers`): số hiệu của những văn bản thuộc **chính các đơn vị của
văn bản sửa đổi**, nên giữ một Điều khi đích nằm trong phạm vi index của chính nó.

| Văn bản | Vòng 1 | Vòng 2 (hiện hành) | Ghi chú |
|---|---|---|---|
| 184/2025/NĐ-CP | 1/28 Điều 27 | **1/28** Điều 27 | không đổi (đơn vị 3 chỉ có 151/2024, 184/2025, 236/2026) |
| 13/2025/TT-BCA | 4/14 (Điều 6, 10, 11, **12**) | **3/14** (Điều 6, 10, 11) | Điều 12 sửa 79/2024 (đơn vị 15) bị bỏ; node 77/232 → 53/232 |
| 37/2026/TT-BCA | 2/8 (Điều 1, 2) | **2/8** (Điều 1, 2) | không đổi: 37/2026 thuộc đơn vị 15 nên 79/2024 nằm trong phạm vi của nó |
| 24/2026/TT-BXD | 2/26 (Điều 8, 9) | **2/26** (Điều 8, 9) | không đổi (luật `chapters`) |

Test: `test_filter_scope_is_the_documents_own_units` (13/2025 có 65/2024 + 72/2024 +
73/2024 trong phạm vi, **không** có 79/2024; 79/2024 vẫn `index = false`; 37/2026 có
79/2024) + `test_article_filter_keeps_only_the_articles_for_the_corpus` cập nhật. Số
liệu artifact hiện hành: **8.632** provision (**5.013** `index = true`), **6.631** ID,
0 trùng; log **1.037** dòng = 36 `drop` + 3 `annex` + **998** `filter` (13/2025: 155 →
179 dòng). Hai lần dựng byte-identical (5 file + 25 markdown). `manifest.md` đã ghi
quy tắc phạm vi này và thêm câu: bộ lọc bỏ luôn **điều khoản thi hành/chuyển tiếp** của
văn bản có bộ lọc (184/2025 Điều 28, 37/2026 Chương IV, 24/2026 Điều 24–26) vì ngày
ban hành và ngày hiệu lực đã ở metadata.

**SỬA 2 — errata `41/VBHN-BCA` Điều 31 (1 ca, không đổi luật nhận dạng).** HTML do
LibreOffice chuyển viết "1.Các trường hợp đóng lại số máy…" (thiếu dấu cách) nên Khoản 1
không được nhận ra và các Điểm a–đ gắn nhầm vào Điều 31. Đối chiếu **79/2024/TT-BCA**
(văn bản gốc mà VBHN hợp nhất, đã nạp trong corpus): viết đúng "1. Các trường hợp đóng
lại số máy, số khung để đăng ký xe" với ID `79/2024/TT-BCA:Điều31.Khoản1` — nên đây là
lỗi chuyển đổi, không phải lỗi bản gốc. Cơ chế `_ERRATA_SUBSTR` (`provision_parser`),
chỉ thêm một dấu cách, file HTML giữ nguyên, ghi ở `manifest.md` lưu ý 14. Test hồi quy
`test_41_dieu31_missing_space_errata_restores_khoan1` so trực tiếp text và ID với
79/2024.

Thay đổi tập ID đúng **một văn bản** (24 văn bản còn lại không đổi, cổng
`test_provision_ids_unchanged_vs_snapshot` xanh):

| ID | Trước | Sau |
|---|---|---|
| `41/VBHN-BCA@2025-09-11:Điều31.Khoản1` | không có | **thêm** (Khoản 1 được nhận ra; text thêm một dấu cách) |
| `…:Điều31.Khoản1.Điểm{a,b,c,d,đ}` | `…:Điều31.Điểm{a,b,c,d,đ}` | **thêm 5 ID mới** (Điểm chuyển về đúng Khoản 1) |
| `…:Điều31.Điểm{a,b,c,d,đ}` | có | **bớt 5 ID** (Điểm không còn gắn thẳng vào Điều) |

Fixture `tests/fixtures/provision_ids_html.json` cập nhật đúng dòng
`41-VBHN-BCA.bocongan.html`: `count` 400 → 401, `ids_sha256`
`d8e522b…` → `54d6037…`; 24 dòng còn lại giữ nguyên. Cổng "không mất chữ"
(`test_no_source_block_lost`, 25 file) và cổng "không mất chữ" ở mức corpus
(`test_no_source_block_lost_across_every_document`) đều xanh — block nguồn
"1.Các trường hợp…" khớp node sau errata vì cổng áp cùng `_apply_errata`.

```
$ uv run python -m traffic_law_chatbot.corpus.build     # chạy 2 lần, sha256sum -c khớp 5 file
2026-10-07@4788ac081b25: 8632 provision, 50 văn bản, 53 quan hệ, 1037 dòng nhật ký
$ uv run --extra dev pytest tests/ -q --ignore=tests/test_pdf_only_units.py --ignore=tests/test_vbpl_pdf_parser.py
332 passed in 42.52s
$ uv run --extra dev ruff check .        # All checks passed!
$ uv run --extra dev pytest tests/test_vbpl_html_parser.py -q
143 passed in 4.80s
```

Các mục đã chốt ở vòng 1 (thư mục artifact + `.gitignore`, mã Bản corpus, 37/2026 áp bộ
lọc, bỏ điều khoản thi hành/chuyển tiếp, 25 hàng `loaded=false` để ticket 17 điền bằng
`document_meta.py`, title 41/VBHN lấy từ 79/2024, khối chữ ký annex và `94/2026 →
repeal` để ticket 17, hai dòng MEMORY.md): giữ nguyên, không làm lại.

- **Review của kiến trúc sư (08/10/2026), đóng ticket:** tự kiểm độc lập: 310 test xanh (loại `test_amendments.py` của ticket 16 đang sửa), ruff sạch; kiểm trong worktree sạch (HEAD + đúng các file của ticket) vẫn xanh; artifact 8.632 provision, 6.631 ID, 0 trùng; `articles_kept` và `nodes_kept` của `documents.jsonl` khớp số hàng thật ở mọi văn bản nạp; 168 `status` máy đọc được + ngày đúng. Vòng 2 sửa hai lỗi tôi nêu: 13/2025 còn 3/14 Điều (bỏ Điều 12 sửa 79/2024 đã nằm trong 41/VBHN-BCA), errata 41/VBHN Điều 31 (`1.Các` → `1. Các`; ID đổi đúng một văn bản: +Khoản1 +5 Điểm a–đ, −5 Điểm cũ; fixture 400→401). omp (QA) soát độc lập 16 văn bản: cấu trúc, parent, 28/28 chú thích 41/VBHN đều đúng. **Còn nợ, đã ghi vào HANDOFF:** `address`/`chapter` của Chương/Mục dán liền tiêu đề (336: 3 Chương + 2 Mục, 210 provision; 158: 17 hàng), khối ký còn là `annex` (gộp ticket 17), và `status_note` của 37/2026 nên nêu ba văn bản đích (79, 82/2024, 02/2018).
