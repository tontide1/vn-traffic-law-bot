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
