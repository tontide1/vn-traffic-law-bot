---
status: accepted
date: 2026-10-14
---

# Kiểm tra trích dẫn khớp theo câu trên dấu `[n]` nội dòng; RQ3 đo con số đúng bằng gold provision

Generator trả **văn bản thường** có dấu trích dẫn nội dòng `[n]` (n là thứ tự chunk trong Bằng chứng, 1..N), không trả JSON. Kiểm tra trích dẫn tách câu trả lời thành câu và với mỗi câu: (1) mọi `[n]` phải nằm trong 1..N; (2) mọi con số pháp lý trong câu phải xuất hiện **nguyên văn** trong ít nhất một chunk mà **chính câu đó** trích. Con số pháp lý được bắt gồm sáu loại: tiền (đồng), điểm trừ, thời hạn tước theo tháng, số ngày, tốc độ (km/h; khung "vượt 5 km/h đến 10 km/h" quyết định mức phạt) và nồng độ cồn ("miligam/100 mililít máu", "miligam/1 lít khí thở", kể cả số thập phân dấu phẩy như "0,25"). Khoảng số mà đơn vị chỉ đi sau số cuối ("từ 800.000 đến 1.000.000 đồng") được bắt cả hai đầu. Chuẩn hoá chỉ bỏ dấu phân cách hàng nghìn (`4.000.000` = `4000000`), không đổi dấu phẩy thập phân; "4 triệu" tính là trượt, prompt dặn chép nguyên văn. Câu chứa con số pháp lý mà không trích chunk nào cũng tính là trượt. **v1 chưa có lớp kiểm loại xe** (con số đúng nhưng của loại xe khác) bằng nhãn cấu trúc, vì nhãn chỉ phủ 26% chunk (ADR-0004, addendum loại phương tiện).

RQ3 so G0 (không kiểm) với G1 (kiểm, sinh lại một lần, vẫn trượt thì gửi kèm cảnh báo) trên **cùng Bằng chứng đã cache**. Gold set không có đáp án viết sẵn, nên **con số đúng** được định nghĩa là con số có nguyên văn trong text của một gold provision (kèm lời dẫn của provision cha). Metric chính: tỷ lệ con số đúng, citation P/R theo gold provision. Metric phụ: tỷ lệ con số không có trong chunk được trích. Báo cáo riêng nhóm câu nhãn SỐ. Prompt được tinh chỉnh trên dev set, còn G0/G1 chạy trên gold một lần (ADR-0009).

## Considered Options

- **Generator trả JSON có cấu trúc** (`{ket_luan:[{text, cites}]}`): bị loại vì `json_object` của Gemini không ép kiểu object (HANDOFF, spike 12/10/2026) và LLM local yếu JSON. Dấu `[n]` trong văn bản thường vẫn cho mỗi câu trích dẫn riêng của nó.
- **Khớp con số với bất kỳ chunk nào câu trả lời trích**: bị loại vì để lọt lỗi ghép nhầm Khoản (số đúng của Khoản khác).
- **Chấp nhận cách viết số tự nhiên ("4 triệu")**: bị loại vì phép so phải tất định; đổi lại prompt bắt chép nguyên văn.
- **Chỉ đo theo tham chiếu nội bộ** (tỷ lệ con số không có trong chunk được trích): bị loại làm metric chính vì G1 tự tối ưu đúng metric này nên thắng gần như hiển nhiên. Vẫn báo cáo nó làm metric phụ.
- **Bổ sung đáp án ngắn vào gold set**: bị loại vì tốn thêm công duyệt của chủ dự án trước freeze; gold provision đã đủ để chấm con số.

## Consequences

- Con số đúng nhưng sai loại xe vẫn qua kiểm tra trong v1; đây là giới hạn phải ghi trong báo cáo.
- Con số nằm trong gold provision nhưng áp sai điều kiện vẫn được tính là đúng; metric là cận trên của độ đúng.
- Đổi định nghĩa này sau khi chạy gold làm mất tính so sánh của kết quả RQ3.

## Addendum 14/10/2026: số 0 đứng đầu

Corpus viết số có 0 đứng đầu ("từ 05 km/h", "02 điểm", "07 ngày"), còn LLM thường viết "5 km/h", "2 điểm". Chuẩn hoá vì thế bỏ thêm số 0 đứng đầu phần nguyên, giữ tối thiểu một chữ số (`05` = `5`, `0,25` giữ nguyên). So theo cặp (giá trị đã chuẩn hoá, đơn vị). Không chuẩn hoá gì khác: "4 triệu" vẫn trượt, dấu phẩy thập phân giữ. Kiểm tra trích dẫn và metric "con số đúng" của RQ3 dùng **chung một hàm chuẩn hoá**. Chốt trước khi chạy gold nên không ảnh hưởng tính so sánh.

## Addendum 15/10/2026: cổng đầu ra chống injection

Theo ADR-0025, G1 thêm một điều kiện: câu trả lời phải có ít nhất một `[n]` hợp lệ, trừ khi câu đầu tiên đúng nguyên văn "không tìm thấy căn cứ" hoặc "chưa tìm thấy căn cứ trong lần tra cứu này". Không đạt thì sinh lại một lần; vẫn không đạt thì trả Từ chối mẫu thay vì bản nháp kèm cảnh báo. G0 không đổi. Gold chưa chạy nên thay đổi này không phá tính so sánh; báo cáo đếm riêng số câu bị chuyển thành Từ chối.

## Addendum 16/10/2026: phạm vi "con số đúng" và mẫu RQ3 (chốt khi review ticket P4-06)

- **"Con số đúng" tính trên gold provision, provision cha (lời dẫn) và mọi provision con.** Lý do: text của một Khoản không chứa text các Điểm của nó, mà gold có thể ở cấp Khoản/Điều (ADR-0013). Tính cả con cũng khớp luật trúng theo nhánh của ADR-0013. Giới hạn phải ghi trong báo cáo: với gold cấp Điều (39/135 gold của gold-100), gần như mọi con số trong Điều đều được tính là "đúng", nên metric là **cận trên**.
- **Không loại gold "không thể trúng"** khỏi mẫu RQ3. G0 và G1 so trên cùng Bằng chứng, nên trượt truy hồi tác động như nhau lên cả hai chế độ; việc loại câu là chuyện của RQ1/RQ2.
- Analyzer chạy riêng cho từng chế độ, nên harness đếm số câu có ý định đã dùng khác nhau giữa G0 và G1, và in số câu thực sự được ghép cặp trong paired bootstrap.

## Addendum 31/10/2026 (hậu kiểm sau lượt gold): đây là proxy theo nhãn gold, không phải độ đúng pháp lý

Không đổi định nghĩa nào ở trên; mục này ghi những gì **đọc số sau khi chạy gold** (31/10/2026,
`.scratch/p4-answer-product/gold-100/RESULTS.md`) mới thấy. Mọi số dưới đây tính lại từ `raw.json`
(`sha256 bcda5e22…`) bằng chính `gold_numbers()` của harness, không tốn API.

**Bản chất của metric.** "Con số đúng" chỉ nói con số có nguyên văn trong nhánh gold (gold + cha + con),
chứ không nói con số đúng luật. Bằng chứng: ở `g1` **0/156** con số nằm ngoài chunk được trích, ở `g0`
**4/159** (3 ở q16, 1 ở q87 — đúng hai câu phải sinh lại). Nên chênh lệch `số đúng` 0,610 → 0,583 không
phải model bịa số, mà là model lấy con số từ provision khác với provision được gắn nhãn gold.

**14 câu "sai hết số" ở `g1`.** 13 câu có nhánh gold **không chứa con số nào**
(q16, 19, 22, 30, 33, 39, 58, 60, 64, 65, 66, 98, 99); chỉ **q83** là nhánh gold có số mà vẫn sai.
7/14 câu có `cite_r = 1,0` và `n_unsupported = 0` (đếm lại 02/11/2026: 7, không phải 8), tức đã trích đúng nhánh gold **và** mọi con số đều có
nguyên văn trong chunk được trích ⇒ giới hạn "ghép nhầm Khoản/loại xe" ở mục Consequences **không** giải
thích được nhóm này; nguyên nhân là nhãn gold ở cấp Điều/Khoản không mang con số mà câu trả lời dùng.
Hệ quả: metric này chủ yếu đo **chất lượng nhãn gold và truy hồi**, nên khi đọc nó phải đọc kèm RQ1.

**Hiệu ứng tất định của G1 nằm trên 2 sự kiện.** Cổng chỉ kích hoạt ở q16 và q87 (2/100 câu, +2 % sinh
lại); toàn bộ phần "ngoài chunk trích" mà nó xoá là 4 con số. Metric phụ này do chính hàm kiểm tính ra nên
G1 thắng nó là hiển nhiên (đã ghi ở Considered Options); giá trị của nó là chứng minh cổng đã chạy đúng,
không phải một hiệu ứng cần suy luận.

**Mẫu số cho bảng "câu trả lời đúng hết con số" (bảng phụ của RQ3).** Ba cách định nghĩa "câu có số",
cùng paired bootstrap 2 000 mẫu, đếm câu không đưa ra con số nào là **sai**:

| định nghĩa "câu có số" | n | g0 | g1 | Δ | CI95 (paired) | p |
|---|---|---|---|---|---|---|
| output của `g1` có ≥1 số | 35 | 0,343 | 0,429 | +8,6 điểm | [+0,0000; +0,2000] | 0,074 |
| `g0` ∪ `g1` có ≥1 số | 38 | 0,316 | 0,395 | +7,9 điểm | [+0,0000; +0,1579] | 0,093 |
| **nhánh gold có ≥1 số (chốt)** | **28** | **0,429** | **0,536** | **+10,7 điểm** | **[+0,0000; +0,2143]** | **0,085** |

Chốt dùng dòng thứ ba: đó là thuộc tính của gold, không phụ thuộc output của model. Hai dòng đầu là chọn
mẫu **sau** điều trị (mẫu số tự đổi theo việc G1 có ra con số hay không). Cách của bản nháp handoff 31/10
(chỉ giữ câu gold có số **và** model có ra số, 22 câu) cho +13,6 điểm, p=0,096 — cùng kết luận. **Cả bốn cách
đều có cận dưới CI đúng bằng 0** ⇒ RQ3 báo cáo bảng này như **mô tả**, không dùng để tuyên bố G1 hơn G0.

**Đếm lại một số của addendum 16/10:** gold cấp Điều của gold-100 là **40/135**, không phải 39/135.

**Đính chính 02/11/2026 — dòng ngay trên sai:** đếm lại lần ba thì **39/135** mới đúng: 39 gold không có
dấu `.` trong địa chỉ provision, tất cả `kind="article"`, không gold nào ở cấp văn bản. Chương RQ3 đã sửa
theo 39/135. Bài học: "đếm lại" phải kèm định nghĩa đếm — ở đây là *gold có dấu `.` trong địa chỉ
provision*; hai lần đếm liên tiếp lệch nhau là dấu hiệu định nghĩa chưa được viết ra.


## Addendum 02/11/2026: tập đo của metric RQ3 chọn theo **gold**, không theo output

Lượt gold 31/10/2026 tính `so_dung = Σ n_correct / Σ n_numbers`, tức mẫu số là **số con số model tự
sinh**. Mẫu số đó phụ thuộc chính điều trị đang so: G1 nhả ít số hơn ở câu có nhãn (`131 → 121`) nhưng nhả
**nhiều hơn** ở câu mà nhánh gold **không** có con số nào (`28 → 35`). Vì mọi con số ở nhóm sau đều bị đếm
sai theo cấu tạo, tổng micro đổi dấu: bảng chính báo G1 kém 2,7 điểm, còn ở **28 câu gold có số** G1 hơn
1,2 điểm micro, +2,6 điểm macro và +10,7 điểm "đúng hết số" (`.scratch/p4-answer-product/gold-100/RESULTS.md`
§9.1). Cùng lỗi chọn mẫu nằm ở `_bootstrap` cũ: ghép cặp chỉ trên câu có `n_numbers > 0` ở **cả hai** chế
độ, nên 6 câu bị loại (qid 8/30/32/33/39/54) đúng là nhóm analyzer đổi ý giữa hai lượt.

Quyết định:
- **Metric chính**: tập đo = câu mà **nhánh gold** (gold + cha + con, mục 16/10) có ≥1 con số; điểm mỗi
  câu = `n_correct / n_numbers`, câu không đưa ra con số nào = **0**; gộp bằng trung bình **theo câu**;
  paired bootstrap cũng trên đúng tập đó.
- Micro `Σđúng/Σsố sinh` giữ lại **chỉ để đối chiếu**, không dùng để kết luận; khi in phải in kèm tập đo.
- Metric phụ "câu trả lời đúng **hết** con số" dùng chung tập đo đó — không còn là "bảng phụ hậu kiểm"
  (mục 31/10), cũng không cần bảng 4 cách định nghĩa mẫu số.
- **Không chạy lại gold-100** (ADR-0009). Bảng mới là hậu kiểm trên `raw.json` của lượt 31/10; bảng cũ giữ
  nguyên trong báo cáo.
- Hạn chế còn lại: hậu kiểm không sửa được chất lượng pháp lý của các trích dẫn ngoài nhánh gold — cần
  nhãn người, xem danh sách ở `.scratch/p4-answer-product/gold-100/nhan-ngoai-nhanh.tsv`.
