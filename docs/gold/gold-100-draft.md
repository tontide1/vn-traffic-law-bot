# Gold set 100 câu — NHÁP cho P2 (chưa duyệt)

Người soạn: omp (Muse Spark 1.3 Contributor) — độc lập với người viết retriever.
Corpus: Bản chốt `2026-10-08@bfc575b04422` (`docs/corpus/artifacts/provisions.jsonl`).
Luật soạn: chỉ đọc provision + chữ luật, KHÔNG chạy retrieval; mỗi câu hỏi bằng ngôn ngữ người dùng thật;
gold = địa chỉ provision đã sinh ra câu hỏi. Không dùng lại câu trong `lexical-audit-16-html.md`.
Chủ dự án duyệt + viết lại theo đợt 25 câu (PLAN).

Cột: STT | câu hỏi | tầng | gold `doc_id` + `provision_id` | rủi ro kiểm | ghi chú.
Tầng: L1 (một provision), L2 (ghép lời dẫn Khoản↔Điểm / cần biết loại phương tiện), L3 (≥2 provision).
Loại đặc biệt trong cột tầng: S1 (hỏi theo địa chỉ pháp lý), S3 (gold đã bị sửa/bãi bỏ), 0HIT (chứa cụm đời thường
mà corpus 0 hit hoặc viết tắt), SỐ (đáp án là con số pháp lý).

| STT | Câu hỏi | Tầng | Gold | Rủi ro kiểm | Ghi chú |
|---|---|---|---|---|---|
| 1 | Lái ô tô mà cứ cầm điện thoại nhắn tin thì bị phạt bao nhiêu? | L2 | 168/2024/NĐ-CP + 168/2024/NĐ-CP:Điều6.Khoản5.Điểmh | số tiền (4–6 triệu, ghép lời dẫn Khoản 5) | |
| 2 | Chạy xe máy không cài quai mũ bảo hiểm có bị phạt không? | L2 | 168/2024/NĐ-CP + 168/2024/NĐ-CP:Điều7.Khoản2.Điểmh | đối tượng áp dụng (xe mô tô/xe máy) | |
| 3 | Điều 7 Nghị định 168/2024 quy định xử phạt những xe gì? | S1/L1 | 168/2024/NĐ-CP + 168/2024/NĐ-CP:Điều7 | hỏi theo địa chỉ | yếu: câu địa chỉ khô, chủ dự án viết lại cho tự nhiên |
| 4 | Tổ chức đua xe trái phép bị phạt bao nhiêu tiền? | L1/SỐ | 168/2024/NĐ-CP + 168/2024/NĐ-CP:Điều35.Khoản2 | số tiền (40–50 triệu cá nhân) | |
| 5 | Xe khách chở quá số người quy định thì chủ xe bị phạt thế nào? | L1/SỐ | 168/2024/NĐ-CP + 168/2024/NĐ-CP:Điều32.Khoản5 | số tiền + trần phạt 75 triệu | |
| 6 | Điều 48 Nghị định 168/2024 nói về việc gì? | S1/L1 | 168/2024/NĐ-CP + 168/2024/NĐ-CP:Điều48 | hỏi theo địa chỉ | |
| 7 | Trường dạy lái xe có được nhận học viên không đủ điều kiện không? | L1 | 27/VBHN-BXD@2026-06-12 + 27/VBHN-BXD@2026-06-12:Điều30.Khoản1.Điểma | tuyển sinh đúng đối tượng | |
| 8 | Xe tập lái bị thu hồi giấy phép trong trường hợp nào? | L1 | 94/2026/NĐ-CP + 94/2026/NĐ-CP:Điều17.Khoản1 | thu hồi giấy phép xe tập lái | |
| 9 | Xe hết hạn đăng kiểm dưới 1 tháng có bị phạt không? | L2 | 168/2024/NĐ-CP + 168/2024/NĐ-CP:Điều13.Khoản5.Điểma | thời hạn + loại giấy tờ | dùng chữ "đăng kiểm" đời thường |
| 10 | Vượt đèn đỏ thì bị trừ mấy điểm bằng lái? | L2/0HIT | 168/2024/NĐ-CP + 168/2024/NĐ-CP:Điều7.Khoản12 | số điểm trừ + cụm 0 hit "vượt đèn đỏ" | gold là Khoản trừ điểm chung của Điều 7 |
| 11 | Bị phạt nguội thì phải làm gì tiếp theo? | L1/0HIT | 73/2024/TT-BCA + 73/2024/TT-BCA:Điều16 | thủ tục + cụm 0 hit "phạt nguội" | gold là Điều xử lý vi phạm khi tuần tra — chủ dự án kiểm có đúng chỗ xử lý qua thiết bị không |
| 12 | Lái xe sau khi uống rượu bia thì ngoài phạt tiền còn bị gì nữa? | L2 | 168/2024/NĐ-CP + 168/2024/NĐ-CP:Điều6.Khoản15 | hình phạt bổ sung (tước GPLX) | tránh chữ "nồng độ cồn" |
| 13 | Xe tải không lắp thiết bị ghi hình tài xế có bị phạt không? | L2 | 168/2024/NĐ-CP + 168/2024/NĐ-CP:Điều20.Khoản5.Điểml | đối tượng (xe ≥8 chỗ kinh doanh vận tải) | "xe tải" 4 hit — kiểm từ vựng yếu |
| 14 | Điểm đ khoản 17 Điều 32 Nghị định 168 còn hiệu lực không? | S1/S3 | 168/2024/NĐ-CP + 168/2024/NĐ-CP:Điều32.Khoản17.Điểmđ | hỏi địa chỉ đã bị bãi bỏ (238/2026) | gold status=bi_bai_bo |
| 15 | Xe bốn bánh chở người chạy tối đa bao nhiêu km/h? | L1/SỐ | 74/2026/VBHN-TT-BXD@2026-09-15 + 74/2026/VBHN-TT-BXD@2026-09-15:Điều8.Khoản1 | số (30 km/h) | |
| 16 | Đi 100 km/h thì phải giữ khoảng cách với xe trước bao nhiêu mét? | L2/SỐ | 74/2026/VBHN-TT-BXD@2026-09-15 + 74/2026/VBHN-TT-BXD@2026-09-15:Điều11.Khoản2.Điểma | số (Bảng 3: 100 km/h → 100 m) | cần đọc nhãn điểm a + bảng trích |
| 17 | Điều 4 VBHN 74/2026 nói về nguyên tắc gì? | S1/L1 | 74/2026/VBHN-TT-BXD@2026-09-15 + 74/2026/VBHN-TT-BXD@2026-09-15:Điều4 | hỏi theo địa chỉ | |
| 18 | Tài xế xe tải được lái liên tục tối đa mấy tiếng? | L1/SỐ | 55/VBHN-VPQH@2026-03-23 + 55/VBHN-VPQH@2026-03-23:Điều64.Khoản1 | số (04 giờ) | |
| 19 | Trẻ con ngồi sau xe máy có phải đội mũ bảo hiểm không? | L1 | 55/VBHN-VPQH@2026-03-23 + 55/VBHN-VPQH@2026-03-23:Điều33.Khoản2 | đối tượng (người được chở) | |
| 20 | Điều 57 Luật Trật tự an toàn giao thông đường bộ quy định về gì? | S1/L1 | 55/VBHN-VPQH@2026-03-23 + 55/VBHN-VPQH@2026-03-23:Điều57 | hỏi theo địa chỉ (GPLX) | |
| 21 | Mất bằng lái thì xin cấp lại ở đâu, cần điều kiện gì? | L2 | 55/VBHN-VPQH@2026-03-23 + 55/VBHN-VPQH@2026-03-23:Điều62.Khoản2 | thủ tục + viết tắt 0 hit "bằng lái" | 0HIT nhẹ (luật viết "giấy phép lái xe") |
| 22 | Lạng lách đánh võng có bị cấm không? | L1 | 55/VBHN-VPQH@2026-03-23 + 55/VBHN-VPQH@2026-03-23:Điều9.Khoản5 | hành vi bị nghiêm cấm | |
| 23 | Xe chở hàng quá khổ quá tải đi đường cần tuân thủ gì? | L1 | 55/VBHN-VPQH@2026-03-23 + 55/VBHN-VPQH@2026-03-23:Điều53 | xe siêu trường siêu trọng | |
| 24 | Giao xe cho người không có bằng lái thì chủ xe có bị phạt không? | L2 | 55/VBHN-VPQH@2026-03-23 + 55/VBHN-VPQH@2026-03-23:Điều9.Khoản1 | chủ thể vi phạm (người giao xe) | |
| 25 | Chở hàng cấm lưu thông trên đường bị xử lý thế nào? | L1 | 55/VBHN-VPQH@2026-03-23 + 55/VBHN-VPQH@2026-03-23:Điều9.Khoản14 | hàng cấm/động vật hoang dã | |
| 26 | Hành lang an toàn đường bộ là dải đất thế nào? | L1 | 49/VBHN-VPQH@2026-03-17 + 49/VBHN-VPQH@2026-03-17:Điều2.Khoản5 | định nghĩa | |
| 27 | Tuyến xe buýt mới mở có phải tuân thủ điều kiện gì khi chạy? | L1 | 29/VBHN-BXD@2026-06-12 + 29/VBHN-BXD@2026-06-12:Điều17.Khoản1 | điều kiện kinh doanh xe buýt | |
| 28 | Nhà xe được từ chối chở khách nào? | L1 | 49/VBHN-VPQH@2026-03-17 + 49/VBHN-VPQH@2026-03-17:Điều59.Khoản1 | quyền từ chối vận tải | |
| 29 | Ai công bố tải trọng cho phép của đường tỉnh? | L1 | 49/VBHN-VPQH@2026-03-17 + 49/VBHN-VPQH@2026-03-17:Điều27.Khoản3.Điểmb | thẩm quyền | |
| 30 | Xe khách thu tiền vé sai giá niêm yết có vi phạm không? | L1 | 49/VBHN-VPQH@2026-03-17 + 49/VBHN-VPQH@2026-03-17:Điều59.Khoản4 | nghĩa vụ thu đúng giá vé | |
| 31 | Muốn mở tuyến xe khách cố định mới thì đăng ký ở đâu? | L2 | 58/VBHN-BXD@2026-07-02 + 58/VBHN-BXD@2026-07-02#p1:Điều4.Khoản1 | điều kiện + thủ tục đăng ký tuyến | |
| 32 | Đổi chủ xe thì có phải xin cấp lại phù hiệu không? | L2 | 58/VBHN-BXD@2026-07-02 + 58/VBHN-BXD@2026-07-02#p1:Điều23.Khoản7 | thủ tục cấp lại phù hiệu | |
| 33 | Bán xe rồi thì phù hiệu cũ có bị thu hồi không? | L1 | 58/VBHN-BXD@2026-07-02 + 58/VBHN-BXD@2026-07-02#p1:Điều23.Khoản10.Điểmđ | thu hồi phù hiệu | |
| 34 | Giấy phép liên vận GMS bị rách thì làm lại thế nào? | L2 | 58/VBHN-BXD@2026-07-02 + 58/VBHN-BXD@2026-07-02#p1:Điều35.Khoản5 | thủ tục cấp lại + loại giấy phép | |
| 35 | Hợp đồng xe du lịch có bắt buộc ký bằng văn bản không? | L1 | 58/VBHN-BXD@2026-07-02 + 58/VBHN-BXD@2026-07-02#p1:Điều7.Khoản7.Điểma | hình thức hợp đồng | |
| 36 | Quốc lộ 1 có giao cho tỉnh quản lý không? | L1 | 65/2026/VBHN-BXD@2026-08-27 + 65/2026/VBHN-BXD@2026-08-27:Điều4.Khoản2 | phân cấp (quốc lộ không phân cấp) | |
| 37 | Điều 20 VBHN 65/2026 quy định về việc gì? | S1/L1 | 65/2026/VBHN-BXD@2026-08-27 + 65/2026/VBHN-BXD@2026-08-27:Điều20 | hỏi theo địa chỉ | |
| 38 | Muốn đào tạo thẩm tra viên an toàn giao thông thì xin phép ai? | L1 | 65/2026/VBHN-BXD@2026-08-27 + 65/2026/VBHN-BXD@2026-08-27:Điều37.Khoản3.Điểma | thẩm quyền chấp thuận | |
| 39 | Hồ sơ học lái xe gồm những gì, nộp ở đâu? | L2 | 27/VBHN-BXD@2026-06-12 + 27/VBHN-BXD@2026-06-12:Điều13 | thủ tục + thành phần hồ sơ | |
| 40 | Học lái xe hạng B mà trượt xét tốt nghiệp quá 1 năm thì sao? | L2/SỐ | 27/VBHN-BXD@2026-06-12 + 27/VBHN-BXD@2026-06-12:Điều6.Khoản5 | thời hạn (01 năm) + hậu quả | |
| 41 | Mở bến xe mới cần giấy tờ gì về đường ra vào? | L1 | 29/VBHN-BXD@2026-06-12 + 29/VBHN-BXD@2026-06-12:Điều38.Khoản2.Điểmb | thành phần hồ sơ | |
| 42 | Xe khách có bắt buộc mang theo bình chữa cháy không? | L1 | 29/VBHN-BXD@2026-06-12 + 29/VBHN-BXD@2026-06-12:Điều8.Khoản4 | trang bị an toàn | |
| 43 | Điều 10 VBHN 29/2026 quy định về gì? | S1/L1 | 29/VBHN-BXD@2026-06-12 + 29/VBHN-BXD@2026-06-12:Điều10 | hỏi theo địa chỉ | |
| 44 | Xe mới mua có được miễn kiểm định lần đầu không, cần giấy gì? | L2 | 47/2024/TT-BGTVT + 47/2024/TT-BGTVT:Điều5 | thủ tục + điều kiện miễn kiểm định | |
| 45 | Mất giấy kiểm định xe thì xin cấp lại thế nào? | L2 | 47/2024/TT-BGTVT + 47/2024/TT-BGTVT:Điều15 | thủ tục cấp lại | |
| 46 | Xe máy cũ trên 5 năm có phải đi kiểm tra khí thải không? | L2/SỐ | 47/2024/TT-BGTVT + 47/2024/TT-BGTVT:Điều27.Khoản2 | thời hạn (05 năm) + đối tượng | |
| 47 | Người chạy xe ôm có phải khám sức khỏe định kỳ không? | L2 | 36/2024/TT-BYT + 36/2024/TT-BYT:Điều1.Khoản1 | đối tượng áp dụng | |
| 48 | Đi xe gắn máy điện có phải khám sức khỏe lái xe không? | L1 | 36/2024/TT-BYT + 36/2024/TT-BYT:Điều1.Khoản2 | loại trừ (xe gắn máy) | |
| 49 | Quy chuẩn báo hiệu đường bộ mới nhất là quy chuẩn nào? | L1 | 51/2024/TT-BGTVT + 51/2024/TT-BGTVT#p1:Điều1 | QCVN 41:2024 | |
| 50 | Thông tư 51/2024 về báo hiệu đường bộ có hiệu lực từ khi nào? | L1/SỐ | 51/2024/TT-BGTVT + 51/2024/TT-BGTVT#p1:Điều2.Khoản1 | ngày hiệu lực (01/01/2025) | |
| 51 | Giấy phép lái xe có những thông tin gì trong cơ sở dữ liệu? | L1 | 151/2024/NĐ-CP + 151/2024/NĐ-CP:Điều11.Khoản1 | dữ liệu đăng ký, quản lý xe | thay câu 62/2026 xa giao thông |
| 52 | Thông tư 71/2025 có hiệu lực từ ngày nào? | L1/SỐ | 71/2025/TT-BXD + 71/2025/TT-BXD:Điều65 | ngày hiệu lực (31/12/2025) | |
| 53 | Nộp hồ sơ đăng kiểm qua bưu điện thì bao lâu được kiểm tra hồ sơ? | L2/SỐ | 71/2025/TT-BXD + 71/2025/TT-BXD:Điều37.Điểmb | thời hạn (01 ngày làm việc) | |
| 54 | Xe tay lái nghịch của khách nước ngoài được vào Việt Nam du lịch không? | L2 | 151/2024/NĐ-CP + 151/2024/NĐ-CP:Điều32.Khoản1 | đối tượng + điều kiện xe nước ngoài | |
| 55 | Điều 18 Nghị định 151/2024 còn hiệu lực không? | S1/S3 | 151/2024/NĐ-CP + 151/2024/NĐ-CP:Điều18 | hỏi địa chỉ đã bị bãi bỏ (xe ưu tiên) | gold status=bi_bai_bo |
| 56 | Bộ Lao động còn phải dạy luật giao thông trong trường nghề không? | S3/L2 | 151/2024/NĐ-CP + 151/2024/NĐ-CP:Điều8 | nội dung đã bị bãi bỏ (Điều 8) | gold status=bi_bai_bo; hỏi đời thường về điều hết hiệu lực |
| 57 | Không xây đường bồi hoàn khi làm hư đường thì bị phạt bao nhiêu? | L1/SỐ | 336/2025/NĐ-CP + 336/2025/NĐ-CP:Điều8.Khoản6 | số tiền (15–20 triệu cá nhân) | |
| 58 | Xe giường nằm 2 tầng có được chạy đường đèo cấp VI không? | L2 | 336/2025/NĐ-CP + 336/2025/NĐ-CP:Điều14.Khoản2.Điểmc | đối tượng + loại đường | |
| 59 | Làm tắc cống thoát nước của đường có bị phạt không? | L1 | 336/2025/NĐ-CP + 336/2025/NĐ-CP:Điều5.Khoản4.Điểmđ | hành vi vi phạm kết cấu đường | |
| 60 | Ngoài phạt tiền, vi phạm đường bộ còn bị hình thức gì? | L1 | 336/2025/NĐ-CP + 336/2025/NĐ-CP:Điều18.Khoản5.Điểmc | hình phạt bổ sung (tước/đình chỉ) | |
| 61 | Nộp hồ sơ đổi bằng lái thì bao lâu có kết quả? | L1/SỐ | 12/2025/TT-BCA + 12/2025/TT-BCA:Điều23.Khoản3.Điểmc | thời hạn (01 ngày làm việc) | |
| 62 | Điều 20 Thông tư 12/2025 quy định về việc gì? | S1/L1 | 12/2025/TT-BCA + 12/2025/TT-BCA:Điều20 | hỏi theo địa chỉ (cấp lại GPLX) | |
| 63 | Bán xe máy cũ thì làm thủ tục sang tên ở đâu, cần gì? | L2 | 41/VBHN-BCA@2025-09-11 + 41/VBHN-BCA@2025-09-11:Điều16 | thủ tục sang tên | |
| 64 | Trúng đấu giá biển số đẹp thì quản lý biển số thế nào? | L1 | 41/VBHN-BCA@2025-09-11 + 41/VBHN-BCA@2025-09-11:Điều30 | biển số trúng đấu giá | |
| 65 | Bài kiểm tra phục hồi điểm bằng lái gồm những nội dung gì? | L1 | 65/2024/TT-BCA + 65/2024/TT-BCA:Điều6.Khoản1 | nội dung kiểm tra | thay câu cà vẹt-sang tên (gold chưa chắc); 0HIT bù ở câu 99 |
| 66 | Ai được dự thi kiểm tra để phục hồi điểm bằng lái? | L1 | 65/2024/TT-BCA + 65/2024/TT-BCA:Điều3 | đối tượng kiểm tra phục hồi điểm | |
| 67 | Kinh phí tổ chức thi phục hồi điểm lấy từ đâu? | L1 | 65/2024/TT-BCA + 65/2024/TT-BCA:Điều9 | kinh phí kiểm tra | |
| 68 | Gặp tai nạn trên đường thì gọi báo cho ai? | L1 | 72/2024/TT-BCA + 72/2024/TT-BCA:Điều4.Khoản1 | tiếp nhận tin báo | |
| 69 | Công an khám nghiệm hiện trường tai nạn thì ghi những gì? | L2 | 72/2024/TT-BCA + 72/2024/TT-BCA:Điều11.Khoản2 | nội dung ghi lời khai | |
| 70 | CSGT có được dừng xe đang chạy để kiểm tra không? | L1/0HIT | 73/2024/TT-BCA + 73/2024/TT-BCA:Điều12.Khoản1 | thẩm quyền + viết tắt 0 hit "CSGT" | |
| 71 | Đang tuần tra thì CSGT xử lý vi phạm thế nào? | L1/0HIT | 73/2024/TT-BCA + 73/2024/TT-BCA:Điều16 | thủ tục + viết tắt "CSGT" | |
| 72 | Đội CSGT công an huyện còn được khám nghiệm tai nạn không? | S3/L2 | 72/2024/TT-BCA + 72/2024/TT-BCA:Điều4.Khoản1.Điểmc | nội dung đã bị bãi bỏ (cấp huyện) | gold status=bi_bai_bo |
| 73 | Trưởng công an huyện còn được huy động lực lượng phối hợp không? | S3/L2 | 73/2024/TT-BCA + 73/2024/TT-BCA:Điều29.Khoản1.Điểmc | nội dung đã bị bãi bỏ (cấp huyện) | gold status=bi_bai_bo |
| 74 | CSGT ra hiệu lệnh dừng xe bằng cách nào? | L1 | 73/2024/TT-BCA + 73/2024/TT-BCA:Điều13.Khoản1 | hiệu lệnh dừng phương tiện | thay câu bấm còi (gold cũ chưa chắc); 0HIT bù ở câu 85 |
| 75 | GPLX quốc tế dùng ở Việt Nam được không? | L1/0HIT | 55/VBHN-VPQH@2026-03-23 + 55/VBHN-VPQH@2026-03-23:Điều57.Khoản8 | viết tắt "GPLX" + GPLX quốc tế | |
| 76 | Điều 60 Luật Trật tự an toàn giao thông đường bộ nói về gì? | S1/L1 | 55/VBHN-VPQH@2026-03-23 + 55/VBHN-VPQH@2026-03-23:Điều60.Khoản4 | hỏi theo địa chỉ (nâng hạng GPLX) | gold là Khoản 4 (thời gian lái xe an toàn) |
| 77 | Xe chở người 4 bánh chạy trong khu du lịch tối đa mấy km/h? | L2/SỐ | 74/2026/VBHN-TT-BXD@2026-09-15 + 74/2026/VBHN-TT-BXD@2026-09-15:Điều8.Khoản1 | số (30 km/h) + phạm vi áp dụng | gần trùng câu 15 — chủ dự án chọn 1 trong 2 |
| 78 | Tai nạn xảy ra thì công an tạm giữ xe thế nào? | L2 | 72/2024/TT-BCA + 72/2024/TT-BCA:Điều10.Khoản1 | tạm giữ phương tiện khi tai nạn | |
| 79 | Vượt đèn đỏ bằng xe máy thì bị phạt tiền hay trừ điểm? | L3/0HIT | 168/2024/NĐ-CP + 168/2024/NĐ-CP:Điều7.Khoản3 | phạt tiền + trừ điểm cùng hành vi | cần 2 provision (Khoản phạt + Khoản trừ điểm) |
| 80 | Uống rượu lái ô tô: mức phạt cao nhất và có bị giữ bằng không? | L3 | 168/2024/NĐ-CP + 168/2024/NĐ-CP:Điều35.Khoản2 | phạt tiền + hình phạt bổ sung | cần Khoản phạt + Điều tước GPLX |
| 81 | Muốn lái xe khách 16 chỗ thì cần bằng hạng gì và học ở đâu? | L3 | 55/VBHN-VPQH@2026-03-23 + 55/VBHN-VPQH@2026-03-23:Điều57 | hạng GPLX + cơ sở đào tạo (27-VBHN) | cần Luật 36 + 27/VBHN Điều 13 |
| 82 | Xe mới mua: có phải đăng ký biển số trước rồi mới đi kiểm định không? | L3 | 41/VBHN-BCA@2025-09-11 + 41/VBHN-BCA@2025-09-11:Điều1.Khoản1 | trình tự đăng ký → kiểm định (41 + 47) | cần 41-VBHN + 47/2024 Điều 5 |
| 95 | Điểm d khoản 2 Điều 41 Nghị định 168 còn như cũ không? | S3/L2 | 168/2024/NĐ-CP + 168/2024/NĐ-CP:Điều41.Khoản2.Điểmd | hỏi địa chỉ đã bị sửa (238/2026) | gold status=bi_sua_doi; kiểm phân biệt sửa vs bãi |
| 83 | Bị tước bằng lái thì có được lái xe đi làm không, bao lâu được lấy lại? | L3 | 168/2024/NĐ-CP + 168/2024/NĐ-CP:Điều6.Khoản15 | tước GPLX + thời hạn + hậu quả | cần Khoản tước + quy định thi lại (65/2024) |
| 84 | Gây tai nạn rồi bỏ chạy thì bị xử lý hình sự hay hành chính? | L3 | 72/2024/TT-BCA + 72/2024/TT-BCA:Điều16.Khoản2 | dấu hiệu tội phạm + xử lý hành chính | cần 72/2024 + 168/2024 |
| 85 | CSGT phạt nguội qua camera thì tiền phạt có giống phạt trực tiếp không? | L3/0HIT | 73/2024/TT-BCA + 73/2024/TT-BCA:Điều16 | "phạt nguội"+"CSGT" + mức phạt 168 | cần 73/2024 + 168/2024 Điều 7 |
| 86 | Đổi bằng lái hết hạn cần giấy khám sức khỏe không, khám ở đâu? | L3 | 12/2025/TT-BCA + 12/2025/TT-BCA:Điều23.Khoản2.Điểmb | đổi GPLX + khám sức khỏe (36-BYT) | cần 12/2025 + 36/2024/TT-BYT |
| 87 | Xe tải chạy quá tốc độ trong khu dân cư thì phạt theo khung nào? | L3 | 168/2024/NĐ-CP + 168/2024/NĐ-CP:Điều6.Khoản3 | tốc độ + loại xe + khu vực | cần Điều 6 + 74-VBHN tốc độ khu dân cư |
| 88 | Mở trung tâm dạy lái xe cần điều kiện gì về sân tập và giáo viên? | L3 | 94/2026/NĐ-CP + 94/2026/NĐ-CP:Điều3.Khoản5 | sân tập (94) + giáo viên (27-VBHN) | cần 94/2026 + 27/VBHN |
| 89 | Xe khách giường nằm chạy đường đèo bị phạt bao nhiêu, ai phạt? | L3 | 336/2025/NĐ-CP + 336/2025/NĐ-CP:Điều14.Khoản2.Điểmc | mức phạt + thẩm quyền | cần 336 Điều 14 + Điều thẩm quyền |
| 90 | Chở hàng nguy hiểm không dán biểu trưng thì bị phạt và khắc phục gì? | L3 | 55/VBHN-VPQH@2026-03-23 + 55/VBHN-VPQH@2026-03-23:Điều51.Khoản3 | nghĩa vụ + chế tài 168 | cần Luật 36 + 168/2024 |
| 91 | Điều 30 VBHN 41 quy định gì về biển số đấu giá? | S1/L1 | 41/VBHN-BCA@2025-09-11 + 41/VBHN-BCA@2025-09-11:Điều30 | hỏi theo địa chỉ | |
| 92 | Điều 5 Thông tư 47/2024 gồm những giấy tờ gì? | S1/L1 | 47/2024/TT-BGTVT + 47/2024/TT-BGTVT:Điều5 | hỏi theo địa chỉ | |
| 93 | Khoản 2 Điều 64 Luật Trật tự an toàn giao thông đường bộ nói về ai? | S1/L1 | 55/VBHN-VPQH@2026-03-23 + 55/VBHN-VPQH@2026-03-23:Điều64.Khoản2 | hỏi theo địa chỉ (trách nhiệm đơn vị vận tải) | |
| 94 | Điều 15 Luật Đường bộ quy định nguyên tắc gì? | S1/L1 | 49/VBHN-VPQH@2026-03-17 + 49/VBHN-VPQH@2026-03-17:Điều15.Khoản2 | hỏi theo địa chỉ (hành lang chồng lấn) | |
| 96 | Điểm b khoản 2 Điều 5 Thông tư 72/2024 còn như cũ không? | S3/L2 | 72/2024/TT-BCA + 72/2024/TT-BCA:Điều5.Khoản3.Điểmb | hỏi địa chỉ đã bị bãi bỏ | gold status=bi_bai_bo |
| 97 | Khoản 3 Điều 12 Nghị định 151 còn hiệu lực không? | S3/L2 | 151/2024/NĐ-CP + 151/2024/NĐ-CP:Điều12.Khoản3 | hỏi địa chỉ đã bị bãi bỏ | gold status=bi_bai_bo |
| 98 | Điều 25 Nghị định 151 về xe thông minh còn áp dụng không? | S3/L2 | 151/2024/NĐ-CP + 151/2024/NĐ-CP:Điều25.Khoản1 | hỏi địa chỉ đã bị bãi bỏ | gold status=bi_bai_bo |
| 99 | Cà vẹt xe mang tên người khác thì có sang tên được không? | L2/0HIT | 41/VBHN-BCA@2025-09-11 + 41/VBHN-BCA@2025-09-11:Điều16 | "cà vẹt" + thủ tục sang tên | |
| 100 | Bị trừ hết điểm bằng lái thì phải làm gì để lái xe lại? | L2 | 65/2024/TT-BCA + 65/2024/TT-BCA:Điều3 | phục hồi điểm + kiểm tra lại | |

## Bảng kiểm phân tầng

Tầng (đếm bằng script trên file này): L1 28, L1/SỐ 8, L2 20, L2/SỐ 5, L3 10, L3/0HIT 2, S1/L1 12, S1/S3 2, S3/L2 7, L1/0HIT 4, L2/0HIT 2.
L1+L2 thuần (+SỐ/0HIT): 67; S1: 14; S3: 9; L3: 12. (L3 thiếu ~8 so với mục tiêu ~20; S1/S3/SỐ thừa nhẹ —
chủ dự án cắt/bổ sung khi duyệt theo đợt 25 câu.)

Loại đặc biệt: S1 14 (câu 3, 6, 17, 20, 37, 43, 62, 76, 91, 92, 93, 94 + 2 S1/S3 là 14, 55);
S3 9 (câu 14, 55, 56, 72, 73, 95, 96, 97, 98 — thừa 1, bỏ bớt 1); 0HIT 8
(câu 10, 11, 70, 71, 75, 79, 85, 99 — thiếu 2 so với mục tiêu 10, bổ sung khi duyệt); SỐ 13
(câu 4, 5, 15, 16, 18, 40, 46, 50, 52, 53, 57, 61, 77 — thừa, cắt bớt khi duyệt).

Theo văn bản (gold chính, đếm bằng script): 168: 16, 55: 13, 73: 6, 151: 6, 72: 6, 49: 5, 58: 5,
336: 5, 41: 5, 74: 4, 29: 4, 47: 4, 65-BCA: 4, 65-VBHN: 3, 12: 3, 27: 3, 94: 2, 36-BYT: 2,
51: 2, 71: 2. 168 vượt trần ~15% một câu (16) — chủ dự án cắt 1 câu 168 khi duyệt; 62/2026 đã loại (xa giao thông).

Rủi ro: số tiền 8, số điểm trừ 2, thời hạn/ngày 8, thủ tục/hồ sơ 14, đối tượng/điều kiện 12,
định nghĩa 4, thẩm quyền 4, địa chỉ S1 14, hiệu lực S3 9, từ vựng 0HIT 8, còn lại hành vi/chế tài.

Câu yếu/chưa chắc (ưu tiên viết lại): 11 (gold 73-Điều16 chưa chắc là chỗ xử lý qua thiết bị),
77 (gần trùng 15), 3 (câu địa chỉ khô).
