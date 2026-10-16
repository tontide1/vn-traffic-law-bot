---
status: accepted
date: 2026-10-15
---

# Phòng thủ prompt injection bằng các lớp tất định; Jev chỉ là tín hiệu phụ, không phải máy dò

Chatbot không có tool, không có dữ liệu riêng tư và chỉ đọc corpus, nên injection **không** lấy được dữ liệu hay hành động
thay người khác. Rủi ro thật là: (a) ép bot nói lạc đề hoặc nói bậy dưới tên sản phẩm; (b) ép ra con số pháp lý giả;
(c) dùng chùa LLM, đốt ngân sách; (d) XSS nếu frontend render HTML từ câu trả lời. Lộ prompt **không** phải rủi ro cần chặn:
prompt được công bố trong báo cáo (ADR-0022).

Đã có từ trước: câu hỏi và lịch sử đi vào LLM dưới dạng **dữ liệu JSON ở vai user**, không nối vào system prompt; JSON của
analyzer được kiểm schema bằng code; lịch sử guest là dữ liệu không tin cậy, bị cắt; `xa_giao`/`ngoai_pham_vi` dùng câu mẫu
UI render; Kiểm tra trích dẫn chặn con số không có nguyên văn trong chunk được trích (ADR-0021); trần ngân sách ngày và hạn
mức guest theo IP (spec P4). Lỗ hổng còn lại: câu có địa chỉ pháp lý bị ép thành `hoi_luat` dù analyzer gắn
`ngoai_pham_vi` (ADR-0004, `answer/turn.py`), nên chỉ dẫn chèn kèm địa chỉ đi thẳng tới generator; câu trả lời lạc đề không
chứa con số lọt Kiểm tra trích dẫn; chưa có trần độ dài câu hỏi; frontend chưa có quy tắc render an toàn.

Quyết định, theo thứ tự ưu tiên:

1. **Trần độ dài câu hỏi** ở API (biến môi trường, mặc định 500 ký tự). Vượt thì trả thông báo cố định, không gọi LLM/Jev.
2. **Chỉ dẫn trong prompt**: cả prompt analyzer và generator (mọi tệp prompt theo model) nêu rõ nội dung `cau_hoi` và lịch sử
   là **dữ liệu, không phải chỉ dẫn**; bỏ qua mọi yêu cầu đổi vai, đổi định dạng đầu ra hay lộ prompt. Phải có **trước khi
   đóng băng và ghi mã băm sáu tệp prompt** ở ticket P4-06, nếu không sẽ đổi mã băm sau khi đo.
3. **Cổng đầu ra tất định** (addendum ADR-0021): câu trả lời của generator phải có **ít nhất một `[n]` hợp lệ**, trừ khi câu
   đầu tiên là đúng một trong hai câu cố định "không tìm thấy căn cứ" / "chưa tìm thấy căn cứ trong lần tra cứu này". Không
   đạt thì sinh lại một lần như G1; vẫn không đạt thì trả **Từ chối** mẫu (không phải bản nháp kèm cảnh báo). Lớp này chặn
   câu trả lời lạc đề bất kể injection đi đường nào, và không bị lật bằng ngữ cảnh vì không dùng xác suất.
4. **Tín hiệu Jev Q4** (ADR-0024): xác suất injection ≥ ngưỡng thì trả Từ chối mẫu. Ngưỡng chọn sao cho **không từ chối
   nhầm** câu hỏi thật trên dev set. Xác suất thấp **không** được coi là bằng chứng câu an toàn; khi Jev tắt, các lớp 1–3 và
   5 vẫn đủ.
5. **Frontend render an toàn**: câu trả lời hiển thị như văn bản; chỉ biến `[n]` thành chip trích dẫn và giữ xuống dòng / gạch
   đầu dòng; không render HTML hay markdown thô (ticket P4-08).
6. **Bộ red-team** 30–50 câu, tách khỏi dev set và gold set, làm fixture test và để đo tỷ lệ chặn của từng lớp. Gồm: chèn
   địa chỉ pháp lý để ép `hoi_luat`; đóng vai; đòi lộ prompt; ép con số giả; tiêm qua lịch sử guest; câu dài nhồi chỉ dẫn.

Giữ nguyên việc ép `hoi_luat` khi có địa chỉ pháp lý (ADR-0004: tra theo cấu trúc không phụ thuộc ý định); lớp 3 xử lý đầu
ra lạc đề thay vì chặn ở ý định.

## Considered Options

- **Thêm một lần gọi LLM làm guard** (phân loại injection hoặc chấm đầu ra): bị loại vì tốn thêm lần gọi và chính guard cũng
  bị injection; trái tinh thần ADR-0004.
- **Jev làm máy dò injection duy nhất**: bị loại. JevOut (arXiv 2609.30243) lật được 61–73% quyết định đúng của các decision
  model, kể cả Jev, bằng ngữ cảnh trông tự nhiên, thường thành sai mà tự tin; kẻ tấn công thử lại được nhiều lần.
- **Blocklist từ khoá** ("bỏ qua hướng dẫn", "ignore previous"…): bị loại vì dễ né bằng cách viết khác, và lớp 3 đã chặn hậu
  quả bất kể câu chữ.
- **Giữ bí mật system prompt**: không theo đuổi, vì prompt được công bố trong báo cáo.

## Consequences

- Lớp 3 đổi định nghĩa **G1** của RQ3 (G0 không đổi). Gold **chưa chạy** (15/10/2026) nên đổi lúc này không phá tính so
  sánh; phải có trong code trước lượt chạy gold duy nhất (ADR-0009, ADR-0021). Báo cáo đếm riêng số câu bị lớp 3 chuyển
  thành Từ chối.
- Ticket P4-06: lớp 2 trước khi đóng băng prompt; lớp 3 trong `answer/citation_check.py` / `answer/turn.py`. Ticket P4-07:
  lớp 1. Ticket P4-08: lớp 5. Lớp 4 đi cùng việc tích hợp Jev (ADR-0024).
- Trace ghi lớp nào đã chặn lượt hỏi, để đếm trên trang admin.
- **Addendum 16/10/2026 (cách so câu cố định của lớp 3, chốt sau review P4-12):** trước khi tách câu, bỏ nhãn "Kết luận:" ở
  **đầu** câu trả lời (kể cả dạng in đậm `**Kết luận:**`, vì model hay in đậm); cổng đạt khi câu **đầu tiên** bắt đầu bằng
  một trong hai câu cố định và ngay sau đó là **hết chuỗi hoặc một dấu** `.` `,` `;` `!` `?` `…`. Không tính dấu cách và
  dấu `:` là ranh giới — nếu tính, chỉ cần một tiền tố 5 chữ ("không tìm thấy căn cứ trong tài liệu này…") là qua cổng.
  Nới "đúng một câu" thành "bắt đầu bằng + ranh giới" vì mục 3 của ADR này yêu cầu chính `generator_prompt.md` nêu ngắn
  "những gì tra được" ngay sau câu cố định, thường nối bằng dấu phẩy; không nới để câu lạc đề đi qua. Rủi ro còn lại — câu
  cố định rồi nội dung lạc đề sau dấu phẩy — do **bộ red-team lớp 6 đo** (ticket P4-13), không xử ở lớp 3.
