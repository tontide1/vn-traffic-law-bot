# 13: Tra theo địa chỉ mức chunk và phân bổ ô cho các bước cấu trúc

**What to build:** Tra theo địa chỉ (S1) hiện chỉ đưa **ID provision** lên đầu (một ô mỗi provision), trong khi Bằng chứng là chunk; địa chỉ mức Điều kéo cả cây con (trung bình 6,7 chunk, p90 13, tối đa 75), đúng lỗi từng làm S1-first hại (R@5 0,786 → 0,357, p = 0,016). Đưa S1 vào bộ truy hồi ở **mức chunk**, dưới Ngân sách bằng chứng N:

- Địa chỉ do **code** nhận diện từ câu thô; chỉ khi câu thô không cho ứng viên **và** có cờ lịch sử hội thoại mới thử thêm câu viết lại (ADR-0004, addendum).
- Địa chỉ mức Điểm hoặc Khoản → chunk chứa nó. Mức Điều → top-c chunk (khởi đầu c = 3) của nhánh theo điểm **BM25** của câu hỏi, không lấy cả Điều. BM25 (không dùng dense) để chạy được cả ở profile `cpu` và ở chế độ hạn chế. Tổng chunk S1 ≤ trần S1 (khởi đầu 4).
- Câu **chỉ nêu văn bản** (không nêu Điều): không sinh ứng viên; ưu tiên (phân hoạch ổn định) chunk thuộc văn bản đó trong danh sách hybrid, **sau rerank**, không thêm chunk.
- Địa chỉ **không kèm số hiệu**: không tra ở v1 (ADR-0004, addendum); vết ghi `resolution` và cả các chuỗi giống địa chỉ mà parser không bắt được, để đo nhu cầu thật.
- Địa chỉ trỏ provision đã bị bãi bỏ: không có chunk (chunk bãi bỏ không nằm trong index); Ghi chú là việc của ticket 14.
- **Phân bổ ô dùng chung:** các bước cấu trúc **thay chỗ** ứng viên điểm thấp nhất, không cộng thêm; tổng ô cấu trúc ≤ ⌊N/2⌋; ưu tiên S1 > S3a > S2; ô một bước không lấp được thì trả lại ứng viên kế tiếp nên danh sách luôn đủ N khi còn ứng viên (ADR-0018). S3a và S2 ở ticket 14, 15 cắm vào cùng bộ phân bổ. Chunk S1 chọn không bị rerank chấm lại.

Giới hạn đã biết, **không sửa ở ticket này**: địa chỉ dạng danh sách điểm ("điểm b c") hiện chỉ lấy Điểm b (HANDOFF §6.8); ghi số câu bị ảnh hưởng nếu gặp.

**Đọc trước:** [spec](../spec.md) (mục Tra theo địa chỉ; Ngân sách bằng chứng và phân bổ ô; Thứ tự các bước), ADR-0004 (các addendum 08/10/2026), ADR-0018, ADR-0019, `CONTEXT.md` (Tra theo địa chỉ, Ngân sách bằng chứng).

**Chạy trên:** Ubuntu (fixture, dense tắt); chỉ chạy test nhắm đích. Không cần Arch.

**Blocked by:** 07 (Sửa Tra theo địa chỉ cho ID `#pN`), 12 (Rerank trong bộ truy hồi; kiểm thứ tự "cấu trúc chạy sau rerank").

**Status:** done (14/10/2026; opencode `w6:pE` làm, kiến trúc sư pi `w6:p3` kiểm chứng độc lập: 90 test dense-tắt + 2 test integration xanh, ruff sạch, pin b2s1 “trước” tái lập được trên mã pre-13, fixture mở rộng đúng yêu cầu)

- [x] Mở rộng fixture của ticket 08 (không dựng fixture riêng): thêm một Điều tách thành nhiều hơn c chunk (ví dụ theo loại xe) và một địa chỉ trên văn bản có ID `#pN`. (Fixture còn **24 chunk / 3 văn bản**; `168/2024/NĐ-CP:Điều13` tách **4 chunk**; 6 chunk có `#pN` trong `provision_id`; thêm `provisions.jsonl`/`documents.jsonl`/`relations.jsonl` trong **cùng** thư mục fixture. Kiến trúc sư kiểm lại: `doc_id` đã bỏ `#pN` cho khớp artifact thật — fixture ticket 08 để `doc_id` mang `#pN` là **sai** so với corpus thật, ticket này sửa.)
- [x] Địa chỉ mức Điểm/Khoản cho đúng chunk chứa nó; mức Điều cho đúng c chunk có điểm BM25 cao nhất của nhánh (test với Điều có hơn c chunk: đúng c, và chọn theo điểm BM25 chứ không theo thứ tự trong văn bản); tổng S1 ≤ trần. (`test_s1_diem_khoan_dung_chunk_va_dieu_lay_top_c_theo_bm25`: Điều 13 chọn `~3,~1,~4`, loại `~2`; tổng ≤ `cap_s1`.)
- [x] Bằng chứng vẫn đúng N chunk; hybrid giữ ít nhất N − ⌊N/2⌋ ô; tổng ô cấu trúc ≤ ⌊N/2⌋; ô S1 không lấp được trả cho ứng viên kế tiếp (test với địa chỉ trỏ ít chunk hơn trần). (`promote_structural` — seam dùng chung cho S1/S3a/S2; `test_bang_chung_du_N_o_khong_lap_duoc_tra_lai_ung_vien_ke_tiep`.)
- [x] Câu chỉ nêu văn bản: không thêm chunk; chunk thuộc văn bản đó được đẩy lên bằng phân hoạch ổn định (thứ tự tương đối trong từng nhóm giữ nguyên); xảy ra **sau** rerank. (`_stable_partition_by_doc`; test `test_chi_neu_van_ban_phan_hoach_on_dinh_sau_rerank`.)
- [x] Câu không nêu địa chỉ cho kết quả **y hệt** biến thể không có S1 (test). (`test_cau_khong_dia_chi_giong_het_bien_the_khong_s1`.)
- [x] Địa chỉ không kèm số hiệu không sinh ứng viên; vết có `resolution` và các chuỗi giống địa chỉ mà parser bỏ sót. (`missed_address_strings` trong `address_lookup.py`; test `test_dia_chi_khong_kem_so_hieu_va_chuoi_giong_dia_chi_bi_bo_sot` → `missed=["điểm b c"]`.)
- [x] Địa chỉ phân giải từ câu thô; câu viết lại chỉ được thử khi câu thô không cho ứng viên **và** cờ lịch sử bật (test hai nhánh: có/không lịch sử). (`Query` thêm `raw` tách câu thô khỏi `parts` (câu viết lại) — đúng ADR-0004 addendum; `test_s1_dung_cau_tho_va_chi_thu_cau_viet_lai_khi_co_lich_su`.)
- [x] Chunk S1 không bị rerank chấm lại; S1 vẫn chạy khi dense tắt (chế độ hạn chế, ticket 11). (`_step_rerank` tách ứng viên cấu trúc ra khỏi pool chấm; `test_chunk_s1_khong_bi_rerank_cham_lai_va_s1_chay_khi_dense_tat`.)
- [x] Hồi quy: ca dòng 49 của dev set template (VBHN 58, `#pN`) cho chunk đúng ở cấp bộ truy hồi; bộ test tra theo địa chỉ hiện có giữ nguyên xanh, **không sửa**. (`test_hoi_quy_dong_49_devset_van_ban_hau_to_pN`; `tests/test_address_lookup.py` **không bị sửa** — `git status` xác nhận; 24 test trong tệp đó xanh.)
- [x] Chạy trên dữ liệu thật, dense tắt (BM25 + S1, Ubuntu) với các câu **có địa chỉ của dev set** (39 câu L1 của dev set template và 7 câu `L1/llm-addr`; 7 câu `L2/llm-addr` chỉ nêu văn bản cho nhánh "chỉ nêu văn bản"): ghi vào `## Comments` số chunk S1 mỗi câu, ca nào chạm trần, ca Điều nhiều chunk. **Không đọc output của gold set để chọn c hay trần S1** (ADR-0009: c và trần tune trên dev ở ticket 18). Đây là kiểm sanity, **không phải số đo ablation**. (Chạy trên **Arch** (không có máy Ubuntu trong phiên): 46 câu L1 → 89 chunk S1, 11 câu chạm trần, 16 ca Điều > `s1_branch`; ca đáng nhớ `168/2024/NĐ-CP:Điều32` **75 chunk → lấy 3**; 7/7 câu `L2/llm-addr` = `van_ban` → 0 chunk thêm. Bảng chi tiết trong Comments.)
- [x] `ruff check` sạch. (`ruff check src tests scripts` → `All checks passed!`; kiến trúc sư chạy lại: 90 passed dense-tắt + 2 integration passed.)

## Comments

### Kết quả (opencode `w6:pE`, 14/10/2026, máy Arch/Omarchy — Qdrant + embed sẵn có)

> Ticket có **11 ô** checklist (phong bì ghi 10). Đã làm và báo cáo đủ **11 ô** +
> 3 sửa kèm theo. Không đổi `Status`, không tick ô theo yêu cầu.

**11 ô**

1. ✅ Fixture `tests/fixtures/p3-artifacts/` mở rộng (không dựng fixture riêng):
   thêm `provisions.jsonl` (22 đỉnh), `documents.jsonl` (3 văn bản),
   `relations.jsonl` (consolidate 158/2024 → 58/VBHN-BXD), và tách
   `168/2024/NĐ-CP:Điều13` thành **4 chunk** theo loại xe (> `s1_branch` = 3).
   Test `test_fixture_co_ho_so_dia_chi_va_dieu_nhieu_hon_c_chunk`.
2. ✅ `test_s1_diem_khoan_dung_chunk_va_dieu_lay_top_c_theo_bm25`: "Khoản 5 Điều 5"
   → chunk `168/2024/NĐ-CP:Điều5.Khoản5`; "Điều 13 …xe máy chuyên dùng…" → đúng
   `s1_branch`=3 chunk `~3, ~1, ~4` (loại `~2`) — **không** theo thứ tự văn bản;
   tổng S1 ≤ `cap_s1`.
3. ✅ `test_bang_chung_du_N_o_khong_lap_duoc_tra_lai_ung_vien_ke_tiep`: Bằng chứng
   đúng N=10 khi còn ứng viên; địa chỉ trỏ 1 chunk < trần ⇒ `slots=1` và ô trống
   trả lại ứng viên kế tiếp; `cap_s1=10` vẫn bị chặn ở `cap_structural`=⌊N/2⌋=5;
   hybrid giữ ≥ N − ⌊N/2⌋.
4. ✅ `test_chi_neu_van_ban_phan_hoach_on_dinh_sau_rerank`: không thêm chunk (cùng
   tập chunk), phân hoạch **ổn định** đưa chunk của văn bản nêu lên đầu, giữ nguyên
   thứ tự tương đối trong từng nhóm, và chạy **sau rerank** (so với pool đầy sau
   rerank); `boost_docs` ghi ở vết.
5. ✅ `test_cau_khong_dia_chi_giong_het_bien_the_khong_s1`: cùng danh sách
   (chunk_id, step, rank) như biến thể không có S1, `slots=0`.
6. ✅ `test_dia_chi_khong_kem_so_hieu_va_chuoi_giong_dia_chi_bi_bo_sot`: "Khoản 2
   Điều 64" → 0 ứng viên, `resolution=provision_khong_co`, `slots=0`; vết có
   `missed` — ca danh sách điểm "điểm b c khoản 1 điều 24…" → `missed=["điểm b c"]`
   (HANDOFF §6.8).
7. ✅ `test_s1_dung_cau_tho_va_chi_thu_cau_viet_lai_khi_co_lich_su`: câu thô "còn
   khoản 5 thì sao?" không cho ứng viên; `has_history=True` → thử câu viết lại và
   ghim chunk; `has_history=False` → 0 chunk. Vết có `used_rewrite`.
8. ✅ `test_chunk_s1_khong_bi_rerank_cham_lai_va_s1_chay_khi_dense_tat`: với
   `steps=("bm25","s1","rerank")` chunk S1 giữ nguyên vị trí đầu và **không** nằm
   trong chuỗi đưa cho bộ chấm; dense lỗi (`b2s1`) ⇒ cờ hạn chế bật mà S1 vẫn có
   ứng viên.
9. ✅ `test_hoi_quy_dong_49_devset_van_ban_hau_to_pN`: đọc thẳng dòng 49
   `devset-v1.jsonl` (VBHN 58, `#p1`) → `resolution=phan_giai_duoc`, chunk đầu
   đúng `gold_provision_id`. Bộ test tra theo địa chỉ **giữ nguyên, không sửa** →
   `tests/test_address_lookup.py` xanh (24 test, kể cả 13 câu S1 gold nháp và
   `test_dia_chi_tren_van_ban_co_id_hau_to_pN`).
10. ✅ Kiểm sanity trên **dữ liệu thật, dense tắt** (`steps=("bm25","s1")`) — số ở
    mục dưới; **không** đọc output gold để chọn `c`/trần (ADR-0009).
11. ✅ `uv run ruff check src tests scripts` → **All checks passed!**

**Kiểm sanity (box 10)** — Bản corpus `2026-10-08@bfc575b04422`, `cap_s1=4`,
`s1_branch=3`, dense tắt. 46 câu L1 + 7 câu `L2/llm-addr`:

| Bộ | số câu | `phan_giai_duoc` | `van_ban` | `provision_khong_co` | chạm trần S1 | Điều > `s1_branch` | tổng chunk S1 |
|---|---|---|---|---|---|---|---|
| devset-v1 L1 (template) | 39 | 39 | 0 | 0 | 11 | 16 | 89 |
| devset-v1-llm-addr L1 | 7 | 3 | 0 | 4 | 0 | 1 | 5 |
| devset-v1-llm-addr L2 | 7 | 0 | 7 | 0 | 0 | 0 | 0 |

- Phân bố ô S1 mỗi câu (46 câu L1): `0` ô ×11, `1` ô ×24, `3` ô ×7, `4` ô ×11.
- Ca **Điều nhiều chunk** đáng nhớ: `168/2024/NĐ-CP:Điều32` có **75 chunk**
  (đúng con số tối đa nêu ở spec) nhưng câu 8 chỉ lấy 3 (`s1_branch`), `slots=3`;
  `41/VBHN-BCA@2025-09-11:Điều33` 22 chunk → 4 ô (chạm trần); `27/VBHN-BXD:Điều30`
  15 chunk → 4 ô.
- Ca **chạm trần** (11 câu): qid 4, 5, 7, 9, 12, 14, 22, 26, 28, 31, 36.
- 4/7 câu `L1/llm-addr` là `provision_khong_co` (địa chỉ có nhưng provision không
  trong corpus, ví dụ bị bộ lọc theo Điều) ⇒ 0 ứng viên, đúng thiết kế.
- 7/7 câu `L2/llm-addr` là `van_ban` ⇒ 0 chunk thêm, chỉ phân hoạch (box 4).
- Bảng chi tiết: `/tmp/opencode/p313-sanity.tsv` (sinh bởi script tạm ngoài repo).

**Ba sửa kèm theo**

1. ✅ `--url`/`--collection` không còn bị bỏ qua: `Retriever.build(dense_url=…,
   dense_collection=…)` → `_Pipeline` → `_dense_endpoint` (mặc định **lười** như
   trước nên số đo cũ không đổi); harness truyền `args.url`/`args.collection`.
   Test `test_via_retriever_truyen_url_va_collection_xuong_buoc_dense`; kiểm tay:
   `Retriever.build(dense_url="http://qdrant-khac:9999", …)` → bước dense nhận
   đúng cặp `('http://qdrant-khac:9999','collection-khac')`.
2. ✅ `s1`/`b2s1`/`r1`/`r2` chạy qua **bộ truy hồi**; không còn đường ghép thứ hai:
   `s1` = `("s1",)`, `b2s1` = `("bm25","dense","rrf","s1")`, `r1`/`r2` =
   `("bm25","dense","rrf","rerank","s1")` (rerank chỉ chấm ứng viên nội dung, S1
   ghim ở đầu ⇒ đúng "rerank trên danh sách b2s1" của bảng `rerank_base` cũ).
   Đã xoá `compose.s1_rankings` và `compose.reranked_rankings` (đường cũ chấm text
   dòng provision). **Giữ** `combine_s1_auto`/`combine_s1_first`/`doc_of` trong
   `compose.py` vì `tests/test_address_lookup.py` ghim chúng và ô 9 buộc **không
   sửa** bộ test tra theo địa chỉ; chúng không còn được harness dùng.
   Test `test_bien_the_s1_di_qua_bo_truy_hoi_khong_con_duong_ghep_thu_hai`.
3. ✅ `_step_rerank` bắt rộng: lỗi khác `ModelUnavailable` (OOM, lỗi tải file) →
   hạ cấp + `degraded_reason`, không ném; R2 **thiếu trọng số** vẫn `ModelUnavailable`
   rõ ràng. Test `test_rerank_loi_khac_model_unavailable_thi_ha_cap`.

**Pin test đã đổi** (`tests/test_eval_retrieval.py::test_cli_parity_union_b2_b2s1_tren_devset`,
gold 127 câu, cùng Bản corpus):

| Biến thể | trước (P3-09, compose cũ) | sau (P3-13, bộ truy hồi) | chênh |
|---|---|---|---|
| b2 | R@5 .2677 / R@10 .3937 / MRR .1961 / nDCG .2415 | **không đổi** | 0 |
| b2s1 | R@5 .6457 / R@10 .7008 / MRR .6023 / nDCG .6254 | R@5 .6378 / R@10 .7165 / MRR .5976 / nDCG .6251 | −.0079 / +.0157 / −.0047 / −.0003 |

Lý do: S1 chuyển từ "prepend ID provision" (đơn vị provision, không chia ô) sang
"bước mức chunk chia ô trong N, trần `cap_s1`/⌊N/2⌋" — chênh nhỏ và không âm rõ
R@10. b2 không đổi (S1 không đụng đường hybrid). Test integration chạy trên Arch:
`1 passed` (78,76 s); `test_cli_variant_s1_chay_tren_corpus_chot` `1 passed` (2,40 s).

**Quyết định tự đưa**

- `Query` thêm trường `raw` (câu thô) — cần để phân biệt câu thô vs câu viết lại
  (`parts`) theo ADR-0004 addendum; `from_text` đặt `raw=text` nên mọi đường cũ
  không đổi.
- `missed` (vết) chỉ đo mức Điều/Khoản/Điểm: `legal_address` phân giải số hiệu ở
  đường riêng (`find_doc_mentions`) và **không lộ span**, nên không đo được mức văn
  bản một cách trung thực; đã thêm mẫu danh sách điểm ("điểm b c").
- Fixture: chuẩn hoá `doc_id` bỏ hậu tố `#pN` cho **mọi** dòng để khớp artifact
  thật (hậu tố chỉ ở `id`/`chunk_id`); thêm `relations.jsonl` để `158/2024/NĐ-CP`
  phân giải qua VBHN 58 (ADR-0002).
- Bỏ cờ `--s1-mode` (S1 là một bước, không còn chính sách ghép); giữ `rerank_base`
  làm hàm thuần vì `tests/test_rerank.py` ghim (ngoài vùng tệp được sửa).
- `promote_structural(state, entries, cap, label)` là seam dùng chung cho S1 ở đây
  và S3a/S2 (ticket 14/15), đã xuất ở `__all__` của `retriever`.

**Tệp sửa**: `src/traffic_law_chatbot/retrieval/{retriever,address_lookup,compose}.py`,
`scripts/eval_retrieval.py`, `tests/test_retriever.py`, `tests/test_eval_retrieval.py`,
`tests/fixtures/p3-artifacts/{chunks.jsonl,provisions.jsonl,documents.jsonl,relations.jsonl}`.
Không đụng `docs/gold/**`, `docs/corpus/**`, `src/.../corpus/**`, `db/**`,
`.scratch/**` khác, `HANDOFF.md`, `MEMORY.md`, `docs/adr/**`; `tests/test_address_lookup.py`
**không sửa**.

**Chưa làm được**: không chạy full suite; chạy trên Arch/Omarchy (không có Ubuntu)
nên ô 10 chạy ở đây; chưa tune `c`/`cap_s1` (ticket 18) và chưa nối S3a/S2 vào
`promote_structural` (ticket 14/15).

