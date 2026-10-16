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

**Tên thường gọi**:
Cách người dùng gọi một văn bản thay cho số hiệu, ví dụ "luật giao thông", "nghị định 100"; một tên có thể ứng với nhiều văn bản, hoặc với văn bản đã hết hiệu lực.
_Avoid_: alias, bí danh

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

**Lời dẫn**:
Phần text của một provision đứng trước các provision con của nó, thường mang con số pháp lý và điều kiện chung cho mọi con; ví dụ "Phạt tiền từ 400.000 đồng đến 600.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:" ở Khoản 1 Điều 6 NĐ 168, đứng trước các Điểm mô tả hành vi.
_Avoid_: tiêu đề (khi ý là text của Khoản), phần mở đầu

**Trạng thái hiệu lực**:
Tình trạng áp dụng của một văn bản hoặc một provision tại một thời điểm: còn hiệu lực, hết hiệu lực một phần, hết hiệu lực; riêng provision còn có thêm trạng thái bị bãi bỏ hoặc bị sửa đổi.
_Avoid_: status (trong văn nói), active

**Quan hệ**:
Liên kết có kiểu giữa hai văn bản hoặc hai provision: sửa đổi, thay thế, hợp nhất, hướng dẫn, tham chiếu.

**Tham chiếu chéo**:
Quan hệ tham chiếu ở mức provision, khi nội dung một provision dẫn tới provision khác ("theo quy định tại khoản 2 Điều 6…").
_Avoid_: link, liên kết ngoài

**Provision sửa đổi**:
Provision của một văn bản sửa đổi mang nội dung mới để sửa, bổ sung hoặc thay thế một provision của văn bản khác (provision bị sửa đổi).
_Avoid_: provision mới, bản sửa

**Loại phương tiện**:
Nhóm phương tiện mà văn bản quy định riêng mức xử phạt hoặc nghĩa vụ, ví dụ xe ô tô; xe mô tô, xe gắn máy; xe máy chuyên dùng.
_Avoid_: "xe máy" khi ý là xe mô tô, xe gắn máy — "xe máy chuyên dùng" là loại khác hẳn

**Con số pháp lý**:
Giá trị định lượng trong một provision: mức phạt tiền, số điểm bị trừ, thời hạn tước giấy phép lái xe.

**Bản corpus**:
Tập văn bản, provision và chunk được dựng trong một lần build, định danh bằng ngày build và commit; mọi kết quả đo gắn với đúng một bản corpus.
_Avoid_: snapshot, version dữ liệu

### Truy hồi và trả lời

**Chunk**:
Đơn vị được index để truy hồi, sinh từ đúng một provision (cùng toàn bộ provision con của nó nếu vừa trần kích thước), kèm tiêu đề và lời dẫn của các provision cha. Phần thân của các chunk trong một văn bản (không kể tiêu đề và lời dẫn của provision cha lặp lại ở đầu chunk) không chồng lấn và không bỏ sót chữ nào của provision.
_Avoid_: dùng "chunk" để chỉ provision

**Ứng viên**:
Chunk do một bước truy hồi đề xuất cho một câu hỏi, kèm hạng và bước đã đề xuất nó, trước khi được chọn vào bằng chứng.
_Avoid_: kết quả, hit (dành riêng cho việc "trúng gold" khi đo)

**Tra theo địa chỉ**:
Bước truy hồi (S1) đưa lên đầu ứng viên thuộc provision mà câu hỏi nêu địa chỉ pháp lý.
_Avoid_: tra cứu cấu trúc

**Mở rộng tham chiếu**:
Bước truy hồi (S2) thêm vào ứng viên các chunk của provision mà một ứng viên tham chiếu chéo tới.
_Avoid_: follow link, sibling (nghĩa khác: provision cùng cha)

**Chuẩn hoá truy vấn**:
Bước thêm vào cuối câu hỏi các cụm luật tương ứng với viết tắt hoặc từ đời thường trong câu (giữ nguyên chữ gốc), theo một bảng ánh xạ có nguồn.
_Avoid_: viết lại truy vấn (khác: câu hỏi viết lại độc lập của analyzer)

**Bằng chứng**:
Tập chunk, kèm các ghi chú hiệu lực, được đưa cho mô hình ngôn ngữ để trả lời một câu hỏi.
_Avoid_: context (mơ hồ), nguồn

**Ngân sách bằng chứng**:
Số chunk tối đa của bằng chứng; cố định khi so các biến thể với nhau và luôn được lấp đủ khi còn ứng viên. Ghi chú hiệu lực không tính vào ngân sách.
_Avoid_: ngân sách context

**Ghi chú hiệu lực**:
Thông tin kèm bằng chứng cho biết một provision được nhắc tới hoặc được trích đã bị bãi bỏ, bị sửa đổi (và bởi provision nào), hoặc chỉ có hiệu lực từ một ngày sau hôm nay.
_Avoid_: cảnh báo, status

**Câu hỏi con**:
Phần độc lập của một câu hỏi ghép, được truy hồi riêng và có hạn mức chỗ riêng trong bằng chứng.
_Avoid_: sub-query

**Trích dẫn**:
Dấu chỉ trong câu trả lời trỏ tới một chunk thuộc bằng chứng, hiển thị cho người dùng dưới dạng địa chỉ pháp lý.
_Avoid_: reference, nguồn tham khảo

**Kiểm tra trích dẫn**:
Phép kiểm tra tất định rằng mọi trích dẫn thuộc bằng chứng và mọi con số pháp lý trong câu trả lời xuất hiện trong chunk được trích.
_Avoid_: validator, LLM judge

**Từ chối**:
Câu trả lời nói rõ chatbot không trả lời được, vì câu hỏi nằm ngoài phạm vi corpus hoặc corpus không có provision nào quy định; không chứa trích dẫn.
_Avoid_: fallback, "không biết"

**Cổng quyết định**:
Một lần gọi Jev ở đầu lượt hỏi, trả các quyết định có xác suất (ý định, câu dựng sẵn khớp, loại phương tiện, tín hiệu injection) để chọn chặn sớm, đi tắt hay chạy pipeline đầy đủ.
_Avoid_: router, guard (khi nói về Jev)

**Câu trả lời dựng sẵn**:
Câu trả lời cho một câu hỏi phổ biến, sinh trước bằng pipeline, qua kiểm tra trích dẫn và được chủ dự án duyệt; chỉ có hiệu lực với đúng Bản corpus đã sinh ra nó.
_Avoid_: FAQ, cache, câu trả lời mẫu

**Lớp phòng thủ injection**:
Một trong sáu lớp chặn prompt injection của ADR-0025: 1 trần độ dài câu hỏi; 2 chỉ dẫn trong prompt; 3 cổng đầu ra tất định (câu trả lời phải có ít nhất một Trích dẫn hợp lệ, trừ câu cố định "không tìm thấy căn cứ"); 4 tín hiệu injection của Cổng quyết định; 5 render an toàn ở frontend; 6 bộ red-team. Luôn viết kèm số: "lớp 3".
_Avoid_: `L3` cho lớp phòng thủ — `L1`…`L4` là Lớp câu hỏi

**Chặn bởi** (`chan_boi`):
Số hiệu lớp phòng thủ injection đã chặn một lượt hỏi, ghi trong `traces.detail` để trang admin đếm; lượt không bị lớp nào chặn thì trường này vắng. Giá trị có trong code: **1** (trần độ dài câu hỏi), **3** (cổng đầu ra), **4** (tín hiệu injection của Cổng quyết định) — lớp 2 và lớp 5 không có điểm chặn ở backend nên không bao giờ xuất hiện.

### Đánh giá

**Lớp câu hỏi**:
Phân loại câu hỏi theo số provision cần dùng và ngữ cảnh phải ghép: L1 một provision đủ trả lời; L2 một provision nhưng phải ghép lời dẫn Khoản↔Điểm hoặc biết loại phương tiện; L3 cần nhiều provision (ví dụ phạt tiền kèm trừ điểm); L4 tình huống hoặc câu hỏi ghép. Câu hỏi nêu thẳng địa chỉ pháp lý không phải một lớp mà mang nhãn **S1** (đúng tên bước truy hồi S1), cắt ngang các lớp. Dev set có nhãn tầng riêng (L1 nêu địa chỉ, L2 hỏi theo chủ đề), không so trực tiếp với lớp của gold set.

**Gold set**:
100 câu hỏi do người duyệt, mỗi câu có lớp câu hỏi và gold provision (không có đáp án viết sẵn: con số pháp lý đúng là con số có nguyên văn trong gold provision); chỉ dùng để báo cáo kết quả, không dùng để tinh chỉnh.
_Avoid_: test set (không kèm định nghĩa này), benchmark

**Gold provision**:
Provision mà câu trả lời đúng bắt buộc phải dựa vào.

**Dev set**:
Câu hỏi tổng hợp do mô hình ngôn ngữ sinh, không duyệt tay, dùng để tinh chỉnh tham số.

**Biến thể**:
Một hàng của bảng ablation (B0…G1): một cách truy hồi hoặc trả lời có tên. Mọi số đo gắn với một biến thể và một Bản corpus.
_Avoid_: mode, phiên bản

### Người dùng

**Guest**:
Người dùng chưa đăng nhập; hỏi được với hạn mức thấp; lịch sử hội thoại chỉ nằm trên trình duyệt của họ, server không lưu (câu hỏi vẫn có trong trace).

**Tài khoản**:
Người dùng đã đăng ký bằng email và mật khẩu; có lịch sử hội thoại và hạn mức cao hơn.
_Avoid_: member, user (khi cần phân biệt với guest)

**Admin**:
Tài khoản có quyền quản trị: xem trace, feedback và chi phí; đặt mật khẩu tạm và khoá tài khoản khác. v1 chỉ có chủ dự án.
_Avoid_: superuser, quản trị viên
