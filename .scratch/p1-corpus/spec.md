# Spec: Đường ống corpus → chunk → quan hệ → index (phần P1 còn lại)

**Status:** done (P1 đóng 08/10/2026, xem HANDOFF §1 và §3; ticket 22 còn backlog)

Thuật ngữ dùng đúng `CONTEXT.md` (Văn bản, Số hiệu, VBHN, Provision, Địa chỉ pháp lý, Lời dẫn, Quan hệ, Tham chiếu chéo, Provision sửa đổi, Chunk, Bản corpus, Bằng chứng, Trích dẫn, Kiểm tra trích dẫn, Gold provision). Quyết định nền: ADR-0001/0002/0003/0004/0005/0009/0010/0012/0013/0014/0015 và đặc biệt **ADR-0016 (chunk)** và **ADR-0017 (làm sạch)**. Chủ dự án đặt nặng **làm sạch corpus** và **chunking**: chúng quyết định cả hệ thống RAG đúng hay sai, nên cổng kiểm chứng của hai việc này là điều kiện nghiệm thu, không phải phần phụ.

## Problem Statement

Chủ dự án đã có parser tách văn bản thành provision cho 19 đơn vị index (ticket P1-01…08), nhưng chưa có gì để đo được baseline ở P2: chưa có chunker, chưa có Quan hệ, chưa có artifact corpus ổn định, chưa có index BM25/Qdrant, chưa nạp PG. Quan trọng hơn, khi đo thử trên dữ liệu thật (07/10/2026, 15 văn bản HTML thuộc phạm vi index) tôi thấy nếu nối thẳng parser hiện tại với một chunker thì chunk sẽ sai âm thầm:

- footer vbpl ("CƠ SỞ DỮ LIỆU QUỐC GIA VỀ PHÁP LUẬT / Đơn vị chủ quản: / Bộ Tư pháp") dính vào provision cuối của 12 văn bản;
- tiêu đề Chương/Mục bị xếp thành node `preamble`, nên không dùng được làm ngữ cảnh;
- đoạn không đánh số giữa hoặc sau các Điểm, và bảng, bị gắn vào Khoản/Điều thay vì provision chứa chúng;
- mức phạt nằm ở Lời dẫn của Khoản, còn Điểm chỉ mô tả hành vi, nên chunk Điểm không mang Lời dẫn sẽ mất con số pháp lý và làm Kiểm tra trích dẫn vô nghĩa;
- 60 đoạn nội dung giống hệt nhau nằm dưới 166 provision của NĐ 168 (ô tô, xe mô tô, …), chỉ tiêu đề Điều phân biệt loại phương tiện.

Một hệ thống trả lời pháp luật mà chunk sai, hoặc mất chữ, hoặc mất con số, là hệ thống trích dẫn sai. Người dùng cuối không tự phát hiện được.

## Solution

Dựng một đường ống tất định, có kiểm chứng ở từng bước:

1. **Parser làm sạch** ở biên (ADR-0017): bỏ nhiễu bằng luật khớp nguyên dòng, gắn đúng tiêu đề Chương/Mục, gắn đúng đoạn nối và bảng vào provision chứa chúng, ghi nhật ký mọi thứ đã bỏ.
2. **Artifact corpus** `documents.jsonl`, `provisions.jsonl`, `relations.jsonl` dựng từ một registry đơn vị index, được commit, kèm mã Bản corpus.
3. **Chunker** thuần (ADR-0016): phân hoạch theo cây provision, mang Lời dẫn cha, trần 512 token.
4. **Quan hệ**: Tham chiếu chéo (có chiều ngược, danh sách tách thành đích nguyên tử) và sửa đổi/bổ sung/thay thế/bãi bỏ ở mức provision, để áp trạng thái hiệu lực theo ADR-0002 addendum.
5. **Index**: BM25 tự viết (ADR-0014) trên chunk, vector Qdrant, và nạp PG cho corpus có cấu trúc.

Chủ dự án không phải đọc cả corpus: các cổng tự động (không mất chữ, đối chiếu hai nguồn, nhật ký làm sạch, chạy đủ 19 đơn vị trên Arch, đọc mẫu có hệ thống) báo những chỗ bất thường để người xem.

## User Stories

**Làm sạch và parser (chủ dự án, QA, agent)**

1. Là chủ dự án, tôi muốn footer vbpl không bao giờ nằm trong provision, để chunk của Điều cuối ("Trách nhiệm thi hành") không chứa "Đơn vị chủ quản: Bộ Tư pháp".
2. Là QA, tôi muốn mỗi dòng bị bỏ khớp nguyên văn một mẫu trong danh sách cho phép và đúng vị trí, để một điều khoản thật có chữ "cơ sở dữ liệu quốc gia" không bị xoá nhầm.
3. Là QA, tôi muốn có nhật ký làm sạch theo văn bản (mẫu, vị trí, số lượng), để kiểm tra không có dòng nào biến mất mà không giải thích được.
4. Là chủ dự án, tôi muốn tiêu đề Chương và Mục được gắn vào node Chương/Mục tương ứng, để mỗi provision biết mình thuộc Chương/Mục nào (làm metadata chunk).
5. Là agent, tôi muốn đoạn không đánh số giữa các Điểm gắn vào Điểm đứng trước, để chunk Điểm trọn câu.
6. Là agent, tôi muốn đoạn sau Điểm cuối gắn vào Điểm khi đoạn trước kết thúc bằng ":" và gắn vào Khoản khi không, để câu kết áp dụng cho mọi Điểm không bị dính nhầm một Điểm.
7. Là agent, tôi muốn bảng gắn vào provision sâu nhất đang mở, để bảng không bị tách khỏi Khoản chứa nó (ví dụ bảng giờ học trong 14/2025/TT-BXD).
8. Là chủ dự án, tôi muốn ID provision không đổi sau khi làm sạch, để gold set (ADR-0012) không gãy.
9. Là chủ dự án, tôi muốn chữ pháp lý được giữ nguyên văn, chỉ sửa qua errata đã đối chiếu nguồn chính thống, để Kiểm tra trích dẫn còn giá trị.
10. Là chủ dự án, tôi muốn một bản markdown sinh ra từ `provisions.jsonl` (mỗi văn bản một file, mỗi provision một mục có ID), để tôi đọc bằng mắt khi cần mà không phải đọc JSON.
11. Là QA, tôi muốn bản markdown không phải bản chuẩn và không commit, để chỉ có một nguồn sự thật.
12. Là QA, tôi muốn parse cả HTML vbpl lẫn PDF Công báo của cùng một văn bản và so từng provision theo ID cho 11 văn bản có đủ hai nguồn (168, 336, 184, 236, 238, 94, 105/2026, 12/2025, 13/2025, 65/2024, 72/2024), để lỗi parser lộ ra mà không cần ai đọc tay.
13. Là QA, tôi muốn mọi khác biệt về con số pháp lý giữa hai nguồn phải được giải thích trong manifest, để không có con số sai lọt qua.
14. Là QA, tôi muốn các đơn vị chỉ có PDF (49, 55, 58, 65, 74, 27, 29, 47, 36-BYT, 51) được kiểm mẫu trang đối chiếu ảnh, để lớp text hỏng (OCR không dấu) không lọt vào corpus.
15. Là chủ dự án, tôi muốn chạy đủ 19 đơn vị trên máy Arch và có báo cáo đính vào ticket, vì máy Ubuntu không được chạy việc nặng.
16. Là QA, tôi muốn agent đọc bản markdown đã sinh và báo mảnh rời, Điểm tách sai, header sót, để tôi chỉ xem những chỗ được báo.

**Registry và artifact corpus**

17. Là chủ dự án, tôi muốn một registry đơn vị index dạng TOML máy đọc được (đơn vị → nguồn → parser → số hiệu → loại → ngày → hiệu lực → index hay chỉ lưu), để không còn parse ngược từ markdown.
18. Là QA, tôi muốn một test đối chiếu registry với dấu ✅ trong `candidates.md` và với danh sách file nguồn, để registry lệch thì test đỏ.
19. Là agent, tôi muốn một đơn vị gồm nhiều văn bản nguồn kèm bộ lọc theo Điều, để biểu diễn đúng 184/2025 (chỉ các Điều sửa đổi 151/2024) và 13/2025 (chỉ các Điều nhắm vào văn bản trong corpus).
20. Là chủ dự án, tôi muốn đơn vị 13, 16, 17 (14, 18, 19-VBHN-BCA không có file VBHN) được dựng từ văn bản gốc 65/2024, 72/2024, 73/2024 cộng 13/2025, để corpus phản ánh đúng nguồn tải được.
21. Là chủ dự án, tôi muốn nhãn văn bản của VBHN ghi số hiệu gốc kèm số hiệu VBHN và ngày (ví dụ "Luật 36/2024/QH15 (VBHN 55/VBHN-VPQH, 23/03/2026)"), vì người dùng gọi theo số gốc (ADR-0002).
22. Là QA, tôi muốn `documents.jsonl`, `provisions.jsonl`, `relations.jsonl` được commit cùng manifest SHA256 của file nguồn, để diff của chúng bắt được ID đổi (ADR-0012) và Bản corpus tái lập được (ADR-0009).
23. Là chủ dự án, tôi muốn mã Bản corpus (ngày build và commit) có trong mọi artifact, để kết quả đo gắn với đúng một Bản corpus.

**Chunking (ADR-0016)**

24. Là người nghiên cứu, tôi muốn chunk là phân hoạch theo cây provision, chỉ đi xuống Khoản rồi Điểm khi vượt trần, để mỗi chunk sinh từ đúng một provision (ADR-0003, ADR-0013).
25. Là người dùng chatbot, tôi muốn chunk Điểm mang Lời dẫn của Khoản chứa nó, để mức phạt và hành vi nằm cùng một chunk và Trích dẫn kiểm được.
26. Là người dùng chatbot, tôi muốn tiêu đề Điều có trong header của chunk, để câu hỏi về xe ô tô và xe mô tô được phân biệt.
27. Là người nghiên cứu, tôi muốn trần 512 token đo bằng tokenizer thật của model nhúng, tính cả header, và một lá không tách được được vượt tới 768, để không cắt cụt thầm lặng khi nhúng.
28. Là agent, tôi muốn `max_len` của embed và rerank bằng 1024, để chunk lớn nhất vẫn nằm trọn trong model.
29. Là người nghiên cứu, tôi muốn tiêu đề Chương/Mục là metadata chứ không nằm trong chữ để embed và BM25 mặc định, để header không lấn át phần thân (35% so với 17% chunk bị header chiếm hơn hai lần).
30. Là QA, tôi muốn đoạn kết của Khoản thành chunk `Khoản#tail` mang Lời dẫn của Khoản, để câu "Trường hợp …" áp dụng cho mọi Điểm không bị dính vào một Điểm.
31. Là agent, tôi muốn lá vượt trần (chủ yếu Provision sửa đổi trích nguyên một Điều mới) được tách theo ranh giới khoản được trích dẫn rồi theo câu, với ID `provision~n`, để vẫn không mất chữ.
32. Là QA, tôi muốn chunk của Provision sửa đổi giữ provision của nó là chính provision sửa đổi, để ADR-0012 và ADR-0013 vẫn đúng.
33. Là chủ dự án, tôi muốn footnote VBHN ở metadata và không vào chữ chunk, để lịch sử sửa đổi không làm nhiễu truy hồi.
34. Là chủ dự án, tôi muốn node `annex` thô không được index (QCVN, mẫu biểu), để v1 không bị chậm vì 1733 node.
35. Là người dùng chatbot, tôi muốn `annex_extracted` có `auto_check: pass` là chunk riêng gắn provision cha, kèm nhãn "bảng trích bằng model", để bảng tốc độ và khung chương trình tập huấn trả lời được mà không giả làm nguyên văn (ADR-0015).
36. Là QA, tôi muốn chunk của provision giữ bảng từ text layer nguyên văn, để Kiểm tra trích dẫn chỉ chạy trên chữ gốc.
37. Là QA, tôi muốn bất biến "không mất chữ, không lặp phần thân" chạy trên mọi đơn vị, để chunker không âm thầm làm rơi một Điểm.
38. Là QA, tôi muốn kiểm mọi con số pháp lý của provision xuất hiện trong ít nhất một chunk của provision đó, để Kiểm tra trích dẫn khả thi.
39. Là QA, tôi muốn kiểm không chunk nào vượt `max_len`, không chunk nào chứa footer, và ID chunk duy nhất, để bắt lỗi sớm.
40. Là QA, tôi muốn test snapshot trên file thật cho vài provision đã biết (Điều 6 Khoản 1 và Khoản 16 NĐ 168; một chỉ thị sửa đổi của 238/2026), để lỗi chunk lộ ra bằng mắt.
41. Là người nghiên cứu, tôi muốn trần, header và việc có Chương/Mục là tham số cấu hình, để tune ở ngân sách token bằng chứng cố định trên dev set (ADR-0009).
42. Là chủ dự án, tôi muốn mỗi chunk mang id Khoản cha, để bước gom bằng chứng sau này gộp được các Điểm anh em mà không tính lại cây.

**Quan hệ và trạng thái hiệu lực (ADR-0002 addendum)**

43. Là người nghiên cứu, tôi muốn Tham chiếu chéo tương đối ("khoản 1", "điểm b" không nêu Điều) phân giải theo vị trí hiện tại, để mở rộng bằng chứng (S2) có đích thật.
44. Là người nghiên cứu, tôi muốn "… này" phân giải sang cùng văn bản, số hiệu nêu rõ tra trong corpus, tên thường gọi tra bảng viết tay (ánh xạ sang VBHN hiện hành), để phần lớn tham chiếu có đích.
45. Là QA, tôi muốn tham chiếu trỏ ra ngoài corpus (ví dụ Luật Xử lý vi phạm hành chính) vẫn được ghi với `target_id = null` và đoạn text gốc, để đo bỏ sót và không dùng nó để mở rộng bằng chứng.
46. Là người nghiên cứu, tôi muốn danh sách và khoảng ("điểm a, b, c khoản 1", "từ điểm a đến e") tách thành từng đích nguyên tử, để câu hỏi hai vế (phạt và trừ điểm) tìm được cả hai provision.
47. Là người nghiên cứu, tôi muốn Quan hệ có chiều ngược dựng khi nạp, để từ một hành vi vi phạm tìm được Điểm trừ điểm (như `Điều6.Khoản16.Điểmb`) tham chiếu tới nó.
48. Là QA, tôi muốn tham chiếu nằm trong nội dung trích dẫn của văn bản sửa đổi phân giải theo provision bị sửa, không theo văn bản sửa đổi, để "khoản 2 Điều này" trỏ đúng.
49. Là chủ dự án, tôi muốn các chỉ thị sửa đổi/bổ sung/thay thế/bãi bỏ thành Quan hệ ở mức provision, ghép địa chỉ từ tiêu đề Điều và chỉ thị (như "Điều 1. … khoản 3 Điều 3" cộng "điểm i"), để áp trạng thái hiệu lực.
50. Là chủ dự án, tôi muốn provision bị bãi bỏ không được index, và provision bị sửa đổi/thay thế vẫn được index nhưng gắn Quan hệ tới provision mới, để chatbot không trích dẫn mức phạt đã hết hiệu lực (168 với 238/2026, 151 với 184/2025 và 236/2026, 65/2024 với 105/2026, 79/2024 với 37/2026).
51. Là QA, tôi muốn Quan hệ cấp văn bản (VBHN và gốc, hướng dẫn) lấy từ registry chứ không trích từ text, để khỏi đoán.
52. Là QA, tôi muốn chấm mẫu 100 Quan hệ phân tầng theo cách phân giải với ngưỡng đúng ≥ 95% cho loại đã phân giải, kèm danh sách tham chiếu "tại điều/khoản…" không sinh Quan hệ, để đo cả độ chính xác lẫn bỏ sót.

**Index và nạp dữ liệu (ADR-0005, ADR-0014)**

53. Là người nghiên cứu, tôi muốn index BM25 dựng từ chunk bằng BM25 tự viết và tokenizer pháp lý hiện có, để B0 chạy được không cần PG hay Qdrant.
54. Là người nghiên cứu, tôi muốn vector Qdrant của chunk (một collection, cosine, 1024 chiều) với điểm id ổn định sinh từ ID chunk và payload gồm provision, văn bản, loại, trạng thái, để B1 và B2 chạy được và nạp lại không tạo bản trùng.
55. Là chủ dự án, tôi muốn nạp PG corpus có cấu trúc (văn bản, provision, Quan hệ) bằng SQL migration thường, chưa dùng ORM cho tới P4, để P4 hiện nguyên văn provision trên UI.
56. Là chủ dự án, tôi muốn việc nạp PG không chặn P2, để đường đo baseline (BM25, Qdrant) đi trước.
57. Là chủ dự án, tôi muốn các bước nặng (parse đủ 19 đơn vị, nhúng) chỉ chạy trên Arch, còn agent trên Ubuntu viết code và test bằng fixture nhỏ, để không vi phạm AGENTS.md.

## Implementation Decisions

**Đường ống và artifact**

- Thứ tự: file nguồn → parser (làm sạch) → `documents.jsonl`, `provisions.jsonl`, `relations.jsonl` (commit) → chunker → index. `chunks.jsonl`, index BM25 và snapshot Qdrant là sản phẩm dựng được, không commit; chúng dựng tất định từ ba file trên cộng cấu hình chunker.
- Mọi artifact mang mã Bản corpus (ngày build và git commit).
- Quy ước ID chunk: `provision_id`; chunk đoạn kết là `Khoản#tail`; chunk của lá bị tách phần là `provision~n`. `provision_id` của chunk luôn có trong `provisions.jsonl`.

**Parser và làm sạch (ADR-0017)**

- Sửa ở gốc `classify_text_blocks` (dùng chung HTML và PDF), không vá trong chunker. ID không đổi; trường `parent` của node `content` và `table` đổi nghĩa thành provision sâu nhất chứa nó.
- Footer vbpl chỉ được bỏ khi khớp nguyên dòng và đứng cuối văn bản; nhật ký làm sạch là danh sách cho phép.
- Đoạn nối gắn theo vị trí và nhìn trước (xem user story 5, 6). Tiêu đề Chương/Mục gắn vào node Chương/Mục.
- Chỉ bỏ nhiễu, không sửa chữ pháp lý; không làm sạch bằng LLM hay regex quét text phẳng.
- Nhiễu riêng của PDF Công báo xử lý trong parser PDF, vẫn theo cùng nguyên tắc.

**Registry và dựng corpus**

- Registry TOML do người duy trì: một đơn vị gồm nhiều văn bản nguồn kèm bộ lọc theo Điều, loại, ngày, hiệu lực, cờ index/lưu, và Quan hệ cấp văn bản. `doc_id` theo quy ước hiện có (VBHN kèm ngày, hậu tố `#p` cho PDF nhiều phần, ADR-0002).
- Test đối chiếu registry với `candidates.md` (dấu ✅) và với file nguồn. Ghi rõ đơn vị 13, 16, 17 dựng từ văn bản gốc cộng 13/2025.
- `documents.jsonl`: số hiệu, loại, tên, ngày ban hành, ngày hiệu lực, trạng thái, nhãn hiển thị (VBHN ghi số hiệu gốc), cờ index.
- `provisions.jsonl`: ID, văn bản, kind, địa chỉ, cha, thứ tự, text, tiêu đề Chương/Mục, footnote (metadata).
- Đối chiếu hai nguồn HTML/PDF cho 11 văn bản; nếu parser PDF không phù hợp với PDF của văn bản sửa đổi/Thông tư thường thì hạ cổng thành so sánh cấp Điều/Khoản/Điểm (số lượng, số hiệu, con số), không dừng cả ticket.

**Chunker (ADR-0016)**

- Hàm thuần: danh sách provision đã làm sạch (kèm tiêu đề văn bản và cấu hình) → danh sách chunk. Tokenizer của `AITeamVN/Vietnamese_Embedding`, đọc bằng thư viện `tokenizers` (nhẹ, không cần torch); ghim hash file tokenizer.
- Quy tắc: phân hoạch, trần 512 (lá tới 768), `max_len` 1024, header = nhãn văn bản + tiêu đề Điều + Lời dẫn các cha, Chương/Mục là metadata, tách lá vượt trần theo khoản được trích dẫn rồi theo câu, chunk `#tail`, `annex_extracted` là chunk riêng, footnote ở metadata, annex thô không index.
- Chunk metadata: `provision_id`, `doc_id`, kind, số token, id Khoản cha, `part`, tiêu đề Chương/Mục.
- Độc lập với `relations.jsonl`. Trạng thái bãi bỏ và phạm vi sửa đổi áp ở bước dựng index.

**Quan hệ (ADR-0004: tất định, không dùng LLM)**

- Mỗi dòng gồm: loại (tham chiếu, sửa đổi, bổ sung, thay thế, bãi bỏ), provision nguồn, vị trí đoạn trong text nguồn, `target_id` hoặc `null`, văn bản đích, đoạn text gốc, và cách phân giải (tương đối, cùng văn bản, tường minh, tên thường gọi, không phân giải được). Danh sách và khoảng tách thành đích nguyên tử. Chiều ngược dựng khi nạp, không lưu thêm.
- Phân giải tên thường gọi dùng chung bảng viết tay trong git với ADR-0004 (ánh xạ sang văn bản hiện hành, ví dụ Luật Trật tự, an toàn giao thông đường bộ → 36/2024/QH15 → 55/VBHN-VPQH).
- Tham chiếu trong nội dung trích dẫn của văn bản sửa đổi phân giải theo provision bị sửa.
- Trạng thái hiệu lực theo ADR-0002 addendum, áp ở bước dựng index.

**Index và lưu trữ (ADR-0005, ADR-0014)**

- BM25: tự viết thuần stdlib, nhận token từ tokenizer pháp lý đã có (ADR-0014).
- Qdrant: một collection cosine, 1024 chiều (đã xác minh `hidden_size` trong cấu hình model; model chạy fp16 max_len 1024), điểm id là `uuid5(ID chunk)` để nạp lại idempotent. Ghi chú đối chiếu: cấu hình trong repo model ghi `max_seq_length` 8192, trong khi P0-08 chép 2048 từ model card; ticket phải đối chiếu và ghi lại nguồn.
- PG: `psycopg` 3 và SQL migration thường cho ba bảng văn bản, provision, Quan hệ; không bảng chunk; không ORM cho tới P4.
- Phụ thuộc mới dự kiến: `tokenizers`, `qdrant-client`, `psycopg`; thư viện nhúng (sentence-transformers) chỉ ở nhóm tùy chọn cho Arch. Theo quy ước toàn cục, mọi thư viện phụ thuộc phiên bản (`qdrant-client`, `psycopg`, `tokenizers`, sentence-transformers) phải tra tài liệu hiện hành qua `ctx7` trước khi viết code, không dựa vào trí nhớ.

**Vận hành**

- Máy Ubuntu không được chạy việc nặng (AGENTS.md). Parse đủ 19 đơn vị và nhúng chỉ chạy trên Arch; agent trên Ubuntu viết code và test bằng fixture nhỏ.
- Mỗi ticket dùng `/tdd` và tuân theo `/test-audit` khi viết hay sửa test.

## Testing Decisions

**Một test tốt** chỉ kiểm hành vi bên ngoài trên dữ liệu thật hoặc fixture trích từ dữ liệu thật; không kiểm chi tiết cài đặt. Bài học đã ghi (`MEMORY.md`): test xanh không chứng minh parser đúng, nên luôn chạy trên file thật và đọc output.

**Ba seam ở mức cao nhất** (chờ chủ dự án xác nhận):

1. **Seam parser:** văn bản nguồn (HTML hoặc PDF) → danh sách provision đã làm sạch kèm nhật ký làm sạch. Kiểm: ID không đổi, footer và nhiễu biến mất đúng theo nhật ký, tiêu đề Chương/Mục gắn đúng, đoạn nối và bảng gắn đúng provision, bất biến không mất chữ.
2. **Seam dựng corpus:** registry → `documents.jsonl`, `provisions.jsonl`, `relations.jsonl`. Kiểm: registry khớp `candidates.md` và file nguồn, đối chiếu HTML và PDF cho văn bản có hai nguồn, Quan hệ có đích hợp lệ, danh sách tách đủ, tham chiếu trong nội dung trích dẫn phân giải đúng. Độ chính xác Quan hệ đo bằng mẫu chấm tay, không bằng unit test.
3. **Seam chunker:** `provisions.jsonl` → danh sách chunk. Kiểm: bộ bất biến (không mất chữ, không lặp phần thân; mọi con số pháp lý có trong chunk; không vượt `max_len`; không footer; ID duy nhất) và test snapshot trên các provision đã biết.

Index BM25 kiểm bằng một test xếp hạng trên fixture nhỏ (như `tests/test_bm25.py`). Qdrant và PG kiểm bằng test tích hợp chạy với docker compose (`pg` và `qdrant`), đánh dấu riêng để chạy trên Arch hoặc khi service sẵn sàng; không bắt chạy trên Ubuntu.

**Tiền lệ trong repo:** `tests/test_vbpl_html_parser.py` (parametrize trên các văn bản sửa đổi, parse file thật), `tests/test_pdf_only_units.py` (parse PDF với `lru_cache`, kiểm số Điều liên tục và ID, errata), `tests/test_bm25.py` và `tests/test_tokenizer.py` (fixture NĐ 168 và ví dụ xếp hạng), `tests/test_vision_extract.py`.

**Cổng nghiệm thu (đặt nặng, theo ADR-0016 và ADR-0017):**

- Làm sạch: danh sách cho phép, không mất chữ, đối chiếu hai nguồn, kiểm mẫu trang cho đơn vị chỉ có PDF, chạy đủ 19 đơn vị trên Arch, đọc mẫu có hệ thống.
- Chunking: bộ bất biến ở trên; thống kê trên đủ 19 đơn vị tại Arch (số liệu đã đo mới chỉ cho 15 văn bản HTML) trước khi đóng băng tham số.

## Out of Scope

- Index node `annex` thô: QCVN 41:2024 của 51/2024/TT-BGTVT và mẫu biểu 27/29/65 (làm sau; hệ quả: nhóm câu hỏi "báo hiệu đường bộ" chưa phủ, ghi trong `PLAN.md`).
- Gom bằng chứng small-to-big (gộp các Điểm anh em) và logic S1–S3: thuộc P3/P4; spec chỉ cung cấp id Khoản cha ở metadata chunk.
- Mở rộng bằng chứng theo Tham chiếu chéo ở lúc truy hồi (S2): spec chỉ dựng Quan hệ.
- Analyzer, generator, kiểm tra trích dẫn, API, UI, tài khoản (P4); ORM và bảng ứng dụng (P4).
- Index nhiều mức chồng lấn (cả Điều, Khoản, Điểm) và giữ Chương/Mục trong chữ để embed: có thể thử như nhánh ablation ở P2/P3.
- Fine-tune reranker (R3), đo Recall (P2), phát sinh metadata loại phương tiện cho S3.
- Làm sạch hay trích Quan hệ bằng LLM; quản lý phiên bản đầy đủ theo provision (ADR-0002).
- Xoá `reference/` khỏi lịch sử git (rủi ro trong PLAN, chỉ làm khi chủ dự án yêu cầu).

## Further Notes

- Hạn P1 là 12/10/2026 (đường găng). Soạn gold set P2 có thể bắt đầu ngay khi có `provisions.jsonl` sạch; B1 và B2 chờ chunker và Qdrant.
- Số liệu thiết kế đo trên 15 văn bản HTML thuộc phạm vi index (07/10/2026); chưa đo các đơn vị chỉ có PDF (49, 55, 58, 65, 74, 27, 29, 47, 36-BYT, 51), gồm cả hai Luật VBHN, là rủi ro tới khi chạy trên Arch. Chi tiết và con số trong ADR-0016/0017.
- Các độ trễ rerank trong P0-08 đo bằng câu ngắn; chunk thật có trung vị khoảng 240 token và p90 khoảng 400, nên phải đo lại.
- Chia ticket dự kiến (to-tickets sẽ chốt, đánh số tiếp từ 09): T0 sửa parser và nhật ký làm sạch và bản xem markdown; T1 registry, dựng corpus, cổng đối chiếu hai nguồn; T2 chunker; T3 tham chiếu chéo; T4 sửa đổi/bãi bỏ và trạng thái; T5 index BM25 và Qdrant (Arch); T6 nạp PG. T2, T3, T4 chạy song song sau T1.
- Quyết định đã chốt trong phiên grill 07/10/2026 nằm ở ADR-0016/0017, `HANDOFF.md`, `CONTEXT.md` (Lời dẫn, Chunk) và `PLAN.md` ("Để sau v1").
