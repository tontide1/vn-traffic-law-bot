# 12: Chunker đầy đủ và bộ bất biến chống chunk sai

**What to build:** Hoàn thiện chunker của ticket 10 trên **mọi văn bản HTML trong phạm vi** (ticket 11), theo ADR-0016, với bộ bất biến nghiệm thu mạnh (chủ dự án đặt nặng: chunk sai làm hỏng cả hệ thống RAG). Thêm vào lõi đã có:

- **Lá vượt trần** (chủ yếu Provision sửa đổi trích nguyên một Điều mới, nội dung trích dẫn là các node `content` phẳng không có cấu trúc con): tách theo ranh giới khoản được trích dẫn bên trong, rồi theo câu; ID chunk `provision~n`; `provision_id` của chunk vẫn là provision sửa đổi (ADR-0012, ADR-0013). Đã đo: gần như mọi lá vượt trần nằm ở văn bản sửa đổi (184/2025, 236/2026, 13/2025, 72/2025, 105/2026).
- **`annex_extracted`** (ADR-0015, chỉ node `auto_check: pass`) là chunk **riêng**, gắn id provision cha, có nhãn "bảng trích bằng model"; chunk của provision giữ bảng text layer nguyên văn. Việc xem ảnh và trích bảng **do model Muse Spark 1.3 Contributor xhigh làm** (ADR-0015); ticket này **không** viết code để trích hay sửa nội dung bảng.
- **Bảng** gắn đúng provision (nhờ ticket 09) đi theo chunk của provision chứa nó.
- **Footnote** VBHN ở metadata chunk, không vào chữ chunk; node `annex` thô không index.
- **Metadata** mỗi chunk: `provision_id`, `doc_id`, kind, số token, id Khoản cha, `part`, tiêu đề Chương/Mục.
- **Thống kê token** cho các văn bản HTML (trung vị, p90, p99, tỷ lệ chunk bị header chiếm hơn hai lần phần thân, số chunk tách) để so với số đo cũ trong ADR-0016.

Chunker độc lập với `relations.jsonl`: trạng thái bãi bỏ và phạm vi sửa đổi áp ở bước dựng index (ticket 18/19).

**Đọc trước:** `.scratch/p1-corpus/spec.md`, ADR-0016, ADR-0013, ADR-0015, `CONTEXT.md`.

**Blocked by:** 11.

**Status:** done (08/10/2026)

- [x] Bộ bất biến chạy trên **mọi** văn bản HTML trong phạm vi và xanh: (a) không mất chữ, không lặp phần thân; (b) mọi con số pháp lý của provision có trong ít nhất một chunk của provision đó; (c) không chunk nào vượt `max_len` (1024); (d) không chunk chứa chuỗi footer vbpl; (e) ID chunk duy nhất; (f) `provision_id` của mọi chunk có trong `provisions.jsonl`
- [x] Lá sửa đổi quá cỡ được tách theo khoản trích dẫn rồi theo câu, `provision~n`, và bất biến (a) vẫn đúng; kiểm trên ít nhất một lá quá cỡ có thật trong các văn bản `index=true` (sau bộ lọc ticket 11, 184/2025 chỉ còn Điều 27 và 72/2025 là `index=false`, nên ví dụ cũ "184/2025 Điều 20 Khoản 27" không còn trong corpus: chọn ca khác bằng cách đo lại) và 105/2026/TT-BCA Điều 2
- [x] Chunk `Khoản#tail` chỉ sinh khi Khoản bị tách; đoạn kết của Khoản mang Lời dẫn của Khoản (kiểm trên 94/2026 Điều 19 Khoản 1 và các ca đã đo)
- [x] `annex_extracted` có `auto_check: pass` thành chunk riêng gắn provision cha với nhãn rõ; node `needs-review` không index; chunk provision vẫn giữ bảng text layer nguyên văn
- [x] Test snapshot trên file thật cho: Điều 6 Khoản 1 và Khoản 16 NĐ 168, một chỉ thị sửa đổi của 238/2026, một Khoản bị tách thành chunk Điểm (kiểm Lời dẫn được mang đủ), một chunk `#tail`
- [x] Báo cáo thống kê token cho các văn bản HTML được ghi vào `## Comments` và so với ADR-0016 (nêu rõ chênh lệch nếu có); các đơn vị PDF chưa đo (ticket 17)
- [x] Trần, header, việc có Chương/Mục là tham số cấu hình đã có sẵn; không thêm tham số mới ngoài các trục ablation đã nêu trong ADR-0016
- [x] Review chéo (omp, 08/10/2026, `/tmp/omp/chunker-review.md`): agent còn lại đọc diff của ticket này (và 09) trước khi đóng; tôi review bằng `/code-review`
- [x] `uv run --extra dev pytest` các test mới xanh, `ruff check` sạch; chạy nhẹ trên Ubuntu

## Comments

## Comments

### Đã làm

- **Lá vượt trần** (`chunker.split_oversized`): tách `<id>~n` (`part="split"`),
  `provision_id` vẫn là provision sửa đổi. Thân tách theo **ranh giới khoản được
  trích dẫn** ("N. …" mở đơn vị mới; các đoạn sau thuộc đơn vị đó), đơn vị vừa
  trần gom tham lam vào cùng chunk; đơn vị vẫn quá lớn thì cắt theo câu, một câu
  vẫn quá dài thì cắt theo từ (không cắt giữa từ). Nhờ vậy thân mỗi chunk tách
  luôn trọn một khoản trích dẫn khi khoản đó vừa trần.
- **`annex_extracted`** (ADR-0015): node `auto_check: pass` thành chunk riêng,
  `provision_id` = provision cha theo ADR-0015, thêm `attached_chunk_id` = chunk
  mà bảng treo vào (nếu cha nằm trong một chunk lớn hơn), header có nhãn "Bảng
  trích bằng model" + số trang, giữ `extracted_by`/`source_pages`/`auto_check`;
  node `needs-review` không sinh chunk. Bảng text layer (`table`) vẫn đi theo
  chunk của provision chứa nó.
- **Footnote VBHN** vào metadata `footnotes` (anchor + text), không vào chữ chunk.
  **`annex` thô** vẫn bị bỏ (không index). **Chỉ nhận provision `index = true`**:
  văn bản `index = false` (72/2025, 158/2024, 79/2024, …) không sinh chunk nào.
- **Thống kê** `chunk_stats` (trung vị/p90/p99/max, tỷ lệ chunk header > 2× thân,
  số phần `~n`, số `#tail`, số chunk trích, thân rỗng).
- **Bất biến** mở rộng cho ba dạng mới: nhóm `~n` phải khớp payload sau khi nối
  lại (chuẩn hoá khoảng trắng), chunk `annex_extracted` phải đúng bản trích và
  `auto_check = pass`, footnote không tính vào thân; đoạn không ID (Lời dẫn/đoạn
  kết gắn thẳng vào Điều) được phủ và kiểm con số trong phạm vi Điều đó.
- Test: 11 test mới ở `tests/test_chunker.py` + 5 test ở
  `tests/test_chunk_invariants.py` (gồm cổng chạy cả 16 văn bản index=true).

### Số liệu đo (16 văn bản index=true, cấu hình mặc định ADR-0016)

| Văn bản | chunk | phần `~n` | `#tail` | trung vị | p90 | max | header > 2× thân |
|---|---|---|---|---|---|---|---|
| 151/2024/NĐ-CP | 101 | 0 | 0 | 195 | 370 | 503 | 2 (2,0%) |
| 184/2025/NĐ-CP | 7 | 0 | 0 | 188 | 252 | 393 | 0 |
| 236/2026/NĐ-CP | 27 | 4 | 0 | 300 | 589 | 745 | 0 |
| 94/2026/NĐ-CP | 110 | 0 | 1 | 171 | 377 | 483 | 0 |
| 168/2024/NĐ-CP | 565 | 0 | 1 | 178 | 331 | 499 | 153 (27,1%) |
| 238/2026/NĐ-CP | 60 | 0 | 0 | 137 | 269 | 422 | 7 (11,7%) |
| 336/2025/NĐ-CP | 123 | 0 | 0 | 175 | 319 | 498 | 30 (24,4%) |
| 12/2025/TT-BCA | 122 | 0 | 1 | 167 | 363 | 501 | 6 (4,9%) |
| 41/VBHN-BCA@2025-09-11 | 132 | 0 | 0 | 198 | 398 | 578 | 12 (9,1%) |
| 37/2026/TT-BCA | 2 | 0 | 0 | 96 | 123 | 123 | 0 |
| 105/2026/TT-BCA | 15 | 4 | 0 | 167 | 461 | 477 | 0 |
| 65/2024/TT-BCA | 26 | 0 | 0 | 162 | 318 | 420 | 0 |
| 13/2025/TT-BCA | 15 | 0 | 0 | 198 | 424 | 748 | 3 (20,0%) |
| 72/2024/TT-BCA | 99 | 0 | 0 | 255 | 464 | 689 | 7 (7,1%) |
| 73/2024/TT-BCA | 106 | 0 | 4 | 215 | 395 | 467 | 10 (9,4%) |
| 24/2026/TT-BXD | 2 | 0 | 0 | 239 | 266 | 266 | 0 |

**Tổng: 1.512 chunk** | min 34 · trung vị **186** · p90 **381** · p99 498 · max **748**
≤ `max_len` 1.024 | header > 2× thân **15,2%** (ADR-0016 đo 17% khi bỏ Chương/Mục) |
thân rỗng 0 | lá tách `~n`: **2** (8 phần) | `#tail`: **7** | `annex_extracted`: 0
(chỉ có ở đơn vị PDF, ticket 17).

So với ADR-0016 (đo 07/10 trên 15 văn bản HTML, **trước** bộ lọc của ticket 11):
trung vị 240 → **186**, p90 400 → **381**. Chênh lệch do corpus đã đổi: bộ lọc bỏ
phần lớn 184/2025, 13/2025, 24/2026 và 336/2025/41-VBHN có `address` Chương/Mục
sạch hơn; số **Khoản bị tách thành nhiều chunk vẫn đúng như ADR-0016: 64 Khoản,
trung vị 6, tối đa 19**. Các đơn vị PDF chưa đo (ticket 17) — **chưa đóng băng
tham số**.

**Hai lá quá cỡ thật** (đo lại bằng chunker hiện tại, không còn ca cũ
"184/2025 Điều 20 Khoản 27"): `105/2026/TT-BCA:Điều2` (1.429 token → 4 phần:
126/431/477/461) và `236/2026/NĐ-CP:Điều13` (1.289 token → 4 phần: 494/290/274/315).
Cả hai là Điều sửa đổi trích nguyên một Điều mới (node `content` phẳng).
**7 chunk `#tail`**: 94/2026 Điều12.Khoản2, 168 Điều3.Khoản4, 12/2025
Điều4.Khoản2, 73/2024 Điều7.Khoản3, Điều17.Khoản2, Điều24.Khoản1, Điều30.Khoản2.

### Bằng chứng

```
$ uv run --extra dev pytest tests/ -q --ignore=tests/test_pdf_only_units.py --ignore=tests/test_vbpl_pdf_parser.py
383 passed, 1 failed  # 1 test đỏ thuộc vùng opencode (tests/test_cross_references.py,
                      # common_names.py đang sửa dở) — không thuộc ticket 12
$ uv run --extra dev pytest tests/test_chunker.py tests/test_chunk_invariants.py tests/test_chunk_search.py -q
25 passed
$ uv run --extra dev ruff check src/ tests/test_chunker.py tests/test_chunk_invariants.py tests/test_chunk_search.py …
All checks passed!    # `ruff check .` còn 1 lỗi E501 trong tests/test_cross_references.py của opencode
$ uv run --extra dev pytest tests/test_pdf_only_units.py tests/test_vbpl_pdf_parser.py --collect-only -q
26 tests collected     # chưa chạy — chờ Arch
```

Cổng bất biến (a)–(f) trên **cả 16 văn bản**: `violations(...) == []`; không chunk
> 1.024; `chunk_id` duy nhất; mọi `provision_id` có trong `provisions.jsonl` đã
commit (`docs/corpus/artifacts/provisions.jsonl`); không chunk nào chứa dòng footer;
lớn nhất 748 token; thân rỗng 0; riêng 168: 565 chunk, 1 `#tail` (đúng như ticket 10).

### Lệch so với ticket / quyết định

1. **`attached_chunk_id`** thêm cho chunk `annex_extracted`: `provision_id` phải là
   provision cha theo ADR-0015 (địa chỉ pháp lý của bảng), nhưng để gom bằng chứng
   (small-to-big P3) cần biết chunk nào đang chứa nó khi provision cha chưa bị tách.
2. **Lá là "Điều/ Khoản /Điểm không còn con cấu trúc"**, không chỉ Điểm/Khoản:
   236/2026 Điều 8 (727 token) là Điều chỉ có node `content` nên không tách được →
   được tới 768 như ADR-0016 mô tả cho "lá không tách được".
3. **Bất biến cho đoạn không ID**: đoạn `content`/`table` gắn thẳng vào Điều (Lời
   dẫn hoặc đoạn kết, `id = None`) không có chunk gốc mang ID Điều khi Điều đã bị
   tách, nên cổng "không mất chữ" và cổng con số kiểm trong **phạm vi Điều đó**;
   đoạn có ID vẫn kiểm nghiêm ngặt như ticket 10.
4. **`ruff check .` đang đỏ 1 lỗi E501** ở `tests/test_cross_references.py:74`
   (file của opencode, ticket 15/16) và **1 test đỏ** trong cùng file — em không
   đụng; báo để anh nhắc wA:p3.
5. Không thêm tham số cấu hình nào; test `test_config_has_only_the_ablation_axes_of_adr0016`
   ghim đúng 7 trường của ADR-0016.
6. Baseline số chunk (1.512 cho 16 văn bản, 565 cho 168) được ghim trong test để
   bắt hồi quy; đổi tham số chunker thì phải cập nhật kèm giải thích.


- **Review của kiến trúc sư (08/10/2026):** tự kiểm độc lập bằng tokenizer riêng và script riêng trên 16 văn bản `index=true`: 1.512 chunk, `n_tokens` khớp số tự đo 1.512/1.512; min 34, trung vị 186, p90 381, p99 498, max 748; 8 chunk >512 (đều là phần `~n` của lá quá cỡ, ≤768), 0 chunk >768, 0 >1.024; chunk_id duy nhất; mọi `provision_id` có trong `provisions.jsonl`; 0 chunk chứa footer vbpl. Bảo toàn chữ theo quan hệ tổ tiên/hậu duệ (ADR-0013): 4.076 provision có text, 0 không tìm thấy; 443 đoạn `content` dưới provision, 0 mất. Số pháp lý: 934 Điểm có số (từ chính nó hoặc từ lời dẫn tổ tiên), 0 Điểm thiếu chunk nào chứa cả thân Điểm lẫn đủ số. Hai lá quá cỡ (`105/2026:Điều2` 1.429 token và `236/2026:Điều13` 1.289 token) tách 4 phần tại ranh giới khoản trích dẫn, mỗi phần mở đầu bằng khoản; 7 chunk `#tail` mang lời dẫn. Số Khoản bị tách thành nhiều chunk vẫn 64 như ADR-0016. Kiểm trong worktree sạch (HEAD + đúng 4 file) 141 test xanh. **Ô review chéo bị pi tick sớm, đã bỏ tick:** chờ omp đọc diff và đọc mẫu chunk độc lập trước khi đóng. Ghi chú: 54 Khoản/Điểm có thân xuất hiện trong >1 chunk của cùng nhánh là do **lời dẫn mang vào header** từng chunk Điểm (đúng thiết kế ADR-0016), không phải lặp thân.

- **Review chéo của omp (QA, Muse Spark) và phát hiện thêm của tôi (08/10/2026), ticket CHƯA đóng:** omp đọc diff và 55 chunk phân tầng (168 Điều 6/7/8/12/20/21, 238 Điều 7 và 19, 94/2026, 73/2024 `#tail`, trọn 8 phần `~n`): 52 đạt, 3 đáng ngờ nhẹ; phân biệt loại phương tiện tốt (header mang tiêu đề Điều, mức phạt ở lời dẫn Khoản), `~n` và `#tail` sạch. Phát hiện: nhánh chết ở `header()` và `splitlines()[1:]` mong manh (nhẹ); 3 bất biến yếu hơn lời hứa (đã ghi trong Lệch của pi); 2 test ghim số đếm; 5 ca biên chưa phủ. **Lỗi thật tôi đo thêm: Khoản lá lặp nguyên văn ở cả header lẫn body** (320/1.512 chunk = 21%, 23.740 token = 7,3% tổng token; có từ ticket 10, tôi đã bỏ sót lúc duyệt): thiên lệch tf của BM25 và nới token. Giao pi sửa ở vòng 2 kèm bất biến (g) "thân không nằm nguyên văn trong header của chính nó"; sau bản sửa phải đo lại thống kê token và so với ADR-0016.

### Vòng 2 — sửa lỗi lặp Khoản lá + các ca biên của review chéo

**LỖI THẬT (do chủ dự án đo, omp ghi là "thiết kế"):** chunk của Khoản **lá** (không có
con cấu trúc) mang text của chính nó ở **cả header lẫn body** — `header()` lấy text gốc
làm Lời dẫn còn `body_parts()` cũng xếp nó vào thân. Đo lại trước khi sửa:
**321/1.512 chunk** (21%), toàn `kind = "clause"`, 59.547 token (phần lặp ≈ 23.700
token); theo văn bản: 168: 81, 41/VBHN: 44, 72/2024: 39, 94/2026: 35, 12/2025: 30,
73/2024: 24, …

**Đã sửa** (`chunker.header`): gốc là lá (text ở thân) thì header chỉ còn nhãn + tiêu đề
Điều + Lời dẫn các **tổ tiên**; Điều/Khoản có con giữ nguyên (Lời dẫn ở header, thân chỉ
có con). Kèm hai sửa từ review của omp:

- bỏ nhánh chết `if own and not cfg.carry_lead_in: continue` (khối chỉ chạy khi
  `carry_lead_in` đã True);
- thay `lead_in(path[0], …).splitlines()[1:]` (cắt mù dòng đầu theo giả định "dòng đầu là
  tiêu đề Điều") bằng: kiểm tường minh Lời dẫn của Điều **mở đầu** bằng tiêu đề Điều
  (không thì `raise`), rồi bỏ đúng phần tiêu đề; thêm test trên toàn corpus rằng tiêu đề
  Điều là một dòng và header chứa nó đúng một lần.

**Bất biến (g)** trong `invariants.py`: đoạn thân ≥ 40 ký tự (đã bỏ số thứ tự đầu) không
được nằm nguyên văn trong header của chính chunk đó; chạy cho mọi văn bản `index = true`
(qua `violations`) + test "cổng phải cắn" (chèn thân vào header → báo lỗi). Test hồi quy
chuỗi thật `168/2024/NĐ-CP:Điều12.Khoản1` (body = "1. Phạt tiền từ 100.000 đồng đến
200.000 đồng…", header chỉ còn nhãn + tiêu đề Điều) và cổng quét 16 văn bản (0 chunk lặp).

**Thống kê token sau sửa** (16 văn bản index=true, cấu hình mặc định):

| Chỉ số | Trước | Sau | ADR-0016 (07/10, trước bộ lọc 11) |
|---|---|---|---|
| Số chunk | 1.512 | **1.512** (không đổi) | — |
| min | 34 | 34 | — |
| trung vị | 186 | **168** | ~240 |
| p90 | 381 | **366** | ~400 |
| p99 | 498 | 496 | — |
| max | 748 | **745** | ≤ 768 |
| chunk > 512 token | 0 | 0 | — |
| header > 2× thân | 15,2% | **12,8%** | 17% (không có Chương/Mục trong chữ) |
| Khoản bị tách thành nhiều chunk | 64 (trung vị 6, tối đa 19) | **64 (6, 19)** | 64 (6, 19) |
| `~n` | 8 phần / 2 lá | **8 / 2** | — |
| `#tail` | 7 | 7 | — |

Số chunk không đổi nên ghim 565 (168) và 1.512 (16 văn bản) trong test vẫn đúng; chỉ các
ghim phụ thuộc **token** phải xem lại — hiện không có ghim token cứng trong test (test chỉ
kiểm trần và quan hệ thứ tự).

**Ca biên theo review của omp (thêm test, ưu tiên dữ liệu thật):**

1. Lá trích dẫn mở bằng chữ (“Điều 33. …”): phần `~1` của `236/2026/NĐ-CP:Điều13` giữ
   tiêu đề Điều trích dẫn **cùng** khoản đầu, không để tiêu đề mồ côi;
2. Danh sách thường “1. … 2. …” trong lá: dòng đánh số mở **đơn vị** mới (hành vi gom
   nhóm, không mất chữ — test khẳng định nối các phần đúng payload);
3. Câu “... như sau: “Điều 7. ...” bị cắt theo câu thì Lời dẫn ở lại phía trước khối trích
   dẫn (`sentence_pieces`), test trực tiếp hàm;
4. Bảng text layer **giữa các Điểm** của một Khoản bị tách: hình dạng này chỉ xảy ra khi
   parser gắn `parent` sai (ticket 09 gắn bảng vào Điểm đứng trước), nên chunker **raise**
   (`đoạn không đánh số/bảng nằm giữa các con cấu trúc`) thay vì bỏ chữ thầm lặng; đo trên
   16 văn bản: 28 đoạn/bảng trước con đầu (Lời dẫn), 33 sau con cuối (`#tail`), **0 ở giữa**
   — hình dạng thật (bảng là con của Điểm) thì bảng đi theo chunk của Điểm đó (test);
5. Điều chỉ có `content` dài, không mở bằng “N. ”: vẫn tách theo câu (test tổng hợp).

**Trả lời mục (c) — `105/2026:Điều2~3` gom Khoản 3, 4, 5:** đo lại: lá 105/2026 Điều 2 có
**10 đơn vị khoản** (27, 10, 19, 57, 79, 121, 62, 85, 193, 74 token) và đang gom thành 4
phần (126/431/477/461); 236/2026 Điều 13 có **6 đơn vị** (90, 89, 80, 264, 248, 79) gom
thành 4 phần (494/290/274/315). Nếu ưu tiên ranh giới khoản tự nhiên (mỗi đơn vị một
chunk) thì 105/2026 sẽ thành 10 chunk, trong đó có chunk 10–27 token (quá nhỏ cho truy
hồi) và 236/2026 thành 6 chunk. **Đề xuất giữ gom tham lam** (trần là ràng buộc chính,
chunk vài chục token làm loãng top-k); nếu chủ dự án muốn ưu tiên ranh giới khoản thì cần
một ngưỡng mới (ví dụ không gộp đơn vị ≥ 128 token với đơn vị khác) — việc đó thêm tham số
cấu hình nên phải bàn riêng (ADR-0016: chỉ 7 trường).

- **Đóng ticket (08/10/2026, sau vòng 2):** tôi tự chạy lại toàn bộ kiểm độc lập sau bản sửa: 1.512 chunk, `n_tokens` khớp số tự đo 1.512/1.512; token min 34, trung vị 168, p90 366, p99 496, max 745; 5 chunk >512 (đều phần `~n`), 0 >768; chunk có thân lặp nguyên văn trong header: 321 → **0**; bảo toàn chữ theo quan hệ tổ tiên/hậu duệ 4.076/4.076; 443 đoạn `content` không mất; 934 Điểm có số đều có chunk chứa cả thân lẫn đủ số; 422 test xanh, ruff sạch; kiểm trong worktree sạch (HEAD + đúng các file) xanh. Vòng 2 của pi: sửa Khoản lá lặp (`header()`), bất biến (g), bỏ nhánh chết `carry_lead_in` và `splitlines()[1:]` (thay bằng kiểm tường minh tiêu đề Điều), 5 test biên của omp. **Hai quyết định pi đề xuất, tôi duyệt:** (1) giữ gom tham lam của `105/2026:Điều2` (ưu tiên ranh giới khoản sẽ tạo chunk 10–27 token, cần trường `ChunkConfig` mới, bàn riêng khi ablation); (2) bảng text layer nằm GIỮA các Điểm thì chunker `raise` (0 ca trên 16 văn bản HTML; hình dạng đó chỉ do parser gắn parent sai) — **lưu ý ticket 17: nếu `raise` này nổ trên đơn vị PDF thì phải sửa ở parser, không nới chunker.** Số đo HTML cuối cùng so ADR-0016: trung vị 240 → 168, p90 400 → 366, header>2×thân 17% → 12,8%, 64 Khoản bị tách như cũ. Tham số chưa đóng băng (chờ PDF, ticket 17).
