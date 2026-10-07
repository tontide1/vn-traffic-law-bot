# Review chéo chunker ticket 12, commit 44babbb (omp, QA chỉ-đọc, 2026-10-07)

Đã đọc: MEMORY (dòng 23, 27, 34), ADR-0016, ADR-0013, ADR-0015, CONTEXT
(Lời dẫn, Chunk), ticket 12 + review kiến trúc sư, diff 44babbb
(`chunker.py`, `invariants.py`, tests). Dựng 1.512 chunk bằng script chỉ-đọc
(`chunk_document(rows, label)` trên `provisions.jsonl` + `documents.jsonl`,
không chạy build): khớp 1.512 và 565 của 168. Đọc mắt 55 chunk phân tầng (§3).
Không sửa repo.

## 1. Review code: 1 lỗi logic thật + 3 điểm yếu bất biến/test (không có lỗi nghiêm trọng)

### 1.1. [Trung bình] `header()` có nhánh chết + `lead_in` Điều bị cắt dòng đầu một cách mong manh
`chunker.py:268-270`: `own and not cfg.carry_lead_in: continue` — `own` chỉ True
khi `cfg.carry_lead_in` đã True ở dòng 261 (khối này chỉ chạy khi carry True), nên
điều kiện `not cfg.carry_lead_in` luôn False: nhánh chết. Hệ quả hiện tại = không
(vẫn chạy đúng), nhưng nó che ý định gốc (biến thể `carry_lead_in=False` cho
ablation — `own_text_in_body` dòng 283-288 đã xử lý phía body, còn phía header thì
nhánh chết khiến biến thể ablation mang Lời dẫn ở cả header lẫn body, tốn token và
làm sai số đo ablation P2/P3). Nên xoá hoặc sửa thành hành vi có chủ đích + test.
Dòng 264: `lead_in(path[0], …).splitlines()[1:]` — cắt dòng đầu với giả định "dòng
đầu là tiêu đề đã thêm ở trên"; nếu text Điều mở bằng xuống dòng hoặc tiêu đề Điều
nằm khác dòng đầu (nguồn dán liền như 336 "Chương INHỮNG…"), `[1:]` cắt sai dòng.
Chưa có ca thật trong 16 VB nhưng là giả định format ngầm — nên assert thay vì cắt mù.

### 1.2. [Nhẹ] Bất biến yếu hơn lời hứa ở 3 chỗ (đúng như TASK gợi ý)
- (a) "Không mất chữ" cho đoạn không-ID gắn thẳng Điều chỉ kiểm **trong phạm vi
  Điều** (`article_scope`), không kiểm chunk nào — yếu hơn "mọi đoạn nguồn nằm
  trong một provision/chunk", nhưng là đánh đổi đúng (Điều bị tách thì không có
  chunk gốc mang ID Điều). Ghi nhận là đã nêu trong ticket (mục 3 "Lệch"), không
  phải lỗi giấu.
- (b) Nhóm `~n` so bằng `norm()` (khoảng trắng gộp) — `sentence_pieces` ghi rõ
  "mất khoảng trắng ở mối nối". Không mất chữ thật, nhưng test snapshot cũng dùng
  normalize nên **mối nối câu mất dấu câu/xuống dòng không bao giờ bị bắt**.
- (c) Cổng số (`_NUMBER_RE`) kiểm "số có mặt", không kiểm số đúng chunk/đúng cột —
  cùng họ điểm mù `auto_check` của ticket 08/16. Với chunk text thì rủi ro thấp hơn
  bảng, nhưng chunk `#tail`/`~n` tách số khỏi ngữ cảnh vẫn lọt (VD ~3 của 105-Điều2
  gom K3+K4+K5: số "01 ngày" của K4 và số của K5 nằm chung một thân).

### 1.3. [Nhẹ] Test khẳng định số đếm thay vì hành vi ở 2 chỗ
- `test_chunk_stats_shape_and_caps` ghim `n_chunks == 565` cho 168 và bất đẳng thức
  p90≤p99≤max≤768 — đổi tham số chunker là đỏ mà không nói hành vi nào sai (đúng
  ticket đã tự ghi "baseline ghim để bắt hồi quy", nhưng ghim số chunk tuyệt đối
  thì mọi thêm/bớt Điều do ticket 11 cũng làm đỏ test ticket 12).
- `test_oversized_amendment_leaf_splits_at_quoted_clauses` assert `parts[1:]` mở
  đầu bằng chữ số — chỉ đúng vì cả 2 lá thật đều là "N. …"; lá trích dẫn mở bằng
  chữ ("Điều 33. …" như 236-Điều13~1 mở bằng `"Điều 33.`) không được phủ (may là
  parts[0] được免).
- Chưa có test cho: Điều chỉ có `content` mà content mở KHÔNG phải "N. " (VD
  168-Điều55 "Các Bộ trưởng…" — clause_units gom cả lá thành 1 unit rồi mới cắt
  câu; đúng nhưng không có test giữ hành vi).

### 1.4. Tham số cứng không trong `ChunkConfig`: không phát hiện ca nào đáng kể
`_SENTENCE_BOUNDARY`, `_QUOTED_CLAUSE`, thứ tự gom — đều là luật tách, không phải
trục ablation ADR-0016; `test_config_has_only…` ghim đúng 7 trường. Không ý kiến.

## 2. Đọc mắt 55 chunk: 52 ĐẠT, 3 đáng ngờ (nhẹ)

Phân tầng đã đọc: 168 Điều 6 (K1, K2 a–đ, K16), Điều 7 K1 (a–e), Điều 8 K1–K2,
Điều 12 (K1–K5), Điều 20 K5, Điều 21 K8; 238 Điều 7 (K1–K4) + Điều 19 (K1–K17);
94 Điều 12 + Điều 19 (K1–K4); 73 4 `#tail`; 41 Điều 1–3; trọn 8 phần `~n`
(105-Điều2 ×4, 236-Điều13 ×4).

- **Phân biệt loại phương tiện: ĐẠT.** Cùng hành vi "chuyển làn…" ở 3 chunk
  (Đ6.K2.Đa ô tô / Đ7.K1.Đe mô tô / Đ8 tương ứng máy chuyên dùng): header mang
  nguyên tiêu đề Điều ("xe ô tô…", "xe mô tô, xe gắn máy…", "xe máy chuyên dùng"),
  LLM chỉ thấy 1 chunk vẫn phân biệt được. Mức phạt nằm ở Lời dẫn Khoản trong
  header mọi chunk Điểm (VD Đ6.K2.Đa header có "600.000–800.000 đồng") — ĐẠT.
- **Lời dẫn/tiêu đề không đổi nghĩa; không chunk nào đứng đầu bằng "d)"/"3." lạc
  ngữ cảnh.** Chunk Điểm luôn có Lời dẫn Khoản + tiêu đề Điều; chunk `#tail` mang
  Lời dẫn Khoản (94-Đ12.K2#tail, 168-Đ3.K4#tail, 73-Đ7.K3#tail… đọc đủ nghĩa).
- **Phần `~n` mở/đóng sạch ở biên khoản trích dẫn** (105-Điều2 ~1–~4 mở bằng
  `"Điều 7./1./2./3./6.`; 236-Điều13 ~1–~4 mở bằng `"Điều 33./3./4./5.`), trừ §2.1.
- **3 ca đáng ngờ (nhẹ):**
  1. `105/2026:Điều2~3` gom K3+K4+**K5** trong một thân (K5 "người có GPLX ô tô bị
     trừ hết điểm được phục hồi khi…" — quy tắc chuyển tiếp quan trọng) vì K5 vừa
     trần nên `pack` tham lam gộp. Đủ chữ nhưng LLM tóm tắt dễ nuốt K5 giữa K3/K4.
  2. `236/2026:Điều13~2` mở bằng "3. Trường hợp thay đổi nội dung…" mà không có
     tên khoản/điều được trích ("Điều 33" chỉ ở header của Điều sửa đổi, còn đây là
     khoản 3 của Điều 33 *được trích* — header không nhắc). Người đọc chunk lẻ phải
     đoán "khoản 3 của cái gì".
  3. `168/2024:Điều7` giữ nguyên lỗi in nguồn "giấy phép lái của người…" (thiếu
     "xe") trong mọi header Điều 7 — đúng quy tắc giữ nguyên văn (MEMORY dòng 27),
     không phải lỗi chunker; nêu để P3/P4 hiển thị không "sửa" hộ.

- **Header lặp thân ở Khoản lá (393 ca, p90 H/B 1.93): là thiết kế, không phải bug.**
  Khoản lá (không Điểm con) mang text vừa ở header (Lời dẫn) vừa ở body (payload) —
  VD `12/2025:Điều9.Khoản5`, `168:Điều12.Khoản1`. Tốn token (~×2 ở chunk lá ngắn)
  nhưng là giá của quy tắc "Lời dẫn ở header + payload ở thân" khi hai thứ trùng
  nhau; bất biến (f) và cổng số đều cần body chứa text. Muốn bớt phải đổi ADR-0016
  (body lá trỏ header), ngoài phạm vi ticket. Ghi nhận để ablation P2 đo, không yêu
  cầu sửa.
- Thuật ngữ: "tước quyền sử dụng GPLX / đình chỉ / thu hồi / tạm giữ / tịch thu"
  xuất hiện đúng ngữ cảnh xử phạt bổ sung (Đ6.K15–K16…); không nhầm lẫn.

## 3. 5 ca biên có thể làm chunker sai mà test chưa phủ (có provision thật)

1. **Điều chỉ có `content` mở KHÔNG phải "N. " mà vượt `leaf_max_tokens`:**
   `168:Điều55` ("Các Bộ trưởng…" + khối ký/TM. CHÍNH PHỦ) hiện vừa trần nên chưa
   tách; văn bản khác có Điều kiểu này dài hơn sẽ vào `split_oversized` với
   `clause_units` gom cả lá thành 1 unit rồi cắt câu — cắt giữa chừng khối ký/Nơi
   nhận vào chunk luật. Chưa có test (test hiện tại chỉ có 2 lá mở "N. " thật).
2. **`_QUOTED_CLAUSE` (`^\d+\.\s`) khớp nhầm số thứ tự không phải khoản trích:**
   lá trích dẫn liệt kê "1. … 2. …" là danh sách thường (không phải khoản) vẫn bị
   coi là ranh giới khoản — tách sai đơn vị ngữ nghĩa mà bất biến `norm()` không
   bắt (vẫn đủ chữ). Cần ít nhất 1 test lá liệt kê thường.
3. **`sentence_pieces` cắt sau ":" trước ngoặc kép trích dẫn:** `_SENTENCE_BOUNDARY`
   gồm `:` nên "như sau: "mở ngoặc kép…" có thể tách Lời dẫn khỏi khối trích ngay
   trước `"…"` nếu ký tự sau là `“` (có trong `_SENTENCE_OPENERS` nên tách) —
   chunk `~n` mở bằng `"Điều…` (236-Điều13~1) là dạng này; khi đơn vị dài hơn trần,
   câu trích bị xé khỏi dấu mở ngoặc. Chưa có test câu có `:` + `“`.
4. **`#tail` khi đoạn kết chứa tham chiếu "khoản/điểm này":** tail mang Lời dẫn
   Khoản nhưng đoạn kết viết "theo quy định tại khoản 1 Điều này" (VD 41-Điều33
   "…theo quy định tại Điều 8 Thông tư này" còn rõ; ca "Điều này" trong tail của
   Khoản thuộc Điều dài sẽ mơ hồ Điều nào). Test tail hiện tại chỉ kiểm có Lời dẫn,
   không kiểm đại từ quy chiếu.
5. **`table` (text layer) trong Khoản bị tách thành Điểm + `#tail`:** `split()`
   gom `tail` chỉ từ `(content, table)` sau con cấu trúc cuối — bảng nằm GIỮA các
   Điểm (trước Điểm cuối) thì đi theo body chunk Điểm đứng trước (đúng ADR-0017:
   bảng thuộc provision chứa nó), nhưng LLM đọc chunk Điểm đó thấy bảng của cả
   Khoản mà header không báo. Chưa có test bảng-kẹp-giữa (test hiện tại
   `test_table_of_provision_stays_in_its_chunk` là bảng trong lá chưa tách).

## 4. Kết luận

- Code đúng thiết kế ADR-0016 trên 55/55 chunk đã đọc về mặt ngữ nghĩa truy hồi;
  lỗi duy nhất có cơ sở là nhánh chết `header()` (§1.1) — mức trung bình, không gây
  sai chunk hiện tại. Không phát hiện chunk sai nghĩa pháp lý, không cắt giữa
  câu/số tiền/trích dẫn ở 8 phần `~n` và 7 `#tail`.
- Đề nghị pi: xoá/sửa nhánh chết + assert `[1:]`, thêm 5 test biên (§3), cân nhắc
  ghi chú header-lặp-thân cho ablation P2 (không sửa mặc định).
