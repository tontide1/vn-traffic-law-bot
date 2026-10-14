# Gold set 100 câu — CHÍNH THỨC (chủ dự án duyệt 14/10/2026)

Người soạn: omp (Muse Spark 1.3 Contributor) — độc lập với người viết retriever.
Corpus: Bản chốt `2026-10-08@bfc575b04422` (`docs/corpus/artifacts/provisions.jsonl`).
Luật soạn: chỉ đọc provision + chữ luật, KHÔNG chạy retrieval; mỗi câu hỏi bằng ngôn ngữ người dùng thật;
gold = địa chỉ provision đã sinh ra câu hỏi. Không dùng lại câu trong `lexical-audit-16-html.md`.
**Trạng thái:** đã rà 6 đợt độc lập và **chủ dự án duyệt 14/10/2026**; tệp chính thức là
`docs/gold/gold-100.md` (trước đó tên `gold-100-draft.md`, harness nhận tên có `draft` nên in banner NHÁP —
đổi tên là hết banner). Không dùng gold để tinh chỉnh; chạy gold **một lần** sau ticket 18 (ADR-0009).

Cột: STT | câu hỏi | tầng | gold `doc_id` + `provision_id` | rủi ro kiểm | ghi chú.
Tầng (định nghĩa chuẩn: `CONTEXT.md`, mục "Lớp câu hỏi"): L1 (một provision), L2 (ghép lời dẫn Khoản↔Điểm / cần biết loại phương tiện), L3 (≥2 provision); L4 chưa dùng.
Loại đặc biệt trong cột tầng: S1 (hỏi theo địa chỉ pháp lý), S3 (gold đã bị sửa/bãi bỏ), 0HIT (chứa cụm đời thường
mà corpus 0 hit hoặc viết tắt), SỐ (đáp án là con số pháp lý).

| STT | Câu hỏi | Tầng | Gold | Rủi ro kiểm | Ghi chú |
|---|---|---|---|---|---|
| 1 | Lái ô tô mà cứ cầm điện thoại nhắn tin thì bị phạt bao nhiêu? | L2 | 168/2024/NĐ-CP + 168/2024/NĐ-CP:Điều6.Khoản5.Điểmh | số tiền (4–6 triệu, ghép lời dẫn Khoản 5) | |
| 2 | Chạy xe máy không cài quai mũ bảo hiểm có bị phạt không? | L2 | 168/2024/NĐ-CP + 168/2024/NĐ-CP:Điều7.Khoản2.Điểmh | đối tượng áp dụng (xe mô tô/xe máy) | |
| 3 | Đăng ký xe mới cần giấy khai gì và kiểm định lần đầu nộp hồ sơ ở đâu? | L3 | 41/VBHN-BCA@2025-09-11 + 41/VBHN-BCA@2025-09-11:Điều8.Khoản1; 47/2024/TT-BGTVT:Điều7 | thủ tục + biểu mẫu (đăng ký → kiểm định) | v2: thay câu S1 khô (168→41/47); 12/10: Điều19 (hồ sơ ĐỔI) → Điều8 (hồ sơ cấp mới) |
| 4 | Tổ chức đua xe trái phép bị phạt bao nhiêu tiền? | L1/SỐ | 168/2024/NĐ-CP + 168/2024/NĐ-CP:Điều35.Khoản2 | số tiền (40–50 triệu cá nhân) | |
| 5 | Xe khách chở quá số người quy định thì chủ xe bị phạt thế nào? | L3/SỐ | 168/2024/NĐ-CP + 168/2024/NĐ-CP:Điều32.Khoản5; 168/2024/NĐ-CP:Điều32.Khoản6 | số tiền + trần phạt 75 triệu (Khoản5: tuyến ≤300 km; Khoản6: tuyến cố định/hợp đồng >300 km) | 12/10 (rà lần 5): Khoản5 chỉ viện dẫn Điều20.Khoản2 (800.000–1.200.000đ/người); tuyến cố định/hợp đồng >300 km thuộc Điều20.Khoản4 và mức cho chủ xe ở Khoản6 (2.000.000–4.000.000đ/người). Câu hỏi không nêu cự ly nên thêm Khoản6 làm gold bổ sung theo điều kiện, cùng cách với câu 12 → L3 |
| 6 | Điều 48 Nghị định 168/2024 nói về việc gì? | S1/L1 | 168/2024/NĐ-CP + 168/2024/NĐ-CP:Điều48 | hỏi theo địa chỉ | |
| 7 | Học lái xe cần điều kiện gì và nộp hồ sơ gồm những gì? | L3 | 27/VBHN-BXD@2026-06-12 + 27/VBHN-BXD@2026-06-12:Điều13; 27/VBHN-BXD@2026-06-12:Điều14; 55/VBHN-VPQH@2026-03-23:Điều59 | điều kiện (quốc tịch, tuổi, sức khỏe) + thành phần hồ sơ | v2: L3 từ 2 provision cùng văn bản; 12/10 (rà lần 3): Điều13.Khoản1 (chỉ quốc tịch, cư trú) → cả Điều13 (yêu cầu đối với người học); thêm 55/VBHN Điều59 (tuổi, sức khỏe của người điều khiển) |
| 8 | Trung tâm sát hạch lái xe là gì và xe tập lái bị thu hồi giấy phép khi nào? | L3 | 94/2026/NĐ-CP + 94/2026/NĐ-CP:Điều3.Khoản4; 94/2026/NĐ-CP:Điều17.Khoản1 | định nghĩa + thu hồi giấy phép | v2: L3 cùng văn bản; 12/10 (rà lần 3): Điều40 (chỉ nghĩa vụ duy trì cơ sở vật chất, không định nghĩa) → Điều3.Khoản4 (giải thích từ ngữ: trung tâm sát hạch lái xe và phân loại); đáp án thay thế Điều23.Khoản1 |
| 9 | Ô tô hết hạn đăng kiểm dưới 1 tháng có bị phạt không? | L2 | 168/2024/NĐ-CP + 168/2024/NĐ-CP:Điều13.Khoản5.Điểma | thời hạn + loại giấy tờ | dùng chữ "đăng kiểm" đời thường; 12/10 (rà lần 4): thêm "ô tô" (gold Điều13 là Điều dành cho ô tô; xe máy chuyên dùng: Điều16.Khoản1.Điểmđ, chủ xe mô tô: Điều32.Khoản1.Điểmb) |
| 10 | Vượt đèn đỏ bằng ô tô thì bị trừ mấy điểm bằng lái? | L3/0HIT | 168/2024/NĐ-CP + 168/2024/NĐ-CP:Điều6.Khoản9.Điểmb; 168/2024/NĐ-CP:Điều6.Khoản16.Điểmb | số điểm trừ + cụm 0 hit "vượt đèn đỏ" | gold là Khoản trừ điểm chung của Điều 7; 12/10: Khoản12 (xử phạt bổ sung) → Khoản13 (trừ điểm); 12/10 (rà lần 2): chuyển sang ô tô (câu 79 đã là xe máy, hết trùng): Điều7.Khoản13 → Điều6.Khoản9.Điểmb (không chấp hành đèn tín hiệu) + Điều6.Khoản16.Điểmb (trừ 04 điểm) → L3 |
| 11 | Bị phạt nguội thì phải làm gì tiếp theo? | L1/0HIT | 168/2024/NĐ-CP + 168/2024/NĐ-CP:Điều47.Khoản8 | thủ tục + cụm 0 hit "phạt nguội" | 12/10: chủ dự án quyết trỏ 168/2024 → Điều47.Khoản8 (thủ tục khi phát hiện qua thiết bị kỹ thuật mà chưa dừng được xe); trước đó 73/2024 Điều16 (xử lý khi tuần tra, kiểm soát) |
| 12 | Lái ô tô sau khi uống rượu bia thì ngoài phạt tiền còn bị gì nữa? | L3 | 168/2024/NĐ-CP + 168/2024/NĐ-CP:Điều6.Khoản15; 168/2024/NĐ-CP:Điều6.Khoản16 | hình phạt bổ sung: tước GPLX (Khoản15) + trừ điểm (Khoản16) | tránh chữ "nồng độ cồn"; 12/10 (rà lần 3): thêm "ô tô" (bản xe máy: 168 Điều7.Khoản12); 12/10 (rà lần 4): Khoản15.Điểmc (tước 22–24 tháng) chỉ áp dụng cho nồng độ cồn >80 mg và ma túy; mức 50–80 mg và <50 mg đi kèm trừ điểm (Khoản16.Điểmd, Điểmb) → thêm Khoản16 → L3 |
| 13 | Xe kinh doanh không lắp thiết bị ghi hình tài xế thì sao, ai chịu trách nhiệm? | L3 | 55/VBHN-VPQH@2026-03-23 + 55/VBHN-VPQH@2026-03-23:Điều35.Khoản2; 168/2024/NĐ-CP:Điều20.Khoản5.Điểml; 168/2024/NĐ-CP:Điều26.Khoản7.Điểmg | nghĩa vụ lắp thiết bị (55) + chế tài người điều khiển và đơn vị vận tải (168) | v2: L3 (55 + 168); cắt 1 câu gold-chính 168 để về trần 15; 12/10 (rà lần 3): 55 Điều64.Khoản2 (điều về thời gian làm việc của lái xe, không nói thiết bị) → Điều35.Khoản2 (nghĩa vụ lắp thiết bị ghi nhận hình ảnh); thêm 168 Điều26.Khoản7.Điểmg (chế tài đơn vị kinh doanh vận tải; bi_sua_doi như Điểml) |
| 14 | Điểm đ khoản 17 Điều 32 Nghị định 168 còn hiệu lực không? | S1/S3 | 168/2024/NĐ-CP + 168/2024/NĐ-CP:Điều32.Khoản17.Điểmđ | hỏi địa chỉ đã bị bãi bỏ (238/2026) | gold status=bi_bai_bo |
| 15 | Xe bốn bánh chở người chạy tối đa bao nhiêu km/h? | L1/SỐ | 74/2026/VBHN-TT-BXD@2026-09-15 + 74/2026/VBHN-TT-BXD@2026-09-15:Điều8.Khoản1 | số (30 km/h) | |
| 16 | Đi 100 km/h thì phải giữ khoảng cách với xe trước bao nhiêu mét? | L2/SỐ | 74/2026/VBHN-TT-BXD@2026-09-15 + 74/2026/VBHN-TT-BXD@2026-09-15:Điều11.Khoản2.Điểma | số (Bảng 3: 80 < V ≤ 100 → 70 m) | cần đọc nhãn điểm a + bảng trích; 12/10: ghi chú cũ "100 km/h → 100 m" sai, đúng 70 m (hàng 80 < V ≤ 100); bảng nằm trong chunk Điều11 |
| 17 | Điều 4 VBHN 74/2026 nói về nguyên tắc gì? | S1/L1 | 74/2026/VBHN-TT-BXD@2026-09-15 + 74/2026/VBHN-TT-BXD@2026-09-15:Điều4 | hỏi theo địa chỉ | |
| 18 | Tài xế xe tải được lái liên tục tối đa mấy tiếng? | L1/SỐ | 55/VBHN-VPQH@2026-03-23 + 55/VBHN-VPQH@2026-03-23:Điều64.Khoản1 | số (04 giờ) | |
| 19 | Trẻ con ngồi sau xe máy có phải đội mũ bảo hiểm không? | L1 | 55/VBHN-VPQH@2026-03-23 + 55/VBHN-VPQH@2026-03-23:Điều33.Khoản2 | đối tượng (người được chở) | |
| 20 | Điều 57 Luật Trật tự an toàn giao thông đường bộ quy định về gì? | S1/L1 | 55/VBHN-VPQH@2026-03-23 + 55/VBHN-VPQH@2026-03-23:Điều57 | hỏi theo địa chỉ (GPLX) | |
| 21 | Mất bằng lái thì có được cấp lại không, cần điều kiện gì? | L2 | 55/VBHN-VPQH@2026-03-23 + 55/VBHN-VPQH@2026-03-23:Điều62.Khoản2 | điều kiện cấp lại + viết tắt 0 hit "bằng lái" | 0HIT nhẹ (luật viết "giấy phép lái xe"); 12/10: bỏ vế "ở đâu" (Luật Điều62.Khoản6 chỉ giao Bộ Công an quy định trình tự; câu 100 đã phủ vế này) |
| 22 | Lạng lách đánh võng có bị cấm không? | L1 | 55/VBHN-VPQH@2026-03-23 + 55/VBHN-VPQH@2026-03-23:Điều9.Khoản5 | hành vi bị nghiêm cấm | |
| 23 | Xe chở hàng quá khổ quá tải đi đường cần tuân thủ gì? | L1 | 55/VBHN-VPQH@2026-03-23 + 55/VBHN-VPQH@2026-03-23:Điều53 | xe siêu trường siêu trọng | |
| 24 | Giao ô tô cho người không có bằng lái thì chủ xe có bị phạt không? | L3 | 55/VBHN-VPQH@2026-03-23 + 55/VBHN-VPQH@2026-03-23:Điều9.Khoản7; 168/2024/NĐ-CP:Điều32.Khoản14.Điểmi | chủ thể vi phạm (người giao xe) | 12/10: Khoản1 (người lái không GPLX) → Khoản7 (giao xe) + chế tài chủ xe 168 Điều32.Khoản14.Điểmi; gold 2 id (55 + 168); 12/10 (rà lần 3): thêm "ô tô" (chủ xe mô tô: 168 Điều32.Khoản10) |
| 25 | Chở hàng cấm lưu thông trên đường có bị nghiêm cấm không? | L1 | 55/VBHN-VPQH@2026-03-23 + 55/VBHN-VPQH@2026-03-23:Điều9.Khoản14 | hàng cấm/động vật hoang dã | 12/10: gold là hành vi bị nghiêm cấm, corpus không có khung phạt riêng cho hàng cấm → bỏ vế "xử lý thế nào" (mẫu câu 22) |
| 26 | Hành lang an toàn đường bộ là dải đất thế nào? | L1 | 49/VBHN-VPQH@2026-03-17 + 49/VBHN-VPQH@2026-03-17:Điều2.Khoản5 | định nghĩa | |
| 27 | Tuyến xe buýt mới mở thì doanh nghiệp có phải giữ đủ điều kiện kinh doanh trong lúc chạy không? | L1 | 29/VBHN-BXD@2026-06-12 + 29/VBHN-BXD@2026-06-12:Điều17.Khoản1 | điều kiện kinh doanh xe buýt | 12/10: gold chỉ là nghĩa vụ tuân thủ, duy trì điều kiện kinh doanh, không liệt kê điều kiện → sửa câu hỏi cho khớp |
| 28 | Tài xế xe khách được từ chối chở khách nào? | L1 | 49/VBHN-VPQH@2026-03-17 + 49/VBHN-VPQH@2026-03-17:Điều59.Khoản1 | quyền từ chối vận tải | 12/10 (rà lần 4): "nhà xe" → "tài xế xe khách" vì Điều59 là quyền của người lái xe, nhân viên phục vụ; quyền của đơn vị kinh doanh ở Điều58.Khoản1.Điểmb (không thêm làm gold: Recall tính theo tỷ lệ gold trúng, sẽ đòi tìm cả hai đáp án tương đương) |
| 29 | Ai công bố tải trọng cho phép của đường tỉnh? | L1 | 49/VBHN-VPQH@2026-03-17 + 49/VBHN-VPQH@2026-03-17:Điều27.Khoản3.Điểmb | thẩm quyền | |
| 30 | Xe khách thu tiền vé sai giá niêm yết có vi phạm không? | L1 | 49/VBHN-VPQH@2026-03-17 + 49/VBHN-VPQH@2026-03-17:Điều59.Khoản4 | nghĩa vụ thu đúng giá vé | |
| 31 | Muốn mở tuyến xe khách cố định mới thì đăng ký ở đâu? | L3 | 58/VBHN-BXD@2026-07-02 + 58/VBHN-BXD@2026-07-02#p1:Điều4.Khoản1; 58/VBHN-BXD@2026-07-02#p1:Điều22 | điều kiện + thủ tục đăng ký tuyến | 12/10: thêm Điều22 (quy trình đăng ký khai thác tuyến) cho vế "đăng ký ở đâu" → L3 |
| 32 | Đổi chủ xe thì có phải xin cấp lại phù hiệu không? | L2 | 58/VBHN-BXD@2026-07-02 + 58/VBHN-BXD@2026-07-02#p1:Điều23.Khoản7 | thủ tục cấp lại phù hiệu | |
| 33 | Bán xe rồi thì phù hiệu cũ có bị thu hồi không? | L1 | 58/VBHN-BXD@2026-07-02 + 58/VBHN-BXD@2026-07-02#p1:Điều23.Khoản10.Điểmđ | thu hồi phù hiệu | |
| 34 | Giấy phép liên vận GMS bị rách thì làm lại thế nào? | L2 | 58/VBHN-BXD@2026-07-02 + 58/VBHN-BXD@2026-07-02#p1:Điều35.Khoản5 | thủ tục cấp lại + loại giấy phép | |
| 35 | Hợp đồng xe du lịch có bắt buộc ký bằng văn bản không? | L1 | 58/VBHN-BXD@2026-07-02 + 58/VBHN-BXD@2026-07-02#p1:Điều7.Khoản7.Điểma | hình thức hợp đồng | |
| 36 | Quốc lộ 1 có giao tỉnh quản lý không và tên đường đặt thế nào? | L3 | 65/2026/VBHN-BXD@2026-08-27 + 65/2026/VBHN-BXD@2026-08-27:Điều4.Khoản2; 65/2026/VBHN-BXD@2026-08-27:Điều8.Khoản1; 49/VBHN-VPQH@2026-03-17:Điều11.Khoản1.Điểma | phân cấp (65/2026 Điều4.Khoản2) + đặt tên đường (65/2026 Điều8.Khoản1 + nguồn tên: Luật Điều11.Khoản1.Điểma) | v2: L3 cùng văn bản; 12/10 (rà lần 4): thêm 49/VBHN Điều11.Khoản1.Điểma (65/2026 Điều8.Khoản1 chỉ nói "Đường" kèm tên theo điểm này; điểm này nói tên đặt theo danh nhân, di tích, địa danh, tập quán) → gold 3 id (65/2026 ×2 + Luật 49) |
| 37 | Điều 20 VBHN 65/2026 quy định về việc gì? | S1/L1 | 65/2026/VBHN-BXD@2026-08-27 + 65/2026/VBHN-BXD@2026-08-27:Điều20 | hỏi theo địa chỉ | |
| 38 | Muốn đào tạo thẩm tra viên an toàn giao thông thì xin phép ai? | L1 | 65/2026/VBHN-BXD@2026-08-27 + 65/2026/VBHN-BXD@2026-08-27:Điều37.Khoản3.Điểma | thẩm quyền chấp thuận | |
| 39 | Hồ sơ học lái xe gồm những gì, nộp ở đâu? | L2 | 27/VBHN-BXD@2026-06-12 + 27/VBHN-BXD@2026-06-12:Điều14 | thủ tục + thành phần hồ sơ | 12/10: Điều13 (yêu cầu đối với người học) → Điều14 (hồ sơ của người học lái xe) |
| 40 | Học lái xe hạng B mà trượt xét tốt nghiệp quá 1 năm thì sao? | L2/SỐ | 27/VBHN-BXD@2026-06-12 + 27/VBHN-BXD@2026-06-12:Điều6.Khoản5 | thời hạn (01 năm) + hậu quả | |
| 41 | Mở bến xe mới cần giấy tờ gì về đường ra vào? | L1 | 29/VBHN-BXD@2026-06-12 + 29/VBHN-BXD@2026-06-12:Điều38.Khoản2.Điểmb | thành phần hồ sơ | |
| 42 | Xe khách tuyến cố định có bắt buộc mang theo bình chữa cháy không? | L3 | 29/VBHN-BXD@2026-06-12 + 29/VBHN-BXD@2026-06-12:Điều8.Khoản4; 168/2024/NĐ-CP:Điều13.Khoản2.Điểma | trang bị an toàn (29) + chế tài thiếu thiết bị chữa cháy (168) | 12/10: 29/VBHN Điều8.Khoản4 dẫn NĐ 136/2020 (không có trong corpus) nên không có chữ "chữa cháy" trực tiếp; thêm 168 Điều13.Khoản2.Điểma ("thiết bị chữa cháy") → L3; 12/10 (rà lần 4): thêm "tuyến cố định" (29/VBHN Điều30.Khoản4, xe hợp đồng, có chữ y hệt Điều8.Khoản4; không thêm làm gold vì Recall sẽ đòi cả hai) |
| 43 | Điều 10 VBHN 29/2026 quy định về gì? | S1/L1 | 29/VBHN-BXD@2026-06-12 + 29/VBHN-BXD@2026-06-12:Điều10 | hỏi theo địa chỉ | |
| 44 | Xe mới mua có được miễn kiểm định lần đầu không, cần giấy gì? | L3 | 47/2024/TT-BGTVT + 47/2024/TT-BGTVT:Điều5; 47/2024/TT-BGTVT:Điều4.Khoản3 | thủ tục + điều kiện miễn kiểm định | 12/10: thêm Điều4.Khoản3 (đối tượng miễn kiểm định lần đầu) cho vế "có được miễn không" → L3 |
| 45 | Mất giấy kiểm định xe thì xin cấp lại thế nào? | L2 | 47/2024/TT-BGTVT + 47/2024/TT-BGTVT:Điều15 | thủ tục cấp lại | |
| 46 | Xe máy cũ phải kiểm tra khí thải từ khi nào và được cấp giấy gì? | L3 | 47/2024/TT-BGTVT + 47/2024/TT-BGTVT:Điều27.Khoản2; 47/2024/TT-BGTVT:Điều31.Khoản9 | đối tượng + giấy chứng nhận | v2: L3 cùng văn bản |
| 47 | Người chạy xe ôm có phải khám sức khỏe định kỳ không? | L2 | 36/2024/TT-BYT + 36/2024/TT-BYT:Điều1 | đối tượng áp dụng | 12/10: Khoản1 (chỉ nói ô tô) → cả Điều1 để phủ Khoản2 (không áp dụng xe gắn máy) |
| 48 | Đi xe gắn máy điện có phải khám sức khỏe lái xe không? | L1 | 36/2024/TT-BYT + 36/2024/TT-BYT:Điều1.Khoản2 | loại trừ (xe gắn máy) | |
| 49 | Quy chuẩn báo hiệu đường bộ mới nhất là quy chuẩn nào? | L1 | 51/2024/TT-BGTVT + 51/2024/TT-BGTVT#p1:Điều1 | QCVN 41:2024 | |
| 50 | Thông tư 51/2024 về báo hiệu đường bộ có hiệu lực từ khi nào? | L1/SỐ | 51/2024/TT-BGTVT + 51/2024/TT-BGTVT#p1:Điều2.Khoản1 | ngày hiệu lực (01/01/2025) | |
| 51 | Dữ liệu đăng ký xe gồm gì và xe nước ngoài vào du lịch cần điều kiện gì? | L3 | 151/2024/NĐ-CP + 151/2024/NĐ-CP:Điều11.Khoản1; 151/2024/NĐ-CP:Điều32.Khoản3; 151/2024/NĐ-CP:Điều32.Khoản4 | dữ liệu + xe nước ngoài | v2: L3 cùng văn bản; 12/10: Điều32.Khoản1 (chỉ liệt kê loại xe) → Khoản3 (điều kiện chung) + Khoản4 (điều kiện đối với xe) |
| 52 | Thông tư 71/2025 có hiệu lực từ ngày nào? | L1/SỐ | 71/2025/TT-BXD + 71/2025/TT-BXD:Điều65 | ngày hiệu lực (31/12/2025) | |
| 53 | Cơ sở đăng kiểm nộp hồ sơ qua bưu điện thì Sở Xây dựng kiểm tra hồ sơ trong bao lâu? | L2/SỐ | 71/2025/TT-BXD + 71/2025/TT-BXD:Điều37.Điểmb | thời hạn (01 ngày làm việc) | 12/10: gold là hồ sơ của cơ sở đăng kiểm gửi Sở Xây dựng, không phải hồ sơ kiểm định xe của chủ xe → câu hỏi nêu rõ chủ thể |
| 54 | Xe tay lái nghịch của khách nước ngoài được vào Việt Nam du lịch không? | L2 | 151/2024/NĐ-CP + 151/2024/NĐ-CP:Điều32.Khoản1 | đối tượng + điều kiện xe nước ngoài | |
| 55 | Điều 18 Nghị định 151/2024 còn hiệu lực không? | S1/S3 | 151/2024/NĐ-CP + 151/2024/NĐ-CP:Điều18 | hỏi địa chỉ đã bị bãi bỏ (xe ưu tiên) | gold status=bi_bai_bo |
| 56 | Bộ Lao động còn phải dạy luật giao thông trong trường nghề không? | S3/L2 | 151/2024/NĐ-CP + 151/2024/NĐ-CP:Điều8 | nội dung đã bị bãi bỏ (Điều 8) | gold status=bi_bai_bo; hỏi đời thường về điều hết hiệu lực |
| 57 | Không xây đường bồi hoàn khi làm hư đường thì bị phạt bao nhiêu? | L1/SỐ | 336/2025/NĐ-CP + 336/2025/NĐ-CP:Điều8.Khoản6 | số tiền (15–20 triệu cá nhân) | |
| 58 | Xe giường nằm 2 tầng có được chạy đường đèo cấp VI không? | L2 | 58/VBHN-BXD@2026-07-02 + 58/VBHN-BXD@2026-07-02#p1:Điều11.Khoản12.Điểmb | đối tượng + loại đường | 12/10 (rà lần 3): 336/2025 Điều14.Khoản2.Điểmc (chế tài nhánh vận tải nội bộ) → 58/VBHN Điều11.Khoản12.Điểmb (quy định "không sử dụng xe ô tô khách có giường nằm hai tầng… cấp V, cấp VI miền núi"), khớp câu hỏi "có được chạy không"; hết trùng gold với câu 89 |
| 59 | Làm tắc cống thoát nước của đường có bị phạt không? | L1 | 336/2025/NĐ-CP + 336/2025/NĐ-CP:Điều5.Khoản4.Điểmđ | hành vi vi phạm kết cấu đường | |
| 60 | Ngoài phạt tiền, vi phạm đường bộ còn bị hình thức gì? | L1 | 336/2025/NĐ-CP + 336/2025/NĐ-CP:Điều3.Khoản3 | hình phạt bổ sung (tước/đình chỉ) | 12/10: Điều18 là điều thẩm quyền xử phạt của CAND, không phải danh mục hình thức → Điều3.Khoản3 (hình thức xử phạt bổ sung). Đáp án thay thế: 168/2024 Điều3.Khoản2 (không dùng để 168 khỏi vượt 16 câu) |
| 61 | Nộp hồ sơ đổi bằng lái thì bao lâu có kết quả? | L1/SỐ | 12/2025/TT-BCA + 12/2025/TT-BCA:Điều21.Khoản3.Điểmc | thời hạn (05 ngày làm việc trả giấy phép; 01 và 03 ngày là bước trung gian) | 12/10 (rà lần 3): Điều23 là đổi GPLX trong Công an nhân dân → Điều21 (Đổi giấy phép lái xe, áp dụng người dân); 12/10 (rà lần 4): Điểmc có ba mốc (01 ngày chuyển dữ liệu, 03 ngày cấp, 05 ngày in và trả) → "bao lâu có kết quả" là 05 ngày làm việc; sửa cột Rủi ro kiểm, gold giữ nguyên |
| 62 | Điều 20 Thông tư 12/2025 quy định về việc gì? | S1/L1 | 12/2025/TT-BCA + 12/2025/TT-BCA:Điều20 | hỏi theo địa chỉ (cấp lại GPLX) | |
| 63 | Bán xe máy cũ thì làm thủ tục sang tên thế nào, cần giấy tờ gì? | L3 | 41/VBHN-BCA@2025-09-11 + 41/VBHN-BCA@2025-09-11:Điều16; 41/VBHN-BCA@2025-09-11:Điều17 | thủ tục + hồ sơ sang tên | 12/10: thêm Điều17 (thủ tục đăng ký sang tên) cho vế "ở đâu" → L3; 12/10 (rà lần 4): bỏ vế "ở đâu" (Điều17 chỉ nói "cơ quan đăng ký xe"; nơi cụ thể ở Điều4.Khoản2/4, Điều4 là bi_sua_doi nên không thêm làm gold) → câu hỏi khớp Điều16 (hồ sơ) + Điều17 (thủ tục) |
| 64 | Trúng đấu giá biển số đẹp thì quản lý biển số thế nào? | L1 | 41/VBHN-BCA@2025-09-11 + 41/VBHN-BCA@2025-09-11:Điều30 | biển số trúng đấu giá | |
| 65 | Bài kiểm tra phục hồi điểm bằng lái gồm những nội dung gì? | L1 | 65/2024/TT-BCA + 65/2024/TT-BCA:Điều6.Khoản1 | nội dung kiểm tra | thay câu cà vẹt-sang tên (gold chưa chắc); 0HIT bù ở câu 99 |
| 66 | Thi phục hồi điểm bằng lái thi những gì và thi bằng hình thức nào? | L3 | 65/2024/TT-BCA + 65/2024/TT-BCA:Điều6.Khoản1; 65/2024/TT-BCA:Điều6.Khoản2 | nội dung + phương pháp kiểm tra | v2: L3 cùng văn bản |
| 67 | Kinh phí tổ chức thi phục hồi điểm lấy từ đâu? | L1 | 65/2024/TT-BCA + 65/2024/TT-BCA:Điều9 | kinh phí kiểm tra | |
| 68 | Gặp tai nạn trên đường thì gọi báo cho ai? | L1 | 72/2024/TT-BCA + 72/2024/TT-BCA:Điều4.Khoản1 | tiếp nhận tin báo | |
| 69 | Công an ghi lời khai người điều khiển xe trong vụ tai nạn thì ghi những gì? | L2 | 72/2024/TT-BCA + 72/2024/TT-BCA:Điều11.Khoản2 | nội dung ghi lời khai | 12/10: câu hỏi cũ nói "khám nghiệm hiện trường" nhưng gold là ghi lời khai (Điều11.Khoản2) → sửa chữ câu hỏi cho khớp gold |
| 70 | CSGT có được dừng xe đang chạy để kiểm tra không? | L1/0HIT | 73/2024/TT-BCA + 73/2024/TT-BCA:Điều12.Khoản1 | thẩm quyền + viết tắt 0 hit "CSGT" | |
| 71 | Đang tuần tra thì CSGT xử lý vi phạm thế nào? | L1/0HIT | 73/2024/TT-BCA + 73/2024/TT-BCA:Điều16 | thủ tục + viết tắt "CSGT" | |
| 72 | Đội CSGT công an huyện còn được tiếp nhận tin báo tai nạn giao thông không? | S3/L2 | 72/2024/TT-BCA + 72/2024/TT-BCA:Điều4.Khoản1.Điểmc | nội dung đã bị bãi bỏ (cấp huyện) | gold status=bi_bai_bo; 12/10: gold nằm trong Điều 4 (tiếp nhận tin báo), không nói khám nghiệm → sửa câu hỏi cho khớp |
| 73 | Trưởng công an huyện còn được huy động lực lượng phối hợp không? | S3/L2 | 73/2024/TT-BCA + 73/2024/TT-BCA:Điều29.Khoản1.Điểmc | nội dung đã bị bãi bỏ (cấp huyện) | gold status=bi_bai_bo |
| 74 | Bấm còi ô tô lúc nửa đêm trong khu dân cư có bị phạt không? | L1/0HIT | 168/2024/NĐ-CP + 168/2024/NĐ-CP:Điều6.Khoản1.Điểmđ | cụm 0 hit "bấm còi" + khung giờ cấm | v2: 0HIT (gold đúng điểm còi xe ô tô); 12/10: thêm "ô tô" vào câu hỏi (xe máy có điều khoản y hệt ở Điều7.Khoản1.Điểmi, không đưa làm gold phụ vì là phương án thay thế) |
| 75 | GPLX quốc tế dùng ở Việt Nam được không? | L1/0HIT | 55/VBHN-VPQH@2026-03-23 + 55/VBHN-VPQH@2026-03-23:Điều57.Khoản8 | viết tắt "GPLX" + GPLX quốc tế | |
| 76 | Điều 60 Luật Trật tự an toàn giao thông đường bộ nói về gì? | S1/L1 | 55/VBHN-VPQH@2026-03-23 + 55/VBHN-VPQH@2026-03-23:Điều60 | hỏi theo địa chỉ (nâng hạng GPLX) | 12/10: gold từ Khoản 4 (thời gian lái xe an toàn) về cấp Điều vì câu hỏi hỏi cả Điều 60 (ADR-0013: trúng khi cùng nhánh) |
| 77 | Thi rớt lý thuyết thì có được thi lại không, phần đã đạt có được giữ lại không? | L3 | 12/2025/TT-BCA + 12/2025/TT-BCA:Điều12.Khoản5; 12/2025/TT-BCA:Điều12.Khoản2.Điểmb | thi lại + bảo lưu kết quả đã đạt | v2: thay câu trùng gold với câu 15 (74→27); 12/10: gold trùng câu 40 (27/VBHN Điều6.Khoản5 là xét tốt nghiệp) → 12/2025 Điều12.Khoản5 (sát hạch lại); 12/10 (rà lần 2): corpus không quy định thời gian chờ thi lại → bỏ vế "bao lâu"; thêm Điều12.Khoản2.Điểmb (bảo lưu kết quả 01 năm) → L3 |
| 78 | Tai nạn xảy ra thì công an tạm giữ xe thế nào? | L2 | 72/2024/TT-BCA + 72/2024/TT-BCA:Điều10 | tạm giữ phương tiện khi tai nạn | 12/10: Khoản1 chỉ dẫn sang Điều 125 Luật XLVPHC (không có trong corpus); chữ trả lời ở Khoản2, Khoản4 → gold về cấp Điều (chunk duy nhất là Điều10) |
| 79 | Vượt đèn đỏ bằng xe máy thì bị phạt tiền hay trừ điểm? | L3/0HIT | 168/2024/NĐ-CP + 168/2024/NĐ-CP:Điều7.Khoản7.Điểmc; 168/2024/NĐ-CP:Điều7.Khoản13 | phạt tiền + trừ điểm cùng hành vi | gold 2 id (Khoản phạt + Khoản trừ điểm); 12/10: Khoản3 → Khoản7.Điểmc (4–6 triệu), Khoản12 → Khoản13 (trừ điểm) |
| 80 | Uống rượu lái ô tô: mức phạt cao nhất và có bị giữ bằng không? | L3 | 168/2024/NĐ-CP + 168/2024/NĐ-CP:Điều6.Khoản11; 168/2024/NĐ-CP:Điều6.Khoản15 | phạt tiền + hình phạt bổ sung | gold 2 id (Khoản phạt + Khoản tước); 12/10: Điều35.Khoản2 (đua xe, trùng câu 4) → Điều6.Khoản11 (nồng độ cồn) |
| 81 | Muốn lái xe khách 16 chỗ thì cần bằng hạng gì, người học phải đáp ứng yêu cầu gì? | L3 | 55/VBHN-VPQH@2026-03-23 + 55/VBHN-VPQH@2026-03-23:Điều57; 27/VBHN-BXD@2026-06-12:Điều13 | hạng GPLX + yêu cầu đối với người học | gold 2 id (55 + 27); 12/10: bỏ vế "học ở đâu" (không provision nào nói nơi học) |
| 82 | Xe mới mua: có phải đăng ký biển số trước rồi mới đi kiểm định không? | L3 | 41/VBHN-BCA@2025-09-11 + 41/VBHN-BCA@2025-09-11:Điều14; 47/2024/TT-BGTVT:Điều5 | trình tự đăng ký → kiểm định | gold 2 id (41 + 47); 12/10: Điều1.Khoản1 (phạm vi điều chỉnh) → Điều14 (thủ tục đăng ký xe lần đầu) |
| 83 | Bị tước bằng lái ô tô thì có được lái xe đi làm không, tước tối đa bao lâu? | L3 | 168/2024/NĐ-CP + 168/2024/NĐ-CP:Điều6.Khoản15; 168/2024/NĐ-CP:Điều5.Khoản4 | tước GPLX + thời hạn tước (tối đa 24 tháng ở Khoản15.Điểmc) + lái khi đang bị tước (Điều5.Khoản4) | 12/10: bỏ gold phụ 65/2024 Điều3 (người bị trừ hết điểm, không phải bị tước) → L2; 12/10 (rà lần 2): thêm 168 Điều5.Khoản4 (đang bị tước mà vẫn lái thì bị xử phạt như không có giấy phép) cho vế "có được lái xe đi làm không" → L3; 12/10 (rà lần 3): thêm "ô tô" (khung tước 10–12 hay 22–24 tháng tuỳ hành vi nên "bao lâu" không xác định) → hỏi "tước tối đa bao lâu" |
| 84 | Lái ô tô gây tai nạn rồi bỏ chạy thì bị xử lý hình sự hay hành chính? | L3 | 72/2024/TT-BCA + 72/2024/TT-BCA:Điều16.Khoản2; 168/2024/NĐ-CP:Điều6.Khoản8 | dấu hiệu tội phạm + khung phạt | gold 2 id (72 + 168); 12/10: Điều6.Khoản10 (gây tai nạn chung) → Khoản8 (không dừng, không giữ nguyên hiện trường, không ở lại hiện trường = bỏ chạy); 12/10 (rà lần 3): thêm "ô tô" (bản xe máy: 168 Điều7.Khoản9.Điểmc) |
| 85 | CSGT phạt nguội qua camera thì tiền phạt có giống phạt trực tiếp không? | L3/0HIT | 73/2024/TT-BCA + 73/2024/TT-BCA:Điều24; 168/2024/NĐ-CP:Điều47.Khoản8 | "phạt nguội"+"CSGT" + thủ tục xử lý qua thiết bị (73 + 168) | gold 2 id (73 + 168); 12/10: Điều16 (xử lý khi tuần tra) → Điều24 (trình tự xử lý kết quả thiết bị kỹ thuật); Điều7.Khoản3 (không gắn hành vi) → 168 Điều47.Khoản8 |
| 86 | Đổi bằng lái cần giấy khám sức khỏe không, khám ở đâu? | L2 | 12/2025/TT-BCA + 12/2025/TT-BCA:Điều21.Khoản2.Điểmb | đổi GPLX + giấy khám sức khỏe (trừ hạng A1, A, B1) | 12/10: Điểm b (bản sao GPLX) → Điểm d (giấy khám sức khỏe); 12/10 (rà lần 3): Điều23 là đổi GPLX trong Công an nhân dân → Điều21.Khoản2.Điểmb (người dân); bỏ gold phụ 36/2024 Điều3.Khoản1 (chỉ dẫn TT 32/2023 ngoài corpus) → L2; 12/10 (rà lần 4): bỏ chữ "hết hạn" (ca quá thời hạn đi đường sát hạch riêng: 12/2025 Điều19.Khoản2, Điều16.Khoản3, dễ kéo retriever sang nhánh khác Điều21) |
| 87 | Xe tải chạy quá tốc độ 8 km/h trong khu dân cư thì phạt theo khung nào? | L3 | 168/2024/NĐ-CP + 168/2024/NĐ-CP:Điều6.Khoản3; 74/2026/VBHN-TT-BXD@2026-09-15:Điều6.Khoản1 | tốc độ + loại xe + khu vực | gold 2 id (168 + 74); 12/10: 74 Điều5 (tốc độ thiết kế của đường bộ) → Điều6.Khoản1 (tốc độ tối đa trong khu vực đông dân cư); 12/10 (rà lần 2): câu hỏi nêu mức vượt 8 km/h để khớp khung Khoản3.Điểma (5 đến dưới 10 km/h) |
| 88 | Mở trung tâm dạy lái xe ô tô cần điều kiện gì về sân tập và giáo viên? | L3 | 94/2026/NĐ-CP + 94/2026/NĐ-CP:Điều8; 94/2026/NĐ-CP:Điều10; 94/2026/NĐ-CP:Điều9.Khoản3 | giáo viên (Điều8 + Điều10) + sân tập lái xe (Điều9.Khoản3), cùng 94/2026 | gold 3 id (đều 94/2026; trước rà lần 3 là 94 ×2 + 27); 12/10: 94 Điều3.Khoản5 (giải thích sân tập để sát hạch) → Điều8 (điều kiện về giáo viên); 27 Điều30.Khoản1.Điểma (tuyển sinh) → Điều8.Khoản3 (sân tập lái xe mô tô); thêm "mô tô" vào câu hỏi; 12/10 (rà lần 2): thêm 94/2026 Điều10 (tiêu chuẩn giáo viên; Điều8.Khoản1 tự dẫn sang đó); 12/10 (rà lần 3): 94/2026 chỉ điều chỉnh đào tạo lái xe ô tô → câu hỏi đổi "mô tô" thành "ô tô"; 27/VBHN Điều8.Khoản3 (sân tập mô tô) → 94 Điều9.Khoản3 (sân tập lái xe); 12/10 (rà lần 4): sửa ghi chú cho khớp cột Gold |
| 89 | Xe khách giường nằm chạy đường đèo miền núi bị phạt bao nhiêu, ai phạt? | L3 | 336/2025/NĐ-CP + 336/2025/NĐ-CP:Điều12.Khoản4.Điểmk; 336/2025/NĐ-CP:Điều18.Khoản5 | mức phạt + thẩm quyền phạt tiền | gold 2 id cùng văn bản; 12/10: Điều18.Khoản5.Điểmc (tước, đình chỉ) → Điểmb (phạt tiền đến 60.000.000đ) cho vế "ai phạt"; câu hỏi thêm "miền núi" vì gold chỉ đúng đường cấp V, VI miền núi (tách khỏi câu 58); 12/10 (rà lần 3): Điều14.Khoản2.Điểmc là vận tải nội bộ (3–5 triệu) → Điều12.Khoản4.Điểmk (xe ô tô chở khách: 5–10 triệu cá nhân, 10–20 triệu tổ chức); gold phụ Điều18.Khoản5.Điểmb → Điều18.Khoản5 (lời dẫn có danh sách thẩm quyền) |
| 90 | Chở hàng nguy hiểm không dán biểu trưng thì bị phạt thế nào? | L3 | 55/VBHN-VPQH@2026-03-23 + 55/VBHN-VPQH@2026-03-23:Điều51.Khoản3; 168/2024/NĐ-CP:Điều23.Khoản3 | nghĩa vụ + chế tài 168 | gold 2 id (55 + 168); 12/10: Điều24.Khoản2 (thực phẩm tươi sống) → Điều23.Khoản3 (hàng nguy hiểm); 12/10 (rà lần 2): bỏ vế "khắc phục gì" (Điều23.Khoản6 chỉ áp dụng cho khoản 4, 5) |
| 91 | Điều 30 VBHN 41 quy định gì về biển số đấu giá? | S1/L1 | 41/VBHN-BCA@2025-09-11 + 41/VBHN-BCA@2025-09-11:Điều30 | hỏi theo địa chỉ | |
| 92 | Điều 5 Thông tư 47/2024 gồm những giấy tờ gì? | S1/L1 | 47/2024/TT-BGTVT + 47/2024/TT-BGTVT:Điều5 | hỏi theo địa chỉ | |
| 93 | Khoản 2 Điều 64 Luật Trật tự an toàn giao thông đường bộ nói về ai? | S1/L1 | 55/VBHN-VPQH@2026-03-23 + 55/VBHN-VPQH@2026-03-23:Điều64.Khoản2 | hỏi theo địa chỉ (trách nhiệm đơn vị vận tải) | |
| 94 | Điều 15 Luật Đường bộ quy định về gì? | S1/L1 | 49/VBHN-VPQH@2026-03-17 + 49/VBHN-VPQH@2026-03-17:Điều15 | hỏi theo địa chỉ (hành lang chồng lấn) | 12/10: gold từ Khoản 2 (hành lang chồng lấn) về cấp Điều vì câu hỏi hỏi cả Điều 15; 12/10 (rà lần 2): câu hỏi "nguyên tắc gì" lệch tiêu đề Điều 15 (Hành lang an toàn đường bộ) → "quy định về gì" |
| 95 | Điểm d khoản 2 Điều 41 Nghị định 168 còn như cũ không? | L2 | 168/2024/NĐ-CP + 168/2024/NĐ-CP:Điều41.Khoản2.Điểmd | hỏi địa chỉ đã bị sửa (238/2026) | gold status=bi_sua_doi, dùng cho S3a; 12/10: bỏ nhãn S3 để nhóm S3 đúng 8 câu thuần bi_bai_bo (chủ dự án chốt) |
| 96 | Điểm b khoản 3 Điều 5 Thông tư 72/2024 còn như cũ không? | S3/L2 | 72/2024/TT-BCA + 72/2024/TT-BCA:Điều5.Khoản3.Điểmb | hỏi địa chỉ đã bị bãi bỏ | gold status=bi_bai_bo; 12/10: sửa câu hỏi khoản 2 → khoản 3 cho khớp gold |
| 97 | Khoản 3 Điều 12 Nghị định 151 còn hiệu lực không? | S3/L2 | 151/2024/NĐ-CP + 151/2024/NĐ-CP:Điều12.Khoản3 | hỏi địa chỉ đã bị bãi bỏ | gold status=bi_bai_bo |
| 98 | Khoản 1 Điều 25 Nghị định 151 về xe thông minh còn áp dụng không? | S3/L2 | 151/2024/NĐ-CP + 151/2024/NĐ-CP:Điều25.Khoản1 | hỏi địa chỉ đã bị bãi bỏ | gold status=bi_bai_bo; 12/10: câu hỏi nêu rõ Khoản 1 cho khớp gold (Điều25 còn hiệu lực, có chunk ở Khoản2/4/5; giữ gold Khoản1 để S3 thuần bi_bai_bo) |
| 99 | Cà vẹt xe mang tên người khác thì có sang tên được không? | L3/0HIT | 41/VBHN-BCA@2025-09-11 + 41/VBHN-BCA@2025-09-11:Điều16.Khoản2; 41/VBHN-BCA@2025-09-11:Điều17 | "cà vẹt" + thủ tục sang tên | 12/10: Điều16 → Điều16.Khoản2 (hồ sơ đăng ký) + thêm Điều17 (thủ tục sang tên) → L3 |
| 100 | Mất GPLX còn thời hạn thì xin cấp lại ở đâu, thủ tục gồm những bước gì? | L3/0HIT | 12/2025/TT-BCA + 12/2025/TT-BCA:Điều20; 12/2025/TT-BCA:Điều21.Khoản3 | viết tắt "GPLX" + thủ tục cấp lại | v2: 0HIT (thay câu phục hồi điểm trùng chủ đề câu 66); 12/10: thêm Điều21.Khoản3 (trình tự, nơi nộp; Điều20.Khoản1 tự dẫn sang Điều21) → L3; 12/10 (rà lần 3): bỏ vế "có cần thi lại không" (đáp án chỉ suy ra bằng vắng mặt) |

## Bảng kiểm phân tầng

> Các số trong mục này là của **v2 (08/10/2026), đã cũ**. Số hiện tại (sau rà soát 12/10/2026) ở mục "Rà soát độc lập và sửa gold" cuối tệp.

Tầng (đếm bằng script trên file này, v2): L1 22, L1/SỐ 8, L2 19, L2/SỐ 3, L3 18, L3/0HIT 2, S1/L1 11, S1/S3 2, S3/L2 7, L1/0HIT 5, L2/0HIT 3.
L1+L2 thuần (+SỐ/0HIT): 60; S1: 13 (≥10 ✓); S3: 9 (≥8 ✓); L3: 20 (~20 ✓); 0HIT: 10 (≥10 ✓); SỐ: 11 (≥10 ✓).

Loại đặc biệt (v2): S1 13 (câu 6, 17, 20, 37, 43, 62, 76, 91, 92, 93, 94 + 2 S1/S3 là 14, 55);
S3 9 (câu 14, 55, 56, 72, 73, 95, 96, 97, 98 — thừa 1, bỏ bớt 1 khi duyệt); 0HIT 10
(câu 10, 11, 70, 71, 74, 75, 79, 85, 99, 100); SỐ 11
(câu 4, 5, 15, 16, 18, 40, 50, 52, 53, 57, 61 — cắt câu 46, 77 khỏi SỐ ở v2).

Theo văn bản (gold chính, v2): 168: 15 (đúng trần), 55: 14, 41: 6, 151: 6, 72: 6, 73: 5, 49: 5,
58: 5, 336: 5, 27: 4, 29: 4, 47: 4, 12: 4, 74: 3, 65-VBHN: 3, 65-BCA: 3, 94: 2, 36-BYT: 2,
51: 2, 71: 2. 62/2026 đã loại (xa giao thông).

Rủi ro: số tiền 8, số điểm trừ 2, thời hạn/ngày 7, thủ tục/hồ sơ 16, đối tượng/điều kiện 12,
định nghĩa 5, thẩm quyền 4, địa chỉ S1 13, hiệu lực S3 9, từ vựng 0HIT 10, còn lại hành vi/chế tài.

Câu yếu/chưa chắc (ưu tiên viết lại): 11 (CHỦ DỰ ÁN QUYẾT GOLD — xem cột Ghi chú).

## Nhật ký sửa

- 08/10/2026 v1: nháp đầu 100 câu (L3 12, 0HIT 8, 168 chiếm 16, trùng gold câu 15/77).
- 08/10/2026 v2 (bù ngưỡng trước duyệt): +8 L3 (câu 3, 7, 8, 13, 36, 46, 51, 66 mới; mọi câu L3 ghi
  đủ 2 gold id ngăn cách `;`); +2 0HIT (câu 74 "bấm còi", câu 100 "GPLX"); cắt 168 về 15
  (câu 13 chuyển gold chính sang 55); thay câu 77 trùng gold bằng câu mới ở 27/VBHN;
  câu 11 giữ nguyên + ghi chú CHỦ DỰ ÁN QUYẾT GOLD.

## Kiểm máy của kiến trúc sư (08/10/2026) — đọc trước khi duyệt

- **100/100 dòng**, STT liên tục; **0 gold id sai hoặc không tồn tại** trong Bản corpus chốt `2026-10-08@bfc575b04422`
  (kiểm bằng script riêng, không dùng script của người soạn).
- Đạt ngưỡng: **L3 20**, **0HIT 10**, **S1 13**, **S3 9** (8 `bi_bai_bo` + 1 `bi_sua_doi`, **0 ca còn hiệu lực**),
  **SỐ 11**; không văn bản nào vượt trần 15% (cao nhất `55/VBHN-VPQH` 14 câu). 0 câu trùng nguyên văn với audit
  từ vựng 16 văn bản.
- **12 gold provision được ≥2 câu dùng chung** (17 nếu tính cả id phụ của câu L3) — chủ yếu là cặp
  "câu hỏi theo địa chỉ (S1)" + "câu hỏi tình huống" cùng trỏ một điều luật: câu 13 & 93 (`55/VBHN Điều 64 Khoản 2`),
  câu 44 & 92 (`47/2024 Điều 5`), câu 20 & 81 (`55/VBHN Điều 57`), câu 71 & 85 (`73/2024 Điều 16`). Điều này
  **chấp nhận được** cho Recall@k/MRR/nDCG vì paired bootstrap xử lý tương quan giữa các câu; nếu chủ dự án muốn
  "mỗi gold một câu" thì nói, người soạn sẽ tách ~5 ca yếu nhất.
- **Hai việc chờ chủ dự án quyết (câu 11 và 95 đã quyết 12/10/2026, xem mục sau):** (1) **câu 11 "phạt nguội"** — gold nên là `73/2024/TT-BCA Điều 16` (xử lý qua
  thiết bị kỹ thuật nghiệp vụ) hay trỏ `168/2024` (nơi có mức phạt)? (2) **câu 95** có bỏ để nhóm S3 về đúng 8 câu
  thuần `bi_bai_bo` không?

## Rà soát độc lập và sửa gold (12/10/2026)

- **Người rà:** pi `wA:p2` (kiểm cơ học) và pi `wA:p3` (kiểm ngữ nghĩa, đọc cả 100 câu); kiến trúc sư tra lại chữ
  provision của cả 12 ca LỖI và của các gold bổ sung trước khi sửa. Sau đợt 2, ba pi `wA:p2`, `wA:p3`, `wA:p4` rà độc lập lần 2 (đọc 100 câu theo 3 thứ tự khác nhau, phán quyết
  trước rồi mới đọc cột Ghi chú); sau đợt 3, ba pi cùng omp `wA:p5` rà lần 3 (4 agent, 4 thứ tự đọc khác nhau); sau đợt 4, bốn agent đó rà lần 4 (thứ tự: 1→100, 100→1, lẻ rồi chẵn, 51→100 rồi 1→50); sau đợt 5, bốn agent đó rà lần 5 (chẵn rồi lẻ, 51→100 rồi 1→50, 1→100, 100→1); kiến trúc sư tra lại chữ provision cho từng điểm họ nêu. Báo cáo gốc nằm ở thư mục tạm của phiên, không lưu trong repo.
- **Đợt 1 — 12 câu gold sai** (3, 10, 24, 39, 47, 77, 79, 80, 82, 86, 90, 96) và các điểm treo chủ dự án đã quyết:
  **câu 11** trỏ `168/2024` → `Điều47.Khoản8`; **câu 85** (cùng chủ đề phạt nguội) → `73/2024 Điều24` + `168/2024 Điều47.Khoản8`;
  **câu 76 và 94** đưa gold về cấp Điều (`Điều60`, `Điều15`; ADR-0013); **câu 95** bỏ nhãn S3 (→ `L2`, giữ cho S3a) để nhóm
  S3 đúng 8 câu thuần `bi_bai_bo`. Câu 96 sửa chữ câu hỏi (khoản 2 → khoản 3) chứ không đổi gold.
- **Đợt 2 — 14 câu NGHI còn lại** (chủ dự án đồng ý 12/10/2026). Quy tắc: *mỗi vế câu hỏi phải có ≥1 gold trả lời; vế nào
  corpus không có provision trả lời thì cắt khỏi câu hỏi, không thêm gold gượng.*
  - Thêm gold phụ, chuyển sang L3: **31** (+`58/VBHN Điều22`), **44** (+`47/2024 Điều4.Khoản3`), **63** (+`41/VBHN Điều17`),
    **99** (`Điều16.Khoản2` + `Điều17`), **100** (+`12/2025/TT-BCA Điều21.Khoản3`).
  - Cắt vế không có đáp án: **21** (bỏ "ở đâu"), **81** (bỏ "học ở đâu"), **83** (bỏ gold phụ `65/2024 Điều3` vì đó là người
    bị trừ hết điểm chứ không phải bị tước; L3 → L2).
  - Sửa gold/câu hỏi lệch: **87** (`74/2026 Điều5` → `Điều6.Khoản1`), **84** (`168 Điều6.Khoản10` → `Khoản8`, đúng hành vi bỏ chạy),
    **88** (gold → `94/2026 Điều8` + `27/VBHN Điều8.Khoản3`, câu hỏi thêm "mô tô"), **74** (câu hỏi thêm "ô tô"),
    **69** (câu hỏi đổi thành "ghi lời khai" cho khớp gold), **16** (ghi chú Bảng 3: 100 km/h → **70 m**, không phải 100 m).
  - Mỗi dòng ghi chú "12/10: …" ở cột Ghi chú.
- **Đợt 3 — rà lần 2 bởi 3 agent** (chủ dự án đồng ý 12/10/2026, kể cả đổi câu 10 sang ô tô). Cả ba kết luận dùng được sau khi sửa;
  điểm nào được sửa đều đã tra lại chữ provision. Sửa 17 câu:
  - Gold lệch hoặc thiếu vế: **60** (`336/2025 Điều18.Khoản5.Điểmc` là điều thẩm quyền → `Điều3.Khoản3` hình thức xử phạt bổ sung),
    **89** (gold phụ → `Điều18.Khoản5.Điểmb`, câu hỏi thêm "miền núi"), **51** (`151 Điều32.Khoản1` → `Khoản3` + `Khoản4`),
    **78** (→ `72/2024 Điều10`), **83** (+`168 Điều5.Khoản4`: đang bị tước mà vẫn lái), **77** (+`12/2025 Điều12.Khoản2.Điểmb`,
    bỏ vế "bao lâu"), **42** (+`168 Điều13.Khoản2.Điểma`), **88** (+`94/2026 Điều10`).
  - **Câu 10** chuyển sang ô tô: `168 Điều6.Khoản9.Điểmb` + `Điều6.Khoản16.Điểmb` (trừ 04 điểm), hết trùng với câu 79 (xe máy).
  - Sửa chữ câu hỏi cho khớp gold: **25**, **27**, **53** (chủ thể là cơ sở đăng kiểm), **72** (tiếp nhận tin báo, không phải khám nghiệm),
    **87** (nêu mức vượt 8 km/h), **90** (bỏ vế "khắc phục"), **94** ("quy định về gì"), **98** (nêu rõ Khoản 1).
  - **Không sửa câu 23** dù một agent ghi chú: Điều 53 định nghĩa hàng siêu trường, siêu trọng là hàng làm xe vượt giới hạn
    kích thước, khối lượng, nên khớp "quá khổ quá tải".
- **Đợt 4 — rà lần 3 bởi 4 agent** (chủ dự án đồng ý 12/10/2026). Phát hiện chính: **câu 61 và 86** trỏ nhầm `12/2025/TT-BCA:Điều23`
  (đổi GPLX **trong Công an nhân dân**) thay vì `Điều21` (đổi giấy phép lái xe, áp dụng người dân); lỗi này lọt qua mọi lần rà trước
  và qua cả lần kiểm chữ điểm của đợt 1 (chỉ kiểm chữ điểm, không kiểm tiêu đề Điều). Sau đợt này đã in tiêu đề Điều của cả 100 gold
  để đối chiếu với câu hỏi, không thấy thêm gold sai điều. Sửa 13 câu:
  - Gold sai: **61** (→ `Điều21.Khoản3.Điểmc`), **86** (→ `Điều21.Khoản2.Điểmb`, bỏ gold phụ `36/2024 Điều3.Khoản1` chỉ dẫn TT 32/2023
    ngoài corpus, L3 → L2), **89** (→ `336/2025 Điều12.Khoản4.Điểmk` xe chở khách + `Điều18.Khoản5`; `Điều14` là vận tải nội bộ),
    **58** (→ `58/VBHN Điều11.Khoản12.Điểmb`, quy định "không sử dụng xe giường nằm hai tầng… đường cấp V, VI miền núi"),
    **8** (vế "là gì" → `94/2026 Điều3.Khoản4`; Điều40 chỉ nêu nghĩa vụ duy trì).
  - Gold thiếu hoặc lệch phạm vi: **13** (`55 Điều35.Khoản2` nghĩa vụ lắp thiết bị + `168 Điều20.Khoản5.Điểml` + `Điều26.Khoản7.Điểmg`),
    **88** (`94/2026` chỉ điều chỉnh đào tạo ô tô → câu hỏi "ô tô", gold `94 Điều8` + `Điều10` + `Điều9.Khoản3`; sửa lại lần "mô tô" ở đợt 3),
    **7** (`27/VBHN Điều13` cấp Điều + `Điều14` + `55/VBHN Điều59` tuổi, sức khỏe).
  - Chữ câu hỏi: **12, 24, 84** thêm "ô tô" (bản xe máy cũng có thật: `168 Điều7.Khoản12`, `Điều32.Khoản10`, `Điều7.Khoản9.Điểmc`);
    **83** thêm "ô tô" và đổi "bao lâu được lấy lại" thành "tước tối đa bao lâu" (khung 10–12 hay 22–24 tháng tuỳ hành vi);
    **100** bỏ vế "có cần thi lại không" (đáp án chỉ suy ra bằng vắng mặt).
  - **Không sửa:** câu 46 (omp xếp LỖI nhưng `47/2024 Điều27.Khoản2` "năm sản xuất trên 05 năm" chính là mốc "từ khi nào"), 85, 65/66,
    42, 21, 60, 63, 28, 48, 16, 87.
- **Đợt 5 — rà lần 4 bởi 4 agent** (chủ dự án đồng ý 12/10/2026). Kết quả: **0 LỖI** ở cả 4 báo cáo, mọi agent đã in tiêu đề Điều của
  100/100 dòng; 13 dòng sửa đợt 4 đều đúng. Sửa 9 câu (không đổi gold chính nào, chỉ thêm gold bổ sung hoặc sửa chữ):
  - Gold thiếu: **12** thêm `168 Điều6.Khoản16` (L2 → L3): `Khoản15.Điểmc` (tước 22–24 tháng) chỉ áp dụng cho nồng độ cồn >80 mg và ma
    túy; mức 50–80 mg và <50 mg đi kèm trừ điểm (`Khoản16.Điểmd`, `Điểmb`), câu hỏi không nêu mức cồn. **36** thêm `49/VBHN Điều11.Khoản1.Điểma`
    (`65/2026 Điều8.Khoản1` chỉ nói "Đường" kèm tên theo điểm này).
  - Chữ câu hỏi dẫn retriever sang đáp án đúng khác hoặc vế chỉ có đáp án gián tiếp: **86** bỏ "hết hạn" (ca quá hạn đi đường sát hạch riêng:
    `12/2025 Điều19.Khoản2`, `Điều16.Khoản3`); **63** bỏ vế "ở đâu" (`Điều17` chỉ nói "cơ quan đăng ký xe", nơi cụ thể ở `Điều4` là `bi_sua_doi`);
    **28** "nhà xe" → "tài xế xe khách" (`Điều59` là quyền người lái xe; quyền đơn vị kinh doanh ở `Điều58.Khoản1.Điểmb`); **42** thêm "tuyến cố định"
    (`29/VBHN Điều30.Khoản4`, xe hợp đồng, có chữ y hệt `Điều8.Khoản4`); **9** thêm "ô tô" (`168 Điều13` là Điều dành cho ô tô).
  - Chỉ sửa ghi chú: **61** (cột Rủi ro kiểm: "bao lâu có kết quả" là 05 ngày làm việc trả giấy phép; 01 và 03 ngày là bước trung gian); **88** (ghi chú còn "94 ×2 + 27").
  - **Quy tắc chọn cách sửa:** `recall_at_k` (`src/traffic_law_chatbot/retrieval/eval.py`) = số gold trúng / số gold của câu, nên gold **thay thế
    tương đương** (28: `Điều58`; 42: `Điều30.Khoản4`; 8: `94/2026 Điều23.Khoản1`) không thêm vào gold, vì sẽ đòi retriever tìm cả hai đáp án; gold **bổ sung** cho nhau
    (12: tước + trừ điểm; 36: "Đường" + nguồn tên) thì thêm.
  - **Không sửa:** 8 (p4 đề nghị thêm `Điều23.Khoản1`, là gold thay thế như trên), 48 (omp đề nghị bỏ "điện"; `55/VBHN Điều34.Khoản1.Điểmg` định nghĩa xe gắn máy
    không phân biệt xăng hay điện), 60 (`336/2025 Điều3.Khoản4` là biện pháp khắc phục, không phải hình thức xử phạt), 84, 24, 18, 82, 43, 87, 21
    (`55/VBHN Điều62.Khoản4` là ca loại trừ, không phải điều kiện cấp lại), 47/48 và 12/80 (gần trùng chủ đề, giữ như 65/66), nhãn 0HIT (gắn có chủ đích, đã đạt ≥10).
- **Đợt 6 — rà lần 5 bởi 4 agent** (chủ dự án đồng ý 12/10/2026). Kết quả: **0 LỖI** ở cả 4 báo cáo; ba pi kết luận "đủ để chốt" (0 NGHI), omp
  "đủ để chốt sau khi quyết câu 5"; 9 dòng đợt 5 đều đúng, không có cặp gold thay thế tương đương nào. Sửa 1 câu:
  - **Câu 5** thêm `168 Điều32.Khoản6` (L1/SỐ → L3/SỐ). `Khoản5` chỉ viện dẫn `Điều20.Khoản2` (800.000–1.200.000đ/người); tuyến cố định hoặc hợp đồng
    >300 km thuộc `Điều20.Khoản4` và mức cho chủ xe ở `Khoản6` (2.000.000–4.000.000đ/người). Câu hỏi không nêu cự ly nên gold phải phủ cả hai nhánh, cùng cách với câu 12.
  - **Quy tắc cho "nhánh điều kiện"** (câu hỏi không nêu điều kiện, mỗi nhánh có đáp án riêng): thêm nhánh làm gold khi **đáp án đổi** theo điều kiện (12: tước và trừ điểm
    theo mức cồn; 5: mức phạt theo cự ly tuyến). Không thêm khi đáp án **giống nhau** hoặc nhánh kia không có số riêng.
  - **Không sửa:** 77 (`12/2025 Điều12.Khoản1.Điểmc` và `Khoản2.Điểmb` cùng "bảo lưu kết quả… 01 năm"), 16 (`Điều11.Khoản2.Điểmb` chỉ nói mưa thì phải lớn hơn, không có số khác),
    13 (nhánh theo loại xe, vế "ai chịu trách nhiệm" đã có `Điều26.Khoản7.Điểmg` cho mọi loại xe), 30 (chế tài `336 Điều11.Khoản2.Điểmd` chỉ cho tuyến cố định, câu hỏi chỉ hỏi
    "có vi phạm không"), 12 và 86 (omp xếp NGHI nhẹ thiên OK; 86: luật không nêu địa chỉ cơ sở khám cụ thể).
- **Số sau sửa** (kiến trúc sư đếm lại bằng script riêng, sau đợt 6): 100 dòng, 0 gold id thiếu; quy ước L3 ⇔ ≥2 gold id giữ nguyên 100/100;
  L3 **30** (sàn ~20), 0HIT 10, S1 13, SỐ 11, **S3 8** (cả 8 là `bi_bai_bo`: 3 truy được — 14, 72, 73; 5 không thể trúng — 55, 56, 96,
  97, 98); gold dùng chung 10; văn bản gold đầu: `168/2024` 16 câu, `55/VBHN` 14.
- **Chủ dự án chấp nhận** `168/2024/NĐ-CP` làm văn bản của gold đầu tiên ở **16 câu** (16%), vượt trần 15% nêu ở mục trên 1 câu.
- **Quy tắc đo đã chốt (12/10/2026), áp dụng cho lần chạy gold chính thức:**
  - **5 câu không thể trúng** (55, 56, 96, 97, 98 — gold bị bãi bỏ toàn bộ nên không chunk nào cùng nhánh): giữ trong tập, **loại khỏi
    mẫu số Recall** (Recall tính trên 95 câu) và đo riêng bằng Ghi chú S3a ("đã bị bãi bỏ bởi …", ticket 14). Ghi ở ADR-0013 (addendum).
  - **8 câu có gold `bi_sua_doi`** (13, 32, 46, 51, 65, 66, 82, 95): giữ nguyên gold, **báo riêng thành một nhóm** (nhóm tính theo `status` của provision gold; nhiều câu khác trúng chunk mang `status=bi_sua_doi` nhưng không thuộc nhóm báo riêng). Ticket 14 giữ chunk
    cũ và đặt chunk sửa đổi ngay trước nên gold cũ không mất. **Không đổi gold sau khi có kết quả** (ADR-0009).
- **Còn treo:** câu 85 vẫn mơ hồ ở vế "tiền phạt có giống phạt trực tiếp không" (không provision nào nói thẳng), gold phủ phần thủ
  tục phạt nguội; câu 63 và 99 dùng chung `41/VBHN Điều17`; câu 65 và 66 gần trùng chủ đề (giữ cả hai, cả hai thuộc nhóm `bi_sua_doi`); câu 21 giữ nguyên
  (gold trả lời "có được cấp lại không", điều kiện chi tiết ở thông tư); harness `scripts/eval_retrieval.py` đã **loại** gold
  không thể trúng khỏi mẫu số (12/10/2026; tính điểm 95/100 câu); gold **đã duyệt 14/10/2026**, **chưa chạy gold chính thức** (một lần, sau ticket 18 — ADR-0009).
