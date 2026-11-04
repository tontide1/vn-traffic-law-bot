# Chương RQ3: Kiểm tra trích dẫn tất định và độ đúng con số pháp lý

## 1. Câu hỏi nghiên cứu và phạm vi

Câu hỏi nghiên cứu thứ ba của đồ án, theo nguyên văn trong `PLAN.md`:

> **RQ3:** Kiểm tra trích dẫn tất định giảm tỷ lệ trích dẫn sai và con số pháp lý sai trong câu trả lời bao nhiêu?

Phạm vi của RQ3 bị giới hạn rõ ràng ở **lớp kiểm trích dẫn và cổng đầu ra** (bước G trong bảng ablation). Chương này không đo chất lượng generator khi nhận bằng chứng tốt hơn, không đo tầng truy hồi, và không so sánh các cấu hình retrieval với nhau — những câu hỏi đó thuộc RQ1 và RQ2.

Chương trả lời **cả hai vế**, ở hai mức khác nhau. Con số pháp lý sai đo trực tiếp (mục 4.1–4.3). Vế
"trích dẫn sai" đo ở **mức câu hỏi**: chấm 100/288 lượt trích ngoài nhánh gold xem provision đó có phải
căn cứ pháp lý cho câu hỏi không (mục 4.4). Mức **câu trả lời** — provision có chống lưng cho đúng câu văn
đó không — thì **không** đo được: lượt gold 31/10 không lưu text câu trả lời và ADR-0009 khoá chạy lại;
đường đo đó cần thêm text vào row và chấm trên **dev**, ghi ở §7.

Hai chế độ được so sánh là G0 (không kiểm tra trích dẫn) và G1 (kiểm tra trích dẫn, sinh lại một lần nếu trượt, áp cổng lớp 3 theo ADR-0025). Cả hai chế độ dùng **cùng Bằng chứng đã cache** — Bằng chứng do tầng `b2s1s3a` sinh ra và không thay đổi giữa G0 và G1. Nhờ vậy, mọi chênh lệch quan sát được giữa hai chế độ chỉ đến từ lớp kiểm, không đến từ truy hồi hay corpus.

---

## 2. Thiết kế đo

### 2.1 Định nghĩa "con số pháp lý"

Theo ADR-0021, sáu loại con số pháp lý được bắt bằng hàm `extract_legal_numbers()`:

1. **Tiền phạt** — đơn vị đồng (ví dụ: "800.000 đồng", "1.000.000 đồng").
2. **Điểm trừ** — đơn vị điểm.
3. **Thời hạn tước giấy phép lái xe** — đơn vị tháng.
4. **Số ngày** — kỳ hạn tính theo ngày.
5. **Tốc độ** — đơn vị km/h, kể cả dạng khoảng ("vượt 5 km/h đến 10 km/h").
6. **Nồng độ cồn** — miligam/100 mililít máu hoặc miligam/1 lít khí thở, kể cả số thập phân dấu phẩy ("0,25").

Khoảng số có đơn vị đi sau số cuối ("từ 800.000 đến 1.000.000 đồng") được bắt cả hai đầu. Chuẩn hoá gồm hai bước: bỏ dấu phân cách hàng nghìn (`4.000.000` = `4000000`) và bỏ số 0 đứng đầu phần nguyên (`05` = `5`, `02` = `2`; nhưng `0,25` giữ nguyên). Không chuẩn hoá nào khác: "4 triệu" vẫn tính là trượt; dấu phẩy thập phân được giữ nguyên. Kiểm tra trích dẫn và metric "con số đúng" của RQ3 dùng chung một hàm chuẩn hoá.

(nguồn: ADR-0021, addendum 14/10/2026)

### 2.2 Quy tắc khớp con số

Mỗi câu trong câu trả lời phải có tất cả con số pháp lý xuất hiện **nguyên văn trong ít nhất một chunk mà chính câu đó trích dẫn** bằng ký hiệu `[n]`. Câu chứa con số pháp lý mà không trích chunk nào cũng tính là trượt. Khớp được thực hiện theo cặp (giá trị đã chuẩn hoá, đơn vị). Bắt buộc khớp với chunk **của câu đó** — không khớp với bất kỳ chunk nào câu trả lời có trích; quy tắc này để tránh lỗi ghép nhầm Khoản.

(nguồn: ADR-0021)

### 2.3 Hai chế độ G0 và G1

- **G0** — generator hoạt động không có lớp kiểm tra trích dẫn sau đó.
- **G1** — generator chạy xong, lớp `check_citations` kiểm tất định; nếu có con số không có trong chunk được trích, hoặc không có ký hiệu `[n]` hợp lệ (ngoại trừ câu từ chối cố định), harness sinh lại một lần. Nếu vẫn không qua, cổng lớp 3 hạ câu trả lời xuống thành Từ chối mẫu thay vì gửi bản nháp kèm cảnh báo.

(nguồn: ADR-0021 addendum 15/10/2026; ADR-0025)

### 2.4 Metric chính và metric phụ (đăng ký trước)

Metric chính và phụ được đăng ký trước khi chạy gold, theo ADR-0021. **Tập đo** của metric chính được sửa
ngày 02/11/2026 (addendum ADR-0021) — đó là **sửa lỗi mẫu số, không đổi định nghĩa "con số đúng"**: mẫu số
cũ do model tự sinh nên phụ thuộc chính điều trị (mục 4.1b). Bảng số gốc của lượt chạy vẫn in nguyên trạng
(ADR-0009: số đã đo không đổi); kết luận của chương rút từ **cả hai cách tính** và không phụ thuộc cách nào.

- **Metric chính:** tỷ lệ con số đúng, tính trên **tập đo cố định theo gold** — chỉ câu mà nhánh gold có ít
  nhất một con số (gold-100: 28/100) — điểm mỗi câu là `n_correct / n_numbers`, câu không đưa ra số nào tính
  0, gộp bằng trung bình **theo câu**; paired bootstrap trên đúng tập đó. Citation P/R theo gold provision giữ
  nguyên định nghĩa, chỉ báo kèm tập đo.
- **Metric phụ:** (i) tỷ lệ con số không có trong chunk được trích — do chính hàm kiểm tính ra, không dùng
  để tuyên bố G1 hơn G0; (ii) câu trả lời đúng **hết** con số, cùng tập đo với metric chính.

"Con số đúng" được định nghĩa là con số có nguyên văn trong text của nhánh gold (gold provision + lời dẫn của provision cha + mọi provision con). Với gold cấp Điều (39/135 gold của gold-100, đếm lại 02/11/2026), gần như mọi con số trong Điều được tính là đúng, nên metric là **cận trên** của độ đúng pháp lý thực sự.

(nguồn: ADR-0021, addendum 16/10/2026, 31/10/2026 và 02/11/2026)

### 2.5 Giao thức gold chạy một lần

Gold set 100 câu chạy đúng **một lần**, toàn bộ tinh chỉnh thực hiện trên dev set (ADR-0009). Prompt và mức thinking được đóng băng và ghi mã băm trước khi chạy gold. Kết quả không thay đổi sau đó, dù có phát hiện thêm trong hậu kiểm.

---

## 3. Điều kiện chạy

Lượt chạy chính thức thực hiện ngày 31/10/2026, trên máy Omarchy.

| Tham số | Giá trị |
|---|---|
| Gold set | `docs/gold/gold-100.md` — 100 câu, đã duyệt 14/10/2026 |
| Bản corpus | `2026-10-08@bfc575b04422` |
| Biến thể truy hồi | `b2s1s3a` (BM25 → dense → RRF → S1 → S3a) |
| Mã băm cấu hình | `0f505b39d692ef31` |
| Model | `deepseek/deepseek-v4.1-flash-1017`, nhà cung cấp **DeepInfra** (ghim `provider.order` + `allow_fallbacks=false`) |
| Mức thinking | `analyzer=low`, `generator=low` (tương ứng 50/100 ngân sách reasoning nội bộ của DeepSeek) |
| Prompt | analyzer `00cfdcda8b4f…`, generator `69714aa66205…` (khớp ADR-0022); kiểu **zero-shot** |
| Chế độ chạy | `g0` và `g1` trên cùng Bằng chứng đã cache |
| Truy hồi | Thật, 99/100 câu (1 câu analyzer phân loại `ngoai_pham_vi`, dừng trước truy hồi) |
| Bộ đếm sạch | `degraded=0`, fallback analyzer `0`, `finish_reason="length"` **0**, `cost_unknown=0` |
| Thời gian chạy | 20:31:25 → ~21:15 (khoảng 44 phút) |
| Chi phí | g0 + g1 = **$0,1336**; cả phiên (kể cả lượt hỏng và 2 probe) **$0,1344** |

(nguồn: `.scratch/p4-answer-product/gold-100/RESULTS.md §1`; mức thinking và kiểu prompt zero-shot: `docs/adr/0022-*` addendum 31/10/2026)

Lưu ý: `$/câu` của G1 thấp hơn G0 do **bộ đệm prompt phía provider** — G0 chạy nguội, G1 chạy lại đúng khối Bằng chứng đó (ấm). Giá dự toán vận hành nên dùng **$0,00086/câu** (số của G0, lạnh).

---

## 4. Kết quả

### 4.1 Bảng chính

| Chế độ | Số đúng | Ngoài chunk trích | cite P | cite R | Từ chối | Bỏ cuộc | Sinh lại | Lớp 3→Từ chối | p50 | p95 | $/câu |
|---|---|---|---|---|---|---|---|---|---|---|---|
| G0 | **0,610** (159 số) | 0,025 | 0,515 | 0,708 | 0,020 | 1/100 | 0 | 0 | 11,3 s | 27,2 s | 0,00086 |
| G1 | **0,583** (156 số) | **0,000** | 0,486 | 0,665 | 0,020 | 1/100 | 0,020 | 0 | 11,7 s | 27,1 s | 0,00048 |

(nguồn: `.scratch/p4-answer-product/gold-100/RESULTS.md §2`)

**Nhóm câu nhãn SỐ** (11/100 câu chứa tier `SỐ`, hơn 150 con số):

| Chế độ | Số đúng | Ngoài chunk trích | Từ chối | Bỏ cuộc |
|---|---|---|---|---|
| G0 | 0,684 | 0,079 | 0,000 | 0/11 |
| G1 | **0,710** | **0,000** | 0,091 (1/11) | 0/11 |

(nguồn: `.scratch/p4-answer-product/gold-100/RESULTS.md §2`)

### 4.1b Vì sao phải sửa mẫu số — tập đo cố định theo gold (02/11/2026)

Bảng 4.1 dùng micro `Σđúng/Σsố model sinh`. Mẫu số đó phụ thuộc chính điều trị đang so: G1 nhả **ít** số
hơn ở câu có nhãn gold (131 → 121) nhưng **nhiều** hơn ở câu mà nhánh gold không có con số nào (28 → 35),
nên 7 con số thêm bị đếm sai theo cấu tạo và **tổng đổi dấu**. Cố định tập đo theo gold (28/100 câu),
trung bình theo câu, câu không đưa số nào tính 0 (ADR-0021 addendum 02/11/2026):

| | G0 | G1 | Δ | CI 95% | p |
|---|---|---|---|---|---|
| **tỷ lệ con số đúng, macro, bỏ cuộc = 0** | 0,637 | **0,663** | +2,6 điểm | [−0,7; +7,2] | 0,169 |
| câu trả lời đúng **hết** con số | 0,429 | **0,536** | +10,7 điểm | [+0,0; +25,0] | 0,085 |
| micro — như bảng 4.1, chỉ để đối chiếu | 0,610 | 0,583 | −2,7 điểm | — | — |

Phân rã: trên 28 câu gold-có-số, micro là 97/131 → 91/121 (0,740 → 0,752); trên 72 câu còn lại, số model
sinh là 28 → 35 và **không** con số nào của hai chế độ nằm trong nhãn (0/28 ở G0, 0/35 ở G1).

(nguồn: `.scratch/p4-answer-product/gold-100/RESULTS.md §9`)

### 4.2 Kết quả paired bootstrap — metric chính

Paired bootstrap G1−G0 trên **28 câu có nhánh gold chứa con số**, 10 000 mẫu (tập đo chọn theo gold, không
theo output; bản 1 000 mẫu ghép 32 câu của lượt 31/10 ở `RESULTS.md` §2):

**Δ tỷ lệ số đúng (macro) = +0,0261; CI 95% [−0,0069; +0,0720]; p = 0,169**

Khoảng tin cậy chứa 0 ⇒ **không có bằng chứng thống kê** rằng G1 khác G0 về tỷ lệ số đúng trên gold-100.

(nguồn: `.scratch/p4-answer-product/gold-100/RESULTS.md §9`)

### 4.3 Bảng phụ — câu trả lời đúng hết con số

Đây là **metric phụ**, khai báo cùng lúc với metric chính (mục 2.4), trên đúng tập đo của metric chính (**28 câu** có nhánh gold
chứa số) — thuộc tính của gold, không phụ thuộc output của model (ADR-0021 addendum 02/11/2026):

| Định nghĩa "câu có số" | n | G0 | G1 | Δ | CI 95% (paired) | p |
|---|---|---|---|---|---|---|
| **nhánh gold có ≥ 1 số (chốt)** | **28** | **0,429** | **0,536** | **+10,7 điểm** | **[+0,0000; +0,2500]** | **0,085** |

Hai định nghĩa từng dùng ở bản trước — "output của G1 có ≥ 1 số" (35 câu, +8,6 điểm, p=0,074) và
"G0 ∪ G1 có ≥ 1 số" (38 câu, +7,9 điểm, p=0,093) — **không dùng nữa**: mẫu số của chúng thay đổi theo
output của model (chọn mẫu sau điều trị). Cách của bản nháp handoff (22 câu) càng lệch hơn.

(nguồn: `.scratch/p4-answer-product/gold-100/RESULTS.md §9`; ADR-0021 addendum 02/11/2026)

### 4.4 Trích dẫn sai ở mức câu hỏi — chấm 100/288 lượt ngoài nhánh

`cite P` không phải tỷ lệ trích dẫn sai (mục 4.1b). Để trả lời vế thứ nhất của RQ3, lấy **100 trong 288**
lượt trích nằm ngoài nhánh gold (seed `20261102`, cả hai chế độ) và chấm: provision đó **có phải căn cứ
pháp lý cho câu hỏi** không.

| nhãn | n | tỷ lệ | CI 95% |
|---|---|---|---|
| `dung_luat` (là căn cứ, dù gold không ghi nhãn) | 46 | 46 % | [36,6; 55,7] |
| `lien_quan` (cùng chủ đề, không phải căn cứ) | 49 | 49 % | [39,4; 58,7] |
| **`sai`** | **5** | **5 %** | **[2,2; 11,2]** |

Theo chế độ: G0 2/54 = 3,7 % sai; G1 3/46 = 6,5 % sai. Δ = +2,8 điểm, CI [−5,2; +11,5] ⇒ **không kết luận**.
Ngoại suy toàn bộ: G1 ≈ 9/240 lượt trích sai (3,8 %), G0 ≈ 5/250 (2,2 %).

Hệ quả: (a) phần lớn "ngoài nhánh" **không** phải trích sai — `cite P` 0,486 là **cận dưới**, `P_eff` = 0,720
nếu `dung_luat` tính là đúng (0,966 nếu "không sai" tính là đúng), và **thứ hạng G0 > G1 không đổi**;
(b) **kiểm tra trích dẫn không làm giảm trích dẫn sai** — cái nó xoá là con số nằm ngoài chunk được trích
(4/159 → 0/156).

Hai giới hạn: nhãn do **agent** gán (`deepseek-v4.1-flash`, một người chấm, **trùng dòng model với model đã
sinh câu trả lời**), chưa có người chấm lại 20–30 dòng; và phép chấm ở **mức câu hỏi**, không phải mức
câu trả lời.

(nguồn: `.scratch/p4-answer-product/gold-100/RESULTS.md §10`; nhãn: `nhan-mau-100-da-gan.tsv`)

---

## 5. Đọc kết quả

**(a) Hiệu ứng tất định của G1 nằm trên 2 sự kiện.** Cổng kiểm trích dẫn chỉ kích hoạt ở **2/100 câu** — qid 16 và qid 87. Tại hai câu này, G1 phải sinh lại một lần và cả hai đều qua được sau lần thứ hai (`lớp 3→Từ chối = 0`). Toàn bộ phần "con số ngoài chunk được trích" mà cổng xoá là 4 con số — giảm từ 4/159 (G0) về 0/156 (G1); trên nhóm SỐ, giảm từ 0,079 về 0,000. Đây là **hiệu ứng tất định** mà cơ chế thiết kế hứa hẹn và G1 đã thực hiện đúng. Tuy nhiên, metric phụ này do chính hàm kiểm tính ra, nên G1 thắng metric này gần như hiển nhiên về mặt thiết kế — giá trị của nó là chứng minh cổng đã chạy đúng, không phải một hiệu ứng mới cần suy luận.

**(b) Độ đúng con số không kết luận được.** Theo cách tính đã chốt (tập đo theo gold), tỷ lệ số đúng là 0,637 → 0,663 (+2,6 điểm, CI [−0,7; +7,2], p = 0,169) và "đúng hết số" là 0,429 → 0,536 (+10,7 điểm, CI [+0,0; +25,0], p = 0,085) — cùng chiều G1 ≥ G0, **không** chỉ số nào đạt 0,05. Con số −2,7 điểm ở bảng 4.1 là artefact của mẫu số (bảng 4.1b), không dùng làm kết luận. Theo ADR-0009, khoảng tin cậy 95% ở N = 100 vào khoảng ±7–10 điểm; power thực tế rất thấp vì chỉ 28/100 câu có con số trong nhánh gold. Cả hai chiều — G1 hơn lẫn G1 kém — đều nằm trong biên không kết luận được.

**(c) Metric là proxy theo nhãn gold, không phải độ đúng pháp lý.** Ở G1, 0/156 con số nằm ngoài chunk được trích; ở G0, 4/159 (3 ở qid 16, 1 ở qid 87 — đúng hai câu phải sinh lại). Chênh lệch "số đúng" giữa G0 và G1 không phải do model bịa số, mà chủ yếu do model lấy con số từ provision khác với provision được gắn nhãn gold. Cụ thể: trong 14 câu "sai hết số" của G1, **13 câu có nhánh gold không chứa con số nào** (qid 16, 19, 22, 30, 33, 39, 58, 60, 64, 65, 66, 98, 99); chỉ **qid 83** là nhánh gold có số mà G1 vẫn trả sai. Thêm nữa, 7/14 câu đó có `cite_r = 1,0` và `n_unsupported = 0`, tức đã trích đúng nhánh gold **và** mọi con số đều có nguyên văn trong chunk được trích — "sai" xuất phát từ nhãn gold không mang con số mà câu trả lời dùng, không phải từ generator.


**(d) Trần truy hồi ở tầng L3.** Tầng L3 (30 câu, trung bình 2,17 gold/câu) có Recall@10 = **0,533** với cấu hình `b2s1s3a` đang ship (R@5 = 0,261, MRR = 0,310, đo ngày 01/11/2026). Citation R đo được ở lượt gold là **0,483**. Hai số khớp nhau, cho thấy phần lớn câu L3 trượt là do **truy hồi không đưa đúng provision vào Bằng chứng**, không phải do generator trích sai hoặc sinh sai số. Điều này cần đọc kèm chương RQ1 khi đánh giá chất lượng tổng thể của hệ thống.

**(e) Vế "trích dẫn sai": hiếm và không giảm.** Trên 100 lượt trích ngoài nhánh được chấm, chỉ **5 %** sai
(CI 2,2–11,2); G0 3,7 % so với G1 6,5 %, Δ nằm trong nhiễu. Vậy RQ3 trả lời được vế thứ nhất bằng một câu
phủ định: lớp kiểm trích dẫn **không giảm** trích dẫn sai, vì trích dẫn sai vốn đã hiếm ở mức câu hỏi; nó
giảm đúng loại lỗi khác — con số không có trong chunk được trích. Nhãn do agent gán (xem §7), cần người
chấm lại trước khi trích vào phần kết luận.


(nguồn: `.scratch/p4-answer-product/gold-100/RESULTS.md §3`, §7.1, §7.3)

---

## 6. Ba câu bất thường và giới hạn instrumentation

**qid 85 — bỏ cuộc ở cả hai chế độ.** Câu này trả về chuỗi cố định "không tìm thấy căn cứ" ở cả G0 lẫn G1. Đây là ca mà cột `bỏ cuộc` bắt được; trước khi thêm cột này, câu bị loại ra khỏi `cite P` mà không có ghi chú.

**qid 30 và qid 52 — analyzer đổi ý định giữa hai lượt.** qid 30: G0 xếp `ngoai_pham_vi`, G1 xếp `hoi_luat`; qid 52 ngược lại. Model `deepseek-v4.1-flash-1017` chạy ở mức thinking `low`, và mỗi chế độ là một lần gọi API riêng biệt, nên cùng prompt vẫn có thể ra quyết định khác. Không phải do tham số nhiệt độ: thinking mode **bỏ qua** `temperature` (đặt vào không có tác dụng — ADR-0022 addendum 31/10/2026). Hệ quả: 2 trong 4 lượt Từ chối của bảng chính là do analyzer dao động, không phải do thiếu bằng chứng. Harness in riêng dòng "câu có `y_dinh_dung` khác nhau giữa G0 và G1: **2/100**".

**qid 16 và qid 87 — sinh lại một lần.** Hai câu này kích hoạt cổng G1 (tỷ lệ sinh lại = **2 %**). Cả hai qua được sau lần thứ hai; không câu nào bị hạ thành Từ chối (`lớp 3→Từ chối = 0`).

**Giới hạn instrumentation.** Trường `trace["chunks"]` có trong `answer/turn.py` nhưng `_score()` của harness **không** chép ra file `--out` trong lượt gold 31/10/2026. Do đó, lượt này không hậu kiểm được từng ca "sai vì chunk nào" (không có text chunk, không có chunk_id). Từ 01/11/2026, row có thêm trường `chunks`; lượt gold 31/10 không tái dựng được phần này.

(nguồn: `.scratch/p4-answer-product/gold-100/RESULTS.md §4`, §7.5; `grill-rq3-31-10.md` Q6)

---

## 7. Hạn chế của phép đo

- **Proxy theo nhãn gold, không phải độ đúng pháp lý.** "Con số đúng" chỉ xác nhận con số có nguyên văn trong nhánh gold; không nói con số đó áp đúng điều kiện pháp lý. Model trích đúng khoản nhưng con số dùng để áp sai tình huống vẫn qua.

- **Metric là cận trên.** Gold cấp Điều chiếm 39/135 gold của gold-100 (đếm lại 02/11/2026; con số 40 ở addendum 31/10 là sai). Với gold cấp Điều, nhánh gold bao gồm toàn bộ text Điều đó (kể cả text các Khoản và Điểm con); gần như mọi con số trong Điều được tính là "đúng", kể cả khi model lấy từ Khoản không đúng nhất.

- **Một model, một lượt, một mức thinking.** Lượt gold 31/10 chỉ chạy `deepseek/deepseek-v4.1-flash-1017` với
  thinking `low`, mỗi chế độ một lượt — không lặp lại (ADR-0009 khoá chạy lại). Không có cơ sở nói kết quả này
  đúng cho model khác hay cho mức thinking khác; muốn vậy phải đo trên dev.

- **v1 chưa kiểm loại xe.** Con số đúng nhưng dùng cho loại xe khác vẫn qua kiểm tra trong v1, vì nhãn loại xe chỉ phủ 26% chunk (ADR-0004, addendum loại phương tiện). Đây là giới hạn đã biết, ghi trong ADR-0021.

- **Hiệu ứng nằm trên 2 sự kiện, không đủ power.** Cổng kích hoạt 2/100 câu; chỉ 28/100 câu có con số trong nhánh gold — đó là toàn bộ mẫu số của metric chính. Power rất thấp để tuyên bố bất kỳ chiều nào: ở N = 100 metric chính chỉ đạt power ~13 % để phát hiện hiệu +2,6 điểm đã quan sát.

- **Mẫu số của metric đã sửa một lần (02/11/2026).** Bản 31/10 tính micro trên số model sinh, nên G1 bị phạt cho 7 con số nói thêm ở 72 câu mà nhãn gold không có số; bảng 4.1b là cách tính thay thế (tập đo theo gold). Số ở bảng 4.1 **giữ nguyên** như số đã công bố (ADR-0009), nhưng **không dùng** để tuyên bố chiều nào.

- **Chất lượng pháp lý của trích dẫn ngoài nhánh gold chưa được chấm.** 142/240 lượt trích của G1 nằm ngoài nhánh gold; báo cáo chỉ nói chúng "ngoài nhãn", không nói chúng đúng hay sai về mặt luật. Cần nhãn người — danh sách và thang nhãn ở `.scratch/p4-answer-product/gold-100/nhan-ngoai-nhanh.tsv`; chưa có nhãn nên câu hỏi này không được dùng để kết luận.

- **Nhãn "trích dẫn sai" do agent gán, chưa có người chấm lại.** 100/288 dòng được chấm theo rubric ba mức
  bởi `deepseek-v4.1-flash` — **cùng dòng model đã sinh câu trả lời** trong lượt gold, nên thiên vị cùng
  nguồn không loại trừ được; không có đồng thuận giữa hai người chấm. Cần người chấm lại 20–30 dòng
  (`nhan-mau-100-da-gan.tsv`); lệch nhiều thì chấm lại cả 100 dòng. Phép chấm ở **mức câu hỏi**, không phải
  mức câu trả lời.

- **S2 (mở rộng tham chiếu) đang tắt.** S2 trượt cổng ADR-0019 trên dev set (MRR −0,2367, p=0,000 trên 58 câu tầng L3) và trên gold giữ đúng dạng đó (tầng `L3/*`: MRR −0,2000, p=0,002). Hướng mở rộng là **mở rộng dev set tầng L3**, không nới quy tắc ADR-0019.

- **Không có dòng "tỷ lệ nền" trong chương.** Gold đã cho 4/159 = 2,5 % con số nằm ngoài chunk được trích (2 câu); chạy thêm 100 câu dev chỉ nhân đôi cỡ mẫu của **cùng một** ước lượng, không tạo ra sự kiện mới — quyết định 31/10/2026, ghi ở đây thay vì chạy thêm.

- **Ghép cặp theo gold, không theo output.** Bản 31/10 ghép cặp câu có ít nhất một con số ở **cả hai** chế độ
  (`n_numbers > 0`), tức chọn mẫu theo biến sau điều trị; từ 02/11/2026 harness ghép cặp trên **28 câu có
  nhánh gold chứa số** (ADR-0021 addendum 02/11/2026). Sáu câu có số ở một chế độ mà không ở chế độ kia
  (qid 8, 32, 54 ra số ở G0; qid 30, 33, 39 ở G1) vẫn được nêu vì chúng cho thấy analyzer đổi ý (qid 30)
  và mức dao động của generator, nhưng không còn ảnh hưởng mẫu số.

- **RQ3 báo n = 100 trong khi RQ1/RQ2 báo n = 95.** Năm gold bị loại khỏi tính điểm retrieval (không chunk nào cùng nhánh, theo ADR-0013 addendum 12/10). RQ3 không loại câu này vì G0 và G1 so trên cùng Bằng chứng, nên trượt truy hồi tác động như nhau lên cả hai chế độ. Người đọc không nên so thô hai con số n.

- **Bằng chứng do `b2s1s3a` sinh, cấu hình này kém `b2s1` về thứ hạng.** Trên gold 95 câu: ΔR@5 = −6,5 điểm (CI [−0,1263; −0,0088], p = 0,027); ΔMRR = −0,279 (CI [−0,3554; −0,2074], p = 0,000). R@10 gần như không đổi (Δ = −0,005, p = 0,737), cho thấy S3a đảo thứ hạng chứ không làm mất độ phủ. Điều này **không ảnh hưởng so sánh G0 ↔ G1** vì cả hai chế độ dùng cùng Bằng chứng. Tuy nhiên, khi đọc RQ3 cùng RQ1, cần nhớ rằng Bằng chứng trong lượt đo này không phải Bằng chứng tốt nhất có thể có.

(nguồn: `.scratch/p4-answer-product/gold-100/RESULTS.md §7.1–§7.4`; ADR-0021; `.scratch/p3-retrieval-seam/issues/18-ablation-and-default-config.md`; ADR-0020 addendum 01/11/2026)

---

## 8. Kết luận RQ3

Câu hỏi RQ3 hỏi cơ chế kiểm tra trích dẫn tất định có giảm **tỷ lệ trích dẫn sai** và **con số pháp lý sai**
không. Căn cứ lượt gold 31/10/2026 trên 100 câu (và mẫu chấm 100 lượt trích), câu trả lời có ba phần.

**Phần một — vế "trích dẫn sai": hiếm, và G1 không giảm.** Trên 100 lượt trích ngoài nhánh gold được chấm
(mục 4.4), chỉ **5 %** sai (CI 2,2–11,2); G0 3,7 % so với G1 6,5 %, Δ nằm trong nhiễu. Ngoại suy toàn bộ:
≈ 2–4 % lượt trích là sai ở **mức câu hỏi**. Nghĩa là trích dẫn sai không phải vấn đề lớn của hệ thống này,
và lớp kiểm trích dẫn — vốn kiểm sự tồn tại của con số trong chunk được trích — **không** nhắm vào nó.

**Phần hai — cơ chế hoạt động đúng như thiết kế, ở đúng loại lỗi nó nhắm.** G1 đưa tỷ lệ con số ngoài chunk
được trích về **0/156** (từ 4/159 ở G0). Cổng lớp 3 kích hoạt đúng 2/100 câu cần sinh lại, cả hai qua được
sau lần thứ hai, không câu nào bị hạ thành Từ chối. Điều G1 hứa về mặt tất định — "không câu nào có số nằm
ngoài chunk trích của chính câu đó" — G1 thực hiện được trên toàn bộ gold-100.

**Phần ba — kích thước vấn đề trên gold này nhỏ, không đủ power để kết luận về độ đúng.** Cổng chỉ kích hoạt 2/100 câu. Trên tập đo đã chốt (28 câu gold-có-số), metric chính cho +2,6 điểm (CI [−0,7; +7,2], p = 0,169) và "đúng hết số" cho +10,7 điểm (p = 0,085) — cùng chiều G1 ≥ G0 nhưng **chưa chỉ số nào đạt 0,05**. Phần lớn "sai số" không đến từ model bịa số: 13/14 câu "sai hết số" ở G1 là câu mà nhánh gold không chứa con số nào; 7 trong số đó có `cite_r = 1,0` và `n_unsupported = 0`, tức đã trích đúng nhánh gold. Metric "con số đúng" chủ yếu phản ánh **chất lượng nhãn gold và truy hồi**, không phải chất lượng lớp kiểm.

**Cách đọc đúng cho RQ3:** cơ chế kiểm trích dẫn đúng ở loại lỗi nó nhắm (số ngoài chunk trích), còn hai
thứ người ta dễ gán cho nó thì **không**: nó không giảm trích dẫn sai (vốn đã 2–5 %) và không có bằng chứng
nó tăng độ đúng con số. Muốn tuyên bố về độ đúng số cần gold mới lớn hơn với nhiều câu có con số trong nhánh
gold; muốn tuyên bố về trích dẫn sai cần người chấm lại mẫu ở mục 4.4 (ADR-0009 không cho phép chạy lại gold
này).

(nguồn: `.scratch/p4-answer-product/gold-100/RESULTS.md §3`, §6; `grill-rq3-31-10.md` Q1, Q2, Q12)
