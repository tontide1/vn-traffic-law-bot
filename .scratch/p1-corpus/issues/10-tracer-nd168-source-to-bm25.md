# 10: Tracer: NĐ 168 từ nguồn đến tìm kiếm BM25

**What to build:** Một lát cắt mỏng chạy **trọn đường ống trên một văn bản**: file nguồn NĐ 168/2024/NĐ-CP → provision sạch (ticket 09) → chunk → tìm kiếm BM25 trả chunk đúng. Mục đích: lộ lỗi đường ống sớm, trước khi nhân ra 16 văn bản. Gồm:

- **Registry tối thiểu** (TOML, do người duy trì) với một đơn vị (168); định dạng này sẽ được mở rộng ở ticket 11, nên giữ gọn nhưng đúng hướng (đơn vị → nguồn → số hiệu → loại → ngày → hiệu lực → cờ index).
- **`provisions.jsonl`** của 168 (có mã Bản corpus: ngày build + commit), cùng **bản markdown xem** sinh từ nó (mỗi provision một mục có ID; không commit).
- **Chunker lõi** theo ADR-0016: phân hoạch theo cây, mang Lời dẫn cha, header = nhãn ngắn của văn bản + tiêu đề Điều + Lời dẫn các cha (tiêu đề Chương/Mục là metadata), trần 512 token tính cả header (lá không tách được tới 768), `max_len` 1024, chunk `Khoản#tail` cho đoạn kết của Khoản. Đếm token bằng tokenizer thật của `AITeamVN/Vietnamese_Embedding` đọc bằng thư viện `tokenizers`; **tra tài liệu `tokenizers` bằng `ctx7` trước khi viết**; không commit file tokenizer (17 MB), chỉ ghi hash và cách tải, test dùng cache.
- **Tìm kiếm BM25** trên chunk bằng BM25 tự viết và tokenizer pháp lý hiện có (ADR-0014).
- **Bộ bất biến** chạy được trên 168.

Chưa gồm: Qdrant, PG, quan hệ, văn bản khác, đoạn lá sửa đổi quá cỡ (không có ở 168).

**Đọc trước:** `.scratch/p1-corpus/spec.md`, ADR-0016, ADR-0017, ADR-0013, ADR-0014, `CONTEXT.md` (Lời dẫn, Chunk).

**Blocked by:** 09.

**Status:** done

- [x] Registry tối thiểu đọc được bằng thư viện chuẩn (`tomllib`), có test đối chiếu với `docs/corpus/candidates.md` (168 phải là ✅) và với file nguồn thật
- [x] `provisions.jsonl` của 168 dựng được và tái lập: hai lần dựng cho kết quả byte-identical
- [x] Bản markdown sinh được từ `provisions.jsonl` (không commit)
- [x] Chunker lõi: chunk Điểm mang Lời dẫn của Khoản (chunk `Điều6.Khoản1.Điểmb` hoặc cha của nó chứa "Phạt tiền từ 400.000 đồng đến 600.000 đồng" nhờ Lời dẫn mang theo), tiêu đề Điều trong header (Điều 6 xe ô tô phân biệt với Điều 7 xe mô tô), không còn tiêu đề Chương/Mục trong chữ để embed
- [x] Bất biến chạy trên 168 và xanh: không mất chữ, không lặp phần thân; mọi con số pháp lý của provision (tiền, điểm trừ, thời hạn) có trong ít nhất một chunk của nó; không chunk nào vượt `max_len`; không chunk chứa footer; ID chunk duy nhất; `provision_id` luôn có trong `provisions.jsonl`
- [x] Test snapshot trên file thật: `Điều6.Khoản1` (Lời dẫn mức phạt), `Điều6.Khoản16` (điểm trừ điểm chỉ là tham chiếu), một Điều đủ ngắn không bị tách
- [x] Ít nhất ba truy vấn do agent chọn từ nội dung 168 (ví dụ đèn tín hiệu giao thông với xe ô tô, nồng độ cồn với xe mô tô, mũ bảo hiểm) trả về trong top 5 một chunk chứa đúng hành vi kèm mức phạt, đối chiếu với nguồn và ghi vào `## Comments` (chunk id, điểm, nội dung chunk)
- [x] Trần, header và việc có Chương/Mục là tham số cấu hình (không hard-code), vì sẽ là trục ablation ở P2/P3
- [x] Việc chạy nhẹ trên Ubuntu (một văn bản); `uv run --extra dev pytest` các test mới xanh, `ruff check` sạch

## Comments

### Đã làm

- **Registry** `docs/corpus/units.toml` (dữ liệu người duy trì, đọc bằng `tomllib`): đơn vị `nd168`
  → 1 văn bản nguồn (`sources/168-2024-ND-CP.vbpl.html`, parser `vbpl_html`, loại Nghị định, ban hành
  2024-12-26, hiệu lực 2025-01-01, `index=true`) + nhãn ngắn "Nghị định 168/2024/NĐ-CP" dùng cho header
  chunk. Loader `corpus/registry.py`; test đối chiếu `candidates.md` (hàng 168 phải ✅, không ❌) và
  file nguồn thật. Ticket 11 thêm 15 văn bản + bộ lọc theo Điều vào cùng file.
- **Dựng corpus** `corpus/build.py`: `provisions.jsonl` (13 trường: `id`, `doc_id`, `kind`, `address`,
  `parent`, `order`, `text`, `chapter`, `chapter_title`, `section`, `section_title`, `annex_note`,
  `corpus`) + nhật ký làm sạch + bản markdown xem (mỗi provision một mục có ID, thụt theo cây). Mã Bản
  corpus = `<ngày build>@<commit 12>`; ghi vào `artifacts/corpus/` (đã bị `.gitignore`, ticket 11 sẽ
  chọn chỗ commit).
- **Chunker** `corpus/chunker.py` theo ADR-0016: phân hoạch cây Điều › Khoản › Điểm; header = nhãn văn
  bản + tiêu đề Điều + Lời dẫn mọi cha (Chương/Mục chỉ là metadata); `Khoản#tail` cho đoạn kết của Khoản
  bị tách; trần 512 (đếm cả header), lá tới 768, `max_len` 1024 (raise nếu vượt, không cắt cụt);
  `OversizedLeafError` cho lá vượt 768 (ticket 12 tách `~n`). `ChunkConfig` có 7 tham số (trần, cờ
  header, Chương/Mục trong chữ) làm trục ablation.
- **Đếm token** `corpus/embed_tokenizer.py`: tokenizer thật `AITeamVN/Vietnamese_Embedding` qua thư viện
  `tokenizers` 0.23.2 (API tra bằng `ctx7`: `/huggingface/tokenizers` → docs `Tokenizer.from_file`,
  `encode().ids`, truncation/padding mặc định off). File 17.098.251 byte, SHA256
  `b74659c780d49afad7a7b9799868f75cbd3014fb6c34956e85a793028d38094a`; **không commit**; cache
  `~/.cache/traffic-law-chatbot/AITeamVN-Vietnamese_Embedding.tokenizer.json`, đổi bằng
  `TRAFFIC_LAW_EMBED_TOKENIZER`; tự tải lần đầu rồi kiểm hash. Đếm cả `<s>`/`</s>` (2 token) = số token
  model nhận.
- **Bất biến** `corpus/invariants.py` (dùng lại ở ticket 12): thân chunk đúng bằng payload cây con (so
  theo **định danh** provision, không so chuỗi — 168 có những Điểm khác Điều nhưng text giống hệt), không
  mất chữ, Lời dẫn các cha được mang, con số pháp lý có trong chunk liên quan, trần, footer, ID duy nhất,
  header không bịa chữ.
- **Tìm kiếm** `retrieval/chunk_index.py`: ghép mỏng chunk → `tokenize` (ADR-0014) → `BM25`.

### Bằng chứng

```
$ uv run --extra dev pytest tests/ -q --ignore=tests/test_pdf_only_units.py --ignore=tests/test_vbpl_pdf_parser.py
209 passed in 13.99s          # 31 test mới của ticket 10 (registry 5, tokenizer 3, build 7, chunker 9,
                              # invariant 3, search 4); 2 file test PDF chưa chạy (chờ Arch)
$ uv run --extra dev ruff check .
All checks passed!
$ uv run python -m traffic_law_chatbot.corpus.build     # chạy 2 lần, sha256sum -c khớp cả 3 file
Nghị định 168/2024/NĐ-CP: 1340 dòng
artifacts/corpus/168-2024-NĐ-CP.md: OK · cleaning_log.jsonl: OK · provisions.jsonl: OK
```

Chunker trên 168 (thật, tokenizer thật): **565 chunk** (item 313, clause 226, article 26); token
min 54, trung vị **178**, p90 331, max **499** → **0 chunk > 512**, 0 chunk > 768; 1 chunk `#tail`
(`168/2024/NĐ-CP:Điều3.Khoản4#tail`); bất biến **0 vi phạm**.

Ba truy vấn do agent chọn từ nội dung 168 (cách nói của văn bản), top-5 có chunk chứa **đúng hành vi và
mức phạt**:

| Truy vấn | Hạng 1 | Điểm | Chunk | Hành vi + mức phạt trong chunk |
|---|---|---|---|---|
| không chấp hành hiệu lệnh của đèn tín hiệu giao thông xe ô tô | 1/5 | 59,83 | `168/2024/NĐ-CP:Điều6.Khoản9` | "Không chấp hành hiệu lệnh của đèn tín hiệu giao thông" + 18.000.000 đồng (Lời dẫn Khoản 9 ở header) |
| nồng độ cồn xe mô tô | 1/5 | 32,11 | `168/2024/NĐ-CP:Điều7.Khoản8` | "nồng độ cồn vượt quá 50 miligam đến 80 miligam/100 mililít máu" + 6.000.000 đồng |
| không đội mũ bảo hiểm xe mô tô | 1/5 | 63,48 | `168/2024/NĐ-CP:Điều7.Khoản2.Điểmh` | "Không đội “mũ bảo hiểm cho người đi mô tô, xe máy”" + 400.000 đồng (Lời dẫn Khoản 2) |

Chi tiết đối chiếu: Khoản 9 Điều 6 (xe ô tô, 18–20 triệu) có Điểm b "Không chấp hành hiệu lệnh của đèn
tín hiệu giao thông" — chunk ở mức Khoản vì Khoản vừa trần (241 token) nên Điểm không bị tách; Điều 8
Khoản 7 (xe máy chuyên dùng) và Điều 7 Khoản 7 (xe mô tô) xếp sau vì cùng hành vi nhưng khác loại
phương tiện — đúng như ADR-0016 dự đoán (tiêu đề Điều trong header mới phân biệt được). Điều 6 Khoản 1
(422 token, chunk mức Khoản) và Điều 6 Khoản 16 (295 token) là snapshot test riêng.

### Lệch so với ticket / ghi chú

1. **Điểm truy vấn "vượt đèn đỏ"**: văn bản không dùng từ đó (dùng "Không chấp hành hiệu lệnh của đèn
   tín hiệu giao thông"); truy vấn theo cách nói trong văn bản mới trúng. Đây là việc của P2 (mở rộng
   truy vấn/đồng nghĩa), không sửa ở ticket này.
2. **`Provision sửa đổi` quá cỡ** chưa có trên 168 nên `OversizedLeafError` chưa được kích hoạt ở dữ
   liệu thật (chỉ có test gián tiếp qua config nhỏ); ticket 12 mới gặp ở 184/236/13/72/105.
3. **`provision_id` chưa nhân bản**: chưa có `annex_extracted` (ADR-0015) nên mỗi chunk một provision;
   ticket 12 thêm `annex_extracted` (nhiều chunk cùng provision cha).
4. **Nhãn văn bản trong header** dài 10 token với 168; với VBHN sẽ dài hơn ("Luật 36/2024/QH15 (VBHN
   55/VBHN-VPQH, 23/03/2026)") — ticket 12/17 đo lại tỷ lệ header.
5. **File tokenizer 17 MB không commit** (đúng yêu cầu): chỉ có hash + URL + cache trong
   `embed_tokenizer.py`; CI/máy mới cần mạng ở lần chạy đầu.

### Review (claude, 08/10/2026): ĐẠT

Tự kiểm độc lập: 209 test xanh, `ruff` sạch; chạy lại chunker trên 168 bằng tokenizer riêng: 565 chunk, token trung vị 178, p90 331, tối đa 499 (khớp báo cáo). Không đoạn nào của provision vắng mặt trong chunk; 674 Điểm có con số ở chính nó hoặc Lời dẫn cha, 0 chunk thiếu con số. Tiêu đề Điều 7 "giấy phép lái của" (thiếu chữ "xe") là lỗi in của nguồn chính thống (HTML và PDF Bộ Công an đều như vậy), chunk giữ nguyên văn. Quan sát cho các ticket sau: (1) BM25 trên chunk không tra được theo địa chỉ pháp lý ("Điều 6 Nghị định 168/2024/NĐ-CP" trả các chunk có tham chiếu "Điều 6" trong thân; số hiệu có ở mọi chunk nên idf gần 0): việc này của S1 (ADR-0004), đã chỉnh tiêu chí ở ticket 18; (2) top-5 của truy vấn "ô tô … nồng độ cồn" trộn Điều 6/7/8 (loại phương tiện): việc của S3, không phải lỗi chunk; (3) URL tokenizer dùng `resolve/main` (có hash bảo vệ); nên ghim theo commit khi làm CI.
