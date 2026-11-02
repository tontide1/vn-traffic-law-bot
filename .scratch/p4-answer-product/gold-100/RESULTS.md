# Gold 100 — lượt chạy CHÍNH THỨC (31/10/2026)

Lượt chạy gold **một lần** theo ADR-0009, sau khi đóng băng prompt (ADR-0022) và mức thinking (`low`,
addendum 31/10). Nguyên liệu thô: `/tmp/gold-100.json` (272 KB, `--out`), log `/tmp/gold-100.log`.

## 1. Điều kiện chạy (đọc từ dòng định danh của chính lượt chạy)

| | |
|---|---|
| gold | `docs/gold/gold-100.md` — 100 câu (chính thức, đã duyệt 14/10) |
| Bản corpus | `2026-10-08@bfc575b04422` |
| biến thể | `b2s1s3a` (bm25 → dense → rrf → s1 → s3a), mã băm cấu hình `0f505b39d692ef31` |
| model | `deepseek/deepseek-v4.1-flash-1017`, provider **DeepInfra** (`provider.order` + `allow_fallbacks=false`) |
| thinking | `analyzer=low`, `generator=low` |
| prompt | analyzer `00cfdcda8b4f87dd…`, generator `69714aa66205bad7…` (khớp ADR-0022) |
| chế độ | `g0` (không kiểm) và `g1` (kiểm trích dẫn + cổng lớp 3, ADR-0021) |
| truy hồi | **thật**, 99 lần / 100 câu (1 câu analyzer xếp `ngoai_pham_vi` nên dừng trước truy hồi) |
| sạch | `degraded=0`, fallback analyzer `0`, `finish_reason="length"` **0**, `cost_unknown=0` |
| thời gian | 20:31:25 → 21:15 (≈ 44 phút), Omarchy |
| chi phí | g0 + g1 = **$0,1336**; cả phiên (kể cả lượt hỏng và 2 probe) $0,3977 − $0,2633 = **$0,1344** |

## 2. Bảng chính

| chế độ | số đúng | ngoài chunk trích | cite P | cite R | từ chối | bỏ cuộc | sinh lại | lớp 3→Từ chối | p50 | p95 | $/câu |
|---|---|---|---|---|---|---|---|---|---|---|---|
| g0 | **0,610** (159 số) | 0,025 | 0,515 | 0,708 | 0,020 | 1/100 | 0 | 0 | 11,3 s | 27,2 s | 0,00086 |
| g1 | **0,583** (156 số) | **0,000** | 0,486 | 0,665 | 0,020 | 1/100 | 0,020 | 0 | 11,7 s | 27,1 s | 0,00048 |

Nhóm `SỐ` (11/100 câu chứa tier `SỐ`, 150+ con số):

| chế độ | số đúng | ngoài chunk trích | từ chối | bỏ cuộc |
|---|---|---|---|---|
| g0 | 0,684 | 0,079 | 0,000 | 0/11 |
| g1 | **0,710** | **0,000** | 0,091 (1/11) | 0/11 |

Paired bootstrap G1−G0 (số đúng, **32 câu** ghép cặp, 1000 mẫu): **+0,0229 [−0,0044; +0,0618], p=0,132**.

## 3. Đọc số

- **Điều G1 hứa thì G1 làm được, mức tuyệt đối:** con số không có trong chunk được trích giảm
  **0,025 → 0,000** (và 0,079 → 0,000 ở nhóm SỐ). Đây là hiệu ứng tất định của `check_citations` + sinh lại.
- **Độ đúng con số: không đủ bằng chứng G1 hơn G0.** Tổng số đúng 0,610 → 0,583 (−2,7 điểm) nhưng
  paired chỉ trên 32 câu có số ở cả hai chế độ cho +2,3 điểm với CI chứa 0 (p=0,132). Theo ADR-0009
  (CI ±7–10 điểm ở N=100), cả hai chiều đều **không kết luận được**; nhóm SỐ (68,4 → 71,0) cũng vậy.
- **Mẫu số nhỏ là điểm yếu thật của phép đo này:** chỉ 35/100 câu có con số hợp pháp, 32 câu ghép cặp
  ⇒ power rất thấp. Muốn tuyên bố về độ đúng con số phải tăng số câu có `SỐ` trong gold (không được sửa
  gold), hoặc báo cáo như mô tả định tính.
- `cite P` giảm nhẹ (0,515 → 0,486) và `cite R` giảm (0,708 → 0,665): G1 trích **ít hơn** và trích **kém
  chính xác hơn** theo hai metric này. Chỗ G1 hơn G0 là cột `ngoài chunk trích` (0,025 → 0,000), không phải
  P/R. Đừng đọc P/R của G0 là "tốt hơn": P chỉ tính trên câu **có** trích dẫn, và G0 không bị kiểm nên
  trích nhiều hơn (2,60 so với 2,47 provision/câu).

## 4. Ba câu bất thường phải nêu (kiểm từng hàng, không chỉ đọc bảng)

- **qid 85 — bỏ cuộc ở cả hai chế độ** (câu cố định `Kết luận: không tìm thấy căn cứ`). Đây là ca mà cột
  `bỏ cuộc` thêm hôm nay bắt được; trước đó nó vô hình (không vào `từ chối`, bị loại khỏi `cite P`).
- **qid 30 và 52 — analyzer đổi ý định giữa hai lượt** (30: `ngoai_pham_vi` ở g0 nhưng `hoi_luat` ở g1;
  52 ngược lại). Đây là **hai lần gọi khác nhau** ở thinking mode — mode này bỏ qua `temperature` (ADR-0022 addendum
  31/10/2026), nên nhiệt độ không phải nguyên nhân — và 2 trong 4 lượt Từ chối của
  bảng là do analyzer dao động, không do thiếu bằng chứng. Bảng in riêng dòng "câu có `y_dinh_dung` khác
  nhau giữa G0 và G1: 2/100".
- **qid 16 và 87 — sinh lại 1 lần** (2 %): cả hai qua được sau lần hai, không câu nào bị hạ thành Từ chối
  (`lớp 3→Từ chối = 0`).

## 5. Phát hiện về giá: `$/câu` của G1 là giá "ấm", không dùng để dự toán

G1 rẻ hơn G0 ở **97/100 câu** dù tốn **nhiều token hơn** (completion trung bình 1117 so với 1034). Nguyên
nhân là **bộ đệm prompt phía provider**: câu hỏi chạy g0 trước (nguội), g1 chạy lại đúng khối Bằng chứng đó
(ấm). Kiểm trực tiếp bằng 2 lần gọi cùng prompt (DeepInfra, cùng model):

| lần | prompt_tokens | cached | cost |
|---|---|---|---|
| 1 | 5 904 | 1 792 | $0,000516 |
| 2 | 5 904 | **5 888** | **$0,000209** |

⇒ **dự toán dùng `$0,00086/câu` (g0, lạnh)**; `$0,00048/câu` là giá khi mọi thứ đã ấm, và con số
`$0,00058/câu` ghi trong `effort-levels/RESULTS.md` (đo trên `g1`) cũng thuộc loại ấm. Không đổi ngân sách
ngày: `DAILY_BUDGET_USD` vẫn là chốt chặn.

## 6. Việc tiếp

- Báo cáo RQ3 dùng bảng §2 nguyên trạng, ghi rõ CI và mẫu số 32 câu ghép cặp.
- Gold đã tiêu (ADR-0009): **không chạy lại** cho bất kỳ biến thể nào, kể cả Jev (ticket 14/15 phải dùng dev).
- Nếu muốn kết luận về độ đúng con số: cần gold/dev **lớn hơn có nhiều câu SỐ**, không phải chạy lại gold này.

## 7. Đọc lại số sau đăng ký — hậu kiểm 01/11/2026 (không tốn API)

Bảng §2 giữ nguyên làm số chính thức. Mục này là những gì **đọc lại `raw.json`** mới thấy; mọi phép dưới
đây chạy bằng chính `gold_numbers()` và `extract_legal_numbers()` của harness, trên `raw.json`
(`sha256 bcda5e22…`, trùng `/tmp/gold-100.json` — không có dữ liệu nào khác ngoài tệp này).

**7.1 "Con số đúng" là proxy theo nhãn gold** (định nghĩa gốc: ADR-0021; cách đọc: addendum ADR-0021
31/10/2026). Ở `g1`, **0/156** con số nằm ngoài chunk được trích; ở `g0` là **4/159** (3 ở q16, 1 ở q87 —
đúng hai câu phải sinh lại). Cổng chỉ kích hoạt ở **2/100 câu**. Trong 14 câu "sai hết số" của `g1`,
**13 câu có nhánh gold không chứa con số nào**; chỉ **q83** là nhánh gold có số mà vẫn sai. 7/14 câu đó có
`cite_r = 1,0` và `n_unsupported = 0` (đếm lại 02/11/2026: **7**, không phải 8; ở `g0` là 6/14), tức đã trích đúng nhánh **và** mọi con số đều có nguyên văn trong
chunk được trích ⇒ phần lớn "sai số" là **nhãn gold không mang con số mà luật dùng**, không phải model bịa.

**7.2 Bảng phụ "câu trả lời đúng hết con số"** (bảng phụ của RQ3, nhãn hậu kiểm). Ba cách định nghĩa "câu
có số", paired bootstrap 2 000 mẫu, câu không đưa ra con số nào tính là sai:

| định nghĩa "câu có số" | n | g0 | g1 | Δ | CI95 (paired) | p |
|---|---|---|---|---|---|---|
| output của `g1` có ≥1 số | 35 | 0,343 | 0,429 | +8,6 điểm | [+0,0000; +0,2000] | 0,074 |
| `g0` ∪ `g1` có ≥1 số | 38 | 0,316 | 0,395 | +7,9 điểm | [+0,0000; +0,1579] | 0,093 |
| **nhánh gold có ≥1 số (chốt)** | **28** | **0,429** | **0,536** | **+10,7 điểm** | **[+0,0000; +0,2143]** | **0,085** |

Chốt dòng thứ ba vì nó là thuộc tính của gold, không phụ thuộc output của model; hai dòng đầu là chọn mẫu
**sau** điều trị. Cách của bản nháp handoff (chỉ câu gold có số **và** model ra số, 22 câu) cho +13,6 điểm,
p=0,096 — cùng kết luận. **Cả bốn cách có cận dưới CI đúng bằng 0** ⇒ báo cáo như mô tả, không tuyên bố
G1 hơn G0.

**7.3 Limitations cho tầng L3** (30 câu, 2,17 gold/câu). Trần truy hồi của cấu hình đang ship trên gold:
**Recall@10 = 0,533** (R@5 0,261, MRR 0,310 — đo 01/11/2026, ticket P3-18)
trong khi **cite R đo được ở lượt này là 0,483**. Hai số khớp nhau ⇒ phần lớn câu L3 trượt là do **truy
hồi**, không do generator. Tham chiếu: `b2` không S3a được R@10 0,550; `b2r1` 0,567 trên cùng tầng (chênh
lệch không có ý nghĩa, n=30). S2 (mở rộng tham chiếu) đang tắt vì trượt ADR-0019 trên dev; trên gold nó
vẫn đúng dạng đó (`L3/*`: MRR −0,200, p=0,002). Hướng mở rộng là **mở rộng dev set tầng L3**, không nới
quy tắc.

**7.4 Bằng chứng của lượt này do `b2s1s3a` sinh ra, và cấu hình đó kém `b2s1` về thứ hạng** (ΔR@5 −6,5
điểm p=0,027, ΔMRR −0,279 p=0,000 trên gold; cùng dấu với dev). Không ảnh hưởng so sánh G0↔G1 (hai chế độ
dùng **cùng** Bằng chứng), nhưng phải ghi khi so RQ3 với RQ1. Chi tiết: addendum ADR-0020 01/11/2026.

**7.5 Giới hạn instrumentation.** `trace["chunks"]` có trong `answer/turn.py` nhưng `_score()` của harness
**không** chép ra `--out`, nên lượt này không hậu kiểm được từng ca "sai vì chunk nào" (không có text, không
có chunk_id). Từ 01/11/2026 row có trường `chunks` (chỉ thêm chỗ ghi, không đổi hành vi); lượt gold 31/10
không tái dựng được phần này.

## 8. Hậu kiểm `cite P` — 02/11/2026 (không tốn API)

Nghi vấn: `cite P = 0,486` là **artefact của metric** (khớp chuỗi provision) hay số thật? Kiểm bằng `raw.json`
+ `docs/gold/gold-100.md` + `parent_of` đọc từ `docs/corpus/artifacts/provisions.jsonl` (cùng Bản corpus
`2026-10-08@bfc575b04422`), dùng chính `E.branch_hit`/`E.hits_of` của `retrieval/eval.py`.

**Kết luận: không phải artefact.** `cite P` của lượt này **đã** tính trúng theo nhánh gold (cha/con/đúng
provision), không phải khớp chuỗi — tính lại từ `raw.json` ra đúng số đã lưu, cả hai chế độ:

| | cite P lưu | tính lại theo nhánh | nếu **chỉ** khớp đúng provision gold | cite R lưu / tính lại |
|---|---|---|---|---|
| `g0` | 0,515 | 0,515 | 0,232 | 0,708 / 0,708 |
| `g1` | 0,486 | 0,486 | **0,218** | 0,665 / 0,665 |

Nhánh gold đang **cứu** 57/240 lượt trích của `g1` (32 trích cấp cha, 25 trích cấp con); bỏ nhánh đi thì
42 câu mất ít nhất một trích dẫn đúng. Nếu `cite P` là artefact khớp chuỗi thì số phải là 0,218, không phải
0,486.

**Phân loại 240 lượt trích của `g1`** (mỗi lượt trích = một provision, đã khử trùng theo câu):

| loại | n | tỷ lệ |
|---|---|---|
| đúng provision gold | 41 | 17,1 % |
| provision **cha** của gold (trích cấp Điều/Khoản) | 32 | 13,3 % |
| provision **con** của gold (trích cấp Điểm) | 25 | 10,4 % |
| **trong nhánh gold** | **98** | **40,8 %** |
| anh em — cùng Điều, khác Khoản | 20 | 8,3 % |
| cùng văn bản, khác Điều | 51 | 21,2 % |
| khác văn bản | 71 | 29,6 % |

Trong 142 lượt ngoài nhánh, chỉ **15 (10,6 %)** có cạnh `tham_chieu` trực tiếp tới gold
(`relations.jsonl`) ⇒ phần ngoài nhánh **không** phải chủ yếu là "provision lân cận được luật dẫn tới".

**Vì sao 0,486 vẫn là số thấp, và nó đo cái gì.** Gold có **1,35** provision/câu (70 câu 1 gold, 25 câu 2,
5 câu 3) trong khi câu trả lời trích **2,47** provision/câu. P là trung bình **không trọng số** trên từng
câu nên bị chi phối bởi số trích dẫn thêm — và trích thêm chỉ có thể là provision **đã nằm trong Bằng
chứng**: model không thể trích chunk không được đưa. Theo số gold/câu: 1 gold → P 0,466; 2 gold → 0,517;
3 gold → 0,600. Phân bố P theo câu: 29 câu = 1,0; 18 câu = 0,5; 23 câu = 0,0 (23 câu này đều `cite_r = 0`,
tức truy hồi trượt chứ không phải trích sai).

⇒ Cách đọc đúng: `cite P` là **tỷ lệ trích dẫn nằm trong nhánh gold**, bị chặn trên bởi độ hẹp của nhãn
gold và bởi việc Bằng chứng chứa provision ngoài nhánh; **không** đọc là "51 % trích dẫn sai". Muốn một
số đo "trích dẫn sai" thật thì phải chấm provision ngoài nhánh theo nghĩa pháp lý (hiện không có nhãn) —
ghi vào hạn chế của chương RQ3.

Đính chính kèm theo: §3 của tệp này từng viết "G1 trích ít hơn nhưng chính xác hơn" — sai chiều, `cite P`
**giảm**; cái về 0 là cột `ngoài chunk trích`.

## 9. Bảng kết quả với công thức sửa (02/11/2026 — hậu kiểm, không tốn API)

Metric chính **đổi tập đo, không đổi định nghĩa "con số đúng"**: tập đo = câu mà **nhánh gold** có ≥1 con
số (gold-100: **28/100**), rồi lấy trung bình **theo câu** của `n_correct / n_numbers`; câu không đưa ra
con số nào tính **0**. Câu hỏi "chọn mẫu theo output hay theo gold" là chỗ sai của bản §2 — lý lẽ và bằng
chứng ở §8, quyết định ở `docs/adr/0021-*` addendum 02/11/2026. Mọi ô dưới đây **tính lại từ `raw.json`
của lượt 31/10**, không chạy lại model; số ở §2 **giữ nguyên** (ADR-0009: số đã đo không đổi).

### 9.1 Vì sao phải đổi: micro đổi dấu kết quả

| | số model sinh | số đúng | micro |
|---|---|---|---|
| 28 câu gold **có** số | 131 → 121 | 97 → 91 | 0,740 → **0,752** |
| 72 câu gold **không** có số | 28 → **35** | 0 → 0 | 0 → 0 |
| tổng (bảng §2) | 159 → 156 | 97 → 91 | 0,610 → **0,583** |

Toàn bộ −2,7 điểm của bảng §2 nằm ở dòng giữa: **7 con số G1 nói thêm ở 72 câu mà nhãn gold không có con
số nào để đối chiếu**, nên mỗi con số đó bị đếm "sai" theo cấu tạo. Ở chính 28 câu có nhãn số, G1 **hơn**
1,2 điểm micro, +2,6 điểm macro và +10,7 điểm nhị phân. Mẫu số của metric cũ do **model** quyết định.

### 9.2 Metric chất lượng — 28 câu gold-có-số (metric chính từ 02/11/2026)

| | g0 | g1 | Δ | CI 95 % | p |
|---|---|---|---|---|---|
| **tỷ lệ số đúng, macro, bỏ cuộc = 0 (chính)** | 0,637 | **0,663** | **+2,6 điểm** | [−0,7; +7,2] | 0,169 |
| câu trả lời đúng **hết** con số (phụ) | 0,429 | **0,536** | **+10,7 điểm** | [+0,0; +25,0] | 0,085 |
| micro `Σđúng/Σsố sinh` (đối chiếu) | 0,740 (97/131) | 0,752 (91/121) | +1,2 điểm | — | — |
| cite P micro / macro | 0,403 / 0,591 | 0,375 / 0,528 | −2,8 / −6,3 điểm | — | — |
| cite R micro (`Σ gold trúng/Σ gold`) / macro | 0,600 / 0,667 | 0,533 / 0,583 | −6,7 / −8,4 điểm | — | — |
| từ chối / bỏ cuộc / sinh lại | 0 / 1 / 0 | 0 / 1 / 1 | — | — | — |

### 9.3 Metric vận hành — toàn 100 câu (không phụ thuộc công thức)

| | g0 | g1 |
|---|---|---|
| con số nằm ngoài chunk được trích | 4/159 = 0,025 | **0/156 = 0,000** |
| từ chối / bỏ cuộc / lớp 3→Từ chối | 2 / 1 / 0 | 2 / 1 / 0 |
| số đúng macro (mọi câu, bỏ cuộc = 0) | 0,178 | 0,186 (Δ +0,7 điểm, CI [−0,2; +2,0], p=0,163) |
| đúng hết con số (mọi câu) | 0,120 | 0,150 (Δ +3,0 điểm, CI [+0,0; +7,0], p=0,092) |
| cite P macro / cite R macro | 0,515 / 0,708 | 0,486 / 0,665 |
| p50 / p95 | 11,3 / 27,2 s | 11,7 / 27,1 s |
| $/câu (g1 là giá **ấm**, không dự toán) | **0,00086** | 0,00048 |

Khác biệt so với §7.2: bảng ở §7.2 dùng 2 000 mẫu bootstrap; ở đây 10 000 mẫu. p trùng (0,085); cận trên
lệch (25,0 so với 21,4 điểm) là nhiễu bootstrap với n = 28.

### 9.4 Dùng bảng nào ở đâu

- **Chương RQ3 in cả hai.** §4.1 giữ bảng gốc (số đã đo, đã công bố); thêm bảng 9.2 làm "cách tính thay
  thế" kèm một câu: metric cũ có mẫu số do model quyết định nên đổi dấu.
- **Kết luận không đổi về chất:** cả ba cách tính đều nói G1 ≥ G0, **không cách nào đạt p < 0,05** ở
  N = 100 ⇒ RQ3 vẫn là "cơ chế đúng, kích thước vấn đề nhỏ", không phải "G1 tốt hơn về độ đúng".
- **Bỏ** câu "tổng −2,7 điểm" ra khỏi phần diễn giải; nếu cần nêu thì nêu kèm bảng 9.1.

### 9.5 Nếu chạy lại với gold mới lớn hơn (không phải gold-100 — ADR-0009)

| metric (9.2) | N = 100 | **N = 300** (84 câu có số) | N = 600 (168 câu) |
|---|---|---|---|
| tỷ lệ số đúng macro | power 13 % | power **66 %**, CI [+0,4; +4,9 điểm] | power 96 % |
| đúng hết con số | power 36 % | power **98,5 %**, CI [+4,2; +17,3 điểm] | power 100 % |

Dự phóng giả định phân bố câu không đổi khi hái mẫu mới. Cách rẻ hơn tăng N: **tăng mật độ câu có số**
trong gold mới (28 % → 60 % thì 300 câu cho 180 câu có số, power > 99 % ở metric chính).

## 10. Chấm mẫu "trích dẫn sai" (02/11/2026 — vế thứ nhất của RQ3)

`cite P` chỉ nói trích dẫn có nằm trong nhánh gold hay không (§8). Vế **"trích dẫn sai"** của RQ3 cần một
phép chấm khác. Lấy **100/288 dòng** ngẫu nhiên (seed `20261102`, cả g0 và g1) trong
`nhan-ngoai-nhanh.tsv`, chấm theo thang ba mức ở `nhan-ngoai-nhanh.md`; nhãn đã gán ở
`nhan-mau-100-da-gan.tsv`.

**Ba mức:** `dung_luat` = provision là căn cứ pháp lý cho câu hỏi, dù gold không ghi nhãn; `lien_quan` =
cùng chủ đề nhưng không phải căn cứ để trả lời; `sai` = không liên quan / sai văn bản.

| | n | tỷ lệ | CI 95% (Wilson) |
|---|---|---|---|
| `dung_luat` | 46 | **46 %** | [36,6; 55,7] |
| `lien_quan` | 49 | 49 % | [39,4; 58,7] |
| **`sai`** | **5** | **5 %** | **[2,2; 11,2]** |

Theo chế độ: `g0` 25/27/2 trên 54 dòng (46,3 / 50,0 / **3,7 %**); `g1` 21/22/3 trên 46 dòng
(45,7 / 47,8 / **6,5 %**). Δ tỷ lệ "sai" (g1 − g0) = **+2,8 điểm, CI [−5,2; +11,5]** ⇒ **không kết luận**.

**Đọc ra ba điều:**

1. **Phần lớn "ngoài nhánh" không phải trích sai:** 46 % là căn cứ đúng, 49 % liên quan, chỉ **5 % sai**.
   Ngoại suy cho toàn bộ 240 lượt trích của g1 (98 trong nhánh + 142 ngoài nhánh): ≈ 9 lượt sai ⇒ **≈ 3,8 %**;
   g0 ≈ 5/250 ⇒ **≈ 2,2 %**. Ở mức câu hỏi, **trích dẫn sai là chuyện hiếm**.
2. **Kiểm tra trích dẫn không làm giảm nó.** Δ "sai" giữa hai chế độ nằm trong nhiễu; thứ G1 xoá được là
   **con số nằm ngoài chunk được trích** (4/159 → 0/156), không phải trích dẫn sai.
3. **`cite P` đã công bố là cận dưới.** Nếu `dung_luat` tính là đúng: `P_eff` = 0,740 (g0) / **0,720 (g1)**,
   CI ≈ [0,65; 0,80]; nếu "không sai" tính là đúng: 0,982 / 0,966. Ở cả hai cách, **thứ hạng g0 > g1 không
   đổi** — nên không có chuyện P thấp là artefact riêng của G1.

**Hai hạn chế phải nói khi trích con số này:**

- **Người chấm là agent** (`deepseek-v4.1-flash`, rubric ở `nhan-ngoai-nhanh.md`), **một người chấm, không có
  đồng thuận giữa hai người chấm**, và **trùng dòng model với model đã sinh câu trả lời** trong lượt gold —
  thiên vị cùng nguồn không loại trừ được. Cần người chấm lại **20–30 dòng** (`nhan-mau-100-da-gan.tsv`,
  cột `nhan`) trước khi dùng con số trong báo cáo; lệch nhiều thì chấm lại toàn bộ 100 dòng.
- Phép chấm ở **mức câu hỏi**, không phải mức câu trả lời: nó trả lời "provision này có phải căn cứ cho câu
  hỏi", không trả lời "trích dẫn này có chống lưng cho đúng câu văn". Vế sau cần text câu trả lời, hiện không
  lưu trong row (và gold đã khoá theo ADR-0009).
