# 15: Mở rộng tham chiếu tối thiểu (S2), mặc định tắt

**What to build:** Khi hai provision cùng cần cho câu trả lời và liên hệ bằng Tham chiếu chéo (hành vi ở Khoản 5, trừ điểm ở Khoản 16), cả hai nên có mặt trong Bằng chứng **nếu** bước này được chứng minh có ích. Dựng bản **tối thiểu**, **mặc định tắt**, cắm vào bộ phân bổ ô của ticket 13 với ưu tiên thấp nhất:

- Hạt giống = top-m (m = 2) sau khi gộp; theo cả cạnh **ra** và cạnh **vào** của Quan hệ tham chiếu (dữ liệu quan hệ nạp từ artifact của Bản corpus).
- Mỗi provision đích lấy **top-1 chunk** trong nhánh theo điểm BM25 của câu hỏi.
- Tối đa e = 3 ô; thay chỗ ứng viên thấp nhất; luôn đủ N; bỏ qua đích bị bãi bỏ (không có chunk).

Ticket **không** quyết định bật hay tắt: số đo hàng S2 ở hybrid, tune lưới nhỏ (m ∈ {1, 2, 3}, e ∈ {2, 3, 5}) và kết luận theo ADR-0019 thuộc ticket 18. Đo sơ bộ (BM25, 08/10/2026) cho +0,3 đến +3,2 điểm Recall@10 với khoảng tin cậy chứa 0, nên rất có thể kết quả là **âm và đóng băng**: đó là kết quả hợp lệ của RQ1. Giữ ticket nhỏ.

Giới hạn dữ liệu đã biết, **không sửa ở ticket này** (HANDOFF §6.6, §6.8): tham chiếu dạng danh sách điểm ("điểm b c") có thể thiếu cạnh, nên trần S2 có thể bị đánh giá thấp; có 1 cạnh sai đã biết (`65/2026` Điều 67). Ghi lại số cạnh nếu gặp.

Nếu trễ có thể **cắt** ticket này theo thứ tự cắt của PLAN (R3, rồi S3b, rồi S2): khi đó bỏ nó khỏi "Blocked by" của ticket 18 và ghi hàng S2 là "chưa đo".

**Đọc trước:** [spec](../spec.md) (mục Mở rộng tham chiếu; Rủi ro số 2 và 4), ADR-0018, ADR-0019, `CONTEXT.md` (Mở rộng tham chiếu, Tham chiếu chéo, Quan hệ).

**Chạy trên:** Ubuntu cho code và test fixture; Arch cho test `integration` có dense. Chỉ chạy test nhắm đích trên Ubuntu. **Điều kiện chạy đo hybrid:** chỉ chạy kịch bản có dense sau khi ADR-0018, ADR-0019 và spec đã nằm trong một commit (mốc đăng ký trước, ADR-0019; xem ticket 18).

**Blocked by:** 13 (Tra theo địa chỉ mức chunk và phân bổ ô).

**Status:** done (14/10/2026; pi `w6:pJ` làm trên nhánh `t15`, kiến trúc sư pi `w6:p3` kiểm chứng trên nhánh rồi merge ở `4d98496`; sau merge **3 test S2 đỏ vì ghim thứ hạng fixture** — chủ sở hữu đã viết lại theo **khẳng định tính chất** (oracle BM25 độc lập, hạt giống suy từ vết bước `bm25`, đích suy từ `relations`, câu hỏi có từ khoá riêng) và merge ở `1a91e04`: 194 test dense-tắt xanh, ruff sạch)

- [x] Mặc định tắt: cấu hình có tên chỉ bật S2 khi được chọn; cấu hình không chọn cho kết quả y hệt trước (test). (**ĐÃ KIỂM:** `test_s2_mac_dinh_tat_va_chi_bat_khi_duoc_chon` — `DEFAULT_VARIANT == "b0"`, `s2` không có trong `b0.steps`; cấu hình không chọn S2 cho từng chunk/hạng/nhãn **giống hệt** (slots = 0); biến thể duy nhất có S2 là `b2s1s2 = (bm25,dense,rrf,s1,s2)`.)
- [x] Mở rộng fixture dùng chung với tham chiếu chéo hai chiều và một đích bị bãi bỏ (không dựng riêng). Test fixture: đúng m hạt giống, đúng hướng cạnh (ra và vào), top-1 chunk mỗi đích theo BM25, tối đa e ô, bỏ đích bị bãi bỏ, Bằng chứng luôn đủ N. (**ĐÃ KIỂM:** fixture chỉ **thêm dòng ở cuối** (`provisions` +2, `relations` +6 rồi +3 — kiến trúc sư xác nhận không sửa dòng cũ); test kiểm m hạt giống **suy từ vết bước `bm25`**, hai hướng cạnh, top-1 chunk trong nhánh so với **oracle BM25 tính lại trong test**, trần `e`, bỏ đích bãi bỏ, đích đã có trong N.)
- [x] Ưu tiên thấp nhất: khi S1 và S3a đã dùng hết trần cấu trúc ⌊N/2⌋ thì S2 không lấy thêm ô (test); trần cấu trúc không bao giờ bị vượt. (**ĐÃ KIỂM:** `test_s2_uu_tien_thap_nhat_nhuong_o_cho_s1_va_khong_vuot_tran` — `cap_s1` chiếm hết ⌊N/2⌋ ⇒ `s2.slots == 0` dù `s2.ranked` không rỗng; cùng câu với `cap_s1=0` ⇒ S2 lấy được ô (chứng minh 0 ô là do **ưu tiên**, không phải rỗng tay); trần cấu trúc không bị vượt.)
- [x] Kịch bản "phạt kèm trừ điểm" trên Bản corpus chốt (`integration`, Arch, dense bật): câu hỏi do agent soạn từ Khoản 5 điểm a và Khoản 16 điểm a của Điều 6 Nghị định 168/2024/NĐ-CP; với S2 bật, Bằng chứng chứa cả hai provision đó, hoặc nêu rõ vì sao không (chunk nào, cạnh nào thiếu). Ghi vào `## Comments`. (**ĐÃ KIỂM:** **KẾT QUẢ ÂM** (ghi đủ trong `## Comments`): chỉ khi câu **nêu địa chỉ Điều 6** thì cả Khoản 5 (phạt tiền) và Khoản 16 (trừ điểm) cùng có mặt — và đó là công của **S1**, không phải S2; không nêu địa chỉ thì hạt giống top-2 sau gộp (`Điều6.Khoản9`, `Điều7.Khoản7`) không phải hai provision đích nên S2 **không cứu được**. Không tune `m`/`e`, không quyết định bật/tắt sản phẩm (ticket 18).)
- [x] `ruff check` sạch. (**ĐÃ KIỂM:** `ruff check src tests scripts` → `All checks passed!`; `pytest tests/test_retriever.py -q -m "not integration"` → 63 passed (kiến trúc sư chạy lại sau merge: 194 passed toàn tập liên quan).)

## Comments

**Cài đặt.** Bước `_step_s2` + `STEPS["s2"]` cắm vào `promote_structural` (ưu tiên S1 > S3a > S2),
`VariantConfig` thêm `s2_seeds = 2` **ở cuối**, một biến thể mới `b2s1s2` (`bm25,dense,rrf,s1,s2`) —
không biến thể nào khác chứa `s2`, `DEFAULT_VARIANT` vẫn `b0`. `e = cap_s2 = 3` đã có sẵn. Thêm
trường vào `VariantConfig` làm đổi `config_hash` của mọi biến thể; đã grep `config_hash` trong
`tests/` + `scripts/`: không chỗ nào ghim giá trị băm (chỉ so trong cùng tiến trình).

**Ba lệch so với spec, kèm lý do đo được** (số trên Bản corpus chốt `2026-10-08@bfc575b04422`):

1. **Khớp cạnh = đúng ID + subtree của hạt giống** (cả hai chiều), không chỉ đúng ID. Chunk neo ở
   mức provision còn cạnh nằm ở provision con: seed `168/2024/NĐ-CP:Điều6.Khoản16` (chunk thật)
   **không có cạnh đúng-ID nào** — toàn bộ cạnh nằm ở `…:Điều6.Khoản16.Điểm a`. Khớp đúng ID thôi
   thì cơ chế gần như không chạy trên corpus thật.
2. **Nhánh rỗng ⇒ leo tổ tiên gần nhất có chunk** (dừng trước mức văn bản), **và bỏ đích bị bãi bỏ**
   bằng `provisions.jsonl`. 32.040 provision / 3.190 chunk: đa số provision gộp vào chunk cha. Đo
   trên 3.835 cạnh `tham_chieu` (3.517 cạnh có `target_id`, 1.907 đích khử trùng): **988 đích có
   chunk riêng, 905 (47,5%) chỉ với tới được nhờ leo tổ tiên, 14 đích bị bãi bỏ**. Không có fallback
   thì kịch bản "phạt kèm trừ điểm" thất bại vì **cấu trúc dữ liệu** chứ không vì cơ chế (Điểm a của
   Khoản 16 không có chunk; chữ nằm trong chunk `…:Điều6.Khoản16`); có fallback thì buộc phải kiểm
   trạng thái, nếu không đích Điểm bị bãi bỏ sẽ kéo chunk cha (chữ của provision khác còn sống) vào
   Bằng chứng.
3. **Hạt giống = top-m ứng viên nội dung** (bỏ nhãn `s1`/`s3a`/`s2`). "Sau gộp" là bước 4 của spec,
   trước các bước cấu trúc (bước 5); nếu tính cả chunk S1 ghim thì S2 thành hệ quả của S1 và hàng
   ablation ở ticket 18 không tách được đóng góp.

**Số đo kịch bản "phạt kèm trừ điểm"** (Arch/Omarchy, Qdrant `traffic_law_chunks` 3.190 point, dense
bật; `b2s1` = không S2, `b2s1s2` = S2 bật m=2/e=3; 15/10/2026). "Có mặt" tính theo cùng nhánh
(ADR-0013): nhánh phạt tiền `…:Điều6.Khoản5*`, nhánh trừ điểm `…:Điều6.Khoản16*`.

| câu hỏi (rút gọn) | `b2s1` | `b2s1s2` | hạt giống S2 |
|---|---|---|---|
| "…không chấp hành hiệu lệnh của đèn tín hiệu giao thông thì bị phạt bao nhiêu tiền và bị trừ mấy điểm GPLX?" | phạt tiền: `Điều6.Khoản5.Điểme` hạng 5; **trừ điểm: không** | y hệt phạt tiền (hạng 8); trừ điểm: không | `Điều6.Khoản9`, `Điều7.Khoản7` |
| "Vượt đèn đỏ thì bị phạt bao nhiêu tiền và bị trừ mấy điểm GPLX?" | cả hai: không | cả hai: không (S2 thêm `Điều20.Khoản3`, `Điều20.Khoản5.Điểma`, `Điều20.Khoản5.Điểmb`) | `Điều20.Khoản10`, `Điều6.Khoản1` |
| "…Điều 6 Nghị định 168/2024/NĐ-CP?" (nêu địa chỉ) | **cả hai có** — nhờ **S1**: `Điều6.Khoản16` hạng 2, `Điều6.Khoản5.Điểme` hạng 3 | cả hai có (hạng 4–5) + 2 ô S2 vô quan (`Điều41.Khoản3.Điểmb`, `Điều48.Khoản1.Điểmb`) | `Điều7.Khoản7`, `Điều7.Khoản1.Điểma` |

⇒ **Hàng S2 là âm cho lớp L3**: khi câu **không** nêu địa chỉ, S2 không mang được provision trừ điểm
(hạt giống top-2 sau gộp là `Điều6.Khoản9` / `Điều7.Khoản7`, không phải hai provision đích; provision
trừ điểm còn không nằm trong rrf pool top-10); khi câu **có** nêu địa chỉ thì S1 đã mang đủ cả hai, S2
chỉ tiêu 2–3 ô vào đích không liên quan và **đẩy một chunk S1 ra khỏi N**. Không tune (thuộc ticket
18: lưới m ∈ {1,2,3}, e ∈ {2,3,5} và kết luận theo ADR-0019). Test `integration` ghim đúng thực tế
này để lần mint Bản corpus sau còn thấy chênh lệch.

**Bất thường dữ liệu gặp khi đo:** tham chiếu dạng danh sách điểm làm cạnh nở rộng —
`168/2024/NĐ-CP:Điều6.Khoản1.Điểm a` có **30 cạnh ra** trải sang Khoản 2/3/4/5/6/9/10/11 (HANDOFF
§6.6); hạt giống ở provision kiểu này làm 3 ô S2 rơi vào đích tuỳ ý theo thứ tự tệp, đúng hiện tượng
ở bảng trên. Cạnh sai đã biết `65/2026/VBHN-BXD@2026-08-27:Điều67.Khoản1 → …:Điều1.Khoản2`
(`resolution = tuong_doi`, `origin = noi_dung_sua_doi`) **vẫn qua** bộ lọc S2 vì có `target_id`; ba
cạnh khác cùng nguồn có `target_id = null` nên bị bỏ.

**Ngoài phạm vi:** `scripts/eval_retrieval.py` (help `--variant`) chưa có `b2s1s2` — ticket 18 bổ sung
khi đo hàng S2; ticket này không quyết định bật/tắt trong sản phẩm.

### Bản vá sau merge (14/10/2026, hợp nhất `main` = t14 + t16 vào `t15`)

**Chuyện xảy ra:** t14 (S3a) thêm 4 chunk vào fixture dùng chung ⇒ thứ hạng BM25 của fixture đổi ⇒ 3 test
S2 ghim giá trị theo thứ hạng cũ đỏ (`test_s2_mo_rong_hai_huong_va_top1_chunk_trong_nhanh`,
`test_s2_tran_e_va_neo_to_tien`, `test_s2_dung_dung_m_hat_giong`). **Cơ chế S2 không đổi** — chỉ kỳ vọng
trong test là kỳ vọng cứng theo thứ hạng. Đã viết lại theo **khẳng định tính chất**, không ghim danh sách
chunk/seed:

- **Câu hỏi có từ khoá riêng** `S2_QUERY = "đua ngồi"` ("đua" chỉ có ở `168/2024/NĐ-CP:Điều20`, "ngồi"
  chỉ có ở `58/VBHN-BXD@2026-07-02#p1:Điều21`) ⇒ đúng hai chunk có điểm BM25 > 0, nên hạt giống và kết
  quả không phụ thuộc việc ticket khác thêm dòng vào fixture.
- **Hạt giống** suy từ chính bước trước S2 (`trace["steps"]["bm25"]["ranked"]`, khử trùng theo
  `provision_id`, lấy m đầu) — không chép tay; thêm ca `s2_seeds = 1` và `s2_seeds = 5`.
- **Hai hướng cạnh**: tập đích S2 đã thử (`anchor ∪ skipped`) phải **giao** với tập đích cạnh ra và với
  tập nguồn cạnh vào của các hạt giống (suy từ `relations` của fixture) và **không vượt** hợp hai tập đó.
- **Top-1 theo BM25 trong nhánh**: tính lại điểm BM25 từ `ChunkIndex` (oracle độc lập) rồi so chunk được
  đưa lên với đỉnh nhánh; neo phải là đích hoặc tổ tiên của đích. Thêm test dùng câu hỏi **phân biệt được
  trong nhánh** (`Điều6`: `…:Điều6.Khoản16.Điểma` 34,83 điểm > `…:Điều6` 0,0 điểm) để khẳng định không
  lấy chunk đầu tệp.
- **Trần e / đủ N**: `slots == min(cap_s2, ⌊N/2⌋, số đích)` với cap ∈ {1, 2, 3, 4}; `len(Bằng chứng) ==
  ứng viên gộp + slots` (thay chỗ, không cộng thêm); câu nhiều ứng viên ⇒ đúng N, không trùng, hạng 1..N,
  tổng ô cấu trúc ≤ ⌊N/2⌋.
- **Đích bãi bỏ / đích đã có trong N**: suy từ `provisions.jsonl` (trạng thái `bi_bai_bo`) và từ chính
  hạt giống (đích là hạt giống ⇒ luôn nằm trong N) ⇒ lý do bỏ được khẳng định mà không phụ thuộc thứ hạng.
- Fixture chỉ **thêm 3 dòng quan hệ ở cuối** (`relations.jsonl` 8 → 11) để neo hai hạt giống mới
  (`58/VBHN-BXD…#p1:Điều23 → Điều20` là cạnh vào; `…#p1:Điều21 → …#p1:Điều4.Khoản1` là ca neo tổ tiên;
  `…#p1:Điều21 → 168/2024/NĐ-CP:Điều13` là nhánh nhiều chunk). Không thêm chunk.
- `src/**` **không đổi** trong bản vá này (không phát hiện lỗi thật của S2).
- Hai lưu ý cho người đọc test: `zip(info["ranked"], info["anchor"])` dựa vào **thứ tự chèn** của dict trong vết
  (tất định từ Python 3.7, nhưng đổi schema vết thì test đỏ lộ liễu — chấp nhận); và
  `test_s2_uu_tien_thap_nhat_nhuong_o_cho_s1_va_khong_vuot_tran` vẫn phụ thuộc nhẹ vào bm25 top-2 của câu hỏi
  dài có địa chỉ (cần hạt giống có cạnh) — nếu sau này đỏ thì đổi câu hỏi thành
  `"đua ngồi theo Điều 5, Điều 6 và Điều 17 Nghị định 168/2024/NĐ-CP"` (từ khoá riêng + địa chỉ ⇒ hạt giống
  tất định), **đo lại trước khi sửa**.
