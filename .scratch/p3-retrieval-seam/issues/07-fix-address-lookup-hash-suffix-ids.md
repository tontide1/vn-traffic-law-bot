# 07: Sửa Tra theo địa chỉ cho văn bản có ID mang hậu tố `#pN`

**What to build:** Một câu hỏi nêu địa chỉ pháp lý trên văn bản có ID provision mang hậu tố `#pN` hiện **không phân giải được** (kết quả `provision_khong_co`), nên mọi địa chỉ trên VBHN 58 và 51/2024 bị hụt. Đã kiểm trên Bản corpus chốt (08/10/2026): 947 provision có hậu tố này (943 thuộc `58/VBHN-BXD@2026-07-02#p1`, 4 thuộc `51/2024/TT-BGTVT#p1`; gồm 80 Điều, 365 Khoản, 502 Điểm), và không có địa chỉ nào trùng nhau giữa các phần. Sửa ở ranh giới dùng chung của bước Tra theo địa chỉ để mọi nơi gọi nó đều được sửa, không vá riêng từng đường gọi.

Ca hồi quy đã biết: dòng 49 của dev set template (gold `58/VBHN-BXD@2026-07-02#p1:Điều4.Khoản4.Điểmc`). Tác động lên số đo hiện có rất nhỏ (chỉ câu này bị ảnh hưởng; gold nháp và `llm-addr` có 0 câu), nhưng trong sản phẩm lỗi chặn mọi địa chỉ trên hai văn bản trên.

**Đọc trước:** [spec](../spec.md) (mục Tra theo địa chỉ; Problem Statement), ADR-0004 (addendum địa chỉ pháp lý), ADR-0012, `CONTEXT.md` (Địa chỉ pháp lý, Tra theo địa chỉ).

**Chạy trên:** Ubuntu cho test hồi quy, quét 947 ID và đếm số câu phân giải được (không cần GPU hay Qdrant; chỉ chạy test nhắm đích); Arch cho bảng metric trước/sau, vì biến thể S1 hiện có đi qua b2s1 → dense.

**Blocked by:** 01 (Chuyển phép ghép truy hồi từ script đo vào thư viện; cần ghim parity trước để thấy riêng tác động của lỗi này).

**Status:** done (14/10/2026; agent `w6:p5` làm, kiến trúc sư pi `w6:p3` kiểm chứng độc lập cùng ngày: test hồi quy **đỏ trên mã cũ**/xanh trên mã mới, quét 947 ID 0/947 → 947/947 bằng script riêng, `ruff` sạch, bảng metric đo lại khớp — và **đã đính chính số `b2`** trong Comments)

- [x] Test hồi quy **đỏ trước khi sửa, xanh sau khi sửa**: câu thứ 49 của dev set template được phân giải về đúng `58/VBHN-BXD@2026-07-02#p1:Điều4.Khoản4.Điểmc`. (Kiến trúc sư kiểm độc lập: chạy chính test mới với mã **trước sửa** ở cây `.worktrees/verify` + `PYTHONPATH` → `1 failed` (`provision_khong_co` ≠ `phan_giai_duoc`); trên mã mới → `1 passed`.)
- [x] Quét toàn bộ trên Bản corpus chốt: với mỗi trong 947 provision có hậu tố `#pN`, câu nêu số hiệu văn bản và địa chỉ pháp lý của nó phân giải về đúng ID đó; số provision tra được tăng đúng 947 so với trước. (Kiến trúc sư viết script quét riêng (`Theo {Điểm/Khoản/Điều} {loại} {số hiệu}` → `lookup` chứa đúng ID): mã cũ **0/947**, mã mới **947/947**; 0 ID trần cho hai văn bản này ⇒ trước sửa không thể trúng.)
- [x] Không đổi gì với văn bản không có `#pN`: các test tra theo địa chỉ hiện có (kể cả 13 câu gold nháp thật, thứ tự lý do, địa chỉ không tồn tại trả rỗng, câu chỉ nêu văn bản không có ứng viên) giữ nguyên xanh **không sửa test**. (Kiến trúc sư: `uv run --extra dev pytest tests/test_address_lookup.py -q` → **25 passed in 17,51s**; diff chỉ **thêm** 18 dòng test mới, không sửa test cũ.)
- [x] Ubuntu: số câu phân giải được trước/sau trên dev set hợp nhất (127 câu) và `llm-addr` (14 câu), đếm trực tiếp từ bước Tra theo địa chỉ (không cần dense); kỳ vọng chỉ câu 49 đổi. (Đếm trên Arch — việc nhẹ, không dense: devset-v1 58 `phan_giai_duoc` + 31 `van_ban`; devset-v1-llm 37 `khong_co_dia_chi` + 1 `khong_phan_giai`; llm-addr 7/4/3; compound 35/5. Kiến trúc sư chạy lại `compose.s1_rankings` và khớp từng bộ; chỉ devset-v1 tăng 57→58.)
- [x] Arch: bảng metric trước/sau trong `## Comments` cho b2 và b2s1 (biến thể S1 hiện có) trên cùng hai bộ; kỳ vọng chỉ câu 49 đổi, nếu khác thì giải thích. (Kiến trúc sư đo lại cả hai phía: b2s1 .6299/.5631/.5793 → **.6535/.5867/.6030** (trước đo ở `.worktrees/verify` = mã cũ); b2 **.2992/.3858/.1994/.2430** khớp HANDOFF §4 — số b2 trong báo cáo agent đã **đính chính** ở Comments.)
- [x] `ruff check` sạch. (Kiến trúc sư: `uv run ruff check src tests scripts` → `All checks passed!`)

## Comments

### Kết quả (agent `w6:p5`, 14/10/2026, Arch/Omarchy, Bản corpus `2026-10-08@bfc575b04422`; kiến trúc sư `w6:p3` kiểm chứng lại cùng ngày)

- Nguyên nhân gốc: `emit()` trong `AddressIndex.lookup`
  (`src/traffic_law_chatbot/retrieval/address_lookup.py`, trước sửa dòng 282–299)
  ghép ID ứng viên dạng `f"{doc}:Điều{article}…"` — luôn thiếu hậu tố `#pN` nằm
  giữa `doc_id` và địa chỉ trên VBHN 58 (`58/VBHN-BXD@2026-07-02#p1:…`, 943 ID)
  và `51/2024/TT-BGTVT#p1:…` (4 ID). Mọi `pid` ghép ra đều `not in self.ids` nên
  rơi vào `provision_khong_co`. Sửa ở seam chung: `__init__` dựng
  `self._suffixes: {doc_id: ("#p1", …)}` một lần từ `ids` (chỉ 2 văn bản có hậu
  tố đứng sau `doc_id`, trước `:`); `emit()` thử base trần trước rồi tới từng
  base mang hậu tố, giữ nguyên thứ tự cụ thể Điểm > Khoản > Điều. Không vá riêng
  từng đường gọi (`compose.s1_rankings` và mọi caller `lookup` đều được sửa).
- Test hồi quy `test_dia_chi_tren_van_ban_co_id_hau_to_pN` (câu devset-v1 dòng 49):
  ĐỎ trước sửa (`assert 'provision_khong_co' == 'phan_giai_duoc'`), XANH sau sửa.
- Quét 947 ID `#pN` (câu `Theo {địa chỉ} {số hiệu đủ loại+số}` → `lookup` chứa
  đúng ID): trước **0/947**, sau **947/947** (+947 đúng kỳ vọng).
  Đếm lại corpus: 947 = 943 `58/VBHN-BXD@2026-07-02#p1` + 4 `51/2024/TT-BGTVT#p1`
  (80 Điều, 365 Khoản, 502 Điểm). 4 địa chỉ "trùng" (`Điều1/2`, `Điều2.Khoản1/2`)
  là trùng số Điều **giữa hai văn bản khác nhau**, trong mỗi văn bản không trùng;
  câu hỏi nêu đúng văn bản nên không xung đột.
- Test nhắm đích: `uv run --extra dev pytest tests/test_address_lookup.py -q` →
  **25 passed** (24 cũ giữ nguyên xanh, không sửa test cũ + 1 mới). Test dense
  (`test_cli_variant_s1…`) tự skip như thiết kế — nhưng máy này có embed+Qdrant
  nên bảng metric dưới chạy thật qua dense.
- `uv run ruff check src tests scripts` → **All checks passed!**
- Đếm trực tiếp từ bước Tra theo địa chỉ (`phan_giai_duoc`), old = code mới với
  `_suffixes={}` (tương đương `emit` cũ chỉ thử base trần):
  devset-v1 (89 câu): 57 → **58** (chỉ câu 49 đổi);
  devset-v1-llm (38): 0 → 0;
  devset-v1-llm-addr (14): 3 → 3;
  devset-v1-compound (40): 35 → 35.
- Bảng metric Arch, dev set hợp nhất devset-v1+devset-v1-llm (127 câu, k=5,
  auto-boost, `--out /tmp/p307-after.json` cho lần sau):
  b2s1 trước R@5 .6299 / MRR .5631 / nDCG@10 .5793 (không trúng: 47) →
  sau **R@5 .6535 / MRR .5867 / nDCG@10 .6030** (không trúng: 44).
  b2 **R@5 .2992 / R@10 .3858 / MRR .1994 / nDCG@10 .2430** — b2 không gọi S1 nên
  trước = sau, và số này khớp HANDOFF §4 (kiến trúc sư đo lại 14/10/2026, k=5,10,
  cùng hai bộ). **Đính chính 14/10/2026:** bản báo cáo đầu của agent ghi b2
  `R@5 .3071 / MRR .1751 / nDCG@10 .2071` — số **sai** (không tái lập được bằng
  lệnh chuẩn trên cùng hai bộ), đã thay bằng số đo lại ở trên. `S1 phân giải` sau:
  58 `phan_giai_duoc` / 31 `van_ban` / 37 `khong_co_dia_chi` / 1 `khong_phan_giai`.
  q49 (`devset-v1:49`) được prepend đúng top-1 b2s1 sau sửa (kiểm qua
  `compose.s1_rankings` + `combine_s1`).
- Quyết định tự đưa: (1) map hậu tố dựng trong `__init__` thay vì quét `ids` mỗi
  `emit` — O(1) mỗi tra, văn bản không `#pN` đi đúng 1 base như cũ;
  (2) thử base trần TRƯỚC base hậu tố — với corpus hiện tại hai tập base không
  giao nhau (đã kiểm: 0 ID trần cho 2 văn bản này) nên thứ tự không đổi hành vi,
  nhưng giữ trần trước để văn bản thường không bao giờ bị chèn ứng viên lạ;
  (3) chỉ match hậu tố đứng sau `doc_id` (trước `:`), KHÔNG động tới hậu tố sau
  địa chỉ kiểu `09/2025/TT-BXD:Điều2.Khoản5#2` (loại đó đã có ID base trần tương
  ứng và resolve bình thường).
- Đóng ticket (14/10/2026): ticket 01 (parity harness) đã xong từ trước, số ghim B0
  giữ nguyên; kiến trúc sư đã kiểm chứng độc lập và commit kèm ticket này.
