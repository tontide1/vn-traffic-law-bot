# Báo cáo ticket 12 vòng 2 — sửa lỗi lặp Khoản lá + ca biên omp + cắt trạng thái (ticket 18)

Máy: **Ubuntu**, không PDF, không embedding. **Không commit, không `git add -A`, không push.**
File đã sửa: `src/.../corpus/chunker.py`, `src/.../corpus/invariants.py`, `src/.../retrieval/chunk_index.py`,
`tests/test_chunker.py`, `tests/test_chunk_invariants.py`, `tests/test_chunk_index.py`, `## Comments` ticket 12 + 18.
**Không đụng** `build.py`, `legal_address.py`, `common_names.py`, `cross_references.py`, `amendments.py`.

## 1. LỖI THẬT — Khoản lá lặp nguyên văn ở header và body (đã sửa)

Đo lại trước khi sửa: **321/1.512 chunk (21%)** có thân nằm nguyên văn trong header, toàn
`kind = "clause"`, 59.547 token (phần lặp ≈ 23.700 token ~7,3% corpus); theo văn bản: 168: 81,
41/VBHN: 44, 72/2024: 39, 94/2026: 35, 12/2025: 30, 73/2024: 24, …

Sửa trong `chunker.header()`: **gốc là lá (text ở thân) ⇒ header chỉ còn nhãn + tiêu đề Điều
+ Lời dẫn các tổ tiên**, không gồm chính nó; Điều/Khoản có con giữ nguyên (Lời dẫn ở header,
thân chỉ có con). Sau sửa: **0/1.512 chunk lặp** (quét cả 16 văn bản) và
`168/2024/NĐ-CP:Điều12.Khoản1` có header = nhãn + tiêu đề Điều 12, body =
"1. Phạt tiền từ 100.000 đồng đến 200.000 đồng…" (n_tokens 140 → **79**).

**Bất biến (g)** thêm vào `invariants.py`: đoạn thân ≥ 40 ký tự (đã bỏ số thứ tự đầu) không
được nằm nguyên văn trong header của chính chunk đó; chạy cho mọi văn bản `index = true` qua
`violations` + test "cổng phải cắn".

**Thống kê token trước → sau** (16 văn bản index=true, cấu hình mặc định):

| Chỉ số | Trước | Sau | ADR-0016 (đo 07/10, trước bộ lọc ticket 11) |
|---|---|---|---|
| Số chunk | 1.512 | **1.512** (không đổi) | — |
| min / trung vị | 34 / 186 | 34 / **168** | — / ~240 |
| p90 / p99 / max | 381 / 498 / 748 | **366 / 496 / 745** | ~400 / — / ≤768 |
| chunk > 512 token | 0 | 0 | — |
| header > 2× thân | 15,2% | **12,8%** | 17% |
| Khoản bị tách thành nhiều chunk | 64 (6 / 19) | **64 (6 / 19)** | 64 (6 / 19) |
| `~n` / `#tail` | 8 phần / 2 lá / 7 | **8 / 2 / 7** | — |

Số **chunk** không đổi nên các ghim 565 (168) và 1.512 (16 văn bản) vẫn đúng; không có ghim
token cứng nào trong test (test chỉ kiểm trần và quan hệ thứ tự) nên không phải sửa ghim.

## 2. Từ review chéo của omp

**(a) `header()`** — đã bỏ nhánh chết `if own and not cfg.carry_lead_in: continue` (khối chỉ
chạy khi `carry_lead_in` True) và bỏ `lead_in(path[0], …).splitlines()[1:]`: giờ kiểm tường
minh Lời dẫn của Điều **mở đầu** bằng tiêu đề Điều (không thì `raise`), rồi bỏ đúng phần
tiêu đề. Thêm test trên 3 văn bản: mọi `text` của Điều là **một dòng** và dòng thứ hai của
header đúng bằng tiêu đề Điều đó.

**(b) Ca biên — thêm test (5 ca mới):**

1. Lá mở bằng chữ (“Điều 33. …”): `236/2026/NĐ-CP:Điều13~1` giữ tiêu đề Điều trích dẫn
   **cùng** khoản đầu (không để tiêu đề mồ côi);
2. Danh sách thường “1. … 2. …”: dòng đánh số mở **đơn vị** mới — đây là lựa chọn gom nhóm,
   test khẳng định nối các phần vẫn đúng payload (không mất chữ);
3. “... như sau: “Điều 7. ...” bị cắt theo câu thì Lời dẫn ở lại phía trước khối trích dẫn
   (`sentence_pieces`, test trực tiếp);
4. **Bảng giữa các Điểm của Khoản bị tách** → chunker **raise**
   (`đoạn không đánh số/bảng nằm giữa các con cấu trúc`) thay vì bỏ chữ thầm lặng; đo trên
   16 văn bản: 28 đoạn/bảng **trước con đầu** (Lời dẫn), 33 **sau con cuối** (`#tail`),
   **0 ở giữa** (ticket 09 gắn bảng vào Điểm đứng trước); hình dạng thật (bảng là con của
   Điểm) thì bảng nằm trong chunk của Điểm đó (test khẳng định đúng chunk mang bảng);
5. Điều chỉ có `content` dài, không mở bằng “N. ”: tách theo câu, mọi phần ≤ 768 (test).

**(c) `105/2026:Điều2~3` gom Khoản 3, 4, 5 — trả lời:** đo lại: lá 105/2026 Điều 2 có
**10 đơn vị khoản** (27, 10, 19, 57, 79, 121, 62, 85, 193, 74 token) đang gom thành 4 phần
(126/431/477/461); 236/2026 Điều 13 có **6 đơn vị** (90, 89, 80, 264, 248, 79) thành 4 phần
(494/290/274/315). Ưu tiên ranh giới khoản tự nhiên sẽ cho 105/2026 thành **10 chunk**, trong
đó có chunk **10–27 token** (quá nhỏ, làm loãng top-k) và 236/2026 thành 6 chunk. **Đề xuất
giữ gom tham lam**; nếu muốn ưu tiên ranh giới khoản thì cần một ngưỡng mới (ví dụ không gộp
đơn vị ≥ 128 token) — thêm trường `ChunkConfig` nên phải bàn riêng (ADR-0016: 7 trường).
Không đổi giá trị mặc định nào của `ChunkConfig`.

## 3. Ticket 18 — quy tắc trạng thái đã duyệt: cắt nguyên văn điều đã bãi bỏ

Quy tắc 3 ("bỏ chunk khi **mọi** provision đóng góp thân đều bị bãi bỏ") giữ nguyên; quy tắc
4 cũ (giữ + `repealed_payload`) **đã thay** theo quyết định của anh: chunk giữ lại mà thân có
provision `bi_bai_bo` thì **cắt đúng các dòng của provision đó** khỏi `body`/`text` trước khi
token hoá — khớp **nguyên dòng** theo `rows` (không so chuỗi mờ), dòng cần cắt không tìm thấy
⇒ `raise`, cắt xong mà thân rỗng ⇒ bỏ chunk; `repealed_payload` giữ ID đã cắt làm metadata;
`stats` thêm `trimmed`, `trimmed_lines`, `dropped_empty_after_trim`. `status = bi_sua_doi` chỉ
khi bản thân/tổ tiên/provision **còn sống** trong thân bị sửa đổi; `via` hợp cả `status_via`
của các provision còn sống trong thân. BM25 chỉ token hoá phần còn sống.

Test trên **trạng thái thật** (ticket 16: `extract_amendment_relations` + `infer_provision_status`,
238→168 và 236/184→151):

| Ca | Kết quả |
|---|---|
| `168/2024/NĐ-CP:Điều32.Khoản17` (Điểm d, đ, e, g bị 238 Điều 19 Khoản 17 bãi bỏ) | giữ Điểm a, b, c + Lời dẫn; cắt 4 Điểm; `repealed_payload` = 4 ID; `trimmed` = 1; truy vấn bằng chính câu của Điểm e **không trả** chunk này |
| `151/2024/NĐ-CP:Điều17` (Khoản 4 bị 236/2026 bãi bỏ) | giữ Khoản 1–3, cắt Khoản 4; truy vấn "bảo đảm điều kiện về an ninh, trật tự đối với một số" (chỉ có ở Khoản 4) **không trả** chunk này |
| `151/2024/NĐ-CP:Điều18` (mất toàn bộ) | mọi chunk của Điều 18 không vào index (`dropped_repealed` = 6 cho 151) |
| 175 provision `bi_sua_doi` của 168 | chunk vẫn index, mang `status` + `via` (ví dụ `168:Điều41.Khoản5.Điểmb` với `via = ["238/2026/NĐ-CP:Điều12.Khoản3"]`) |

**Số đo lại ticket 18 sau cả hai bản sửa:** 16 văn bản HTML → **1.512 chunk**; dựng index
**0,81–0,92 s** (3 lần đo), RAM đỉnh 45,1 MB, chunk JSONL tương đương **3,12 MB** (trước
3,23), một truy vấn **10,5–12,5 ms** (5 lần). Chữ đem index 1,126 MB ký tự (trước 1,227 —
bớt đúng phần lặp của Khoản lá). Trên 168 với trạng thái thật: 565 chunk vào index, 1 chunk
bị cắt, 0 chunk bỏ, 95 chunk `bi_sua_doi`. Top-1 của 14 truy vấn thử **không đổi** (mũ bảo
hiểm → `168:Điều7.Khoản2.Điểmh`; nồng độ cồn xe ô tô → `168:Điều6.Khoản11`; đèn tín hiệu
(không nêu loại xe) → `168:Điều8.Khoản7`; xe máy chuyên dùng quá tốc độ → `168:Điều8.Khoản6.Điểma`;
đăng ký xe → 5/5 chunk `41/VBHN-BCA`; 336/2025 → 5/5 chunk của nó). 12 đơn vị PDF vẫn **chờ Arch**.

## 4. Validation

```
$ uv run --extra dev pytest tests/ -q --ignore=tests/test_pdf_only_units.py --ignore=tests/test_vbpl_pdf_parser.py
422 passed in 58.53s
$ uv run --extra dev pytest tests/test_chunker.py tests/test_chunk_invariants.py tests/test_chunk_index.py -q
~50 passed (27 chunker + 8 invariant + 15 index)
$ uv run --extra dev ruff check .
All checks passed!
$ uv run --extra dev pytest tests/test_pdf_only_units.py tests/test_vbpl_pdf_parser.py --collect-only -q
26 tests collected          # chưa chạy — chờ Arch
```

Test mới trong vòng này: 6 ở `tests/test_chunker.py` (lặp Khoản lá, cổng 16 văn bản, tiêu đề
Điều một dòng, lá mở bằng “Điều 33.”, danh sách “1. … 2. …”, bảng giữa/trong Điểm, `content`
dài theo câu), 1 ở `tests/test_chunk_invariants.py` (bất biến (g) phải cắn), 5 ở
`tests/test_chunk_index.py` (cắt trạng thái thật: 168 Điều 32 Khoản 17, 151 Điều 17,
Điều 18 bị bỏ, `via`, + fixture cập nhật theo quy tắc mới).

## 5. Ghi chú

- Không thêm trường nào vào `ChunkConfig` (7 trường như ADR-0016; có test ghim).
- Chunker vẫn độc lập `relations.jsonl`: trạng thái chỉ vào ở `retrieval/chunk_index.py`.
- Ghim số chunk (565/1.512) giữ nguyên vì số chunk không đổi; các số liệu token chỉ nằm trong
  tài liệu/Comments, không ghim cứng trong test.
