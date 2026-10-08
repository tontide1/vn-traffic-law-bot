# 17: Đơn vị chỉ có PDF vào corpus và thống kê đủ 19 đơn vị (cổng đóng băng tham số chunk)

**What to build:** Đưa **toàn bộ đơn vị index chỉ có PDF** vào corpus bằng cùng đường ống (registry → provision sạch → chunk): 49/VBHN-VPQH, 55/VBHN-VPQH, 58/VBHN-BXD (2 phần), 65/2026/VBHN-BXD, 74/2026/VBHN-TT-BXD, 27/VBHN-BXD, 29/VBHN-BXD, 47/2024/TT-BGTVT, 36/2024/TT-BYT, 51/2024/TT-BGTVT (p1..p4: 2 Điều của Thông tư; QCVN là annex, không index), cùng văn bản +P bằng PDF: 62/2026/TT-BCA, 71/2025/TT-BXD (Chương VII, +P của 47/2024). Đây là phần tôi chưa đo được (Ubuntu cấm parse nặng): gồm cả hai Luật VBHN, nơi Điều có thể dài và ít Điểm hơn văn bản HTML.

Kèm **thống kê chunk trên đủ 19 đơn vị**: số chunk, token (trung vị, p90, p99, tối đa), tỷ lệ chunk bị header chiếm hơn hai lần phần thân, số chunk tách, số lá vượt trần; so với số đo HTML trong ADR-0016. Từ đó **chốt và đóng băng** trần (512 hay giá trị khác), kèm các trục ablation còn lại. **Chưa tham số nào được đóng băng trước ticket này.** Ngân sách bằng chứng cố định là điều kiện khi tune sau này (ADR-0013 làm chunk lớn trúng gold dễ hơn).

Kèm **kiểm mẫu trang đối chiếu ảnh** cho các đơn vị chỉ có PDF (lớp OCR không dấu, footnote 1:1, Chương/Điều liên tục), theo cách đã dùng ở ticket 03/07.

**Việc nặng: chỉ chạy trên máy Arch** (AGENTS.md); parse đủ 19 đơn vị ~90–180 giây. Agent trên Ubuntu viết code và test bằng fixture nhỏ; bạn chạy lệnh đủ một lần trên Arch (hoặc chuyển pane sang Arch).

**Đọc trước:** `.scratch/p1-corpus/spec.md`, ADR-0016, ADR-0017, `docs/corpus/manifest.md`, `MEMORY.md` (Lessons), ticket 07 (`.scratch/p1-corpus/issues/07-parse-pdf-only-units.md`).

**Blocked by:** 12.

**Status:** done (08/10/2026; đóng theo HANDOFF §3, xem `## Comments`)

- [x] Registry khai báo đủ 10 đơn vị PDF cộng 62/2026 và 71/2025 (bộ lọc Chương VII); test đối chiếu `candidates.md` ✅ và file nguồn xanh
- [x] `provisions.jsonl` có đủ 19 đơn vị index; số Chương/Điều liên tục, không ID trùng (ngoại lệ đã ghi), footnote 1:1, mã Bản corpus
- [x] Nhật ký làm sạch cho **nhiễu riêng của PDF Công báo** (`_is_noise`: header CÔNG BÁO, khối người ký, số trang), theo cùng nguyên tắc ADR-0017 (khớp nguyên văn, có nhật ký); ticket 09 chỉ phủ nhánh HTML. Cổng **tập ID không đổi** và **không mất chữ** hiện mới phủ HTML, phải mở rộng cho nhánh PDF (→ ticket 21, done)
- [ ] **Audit tiêu đề Chương/Mục của nhánh PDF**: luật gom tiêu đề của ticket 09 (run dòng chữ HOA, dừng ở dòng có chữ thường) chỉ mới kiểm trên HTML; mọi `title` PDF phải là tiêu đề thật, không phải số trang, ký hiệu hay đoạn viết hoa khác (cross-review chỉ ra dòng chỉ gồm số/ký hiệu có thể bị nuốt)
- [x] Cổng "không mất chữ" phải phủ cả những đoạn bị cắt **trước** seam của `classify_text_blocks` (bảng Nơi nhận do `_cut_signature` ở nhánh HTML, nhiễu PDF `_is_noise`), vì cổng của ticket 09 đứng ở seam nên không thấy chúng (→ ticket 21, done)
- [x] Hồi quy parser PDF sau thay đổi của ticket 09 (luật gom tiêu đề Chương/Mục chữ hoa, `parent` mới của đoạn nối): `tests/test_vbpl_pdf_parser.py` và `tests/test_pdf_only_units.py` xanh trên Arch (nếu chưa chạy ở ticket 09)
- [x] Bất biến không mất chữ và bất biến chunk (ticket 12) xanh trên đủ 19 đơn vị
- [ ] Kiểm mẫu trang đối chiếu ảnh cho từng đơn vị PDF, kết quả ghi vào `## Comments`
- [x] **Báo cáo thống kê chunk đủ 19 đơn vị** chạy trên Arch, đính vào `## Comments` và so với ADR-0016; nêu rõ chênh lệch
- [x] Trần chunk và các tham số chốt/đóng băng (hoặc đề xuất điều chỉnh ADR-0016 nếu số đo mới chỉ ra điều khác); không đóng băng trước khi báo cáo xong
- [x] Review chéo: agent còn lại đọc diff trước khi đóng; tôi review bằng `/code-review`
- [ ] Hai lần dựng liên tiếp cho artifact byte-identical; `ruff check` sạch

## Comments

### Đồng bộ trạng thái (08/10/2026, Ubuntu)

Ticket đã xong theo HANDOFF §3 (kiến trúc sư kiểm độc lập trên Arch); dòng Status cũ `ready-for-agent` là lỗi thời nên đã đổi. Khi đồng bộ chỉ tích ô mà chính `## Comments` (hoặc tài liệu được dẫn) có bằng chứng; `ruff check .` sạch được kiểm lại ngày 08/10/2026 trên Ubuntu (mã nguồn = HEAD `5b75249`). Đã tích: ô 1, 2, 6, 7, 9 (số chunk 19 đơn vị; ADR-0016 đã cập nhật), 10 (đóng băng 512/768/1024) và 11 (kiến trúc sư kiểm độc lập trên cây sạch); ô 3 và 5 (phần PDF được chuyển sang ticket 21, done: cổng mức dòng 22 part / 59.908 dòng → 0 vi phạm, HANDOFF §2). Còn trống: ô 4 (audit tiêu đề Chương/Mục trên PDF thật), ô 8 (kiểm mẫu trang đối chiếu ảnh cho từng đơn vị PDF; mới có QA bằng ảnh cho errata và 10 mốc footnote), ô 12 (hai lần dựng byte-identical). Mốc (7) audit từ vựng đã làm sau đó: xem mục "Mốc (7)" bên dưới.

### Nhận từ ticket 11 (vòng 2, chủ dự án giao)

25 hàng `loaded = false` trong `docs/corpus/artifacts/documents.jsonl` hiện đang để trống
`issued`/`effective`. Khi nạp nhóm PDF, **điền bằng `corpus/document_meta.py`** trích từ
chính văn bản (cùng phương pháp đã đối chiếu 25/25 ở `tests/test_registry.py`), **không**
chép tay từ `candidates.md`:

- `issued` = dòng "Hà Nội, ngày …" của văn bản;
- `effective` = ngày hiệu lực của Điều hiệu lực/điều khoản thi hành, sớm nhất và không sớm
  hơn `issued`; VBHN dùng `document_meta.effective_date(..., consolidated=True)` — lấy
  ngày hiệu lực của **văn bản gốc** đã hợp nhất (có thể trước ngày ký VBHN, ADR-0002);
- `title` trích từ dòng loại văn bản; nếu nhánh PDF hỏng dòng đó (tiền lệ 41/VBHN-BCA:
  "T HÔNG TƯ") thì lấy tiêu đề của văn bản gốc và ghi ngoại lệ **có lý do** trong test,
  không nới phép so;
- cờ `index` đã chốt sẵn cho cả 25 hàng (12 `true`: 49/55/58/65-2026/74/27/29-VBHN,
  51/2024/TT-BGTVT, 36/2024/TT-BYT, 62/2026/TT-BCA, 47/2024/TT-BGTVT, 71/2025/TT-BXD;
  13 `false`, trong đó 14/18/19-VBHN-BCA vì đơn vị 13/16/17 dựng từ văn bản thành phần).

### Danh sách việc CODE làm được trên Ubuntu (agent đề xuất 07/10/2026, chưa làm — chờ chủ dự án duyệt)

Phần dưới đây **không chạy được** trên Ubuntu (cần PDF nặng), nhưng code/test thì viết và
kiểm được bằng fixture nhỏ hoặc bằng trang mẫu đã đo; chủ dự án duyệt rồi giao thì agent
làm trước, phần chạy đủ 19 đơn vị vẫn để máy Arch.

1. **Registry 12 văn bản PDF** (`docs/corpus/units.toml`): điền `source`/`parser = "vbpl_pdf"`/
   `issued`/`effective` cho 12 hàng `loaded = false` (49/55-VBHN-VPQH, 58/65/2026/74/2026/27/29-VBHN-BXD,
   47/2024/TT-BGTVT, 36/2024/TT-BYT, 51/2024/TT-BGTVT, 62/2026/TT-BCA, 71/2025/TT-BXD),
   giữ nguyên `doc_id` (hậu tố `#pN` cho part Công báo); test đối chiếu lại với
   `manifest.md` lưu ý 1/10 và với 65 file trong `sources/`.
2. **Điền ngày ban hành/hiệu lực cho 25 hàng `loaded = false`** bằng `corpus/document_meta.py`
   trích từ chính văn bản (không chép tay `candidates.md`), theo đúng mục "Nhận từ ticket
   11 (vòng 2)" ở trên; test mở rộng `tests/test_registry.py` cho nhóm PDF.
3. **Nhật ký nhiễu riêng của PDF** (`vbpl_pdf_parser._is_noise`: header CÔNG BÁO, khối
   người ký, số trang) theo ADR-0017 (khớp nguyên văn, có nhật ký) + test bằng 2–3 trang
   mẫu đã cắt ra fixture (không cần chạy cả file).
4. **Audit tiêu đề Chương/Mục nhánh PDF**: mở rộng luật ticket 09 cho PDF, test bằng
   fixture trang có tiêu đề thật + dòng chỉ gồm số/ký hiệu (đã có ca trong `tests/test_pdf_only_units.py`).
5. **Cổng "không mất chữ" cho phần cắt trước seam**: hôm nay `_cut_signature` (HTML) và
   `_is_noise` (PDF) cắt trước `classify_text_blocks` nên cổng của ticket 09 không thấy;
   viết cổng đối chiếu "trang đọc được = trang parse + trang trong errata/nhật ký" cho
   nhánh PDF bằng code (không cần máy mạnh).
6. **Mở rộng `tests/test_chunk_invariants.py` cho đơn vị PDF**: cùng bộ bất biến (a)–(f)
   chạy trên `chunk_document` của 12 văn bản PDF, ghim số chunk sau khi đo trên Arch.
7. **Bộ lọc theo Điều cho văn bản PDF sửa nhiều văn bản** (nếu cần): 24/2026 đã xong; các
   văn bản PDF khác chưa thấy ca cần lọc.

### Đã làm trên Ubuntu (việc 1 → 2 → 5 → 3 → 4 được duyệt; 6 và 7 không làm)

**Việc 1 — registry 13 văn bản PDF.** `docs/corpus/units.toml`: 12 văn bản trong danh sách
(+ `218/2026/NĐ-CP` cũng có file) khai `source`/`sources` + `parser = "vbpl_pdf"` + `loaded
= false` (cờ khai tường minh; `registry.Document.loaded` đọc cờ này thay vì suy từ
`source`, nhờ vậy `documents.jsonl` không gọi parse nhầm). PDF nhiều part dùng `sources`
theo thứ tự (58/VBHN: p1+p2; 51/2024: p1..p4) — `doc_id` từng part thêm hậu tố `#pN` khi
parse (manifest lưu ý 10); 27/29-VBHN giữ bản Công báo (bản `.signed.pdf` cùng nội dung).
Test: `test_pdf_documents_declare_sources_and_stay_unloaded`, `test_pdf_sources_are_named_in_manifest`.

**Việc 2 — ngày ban hành/hiệu lực cho 25 hàng `loaded = false`.** `document_meta.py` có
thêm bản dùng trên **text** (`issued_date_in_text`, `effective_candidates_in_text`,
`effective_date_in_text`) để đọc trang đầu PDF (`pdftotext -f 1 -l 1`, việc nhẹ). Kết quả:
trích được ngày cho 7 văn bản (65/2026, 74, 62/2026, 47/2024, 71/2025, 218/2026, 51/2024)
và ngày hiệu lực của văn bản gốc cho 5 VBHN (49, 55, 65/2026, 74, 51/2024). **Không trích
được thì để trống + ghi lý do trong `status_note`** (ngày ký ở ảnh trang ký: 49/55/58;
trang 1 là bìa Công báo: 27, 58; Điều hiệu lực ở trang sau: 36-BYT, 62/2026, 47/2024,
71/2025, 218) — danh sách ngoại lệ có tên trong test, không chép tay từ `candidates.md`.
VBHN lấy ngày hiệu lực của văn bản gốc (`consolidated=True`) và **bỏ** giá trị lấy từ
trang 1 khi trang 1 chỉ nhắc 72/2025, 24/2026 (29/VBHN) — thà trống còn hơn sai. Test:
`test_pdf_dates_come_from_the_document_page_one` (11 tham số hoá),
`test_pdf_dates_do_not_contradict_candidates_md`, `test_unloaded_documents_have_no_dates_without_extraction`.

**Việc 5 — cổng "không mất chữ" cho phần cắt trước seam.** Module mới
`corpus/seam_gate.py` với hai hàm thuần: `html_tail_cut_violations` (phần `_cut_signature`
bỏ phải là **đuôi liền mạch** và không chứa dòng mở đầu provision) và
`pdf_page_violations` ("trang đọc được = trang có chữ + nhật ký/errata", kèm cảnh báo
errata thừa khi text layer vẫn tốt). Test `tests/test_seam_gate.py`: **32 test**, gồm cổng
thật trên **cả 25 file HTML** (`test_html_signature_cut_is_a_clean_tail`), đếm lại số file
bị cắt (≥10), fixture cho nhánh PDF, và **phép đọc thật bằng `pdftotext` từng trang** cho
2 PDF nhỏ (74/2026 9 trang, 36-BYT 14 trang) đối chiếu `_PAGE_ERRATA` — không file nào có
trang không chữ mà cũng không có errata.

**Việc 3 — nhật ký nhiễu PDF.** `_noise_pattern` tách khỏi `_is_noise` để nhật ký ghi
**tên mẫu đã khớp** (`pdf:so-trang`, `pdf:tieu-de-trang`, `pdf:header-cong-bao`,
`pdf:nguoi-ky-cong-bao`) kèm `position` = "page N margin|body"; trang bị thay bằng errata
ghi một mục `action="errata"`; mọi mục vào `log` sẵn có của `parse_vbhn_pdf` (ADR-0017:
khớp theo luật vị trí + mẫu, không quét chữ phẳng). Test tổng hợp ở `tests/test_seam_gate.py`
(`test_pdf_noise_pattern_names_the_rule`) — **chưa kiểm trên PDF thật** (xem danh sách Arch).

**Việc 4 — audit tiêu đề Chương/Mục nhánh PDF.** Luật dùng chung `classify_text_blocks`:
dòng chỉ gồm số/ký hiệu **không** thành tiêu đề (`isupper()` False), số Chương dán liền giải
theo dãy liên tục (việc A) — test tổng hợp
`test_chapter_title_rule_rejects_number_and_symbol_lines` (`Chương IINHỮNG QUY ĐỊNH CHUNG`
→ `Chương II` + tiêu đề `NHỮNG QUY ĐỊNH CHUNG`, `123`/`---` không lọt vào tiêu đề).

**Chỗ dừng lại (không làm được trên Ubuntu):** mọi khẳng định về nhánh PDF vẫn **chờ máy
Arch** — 26 test PDF hiện có, nhật ký nhiễu trên trang thật, audit tiêu đề trên PDF thật,
cổng trang cho các PDF lớn, số chunk/thống kê của 12 đơn vị PDF (việc 6), bộ lọc theo Điều
cho PDF (việc 7).

**Artifact:** KHÔNG dựng lại `docs/corpus/artifacts/` trong lượt này — bản dựng hiện tại
(với `build.py` đang được tích hợp ticket 16) đổi **mọi** dòng `provisions.jsonl` (thêm
trường trạng thái + mã Bản corpus mới) nên để chủ dự án dựng lại sau khi ticket 16 xong
(artifact đã được khôi phục về đúng HEAD).

### Danh sách test PHẢI chạy trên Arch (chủ dự án ghi vào HANDOFF)

1. `uv run --extra dev pytest tests/test_vbpl_pdf_parser.py tests/test_pdf_only_units.py -q`
   — 26 test PDF hiện có (chưa chạy lần nào trên bản này; đây là hồi quy chính của ticket 09
   + 07 + 05 trên nhánh PDF).
2. `uv run --extra dev pytest tests/test_seam_gate.py -q` — cổng seam; phần HTML đã xanh
   trên Ubuntu, phần PDF chạy lại trên Arch (đọc `pdftotext` từng trang cho **cả** PDF nhỏ
   lẫn lớn, đối chiếu `_PAGE_ERRATA`).
3. Sau khi chạy 1–2: xác nhận nhật ký nhiễu PDF (`log` của `parse_vbhn_pdf`) trên vài trang
   thật (header Công báo, số trang, người ký) và **không** có dòng luật nào bị ghi là nhiễu.
4. Audit tiêu đề Chương/Mục trên 12 đơn vị PDF: mọi `title` phải là tiêu đề thật (không
   phải số trang, ký hiệu, đoạn viết hoa khác) và số Chương theo dãy liên tục.
5. Sau khi đặt `loaded = true` cho 12 văn bản PDF trong `units.toml`: dựng lại
   `docs/corpus/artifacts/` đủ **19 đơn vị** và chạy
   `tests/test_registry.py tests/test_corpus_build.py tests/test_chunk_invariants.py tests/test_chunk_index.py -q`
   (bất biến chunk (a)–(g) + index BM25 + ngày ban hành/hiệu lực 25/25 hàng).
6. Kiểm `doc_id` part của PDF nhiều part: `58/VBHN-BXD@2026-07-02#p1..#p2`,
   `51/2024/TT-BGTVT#p1..#p4` (thứ tự part + không trộn trang).

### Wave 1c trên máy Arch (08/10/2026) — số chốt, quyết định của kiến trúc sư

**Đã nạp đủ 19 đơn vị** (28 văn bản `index = true`, 38 hàng `loaded`, 50 hàng `documents.jsonl`):
32.040 provision, **11.879 ID duy nhất / 0 trùng**, 4.947 quan hệ, trạng thái 31.181 `con_hieu_luc`
/ 821 `bi_sua_doi` / 38 `bi_bai_bo`. Ngoài 12 văn bản PDF theo kế hoạch, `218/2026/NĐ-CP` cũng được nạp
(`index` vẫn `false`) vì quan hệ sửa đổi của nó là điều kiện để đơn vị 4 (58/VBHN) có nhãn trạng thái.

**Kiểm độc lập của kiến trúc sư, trên CÂY SẠCH** (`.worktrees/verify` = `5cbf2a0` + đúng 6 tệp của pi):
`pytest tests/test_registry.py tests/test_corpus_build.py tests/test_chunk_invariants.py tests/test_chunk_index.py -q`
→ **172 passed**; `pytest tests/ -q` → **538 passed** (766,9 giây); `ruff` sạch. Dựng lại artifact trên cây sạch
→ 50 documents / 32.040 provision / 4.947 quan hệ / 3409 mục nhật ký, khớp lời khai. `scripts/chunk_stats.py --build`
→ **3.199 chunk / trung vị 164 / p90 377 / p99 497 / max 763 / header > 2× thân 10,2% / 108 Khoản bị tách /
11 chunk tách trên 3 lá / 14 tail / 14 thân rỗng / 10 vượt trần mềm 512 / 0 vượt trần cứng 768** — khớp từng số.

**Đóng băng tham số (chốt 08/10/2026): `max_tokens = 512`, `leaf_max_tokens = 768`, `max_len = 1024`.**
Căn cứ: max 763 < 768 và 0 chunk vượt trần cứng. Số đo ba cấu hình (để chủ dự án quyết có mở trục ablation ở P2/P3)
đã ghi vào ADR-0016: 512 → 3.199 chunk; 1024 → 1.680 chunk (−47%, trung vị 254); 2048 → 1.167 chunk.

**Trả lời 5 câu hỏi (mục 9.9 báo cáo của pi):**
1. `documents.jsonl` thiếu `sources`: **THÊM** trường `sources` (danh sách tệp theo thứ tự part) vào `_DOC_FIELDS`
   để hàng artifact tự mô tả được nguồn; đã giao opencode. Không thay `source` (một tệp) — giữ nguyên nghĩa cũ.
2. 218/2026: **3 ca null còn lại là ĐÚNG**, không phải lỗi — ba địa chỉ đó (`12/6/b`, `21/3/a`, `45/4/b`) chỉ tồn
   tại ở bản gốc `158/2024` (`index = false`), bản VBHN không có; note "không có trong" là thông tin trung thực.
   Không thêm bất biến "null phải bằng 0".
3. 14 chunk `article` thân rỗng: **GIỮ** — câu luật nằm ở chính dòng tiêu đề Điều, đã có trong `header`
   (kiểm 14/14). Dời tiêu đề vào thân sẽ lặp chữ và đổi số token. Đã ghi vào ADR-0016.
4. Cổng "không mất chữ" nhánh PDF mới ở mức TRANG: **ghi nhận là khoảng trống**, đưa vào `HANDOFF.md` thành việc nhỏ
   (cần cổng mức block như ticket 09 đã làm cho HTML); bằng chứng hiện tại là kiểm tay multiset 17 part = 0 mất chữ.
5. Số đóng băng: **xác nhận** (xem trên) + ADR-0016 đã cập nhật số 19 đơn vị.

**Việc chưa làm trong wave 1c (không chặn đóng băng):** mốc (7) rà lại audit từ vựng trên 19 đơn vị
(phương pháp ở `reports/prompts/lexical-audit-method.md`) — chuyển sang HANDOFF/backlog.

**Cơ chế errata đã được QA độc lập bằng ảnh** (omp, 3 lượt): không trang nào bị bỏ oan; 2 trang gõ lại khớp từng đoạn;
`51/2024#p4` xác nhận toàn ảnh biển báo. Kiểm chéo của kiến trúc sư bằng số đo: trang trắng PNG 1.200 byte / 0 ảnh nhúng.

### Mốc (7) — audit từ vựng trên đủ 19 đơn vị (omp, 08/10/2026; kiến trúc sư đã kiểm lại số)

Engine riêng của omp (KHÔNG dùng công cụ của pi), 25 cặp hỏi như audit 16 văn bản, corpus = Bản chốt
`2026-10-08@bfc575b04422` (3.199 chunk, chưa áp trạng thái để so tương đối). Kết quả:

- **Đời thường top-5: 12/25** (trước 13/25) và **theo luật top-5: 11/25** (trước 14/25) — thêm 12 văn bản PDF
  làm **xáo trộn thứ hạng cả hai chiều**: tốt lên (P02 vượt đèn đỏ luật 7→3; P08 chở quá người đời 50→8;
  P11 giữ xe >50→5 đời và 1 luật), tệ đi (P03 nồng độ cồn luật 2→40; P10 tước bằng rượu đời 3→50+;
  P14 CSGT luật 4→50+; P22 cà vẹt luật 1→50+ — nhưng gold P22 là `79/2024` **ngoài** 19 đơn vị nên trượt là tất yếu).
- **Còn đúng 4 cụm 0 hit** sau khi có Luật 36/2024 (qua VBHN 55) + 11 văn bản PDF khác: **"vượt đèn đỏ",
  "phạt nguội", "cà vẹt", "bấm còi"**. Hết 0 hit: **"xe tải"** (4 chunk, nhờ Luật 35/2024 qua VBHN 49) và
  **"xe đạp điện"** (2 chunk: `151/2024 Điều4.Khoản3`, `55/VBHN Điều34.Khoản2`) — kiến trúc sư kiểm lại khớp.
- **Ca "cấp lại GPLX"** pi gặp khi chạy BM25 áp trạng thái: omp truy ra gốc là **viết tắt "GPLX" (0 hit trong
  3.199 chunk** — kiến trúc sư kiểm: 0 lần, trong khi "giấy phép lái xe" có **1.341** lần) + hiệu ứng áp trạng thái
  làm rớt chunk đúng; viết đầy đủ thì top-1 đúng (`12/2025:Điều20`). Không phải lỗi index.
- **Kết luận chuẩn hoá truy vấn (khuyến nghị, để chủ dự án quyết ở P2):** (a) mở rộng **viết tắt** là việc rẻ và có
  bằng chứng (GPLX, CSGT); (b) 4 cụm 0-hit cần **bảng đồng nghĩa nhỏ có nguồn**, không tự đặt; (c) **KHÔNG** viết lại
  truy vấn thành câu luật dài (P09/P10/P12/P21: câu ngắn idf cao thắng câu dài); (d) mọi so sánh phải trên **bộ 19
  đơn vị** vì việc nạp PDF đã đổi thứ hạng — gold set P2 phải dựng trên Bản corpus này.

### Mục (8) — kiểm footnote 1:1 trên 12 đơn vị PDF (omp, 08/10/2026; kiến trúc sư ghi lại)

Lý do làm: parser PDF vừa đổi **thứ tự đọc** (`rows.sort(-y1, x0)`, `9bb78fd`), mà footnote từng lệch chủ im lặng
khi block bị gộp (bài học MEMORY) — nên mốc gắn footnote phải được người khác kiểm lại.
Kết quả: **dãy số liên tục 1..N ở 8/8 văn bản có footnote số**; `parent = null` đều giải thích được (khối lịch sử
hợp nhất, tiêu đề Chương, vùng Phụ lục, văn xuôi trong mẫu); **10/10 mốc kiểm bằng ảnh đều gắn ĐÚNG** provision
(vd `27-fn2` → `Điều5.Khoản1`, `29-fn2` → `Điều5.Khoản4.Điểma`, `65-fn2` → `Điều4`, `74-fn2` → `Điều10.Khoản3`).
⇒ Bản sửa thứ tự đọc **không** làm lệch chủ footnote.

**Hai node rác nhỏ (ghi backlog, không sửa trong bộ đóng băng):** `58/VBHN` có 1 node cuối là **ô bảng** Sổ TAD
song ngữ (trang errata 27/28) và `62/2026/TT-BCA` có 1 node là **ô bảng mẫu** ("THU HỒI CON DẤU…") bị ghi thành
`kind="footnote"`. Hệ quả: 1 node rác trong 195 footnote của 58; với 62 thì footnote duy nhất là rác (đừng dùng).
Footnote là metadata (ADR-0016) nên **không ảnh hưởng chunk**; sửa sau đóng băng ở parser (đánh dấu đoạn errata/bảng là annex).
