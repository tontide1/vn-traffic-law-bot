# traffic-law-chatbot

Chatbot hỏi–đáp pháp luật giao thông đường bộ Việt Nam, trả lời kèm trích dẫn tới địa chỉ pháp lý; đồng thời là đồ án tốt nghiệp đo hiệu quả của retrieval hiểu cấu trúc văn bản luật.

## Language

### Văn bản và cấu trúc

**Văn bản**:
Một văn bản quy phạm pháp luật trong corpus (Luật, Nghị định, Thông tư, hoặc VBHN), định danh bằng số hiệu.
_Avoid_: tài liệu, file, document (khi nói về nội dung pháp lý)

**Số hiệu**:
Mã chính thức của một văn bản, ví dụ `168/2024/NĐ-CP`. Số hiệu VBHN không chứa năm (ví dụ `49/VBHN-VPQH`) nên phải kèm ngày mới định danh được.
_Avoid_: mã văn bản, doc_id (trong văn nói)

**Văn bản gốc**:
Văn bản được ban hành lần đầu, trước mọi sửa đổi.

**Văn bản sửa đổi**:
Văn bản sửa đổi, bổ sung, thay thế hoặc bãi bỏ một phần văn bản khác.

**VBHN**:
Văn bản hợp nhất — bản tổng hợp văn bản gốc với các văn bản sửa đổi để tra cứu; không phải nguồn pháp lý độc lập.
_Avoid_: bản hợp nhất chính thức, văn bản mới

**Provision**:
Một đơn vị có địa chỉ trong cây cấu trúc của văn bản: Chương › Mục › Điều › Khoản › Điểm.
_Avoid_: chunk, đoạn, mục (khi ý là Điều/Khoản/Điểm)

**Địa chỉ pháp lý**:
Đường dẫn duy nhất tới một provision, ví dụ "Điểm a Khoản 4 Điều 7 Nghị định 168/2024/NĐ-CP".
_Avoid_: vị trí, location

**Trạng thái hiệu lực**:
Tình trạng áp dụng của một văn bản hoặc một provision tại một thời điểm: còn hiệu lực, hết hiệu lực một phần, hết hiệu lực; riêng provision còn có thêm trạng thái bị bãi bỏ hoặc bị sửa đổi.
_Avoid_: status (trong văn nói), active

**Quan hệ**:
Liên kết có kiểu giữa hai văn bản hoặc hai provision: sửa đổi, thay thế, hợp nhất, hướng dẫn, tham chiếu.

**Tham chiếu chéo**:
Quan hệ tham chiếu ở mức provision, khi nội dung một provision dẫn tới provision khác ("theo quy định tại khoản 2 Điều 6…").
_Avoid_: link, liên kết ngoài

**Loại phương tiện**:
Nhóm phương tiện mà văn bản quy định riêng mức xử phạt hoặc nghĩa vụ, ví dụ xe ô tô; xe mô tô, xe gắn máy; xe máy chuyên dùng.
_Avoid_: "xe máy" khi ý là xe mô tô, xe gắn máy — "xe máy chuyên dùng" là loại khác hẳn

**Con số pháp lý**:
Giá trị định lượng trong một provision: mức phạt tiền, số điểm bị trừ, thời hạn tước giấy phép lái xe.

### Truy hồi và trả lời

**Chunk**:
Đơn vị được index để truy hồi, sinh từ đúng một provision kèm tiêu đề các provision cha.
_Avoid_: dùng "chunk" để chỉ provision

**Bằng chứng**:
Tập chunk được đưa cho mô hình ngôn ngữ để trả lời một câu hỏi.
_Avoid_: context (mơ hồ), nguồn

**Trích dẫn**:
Dấu chỉ trong câu trả lời trỏ tới một chunk thuộc bằng chứng, hiển thị cho người dùng dưới dạng địa chỉ pháp lý.
_Avoid_: reference, nguồn tham khảo

**Kiểm tra trích dẫn**:
Phép kiểm tra tất định rằng mọi trích dẫn thuộc bằng chứng và mọi con số pháp lý trong câu trả lời xuất hiện trong chunk được trích.
_Avoid_: validator, LLM judge

### Đánh giá

**Lớp câu hỏi**:
Phân loại câu hỏi theo độ khó truy hồi: L1 nêu thẳng địa chỉ pháp lý; L2 hỏi một hành vi; L3 cần nhiều provision (ví dụ phạt tiền kèm trừ điểm); L4 tình huống hoặc câu hỏi ghép.

**Gold set**:
100 câu hỏi do người duyệt, mỗi câu có lớp câu hỏi, gold provision và đáp án ngắn; chỉ dùng để báo cáo kết quả, không dùng để tinh chỉnh.
_Avoid_: test set (không kèm định nghĩa này), benchmark

**Gold provision**:
Provision mà câu trả lời đúng bắt buộc phải dựa vào.

**Dev set**:
Câu hỏi tổng hợp do mô hình ngôn ngữ sinh, không duyệt tay, dùng để tinh chỉnh tham số.

### Người dùng

**Guest**:
Người dùng chưa đăng nhập; hỏi được với hạn mức thấp và không có lịch sử hội thoại.

**Tài khoản**:
Người dùng đã đăng ký bằng email và mật khẩu; có lịch sử hội thoại và hạn mức cao hơn.
_Avoid_: member, user (khi cần phân biệt với guest)
