---
status: accepted
date: 2026-10-07
---

# Chunk là phân hoạch theo cây provision, mang lời dẫn của provision cha; header không có tiêu đề Chương/Mục

Chunk là phân hoạch (không chồng lấn phần thân) của cây Điều › Khoản › Điểm: một provision vừa trần thì thành một chunk gồm cả cây con của nó, vượt trần thì tách thành chunk cho từng con, và không bao giờ gói nhiều provision anh em vào một chunk. Mỗi chunk mang header gồm nhãn văn bản, tiêu đề Điều và **lời dẫn** của mọi provision cha. Số liệu đo trên 15 văn bản HTML thuộc phạm vi index (07/10/2026; các đơn vị chỉ có PDF chưa đo, xem Consequences):

- Mức phạt nằm ở lời dẫn của Khoản, còn Điểm chỉ mô tả hành vi (`168/2024/NĐ-CP:Điều6.Khoản1` so với `…Điểmb`). Mô phỏng trên 25 file HTML, trần 512 token: 214/2863 chunk có số tiền chỉ nhờ lời dẫn mang theo. Không mang thì kiểm tra trích dẫn (ADR-0004, ADR-0011) không áp dụng được cho các chunk này.
- Ở NĐ 168, 60 đoạn nội dung giống hệt nhau nằm dưới 166 provision (Điều 6 ô tô, Điều 7 xe mô tô, …); chỉ tiêu đề Điều phân biệt loại phương tiện nên bắt buộc có trong header.
- Tiêu đề Chương/Mục tốn trung bình 48 token mỗi Điều (tiêu đề văn bản 16, tiêu đề Điều 21). Đưa vào header thì 35% chunk có header lớn hơn hai lần phần thân và trần bị header ăn nên tách nhỏ quá mức; bỏ ra còn 17%. Chương/Mục giữ làm metadata của chunk, không nằm trong chữ để embed và BM25.

## Quy tắc

- **Trần:** 512 token (tokenizer của `AITeamVN/Vietnamese_Embedding`, đếm cả header). Một lá không tách được (Điểm hoặc Khoản không có Điểm) được vượt tới 768. `max_len` của embed và rerank = 1024, nên không bao giờ có cắt cụt thầm lặng.
- **Header:** nhãn văn bản + tiêu đề Điều + lời dẫn các cha. Nhãn của VBHN ghi số hiệu gốc: "Luật 36/2024/QH15 (VBHN 55/VBHN-VPQH, 23/03/2026)", vì người dùng gọi theo số gốc (ADR-0002).
- **Đoạn không đánh số** (gắn đúng provision bởi parser, ADR-0017): giữa các Điểm thì thuộc Điểm đứng trước; sau Điểm cuối thì thuộc Điểm nếu đoạn trước kết thúc bằng ":", nếu không là đoạn kết của Khoản và thành chunk `Khoản#tail` mang lời dẫn của Khoản.
- **Lá vượt trần** (chủ yếu chỉ thị sửa đổi trích nguyên một Điều mới): tách theo ranh giới khoản được trích dẫn, rồi theo câu. ID chunk là `provision~n`; provision của chunk vẫn là provision sửa đổi (ADR-0012, ADR-0013).
- Footnote VBHN ở metadata, không vào chữ của chunk. Node `annex` thô không index (ghi chú trong PLAN, "Để sau v1"). `annex_extracted` là chunk riêng, gắn id provision cha (ADR-0015).
- Chunker độc lập với `relations.jsonl`. Trạng thái bãi bỏ và phạm vi sửa đổi (ADR-0002) áp ở bước dựng index.
- Gom bằng chứng (P3/P4) được phép gộp các chunk Điểm anh em cùng Khoản (small-to-big); không ảnh hưởng chunker. Cần vì 64 Khoản bị tách thành chunk Điểm có trung vị 6 chunk anh em (tối đa 19), top-k dễ bị lấp bằng các Điểm của cùng một Khoản.

## Considered Options

- **Cửa sổ trượt cố định như UIT-DSC (256 từ):** bị loại, không có địa chỉ pháp lý (ADR-0001, ADR-0003).
- **Chunk chỉ kèm tiêu đề các cha (định nghĩa cũ trong CONTEXT.md):** bị loại vì mất mức phạt ở Điểm (số liệu trên).
- **Gói các Điểm anh em vào một chunk để bớt chunk nhỏ:** bị loại, phá quy tắc "một chunk sinh từ một provision" và quy tắc trúng gold của ADR-0013.
- **Index nhiều mức chồng lấn (cả Điều, Khoản, Điểm):** không dùng cho v1, vì ADR-0013 coi tổ tiên và con cháu cùng trúng, nên phương án này làm số Recall bị thổi phồng và kết quả trùng lặp; có thể thử như một nhánh ablation sau.
- **Giữ tiêu đề Chương/Mục trong chữ để embed:** bị loại làm mặc định (số liệu trên), vẫn là một trục ablation.

## Consequences

- Trần 512 so với 768 và các biến thể header là trục ablation trên dev set, tune ở **ngân sách token bằng chứng cố định** (ADR-0013 làm chunk lớn trúng gold dễ hơn, tune theo Recall@k trên số chunk sẽ trôi về chunk lớn). Đổi quy tắc chunk thì phải chạy lại toàn bộ bảng ablation.
- Độ trễ rerank phải đo lại với chunk thật (trung vị khoảng 240 token, p90 khoảng 400); P0-08 chỉ đo bằng câu ngắn (5,3 giây cho 20 ứng viên).
- Chưa đo các đơn vị chỉ có PDF (49, 55, 58, 65, 74, 27, 29, 47, 36-BYT, 51). Phải chạy lại toàn bộ thống kê trên đủ 19 đơn vị tại máy Arch trước khi đóng băng bất kỳ tham số nào.
- Cổng nghiệm thu bắt buộc: bất biến "không mất chữ, không lặp" (đã thỏa trên 15 văn bản: 4.523 đoạn, 0 mất, 0 lặp); mọi con số pháp lý của provision có trong ít nhất một chunk của nó; không chunk nào vượt `max_len`; không chunk chứa footer; ID chunk duy nhất; test snapshot trên file thật.
