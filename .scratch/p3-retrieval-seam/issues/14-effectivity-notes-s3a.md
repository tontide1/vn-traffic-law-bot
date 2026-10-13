# 14: Hiệu lực (S3a): Ghi chú hiệu lực và chunk sửa đổi

**What to build:** Trạng thái hiệu lực và `via` hiện chỉ được ghi vào chunk, không code nào dùng; 38 provision bị bãi bỏ vẫn trả được qua Tra theo địa chỉ mà không có ghi chú gì. Thêm bước **Hiệu lực (S3a)** để người dùng không bị dẫn tới quy định đã hết hiệu lực hoặc đã bị sửa mà không biết:

- **Bị sửa đổi, có văn bản sửa đổi riêng trong index** (nhóm "G2", 209 chunk `bi_sua_doi`): chunk của provision sửa đổi được đặt **ngay trước** chunk cũ (tối đa 2 ô, trần S3a, thay chỗ ứng viên thấp nhất), kèm Ghi chú "đã bị sửa đổi bởi …".
- **Bị sửa đổi, nội dung sửa nằm trong chính bản hợp nhất** (nhóm "G1", 209 chunk, `via` trong bản hợp nhất): chỉ Ghi chú, không thêm chunk. Quy tắc này dựa trên giả định của ticket 03; nếu 03 kết luận khác thì theo kết luận đã chốt.
- **Provision bị bãi bỏ** (38 provision): địa chỉ trỏ tới nó cho Ghi chú "đã bị bãi bỏ bởi …" và không có chunk.
- **Hiệu lực tương lai** (khoảng 6 dòng ở Bản corpus chốt, trạng thái còn "còn hiệu lực" nhưng chỉ có hiệu lực từ 2027–2029): bảng viết tay có nguồn trong git; chunk thuộc bảng kèm Ghi chú "có hiệu lực từ <ngày>" khi ngày đó sau hôm nay. "Hôm nay" là tham số để test tất định.

**Ghi chú hiệu lực** là dữ liệu có cấu trúc do **code** sinh (loại ghi chú, provision liên quan, provision hoặc văn bản nguồn, ngày), không do LLM; đi kèm Bằng chứng; **không chiếm ô** trong N. S3a được kiểm bằng test tất định chứ không bằng Recall (ADR-0019).

**Đọc trước:** [spec](../spec.md) (mục Hiệu lực và Ghi chú hiệu lực; Testing Decisions), ADR-0002, ADR-0018, ADR-0019, `CONTEXT.md` (Ghi chú hiệu lực, Trạng thái hiệu lực, Provision sửa đổi), kết luận của ticket 03 (nhóm G1 giữ "chỉ Ghi chú"; đề xuất phân biệt sửa đổi trực tiếp và gián tiếp, stub "(Được bãi bỏ)", và danh sách dò hiệu lực tương lai ở mục D2 làm điểm xuất phát cho bảng).

**Chạy trên:** Ubuntu (fixture và Bản corpus chốt đều nhẹ); chỉ chạy test nhắm đích.

**Blocked by:** 03 (Kiểm mẫu giả định bản hợp nhất), 13 (Tra theo địa chỉ mức chunk và phân bổ ô).

**Status:** done (14/10/2026; opencode `w6:pH` làm trên nhánh `t14`, kiến trúc sư pi `w6:p3` kiểm chứng trên nhánh rồi merge `--no-ff` ở `08bda89` — nhưng merge **sau** ticket 16 và 17 nên 3 test S2 phải sửa lại; ticket 14 xanh độc lập: 71 test trên nhánh, 38/38 provision bãi bỏ và 6/6 dòng hiệu lực tương lai sinh Ghi chú trên Bản corpus chốt)

- [x] Mở rộng fixture dùng chung (không dựng riêng) với: provision bãi bỏ, provision bị sửa đổi có văn bản sửa đổi riêng, provision có `via` nằm trong bản hợp nhất, chunk thuộc bảng hiệu lực tương lai. (**ĐÃ KIỂM:** fixture `tests/fixtures/p3-artifacts/` thêm provision bãi bỏ (`301/2025/NĐ-CP:Điều3.Khoản2`), sửa đổi trực tiếp có văn bản sửa riêng trong index (`301/2025/NĐ-CP:Điều2.Khoản1` ← `300/2026/NĐ-CP:Điều1.Khoản1`), sửa đổi có `via` trong bản hợp nhất, và chunk thuộc bảng hiệu lực tương lai; chỉ **thêm dòng ở cuối** (kiến trúc sư xác nhận bằng diff, cần cho merge song song).)
- [x] Chunk bị sửa đổi mà văn bản sửa đổi riêng nằm trong index: chunk sửa đổi nằm ngay trước + Ghi chú; tổng ô S3a ≤ 2; thay chỗ ứng viên thấp nhất; Bằng chứng vẫn đúng N. (**ĐÃ KIỂM:** `test_s3a_chunk_sua_doi_dat_ngay_truoc_kem_ghi_chu_va_dung_o`: chunk sửa đổi ngay trước chunk cũ, `slots` S3a = 1 ≤ `cap_s3a`, Bằng chứng đúng `BUDGET`.)
- [x] Chunk có `via` nằm trong bản hợp nhất: chỉ có Ghi chú, không thêm chunk. (**ĐÃ KIỂM:** `test_s3a_via_trong_ban_hop_nhat_chi_ghi_chu_khong_them_chunk`.)
- [x] Ghi chú phân biệt sửa đổi **trực tiếp** (provision hoặc provision con trong thân chunk có `via` riêng) và **gián tiếp** (chỉ thừa hưởng `bi_sua_doi` từ cha; khoảng 70/418 chunk, ví dụ `41/VBHN-BCA@2025-09-11:Điều3.Khoản1`); ghi gián tiếp không khẳng định chính chunk bị sửa và không làm chunk sửa đổi được đặt lên trước (kết luận ticket 03). (**ĐÃ KIỂM:** `test_s3a_sua_doi_gian_tiep_khong_khang_dinh_cung_khong_dat_chunk` + trường `direct` trong schema Ghi chú.)
- [x] Địa chỉ trỏ provision bị bãi bỏ: không chunk, có Ghi chú nêu provision hoặc văn bản bãi bỏ. Trên Bản corpus chốt cả 38 provision bãi bỏ đều sinh Ghi chú khi được tra. (**ĐÃ KIỂM:** `test_s3a_dia_chi_tro_provision_bi_bai_bo_chi_ghi_chu` + `test_ca_38_provision_bai_bo_deu_sinh_ghi_chu` (Bản corpus chốt: 38/38, không chunk nào của provision bãi bỏ lọt vào Bằng chứng).)
- [x] Bảng hiệu lực tương lai nằm trong git, mỗi dòng có nguồn (ID provision và câu nêu ngày); test kiểm ID tồn tại và câu nêu ngày có trong chữ nguồn; chunk thuộc bảng có Ghi chú ngày khi ngày > "hôm nay", và **không** có khi ngày đã qua. (**ĐÃ KIỂM:** `docs/corpus/effectivity_future.toml` (viết tay, mỗi dòng có `source_doc` + `source_quote`); `tests/test_effectivity_future_table.py` đối chiếu `source_quote` **nguyên văn** trong chữ provision và ID tồn tại; `today` là tham số cấu hình nên test tất định (có/không Ghi chú theo `today`).)
- [x] Ghi chú là dữ liệu có cấu trúc, không chiếm ô N, đi kèm Bằng chứng (test). (**ĐÃ KIỂM:** `Evidence.notes` (schema 8 khoá ghi trong Comments); `test_s3a_ghi_chu_khong_chiem_o_va_bang_chung_du_N`.)
- [x] Ưu tiên S1 > S3a > S2 và tổng cấu trúc ≤ ⌊N/2⌋ dùng chung bộ phân bổ ở ticket 13 (test kết hợp S1 và S3a). (**ĐÃ KIỂM:** `test_s3a_va_s1_o_chung_bo_phan_bo_uu_tien_s1` — dùng chung `promote_structural` của ticket 13, tổng cấu trúc ≤ ⌊N/2⌋.)
- [x] Chạy trên dữ liệu thật và đọc output: liệt kê vào `## Comments` ba ví dụ thật cho mỗi loại Ghi chú (sửa đổi, bãi bỏ, hiệu lực tương lai) kèm chunk và Ghi chú sinh ra. Mặc định bước bật theo test tất định (ADR-0019), chốt ở ticket 18. (**ĐÃ KIỂM:** mục `### Ba ví dụ thật cho mỗi loại` trong Comments (Bản corpus chốt, `bm25+s1+s3a`, `today = 2026-10-14`); mặc định sản phẩm chốt ở ticket 18.)
- [x] `ruff check` sạch. (**ĐÃ KIỂM:** `ruff check src tests scripts` → `All checks passed!` (kiến trúc sư chạy lại sau merge).)

## Comments

### Cài đặt (14/10/2026, nhánh `t14`)

Bước **S3a** được cắm vào **seam phân bổ ô dùng chung** `promote_structural(state,
entries, cap, label)` của ticket 13, không dựng cơ chế phân bổ riêng. `_step_s3a`
đăng ký `STEPS["s3a"]`; hai trường mới thêm **ở cuối**: `VariantConfig.today`
(chuỗi ISO, để trống thì lấy ngày hệ thống — "hôm nay" là tham số để test tất định)
và biến thể có tên `"b2s3a"`. Không sửa `Retriever.build/__init__/search`,
`promote_structural`, `_step_rerank`; dữ liệu lấy từ `state.provisions`/
`state.relations` (commit `aab507d`) và `status`/`via` của chunk.

Bốn nhánh xử lý:
- **(a) sửa đổi trực tiếp, văn bản sửa đổi riêng nằm trong index** (nguồn `via` có
  dòng provision `index = true`): chunk của provision sửa đổi chiếm **1 ô S3a**
  (trần `cap_s3a = 2`), rồi chunk cũ được đưa **ngay sau** nó (chunk cũ đã ở Bằng
  chứng nên không tính thêm ô) — kèm Ghi chú "đã bị sửa đổi bởi …".
- **(b) sửa đổi trực tiếp, `via` nằm trong chính bản hợp nhất**: chỉ Ghi chú.
- **(c) provision bị bãi bỏ** (địa chỉ S1 trỏ tới): không chunk, chỉ Ghi chú; nguồn
  bãi bỏ lấy `status_via`, nếu trống thì từ Quan hệ `bai_bo`/`thay_the` trong
  `relations.jsonl`.
- **(d) hiệu lực tương lai**: bảng viết tay `docs/corpus/effectivity_future.toml`;
  chunk "thuộc" bảng (chunk ở đúng provision, **con**, hoặc **cha** — chunk thật
  nhiều khi ở mức Điều) có Ghi chú "có hiệu lực từ <ngày>" **chỉ khi** ngày đó sau
  `today`; hôm nay lấy từ `VariantConfig.today`.

Ghi chú đi kèm `Evidence.notes`, **không chiếm ô** trong N, sinh hoàn toàn bằng code
(không LLM).

### Schema Ghi chú (khoá ổn định của mỗi dict trong `Evidence.notes`)

| khoá | ý nghĩa |
|---|---|
| `kind` | `bi_sua_doi` (đã bị sửa đổi) / `bi_bai_bo` (đã bị bãi bỏ) / `co_hieu_luc_tu` (có hiệu lực từ ngày) |
| `provision_id` | provision mà Ghi chú nói về (chunk bị sửa / provision bị bãi bỏ / provision thuộc bảng) |
| `direct` | chỉ ca sửa đổi: `True` = trực tiếp (provision hoặc provision con có `via` riêng), `False` = gián tiếp (chỉ thừa hưởng `bi_sua_doi` từ cha — `status_inherited_from`); các loại khác `None` |
| `via` | danh sách ID provision nguồn (sửa đổi / bãi bỏ); `[]` với hiệu lực tương lai |
| `source_doc` | văn bản của nguồn đầu tiên; `None` khi không có |
| `effective_from` | ngày ISO của hiệu lực tương lai; `None` với loại khác |
| `chunk_id` | chunk Bằng chứng mà Ghi chú đi kèm; `None` khi bãi bỏ mà không có chunk |
| `message` | câu tiếng Việt đã render (tầng trên/UI dùng) |

### Ba ví dụ thật cho mỗi loại (Bản corpus chốt, cấu hình `bm25+s1+s3a`, `today = 2026-10-14`)

**Sửa đổi (a) — văn bản sửa đổi riêng trong index: đặt ngay trước + Ghi chú.**
Ba ca (chunk sửa đổi đứng ngay trước chunk cũ trong Bằng chứng):
1. `Điều 7 Nghị định 151/2024/NĐ-CP` → Bằng chứng: `184/2025/NĐ-CP:Điều27.Khoản1` rồi `151/2024/NĐ-CP:Điều7`; Ghi chú `bi_sua_doi` `direct=True` `via=['184/2025/NĐ-CP:Điều27.Khoản1','184/2025/NĐ-CP:Điều27.Khoản2']` — "Điều 7 — 151/2024/NĐ-CP đã bị sửa đổi bởi Điều 27 Khoản 1 — 184/2025/NĐ-CP, Điều 27 Khoản 2 — 184/2025/NĐ-CP".
2. `Điểm q Khoản 3 Điều 3 Nghị định 168/2024/NĐ-CP` → `238/2026/NĐ-CP:Điều19.Khoản11` rồi `168/2024/NĐ-CP:Điều3.Khoản3.Điểmq`; Ghi chú `via=['238/2026/NĐ-CP:Điều19.Khoản11']` — "Điều 3 Khoản 3 Điểm q — 168/2024/NĐ-CP đã bị sửa đổi bởi Điều 19 Khoản 11 — 238/2026/NĐ-CP".
3. `Điểm b Khoản 1 Điều 24 Thông tư 73/2024/TT-BCA` → `13/2025/TT-BCA:Điều11.Khoản1` rồi `73/2024/TT-BCA:Điều24.Khoản1.Điểmb`; Ghi chú `via=['13/2025/TT-BCA:Điều11.Khoản1']`.

**Sửa đổi (b)/(c) — `via` trong bản hợp nhất và sửa đổi gián tiếp: chỉ Ghi chú (0 ô S3a).**
1. `Khoản 3 Điều 4 VBHN 58/VBHN-BXD` → Ghi chú `direct=True` `via=['218/2026/NĐ-CP:Điều38.Khoản3','218/2026/NĐ-CP:Điều38.Khoản1']` (218/2026 không index — nhóm G1), `slots = 0`.
2. `Khoản 8 Điều 3 VBHN 41/VBHN-BCA` → Ghi chú `direct=True` `via=['51/2025/TT-BCA:Điều1.Khoản1','51/2025/TT-BCA:Điều1.Khoản1.Điểma']`, `slots = 0`.
3. `Khoản 1 Điều 33 Nghị định 151/2024/NĐ-CP` (gián tiếp) → Ghi chú `direct=False`, message "nội dung này nằm trong điều đã bị sửa đổi bởi Điều 13 — 236/2026/NĐ-CP"; không khẳng định chính khoản bị sửa và **không** đặt chunk sửa đổi lên trước.

**Bãi bỏ — không chunk, chỉ Ghi chú.**
1. `Điều 8 Nghị định 151/2024/NĐ-CP` → `via=['184/2025/NĐ-CP:Điều27.Khoản7.Điểmb']` — "Điều 8 — 151/2024/NĐ-CP đã bị bãi bỏ bởi Điều 27 Khoản 7 Điểm b — 184/2025/NĐ-CP", `chunk_id=None`.
2. `Khoản 3 Điều 6 Nghị định 151/2024/NĐ-CP` → `via=['184/2025/NĐ-CP:Điều27.Khoản7.Điểmb']`, `chunk_id=None`.
3. `Khoản 7 Điều 11 Nghị định 151/2024/NĐ-CP` → `via=['236/2026/NĐ-CP:Điều16.Khoản4']`, `chunk_id=None`.
(Kiểm trên toàn bộ: **38/38** provision `bi_bai_bo` đều sinh Ghi chú khi được tra —
`tests/test_retriever_corpus_s3a.py::test_ca_38_provision_bai_bo_deu_sinh_ghi_chu`.)

**Hiệu lực tương lai — Ghi chú khi ngày > "hôm nay".**
1. `Khoản 2 Điều 18 Nghị định 236/2026/NĐ-CP` → `effective_from=2027-07-01`, chunk đi kèm `236/2026/NĐ-CP:Điều18` — "Điều 18 Khoản 2 — 236/2026/NĐ-CP có hiệu lực từ 2027-07-01".
2. `Khoản 2a Điều 88 VBHN 55/VBHN-VPQH` → `effective_from=2028-01-01`, chunk `55/VBHN-VPQH@2026-03-23:Điều88`.
3. `Khoản 11 Điều 7 VBHN 58/VBHN-BXD` (ca rủi ro nhất ticket 03, không có `via`) → `effective_from=2028-01-01`, chunk `58/VBHN-BXD@2026-07-02#p1:Điều7.Khoản11`.
(Bảng có 6 dòng; mọi dòng sinh Ghi chú khi `today=2026-10-14` và **không** sinh khi
`today` đã qua ngày — `tests/test_retriever_corpus_s3a.py::test_bang_hieu_luc_tuong_lai_tren_ban_corpus_chot`.)

### Quyết định tự đưa

- **Chunk sửa đổi chiếm ô, chunk cũ không tính thêm ô.** Chỉ chunk sửa đổi đi qua
  `promote_structural` (đúng "tối đa 2 ô" = 2 chunk sửa đổi); chunk cũ giữ **nhãn bước
  đã đề xuất** (ví dụ `bm25`/`s1`) và được **đưa ngay sau** chunk sửa đổi. Vì sao không
  đẩy cả cặp (chunk sửa đổi, chunk cũ) qua seam như 2 ô: khi chunk cũ đã ở khối cấu
  trúc (S1 ghim trước) thì `promote_structural` **bỏ qua chunk đã cấu trúc** ⇒ cặp bị
  tách, mất tính "ngay trước"; đồng thời gán nhãn `s3a` cho chunk cũ sẽ quy sai kết quả
  về S3a. Cách đã chọn giữ đúng tính "ngay trước" ở mọi ca (kể cả S1 + S3a), và giữ
  trung thực nhãn bước cho đo ablation.
- **Nguồn nhóm G2/G1 suy từ `index` của dòng provision** (`doc_id` của `via` có dòng
  `index = true`), khớp cách phân nhóm 209/209 của ticket 03; nếu **không có chunk**
  cho provision sửa đổi (39 ca thật) thì vẫn là (a) nhưng chỉ còn Ghi chú.
- **Bảng hiệu lực tương lai** đặt ở `docs/corpus/effectivity_future.toml` (mỗi dòng:
  `provision_id`, `effective_from`, `source_doc`, `source_quote`, `note`); bản fixture
  ở `tests/fixtures/p3-artifacts/effectivity_future.toml`. S3a đọc lười qua
  `EFFECTIVITY_PATH`/`_EFFECTIVITY` (seam kiểu `_DENSE_BACKEND`) vì
  `Retriever.build/__init__/search` nằm ngoài vùng được sửa; test trỏ `EFFECTIVITY_PATH`
  vào fixture.
- **Khớp bảng theo cả hai chiều cha/con** (`_effectivity_matches`) vì chunk thật của
  `236/2026`, `238/2026`, `55/VBHN-VPQH` ở **mức Điều** trong khi bảng ở mức Khoản.
- **Cập nhật pin** `test_chunk_hybrid_mang_nhan_nguon`: fixture dùng chung lớn thêm 4
  chunk ⇒ N/IDF của BM25 đổi ⇒ thứ tự hybrid đổi (`Điều5` lên trước `35/Điều11`; tập
  chunk không đổi). Ticket 15/17 mở rộng tiếp sẽ cập nhật lại pin này.
- Biến thể có tên `"b2s3a"` bật S3a; **mặc định sản phẩm vẫn là `b0`** — ticket 18 chốt.

### Tệp sửa

`src/traffic_law_chatbot/retrieval/retriever.py` (bước `_step_s3a`, hằng số loại Ghi
chú, loader bảng, `VariantConfig.today`, `VARIANTS["b2s3a"]`),
`tests/test_retriever.py` (8 test S3a + cập nhật pin hybrid),
`tests/test_effectivity_future_table.py` (mới), `tests/test_retriever_corpus_s3a.py`
(mới), `tests/fixtures/p3-artifacts/{chunks,provisions,documents,relations}.jsonl`
(chỉ thêm dòng cuối) + `tests/fixtures/p3-artifacts/effectivity_future.toml` (mới),
`docs/corpus/effectivity_future.toml` (mới), ticket 14 (mục này).

### Chưa làm được / ngoài phạm vi

- Một test đỏ **có sẵn từ trước** (không do ticket này):
  `tests/test_startup.py::test_ma_ban_corpus_co_trong_vet_moi_bang_chung_khong_can_dich_vu`
  kỳ vọng vet có "kiểm chưa đủ", nhưng ticket 13 đã thêm `provisions.jsonl` +
  `documents.jsonl` vào fixture nên `_ARTIFACT_FILES` đủ ⇒ hết cảnh báo. Đã tái lập
  trên fixture của `aab507d` (`warnings == []`). Không sửa vì `tests/test_startup.py`
  ngoài vùng tệp được sửa.
- Chưa tune `cap_s3a`/thứ tự S1>S3a>S2 (ticket 18); chưa nối S2 (ticket 15).
- Không chạy full suite; chạy nhắm đích trên Arch/Omarchy.

