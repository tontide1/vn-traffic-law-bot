# Spec: Điểm vào truy hồi dùng chung và các bước truy hồi hiểu cấu trúc (P3, RQ1)

**Status:** ready-for-agent

Thuật ngữ dùng đúng `CONTEXT.md` (Văn bản, Provision, Địa chỉ pháp lý, Lời dẫn, Trạng thái hiệu lực, Quan hệ, Tham chiếu chéo, Loại phương tiện, Con số pháp lý, Bản corpus, Chunk, Ứng viên, Tra theo địa chỉ, Mở rộng tham chiếu, Chuẩn hoá truy vấn, Bằng chứng, Ngân sách bằng chứng, Ghi chú hiệu lực, Câu hỏi con, Trích dẫn, Kiểm tra trích dẫn, Từ chối, Gold set, Dev set, Biến thể). Quyết định đã chốt ở ADR-0003, 0004 (kể cả bốn addendum 08/10/2026: địa chỉ pháp lý, loại phương tiện, địa chỉ không kèm số hiệu, chuẩn hoá truy vấn), 0005, 0008 (addendum artifact), 0009, 0012, 0013, 0014, 0016, 0018, 0019. Spec này là kết quả phiên grill chủ đề 1 (08/10/2026); chủ đề 2 (analyzer, generator, kiểm tra trích dẫn) và chủ đề 3 (DB ứng dụng, API, SSE, UI) có spec riêng.

## Problem Statement

**Chủ dự án** đã đo được retrieval ở P2/P3 nhưng chưa có một bộ truy hồi nào để sản phẩm gọi. Toàn bộ phép ghép (BM25, dense, RRF, tra theo địa chỉ, rerank) nằm trong một script đo; `src/` chỉ có các mảnh rời. Hệ quả: cái đang được đo không phải cái sẽ được ship, và RQ1/RQ2 mất ý nghĩa nếu hai thứ đó lệch nhau. Kiểm tra trên code và dữ liệu (08/10/2026) cho thấy chúng đã lệch ở nhiều chỗ:

- Tra theo địa chỉ chỉ prepend ID provision (một ô mỗi provision), trong khi bằng chứng là chunk; địa chỉ mức Điều kéo cả cây con (trung bình 6,7 chunk, p90 13, tối đa 75), đúng lỗi từng làm S1-first hại (R@5 từ 0,786 xuống 0,357, p=0,016).
- Rerank trong harness chấm text của dòng provision (chỉ tiêu đề hoặc Lời dẫn với provision có con), không phải text chunk sẽ gửi cho mô hình; pool rerank còn bị chặn ở độ sâu lớn nhất của metric (`--k 5,10` với `--rerank-candidates 20` thực chỉ rerank ≤ 10). Kết luận "R1 làm hại" vì vậy chưa đáng tin.
- B0 và B1 không khử trùng provision còn B2 trở đi thì có, nên so B0/B1 với B2 lẫn hiệu ứng khử trùng.
- Tra theo địa chỉ hụt toàn bộ địa chỉ trên văn bản có ID mang hậu tố `#pN` (947 ID thuộc VBHN 58 và 51/2024).
- Trạng thái hiệu lực và `via` chỉ được ghi vào chunk, không code nào dùng để ưu tiên provision mới như ADR-0002 hứa; 38 provision bị bãi bỏ vẫn trả được qua tra theo địa chỉ mà không có ghi chú gì.
- Chunk luôn bị chunk hoá lại lúc chạy (cần tokenizer 17 MB), dù Bản corpus gồm cả chunk; mã chunker hay tokenizer đổi thì ranh giới chunk đổi mà snapshot Qdrant vẫn theo bản cũ.

**Người dùng cuối** chịu hậu quả: có thể nhận provision đã hết hiệu lực hoặc đã bị sửa đổi mà không biết; hỏi bằng từ đời thường ("vượt đèn đỏ", "phạt nguội", "cà vẹt", "GPLX", "xe máy") không khớp chữ luật; câu hỏi ghép thiếu một vế (phạt ở Khoản 5, trừ điểm ở Khoản 16); và nếu hệ thống thiếu một thành phần thì họ không được báo.

## Solution

Dựng **một bộ truy hồi duy nhất** (một module sâu, giao diện nhỏ): nhận một truy vấn (một hoặc nhiều Câu hỏi con) và một cấu hình, trả Bằng chứng. Sản phẩm và harness đo gọi đúng bộ này; mỗi Biến thể của bảng ablation là một cấu hình có tên. Bằng chứng luôn đủ N chunk (Ngân sách bằng chứng, ADR-0018); các bước hiểu cấu trúc **thay chỗ** ứng viên điểm thấp nhất chứ không cộng thêm, tối đa nửa ngân sách. Một bước chỉ bật mặc định trong sản phẩm khi có bằng chứng tăng, đăng ký trước (ADR-0019); các bước vì đúng đắn (Ghi chú hiệu lực) được kiểm bằng test tất định.

Các bước, theo thứ tự chạy: Chuẩn hoá truy vấn → hybrid BM25 + dense (RRF) cho từng Câu hỏi con → rerank chỉ trên ứng viên hybrid → gộp các Câu hỏi con theo hạn mức → Tra theo địa chỉ (ghim lên đầu) → Hiệu lực (S3a) → Mở rộng tham chiếu (S2) → cắt đúng N. Dữ liệu lúc chạy đến từ artifact của Bản corpus (thêm tệp chunk sẵn sàng index), kiểm mã Bản corpus lúc khởi động, và không cần PG. Khi dense không dùng được, bộ truy hồi hạ cấp thay vì lỗi.

## User Stories

**Người dùng cuối (guest và tài khoản)**

1. Là người dùng cuối, tôi muốn câu hỏi có nêu "điểm a khoản 5 Điều 6 Nghị định 168/2024/NĐ-CP" nhận đúng provision đó trong bằng chứng, để câu trả lời bám đúng điều khoản tôi hỏi.
2. Là người dùng cuối, tôi muốn địa chỉ chỉ nêu mức Điều chỉ mang vào vài chunk liên quan nhất của Điều đó thay vì cả Điều, để các chunk khác trong bằng chứng không bị đẩy ra.
3. Là người dùng cuối, tôi muốn câu chỉ nêu tên văn bản ("Nghị định 168 quy định gì về nồng độ cồn") ưu tiên chunk của văn bản đó nhưng không bị nhồi cả văn bản, để kết quả không kém so với không nêu văn bản.
4. Là người dùng cuối, tôi muốn hỏi bằng từ đời thường ("vượt đèn đỏ", "phạt nguội", "cà vẹt", "bấm còi", "GPLX", "CSGT", "xe máy") vẫn nhận chunk đúng chữ luật, để tôi không cần biết thuật ngữ pháp lý.
5. Là người dùng cuối, tôi muốn "xe máy" khớp xe mô tô và xe gắn máy nhưng không khớp xe máy chuyên dùng, để mức phạt tôi nhận đúng loại xe.
6. Là người dùng cuối, tôi muốn câu hỏi ghép (phạt tiền kèm trừ điểm, hai hành vi) nhận đủ bằng chứng cho từng vế, để vế này không lấn mất chỗ của vế kia.
7. Là người dùng cuối, tôi muốn khi điều khoản tôi hỏi đã bị sửa đổi bởi văn bản khác trong corpus, quy định mới nằm ngay trước quy định cũ kèm ghi chú, để tôi không bị dẫn tới mức phạt đã hết hiệu lực.
8. Là người dùng cuối, tôi muốn khi điều tôi hỏi đã bị bãi bỏ, tôi được cho biết nó bị bãi bỏ bởi văn bản nào, để tôi không nhận câu "không có quy định" sai.
9. Là người dùng cuối, tôi muốn khi một quy định chỉ có hiệu lực từ ngày sau hôm nay, tôi thấy ngày đó, để tôi không áp dụng sớm.
10. Là người dùng cuối, tôi muốn câu hỏi không nêu địa chỉ nào không bị ảnh hưởng bởi bước tra theo địa chỉ, để câu hỏi thường không bị làm tệ đi.
11. Là người dùng cuối hỏi nhiều lượt, tôi muốn "còn điểm b thì sao?" được hiểu theo ngữ cảnh lượt trước, để tôi không phải nhắc lại địa chỉ.
12. Là người dùng cuối, tôi muốn khi hệ thống đang ở chế độ hạn chế (dense hỏng), tôi được báo rõ rằng kết quả có thể chưa đầy đủ, để tôi không hiểu thiếu kết quả là "không có quy định".
13. Là người dùng cuối, tôi muốn khi hai provision cùng cần cho câu trả lời và liên hệ bằng tham chiếu chéo (hành vi ở Khoản 5, trừ điểm ở Khoản 16), cả hai có mặt trong bằng chứng nếu bước mở rộng tham chiếu đã được chứng minh có ích, để câu trả lời không thiếu vế.

**Chủ dự án (tác giả đồ án)**

14. Là chủ dự án, tôi muốn một điểm vào truy hồi duy nhất dùng chung cho sản phẩm và harness đo, để số đo trong đồ án chính là số của sản phẩm.
15. Là chủ dự án, tôi muốn mỗi Biến thể trong bảng ablation là một cấu hình có tên, để thêm hoặc bớt một bước không phải sửa harness.
16. Là chủ dự án, tôi muốn mọi biến thể được so ở cùng ngân sách N chunk (ADR-0018), để RQ1 tách được "hiểu cấu trúc" khỏi "lấy nhiều chunk hơn".
17. Là chủ dự án, tôi muốn bằng chứng luôn đủ N chunk khi còn ứng viên và ô nào một bước không lấp được thì trả lại ứng viên kế tiếp, để danh sách không co lại âm thầm.
18. Là chủ dự án, tôi muốn các bước cấu trúc không chiếm quá nửa ngân sách, để hybrid vẫn là nền recall và không lặp lại lỗi nhồi của S1-first.
19. Là chủ dự án, tôi muốn quy tắc bật bước được đăng ký trước (ADR-0019), để sản phẩm không ship bước chưa có bằng chứng tăng và đồ án không điều chỉnh quy tắc sau khi thấy số.
20. Là chủ dự án, tôi muốn kết quả âm của một bước vẫn được báo cáo ở RQ1/RQ2 và bước đó chỉ tắt trong sản phẩm, để đồ án trung thực.
21. Là chủ dự án, tôi muốn mỗi chunk trong bằng chứng mang nhãn bước đã đề xuất và hạng, để quy kết quả về từng bước và biết bước nào kéo chunk vào.
22. Là chủ dự án, tôi muốn mọi kết quả đo và mọi trace ghi mã Bản corpus, tên Biến thể và mã băm cấu hình, để tái lập được (ADR-0009).
23. Là chủ dự án, tôi muốn việc chuyển logic từ script đo vào bộ truy hồi không đổi hành vi và được ghim bằng số đo cũ, để biết refactor không làm đổi số.
24. Là chủ dự án, tôi muốn mỗi sửa lỗi harness (ID `#pN`, rerank chấm text chunk, tách pool khỏi k, thống nhất đơn vị) là một thay đổi riêng có bảng số trước/sau, để biết mỗi sửa làm đổi gì.
25. Là chủ dự án, tôi muốn R1 (và R2 khi có trọng số) được đo lại trên text chunk và pool đúng, để kết luận RQ2 không dựa trên artefact của harness.
26. Là chủ dự án, tôi muốn bước mở rộng tham chiếu có bản tối thiểu mặc định tắt để chạy hàng S2 ở hybrid, và đóng băng thành kết quả âm nếu không có lợi, để RQ1 có số thật mà sản phẩm không gánh phức tạp.
27. Là chủ dự án, tôi muốn bảng chuẩn hoá truy vấn có nguồn cho từng dòng, có test kiểm cụm luật nằm nguyên văn trong Bản corpus, và tôi duyệt từng dòng, để không có đồng nghĩa tự bịa.
28. Là chủ dự án, tôi muốn trace ghi kết quả phân giải của tra theo địa chỉ và các câu có chữ giống địa chỉ mà parser không bắt được, để đo nhu cầu thật của "địa chỉ không kèm văn bản" thay vì đoán.
29. Là chủ dự án, tôi muốn dev set có tầng đời thường/0-hit và tầng câu ghép, để tune và chứng minh các bước nhắm tới có ý nghĩa.
30. Là chủ dự án, tôi muốn khi Bản corpus lệch giữa artifact, Qdrant và PG hệ thống từ chối chạy, để không trả trích dẫn sai địa chỉ mà không ai biết.
31. Là chủ dự án, tôi muốn thứ tự cắt khi trễ (R3, rồi S3b, rồi S2) được phản ánh trong cấu hình và ticket, để cắt mà không phá đường lõi.

**Nhà phát triển và agent triển khai**

32. Là nhà phát triển tầng answer, tôi muốn giao diện truy hồi nhận truy vấn (các phần, cờ lịch sử) và cấu hình rồi trả Bằng chứng, để tôi không biết các bước bên trong.
33. Là nhà phát triển tầng answer, tôi muốn bằng chứng có text nguyên văn của chunk, địa chỉ pháp lý hiển thị, trạng thái hiệu lực và `via` của từng chunk, để làm Kiểm tra trích dẫn và panel Trích dẫn.
34. Là nhà phát triển tầng answer, tôi muốn Ghi chú hiệu lực đi kèm bằng chứng dưới dạng dữ liệu có cấu trúc do code sinh (không do LLM), để generator và UI dùng và Kiểm tra trích dẫn kiểm được.
35. Là nhà phát triển, tôi muốn bằng chứng mang cờ chế độ hạn chế và vết từng bước, để tầng trên báo người dùng và ghi trace.
36. Là nhà phát triển, tôi muốn bộ truy hồi dựng một lần lúc khởi động, gọi đồng bộ, và mọi lần gọi GPU đi qua một khoá duy nhất bên trong, để backend một worker không tranh VRAM (ADR-0005).
37. Là nhà phát triển, tôi muốn bộ truy hồi không phụ thuộc PG lúc truy hồi (dữ liệu nạp từ artifact), để profile `cpu` đơn giản và test chạy được không cần dịch vụ.
38. Là nhà phát triển, tôi muốn cấu hình mặc định của sản phẩm chính là Biến thể đã qua quy tắc ADR-0019, để đổi mặc định phải kèm bằng chứng.
39. Là nhà phát triển, tôi muốn các test của bộ truy hồi chạy được trên Ubuntu không cần GPU hay Qdrant (fixture nhỏ, dense tắt), để vòng lặp phát triển nhanh.
40. Là nhà phát triển, tôi muốn test cần dense hoặc Bản corpus chốt được đánh dấu `integration` và tự skip khi thiếu extra hay dịch vụ, để không có test đỏ giả chỉ vì máy thiếu `qdrant-client`.
41. Là nhà phát triển, tôi muốn lỗi dữ liệu (thiếu artifact, mã Bản corpus lệch) báo to và rõ lúc khởi động thay vì trả kết quả sai.

**Người tự host**

42. Là người tự host, tôi muốn `make bootstrap` chỉ tải snapshot Qdrant, corpus jsonl và tệp chunk sẵn sàng index, để không phải tải hay dựng chỉ mục BM25.
43. Là người tự host, tôi muốn khởi động từ tệp chunk mất vài giây, để container sẵn sàng nhanh.
44. Là người tự host, tôi muốn profile `cpu` (không rerank) vẫn cho bằng chứng hybrid cùng các bước cấu trúc đã được bật, để bản mặc định dùng được.
45. Là người tự host, tôi muốn khi Qdrant hay mô hình nhúng chưa sẵn sàng hệ thống chạy ở chế độ hạn chế thay vì chết, để tôi vẫn hỏi được trong lúc xử lý sự cố.
46. Là người tự host, tôi muốn ranh giới chunk không đổi theo phiên bản code, để snapshot Qdrant tải về luôn khớp.

**Người chấm và người đọc báo cáo**

47. Là người chấm đồ án, tôi muốn bảng ablation có hàng S1, S2, S3a, S3b kèm khoảng tin cậy và tầng câu hỏi mà mỗi bước nhắm tới, để thấy bước nào có bằng chứng.
48. Là người chấm đồ án, tôi muốn biết rõ giới hạn (S3b không lọc theo nhãn cấu trúc, cỡ mẫu nhỏ, S2 chưa đo ở dense), để đánh giá công bằng.
49. Là người chấm đồ án, tôi muốn kết quả tái lập được từ Bản corpus, cấu hình và bộ câu hỏi, để kiểm lại.

**QA và agent kiểm độc lập**

50. Là QA, tôi muốn một fixture nhỏ gồm vài văn bản thật dạng trích (có provision bãi bỏ, provision bị sửa đổi có văn bản sửa đổi riêng, tham chiếu chéo, ID `#pN`, Điều tách theo loại xe), để kiểm hành vi từng bước mà không cần Bản corpus chốt.
51. Là QA, tôi muốn một test hồi quy cho địa chỉ trên văn bản có ID `#pN` (ca `devset-v1` qid 49), để lỗi này không quay lại.
52. Là QA, tôi muốn kịch bản kiểm "phạt kèm trừ điểm" (Khoản 5 điểm a và Khoản 16 điểm a của Điều 6 NĐ 168), để biết bằng chứng đủ hai vế khi các bước liên quan được bật.
53. Là QA, tôi muốn test parity chạy các cấu hình có tên trên Bản corpus chốt và so với số đo đã ghi, để bắt hồi quy khi refactor.
54. Là QA, tôi muốn test khởi động với mã Bản corpus lệch phải từ chối chạy, và test với dense tắt phải trả bằng chứng kèm cờ hạn chế.
55. Là QA, tôi muốn mọi giá trị khởi đầu (N, pool, trần các bước) nằm trong cấu hình và có test kiểm cấu hình mặc định không bật bước nào chưa được đăng ký, để mặc định không trôi.

## Implementation Decisions

**Điểm vào truy hồi**

- Một module sâu duy nhất, "bộ truy hồi", với giao diện nhỏ: nhận truy vấn và cấu hình, trả Bằng chứng. Không có đường ghép thứ hai cho harness hay sản phẩm.
- **Truy vấn:** câu thô của người dùng; một hoặc nhiều phần (Câu hỏi con), mỗi phần có câu độc lập (câu viết lại của analyzer, hoặc chính câu thô khi chưa có analyzer); cờ cho biết có lịch sử hội thoại. **Không có trường địa chỉ pháp lý** (ADR-0004, addendum): địa chỉ do code nhận diện.
- **Cấu hình:** mô tả một Biến thể: bước nào bật, tham số từng bước (độ sâu pool, hạn mức, trần), ngân sách N. Biến thể của bảng ablation (B0…S3b) là cấu hình có tên (dữ liệu, không phải nhánh code). Cấu hình có mã băm ổn định. Cấu hình mặc định của sản phẩm là Biến thể đã qua ADR-0019.
- **Bằng chứng:** danh sách có thứ tự đúng N chunk khi còn đủ ứng viên; mỗi chunk mang chunk ID, provision, địa chỉ pháp lý hiển thị, text nguyên văn, trạng thái hiệu lực và `via`, nhãn bước đã đề xuất (tra theo địa chỉ / BM25 / dense / hợp nhất / mở rộng tham chiếu / provision sửa đổi) và hạng; danh sách Ghi chú hiệu lực (không chiếm ô); cờ chế độ hạn chế; vết (kết quả từng bước, mã Bản corpus, mã băm cấu hình, kết quả phân giải của tra theo địa chỉ).
- **Vòng đời:** dựng một lần lúc khởi động (một worker, ADR-0005); gọi đồng bộ (API gọi qua threadpool); mọi lần gọi mô hình trên GPU (nhúng truy vấn, rerank) đi qua một khoá duy nhất bên trong. Bộ truy hồi không ghi PG và không truy vấn PG lúc truy hồi.

**Dữ liệu lúc chạy (ADR-0008, addendum artifact)**

- Bản corpus thêm artifact **chunk sẵn sàng index**: chunk đã áp trạng thái hiệu lực (loại chunk bãi bỏ, cắt dòng bãi bỏ một phần), mang mã Bản corpus, trạng thái và `via`. Nạp Qdrant, dựng BM25 và dựng bộ truy hồi đều từ tệp này; không chunk hoá lại lúc chạy; ID chunk khớp snapshot Qdrant theo cách dựng.
- Chỉ mục BM25 dựng lại lúc khởi động từ tệp chunk (không lưu pickle). Tokenizer của model nhúng không nằm trong artifact, tải cùng model, kiểm SHA.
- Khởi động so mã Bản corpus giữa artifact, payload Qdrant và PG; lệch thì từ chối chạy với thông báo nêu cả ba mã; có cờ dev cho phép bỏ qua. Dữ liệu provision, trạng thái, Quan hệ nạp từ artifact cùng Bản corpus. Nguồn **không truy cập được** (Qdrant hoặc PG tắt) khác với nguồn lệch mã: chỉ ghi cảnh báo và vết, không từ chối khởi động (Qdrant tắt thì vào chế độ hạn chế); chỉ lệch mã mới từ chối (chủ dự án chốt 08/10/2026).

**Ngân sách bằng chứng và phân bổ ô (ADR-0018)**

- N chunk cố định cho mọi biến thể; các bước cấu trúc thay chỗ ứng viên điểm thấp nhất, không cộng thêm; ô một bước không lấp được trả lại ứng viên kế tiếp nên danh sách luôn đủ N.
- Trần tổng của các bước cấu trúc là ⌊N/2⌋; ưu tiên S1 > S3a > S2; hybrid luôn giữ ít nhất nửa ngân sách. Giá trị khởi đầu (tune trên dev set, ADR-0009): N = 10; pool hybrid 20 mỗi nguồn; RRF k = 60 (đã đo không đáng tune); trần S1 = 4, S3a = 2, S2 = 3.
- Khử trùng theo chunk; một provision có thể có nhiều chunk, mỗi chunk một ô. Recall@k, MRR, nDCG@10 tính trên k chunk đầu của bằng chứng, đổi sang provision và khử trùng, với k ≤ N (ADR-0003, ADR-0013).

**Thứ tự các bước**

1. Chuẩn hoá truy vấn (nếu bật). 2. Hybrid BM25 + dense (RRF) cho từng Câu hỏi con. 3. Rerank (nếu profile có) chỉ trên ứng viên hybrid; pool rerank tách khỏi N và khỏi k của metric. 4. Gộp các Câu hỏi con theo hạn mức, khử trùng. 5. Các bước cấu trúc theo thứ tự ưu tiên: Tra theo địa chỉ (ghim lên đầu, gồm cả phần ưu tiên theo văn bản), Hiệu lực (S3a), Mở rộng tham chiếu (S2). 6. Cắt đúng N. Chunk do bước cấu trúc chọn không bị chấm lại bởi rerank; lý do: tiền đề của S1 là địa chỉ nêu rõ thắng độ tương đồng.

**Hybrid và rerank**

- Rerank chấm **text chunk** (thứ gửi cho mô hình), không chấm text dòng provision. Pool khởi đầu: R1 20, R2 10; chỉ ứng viên hybrid; profile không có reranker bỏ bước này. Sau khi sửa phải đo lại R1 (và R2 khi có trọng số).

**Tra theo địa chỉ (S1)**

- Địa chỉ do bộ phân tích bằng code nhận diện từ câu thô; chỉ khi câu thô không cho ứng viên và có lịch sử hội thoại mới parse thêm câu viết lại (ADR-0004, addendum).
- Địa chỉ phân giải về provision; chọn chunk: mức Điểm hoặc Khoản thì chunk chứa nó; mức Điều thì top-c chunk của nhánh theo điểm BM25 của câu hỏi (c nhỏ, khởi đầu 3), tổng S1 không quá trần. Chọn trong nhánh bằng BM25 (không dense) để chạy được cả profile `cpu` và ở chế độ hạn chế.
- Sửa lỗi ID mang hậu tố `#pN` để địa chỉ trên VBHN 58 và 51/2024 phân giải được.
- Địa chỉ trỏ tới provision đã bị bãi bỏ: không có chunk; sinh Ghi chú hiệu lực "đã bị bãi bỏ bởi …".
- Câu chỉ nêu văn bản: không sinh ứng viên; ưu tiên (phân hoạch ổn định) chunk thuộc văn bản đó trong danh sách hybrid, thực hiện sau rerank, không thêm chunk.
- Địa chỉ không kèm số hiệu: **không tra ở v1**; trace ghi `resolution` để đếm tần suất thật (ADR-0004, addendum). Hướng mở rộng đầu tiên: chỉ xét provision thuộc văn bản có tiêu đề "xử phạt" khi câu có từ khoá phạt hoặc trừ điểm.

**Hiệu lực (S3a) và Ghi chú hiệu lực**

- Dữ liệu trạng thái hiệu lực và provision sửa đổi/bãi bỏ lấy từ artifact provisions của cùng Bản corpus.
- Chunk ứng viên là provision bị sửa đổi **và** văn bản sửa đổi riêng nằm trong index: đặt chunk của provision sửa đổi ngay trước nó (tối đa 2 ô, trần S3a) kèm Ghi chú "đã bị sửa đổi bởi …". Chunk có `via` nằm ngay trong bản hợp nhất chứa nó: chỉ ghi chú (giả định chữ bản hợp nhất đã gồm nội dung sửa; ticket kiểm mẫu).
- Hiệu lực tương lai (chunk chỉ có hiệu lực từ ngày sau hôm nay): bảng ghi chú thủ công có nguồn trong git (khoảng 6 dòng ở Bản corpus chốt); chunk thuộc bảng kèm Ghi chú "có hiệu lực từ …".
- Ghi chú hiệu lực do code sinh, không chiếm ô trong N, đi kèm bằng chứng. S3a đo bằng test tất định, không bằng Recall (ADR-0019).

**Mở rộng tham chiếu (S2)**

- Bản tối thiểu, **mặc định tắt**: hạt giống = top-m (m = 2) sau gộp; theo cả cạnh ra và cạnh vào của Quan hệ tham chiếu; mỗi đích lấy top-1 chunk trong nhánh theo điểm BM25; tối đa e = 3 ô; luôn đủ N; bỏ qua đích bị bãi bỏ (không có chunk).
- Tune lưới nhỏ trên dev (m ∈ {1,2,3}, e ∈ {2,3,5}), chọn một cấu hình rồi chạy gold một lần. Nếu ở hybrid không có tăng có ý nghĩa ở lớp L3 thì đóng băng thành kết quả âm của RQ1, không tune thêm.

**Chuẩn hoá truy vấn (S3b)**

- Bảng tất định ánh xạ viết tắt hoặc từ đời thường sang cụm luật, **thêm** cụm luật vào cuối câu (giữ chữ gốc, không viết lại thành câu dài), áp cho BM25 và dense. Phạm vi: viết tắt (GPLX, CSGT…), 4 cụm 0-hit ("vượt đèn đỏ", "phạt nguội", "cà vẹt", "bấm còi"), từ loại xe đời thường.
- Mỗi dòng bảng ghi nguồn (ID provision chứa cụm luật), có test kiểm cụm luật xuất hiện nguyên văn trong Bản corpus, do chủ dự án duyệt từng dòng; bảng do ticket nghiên cứu đề xuất. Mặc định tắt; đo trên nhóm 0HIT và nhóm loại xe (ADR-0019).
- v1 không lọc hay ưu tiên theo nhãn loại phương tiện rút từ cấu trúc (ADR-0004, addendum).

**Câu hỏi con**

- Bộ truy hồi nhận 1..n phần; mỗi phần chạy bước 2–3 riêng; bước 4 gộp theo hạn mức mỗi phần và khử trùng trong cùng N; các bước cấu trúc áp trên danh sách đã gộp. Một phần chính là pipeline đơn lẻ nên số đo cũ giữ nguyên. Hạn mức tune trên dev set (cần tầng câu ghép, xem Further Notes).

**Chế độ hạn chế**

- Khi dense (Qdrant hoặc mô hình nhúng) không dùng được ở một lần gọi: hạ cấp xuống BM25 + Tra theo địa chỉ + S3a, bằng chứng mang cờ hạn chế, trace ghi lại. Cách báo người dùng và cách generator xử lý (không kết luận "không có quy định") thuộc chủ đề 2.

**Harness đo**

- Gọi bộ truy hồi bằng cấu hình có tên; giữ metric (Recall@5/10, MRR, nDCG@10, trúng theo nhánh ADR-0013, paired bootstrap), các cờ CLI hiện có và cache kết quả trung gian giữa các biến thể (nhúng và rerank là phần đắt). Mọi đầu ra in mã Bản corpus, tên biến thể và mã băm cấu hình.
- Thứ tự thực hiện: (1) chuyển logic **không đổi hành vi**, ghim bằng số đo đã ghi; (2) từng sửa lỗi và việc thống nhất đơn vị là một thay đổi riêng có bảng số trước/sau; (3) sau khi thống nhất đơn vị (k chunk đầu, khử trùng, B0…B2 cùng đơn vị), bộ số mới là baseline mới.

**Vết và bàn giao**

- Bộ truy hồi trả vết; tầng API ghi trace (chủ đề 3): mã Bản corpus, tên biến thể, mã băm cấu hình, `resolution` của tra theo địa chỉ, câu có chữ giống địa chỉ mà parser không bắt được, cờ chế độ hạn chế, độ trễ từng bước.

## Testing Decisions

**Một test tốt** chỉ kiểm hành vi bên ngoài trên fixture trích từ dữ liệu thật hoặc trên Bản corpus chốt; không kiểm chi tiết cài đặt (không test từng hàm gộp, hàm phân hoạch, hàm chọn trong nhánh). Bài học đã ghi (`MEMORY.md`): test xanh không chứng minh đúng, nên mọi bước phải chạy thêm trên dữ liệu thật và đọc output. Không viết code production chỉ để phục vụ test; chế độ hạn chế (dense tắt) là tính năng sản phẩm đồng thời là cách chạy test không cần GPU.

**Một seam ở mức cao nhất** (chủ dự án xác nhận 08/10/2026): **giao diện của bộ truy hồi** (truy vấn + cấu hình → Bằng chứng). Chỉ phần ngoài nặng (mô hình nhúng, Qdrant, reranker) được thay bằng bản giả; logic bên trong luôn chạy thật, và không có test riêng cho từng bước bên trong. Chạy ở hai cỡ dữ liệu:

1. **Fixture nhỏ, dense tắt** (chạy được trên Ubuntu và CI): vài văn bản trích dạng artifact thật. Kiểm:
   - bằng chứng đúng N chunk khi đủ ứng viên; ô bước không lấp được trả lại ứng viên kế tiếp; tổng bước cấu trúc ≤ ⌊N/2⌋; hybrid giữ ≥ nửa;
   - S1: địa chỉ có văn bản cho chunk của nhánh với số chunk ≤ trần; mức Điều chọn theo điểm BM25 chứ không lấy cả Điều; địa chỉ trên văn bản ID `#pN` phân giải được (hồi quy qid 49); địa chỉ không kèm số hiệu không sinh ứng viên; câu chỉ nêu văn bản không thêm chunk, chỉ ưu tiên; câu không có địa chỉ không đổi so với baseline;
   - S3a: chunk bị sửa đổi có văn bản sửa đổi riêng thì chunk sửa đổi nằm ngay trước + Ghi chú; chunk có `via` nằm trong bản hợp nhất chỉ có Ghi chú; địa chỉ trỏ provision bị bãi bỏ chỉ có Ghi chú, không chunk; chunk thuộc bảng hiệu lực tương lai có Ghi chú ngày; Ghi chú không chiếm ô;
   - S2: mặc định không làm gì; khi bật, đúng m, c, e, hướng cạnh, bỏ đích bị bãi bỏ, luôn đủ N;
   - Chuẩn hoá truy vấn: mặc định tắt; khi bật, nối đúng cụm luật vào cuối câu, giữ chữ gốc; test bảng: mỗi dòng có nguồn và cụm luật xuất hiện nguyên văn trong corpus;
   - Câu hỏi con: hạn mức, khử trùng, một phần cho kết quả như truy vấn đơn;
   - chế độ hạn chế: dense tắt thì bằng chứng có cờ hạn chế, không ném lỗi;
   - khởi động: mã Bản corpus lệch thì từ chối chạy với thông báo nêu ba mã; cờ dev cho phép;
   - cấu hình: mã băm ổn định giữa các lần chạy; cấu hình mặc định không bật bước nào chưa được đăng ký; biến thể có tên cho đúng danh sách bước.
2. **Bản corpus chốt.** Chỉ test cần dense, rerank hoặc Qdrant mới đánh dấu `integration` (chạy trên Arch, tự skip khi thiếu extra hoặc dịch vụ); test dense-tắt trên Bản corpus chốt không đánh dấu và chạy được nhắm đích trên Ubuntu (chủ dự án chốt 08/10/2026). Gồm: test parity (các cấu hình có tên tái hiện số đo đã ghi trước khi đổi đơn vị: dev set hợp nhất, auto-boost R@5 .6220 / MRR .5780 / nDCG@10 .5995; B2 R@5 .2992 / MRR .1994 / nDCG@10 .2430), test với dense bật, kịch bản "phạt kèm trừ điểm" (Khoản 5 điểm a và Khoản 16 điểm a của Điều 6 NĐ 168) với S2 hoặc S1 bật, và đo lại R1 sau khi sửa.

**Các test hiện có giữ nguyên** (không sửa để cho qua): bộ test tra theo địa chỉ (13 câu gold nháp thật, thứ tự lý do, địa chỉ không tồn tại trả rỗng, câu chỉ nêu văn bản không ứng viên), bộ test harness (metric, paired bootstrap, RRF, smoke CLI), bộ test chunk (bất biến, tracer BM25, áp trạng thái), bộ test nhúng/Qdrant (integration). Test smoke CLI của biến thể `s1` (`test_cli_variant_s1_chay_tren_corpus_chot`, một trong hai test đỏ ở HANDOFF §5) đi qua `b2s1` → dense → `qdrant-client` nên đỏ giả trên máy không có extra `embed` (pi báo 08/10/2026; nguyên nhân `ImportError` cũ đã hết từ commit ead1dca), còn test smoke b0 chỉ cần BM25 nên xanh; test `s1` phải được đánh dấu `integration`/skip khi thiếu extra `embed` để không đỏ giả trên máy không GPU; theo quy tắc kho, dùng skill `test-audit` trước khi sửa test.

**Tiền lệ:** fixture dạng trích từ artifact thật và marker `integration`/`pg` đã dùng ở P1; test tra theo địa chỉ chạy trên gold nháp thật; test harness có chạy CLI trên Bản corpus chốt.

## Out of Scope

- Analyzer, generator, Kiểm tra trích dẫn, khuôn câu trả lời, thông báo chế độ hạn chế cho người dùng, lớp kiểm tra loại xe bằng nhãn cấu trúc, câu cố định về thời điểm áp dụng (chủ đề 2).
- DB ứng dụng (tài khoản, hội thoại, trace, feedback), API/SSE, auth, rate limit, UI, admin (chủ đề 3); cách ghi trace chỉ được liệt kê ở phần bàn giao.
- Đóng gói profile compose, CI, `make bootstrap` ngoài việc đổi bộ artifact (P5).
- Fine-tune reranker R3; lấy trọng số checkpoint-4500 (R2); duyệt gold set 100 câu.
- Trục trần chunk 1024 (phải mint Bản corpus mới, so theo token); tra theo địa chỉ không kèm số hiệu; nhãn cấu trúc loại phương tiện trong retrieval; chấm điểm trong nhánh bằng dense.
- Trang lược đồ quan hệ văn bản cho người dùng (sau v1); quản lý phiên bản đầy đủ theo provision (ADR-0002); index node `annex` thô.
- Sửa câu RQ1 trong `PLAN.md` (đang chờ chủ dự án quyết).

## Further Notes

- **Gợi ý tách ticket** (`/to-tickets` sẽ chốt, đánh số và khai báo blocking): (A) tệp chunk sẵn sàng index + kiểm mã Bản corpus lúc khởi động + addendum ADR-0008; (B) trích bộ truy hồi vào `src/` không đổi hành vi, ghim bằng số cũ, biến thể = cấu hình có tên, bằng chứng có nhãn bước và hạng; (C) các sửa lỗi harness từng cái một có số trước/sau (ID `#pN` kèm hồi quy, rerank chấm text chunk và tách pool, thống nhất đơn vị N chunk và khử trùng, lặt vặt: help `--s1-mode`, kiểu trả về của `s1_rankings`, rerank nạp model hai lần) rồi đo lại R1; (D) S1 mức chunk và đo lại dưới N; (E) S3a và Ghi chú hiệu lực + bảng hiệu lực tương lai + kiểm mẫu bản hợp nhất; (F) S2 tối thiểu và đo ở hybrid; (G) ticket nghiên cứu bảng chuẩn hoá truy vấn (subagent haiku/high theo `CLAUDE.md`, chủ dự án duyệt từng dòng) rồi bước chuẩn hoá và đo; (H) Câu hỏi con + hạn mức; (I) chế độ hạn chế; (J) các tầng dev set: đời thường/0-hit và câu ghép (lọc gần trùng gold theo ADR-0009). Ticket nặng (nhúng, Qdrant, rerank, đo hybrid, parity) chạy trên Arch, phần còn lại viết và test nhẹ được trên Ubuntu. **Đã chốt (08/10/2026) thành 18 ticket trong `issues/` (01–18; xem từng ticket để biết blocking); bản A–J ở trên chỉ còn là gợi ý ban đầu.**
- **Số đo sơ bộ làm căn cứ (08/10/2026, chưa phải kết quả đồ án):** tra theo địa chỉ trên dev set hợp nhất: auto-boost R@5 .6220 so với B2 .2992. S2 (BM25, 189 câu gold nháp + dev): +0,3 đến +3,2 điểm Recall@10 nếu bù đủ N, khoảng tin cậy chứa 0; bản "tối đa N" âm trên gold nháp; cần khoảng 800 câu để thấy +3 điểm có ý nghĩa; chưa đo dense. Nhãn loại xe từ tiêu đề phủ 26,3% chunk, chỉ 5/100 câu gold nháp nêu loại xe đúng chữ luật và 15 câu dùng từ đời thường. Ở chunk bi_sua_doi (418): 209 có văn bản sửa đổi riêng trong index, 209 có `via` nằm trong bản hợp nhất; 38 provision bãi bỏ; 6 dòng hiệu lực 2027–2029 mà trạng thái vẫn còn hiệu lực. 0/241 câu đánh giá nêu địa chỉ không kèm số hiệu. Dựng lại BM25 khoảng 5,6 s và 524 MB RAM (đã gồm chunk hoá).
- **Rủi ro và điều chưa biết:** (1) giả định "bản hợp nhất đã gồm nội dung sửa" (209 chunk) chưa đối chiếu từng chữ; (2) trích danh sách điểm trong tham chiếu ("điểm b c") có thể còn thiếu cạnh (HANDOFF §6.8), nên trần S2 có thể bị đánh giá thấp; (3) cỡ mẫu nhỏ: tầng nhắm tới của S1 chỉ 13 câu gold nháp, nhóm 0-hit 10 câu, nên cần mở rộng dev set đúng tầng chứ không nới quy tắc ADR-0019; (4) đo S2 và R1 ở dense/hybrid chưa có; (5) gold set vẫn là bản nháp chờ duyệt; (6) bảng chuẩn hoá có rủi ro ngữ nghĩa pháp lý (ví dụ xe đạp điện thuộc loại xe nào) nên mọi dòng phải có nguồn và do chủ dự án duyệt (`MEMORY.md`).
- **Mâu thuẫn tài liệu đã xử lý hoặc chờ quyết:** ADR-0004 đã có addendum (địa chỉ do code; không nhãn loại xe cấu trúc; địa chỉ không kèm số hiệu; chuẩn hoá truy vấn); ADR-0008 addendum artifact; `PLAN.md` đã tách S3a/S3b và thứ tự cắt; câu RQ1 trong `PLAN.md` còn ghi "lọc … loại phương tiện", chờ chủ dự án quyết.
- **Bàn giao chủ đề 2:** analyzer không có trường địa chỉ; Bằng chứng gồm chunk cùng Ghi chú hiệu lực; Câu hỏi con; thông báo chế độ hạn chế do UI render và không dùng câu "không tìm thấy căn cứ"; có dùng nhãn loại xe làm lớp kiểm tra trích dẫn (đúng số nhưng sai loại xe) hay không; câu cố định về thời điểm áp dụng từ ngày hiệu lực văn bản được trích. **Bàn giao chủ đề 3:** các trường trace nêu trên; bộ artifact mới trong `make bootstrap`.
- Quy trình commit theo `HANDOFF.md` §8 (pathspec, không agent nào push).
