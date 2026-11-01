# Grill RQ3 — 12 quyết định, 31/10–01/11/2026

Phiên grill 3 vòng (Q1–Q5, Q6–Q9, Q10–Q12) ngay sau lượt gold answer. Tệp này là bản ghi duy nhất của
*toàn bộ* 12 câu; trước đây chúng chỉ nằm rải trong ADR-0020/0021, `RESULTS.md` và session log
`2026-10-31T16-59-36…jsonl` (Q4, Q6, Q9 từng không có dấu vết nào trong repo).

Mỗi mục: câu hỏi → chốt → lý do → nơi ghi. "Nơi ghi = —" nghĩa là quyết định chỉ có hiệu lực qua tệp này.

## Vòng 1 — metric và cách ghi

**Q1 — Metric chính của RQ3 có giữ nguyên ADR-0021?**
Chốt: giữ "tỷ lệ số đúng" làm metric chính; bảng "câu đúng hết số" chỉ là bảng phụ gắn nhãn hậu kiểm.
Lý do: đổi metric sau khi đã chạy gold thì mất tính đăng ký trước (ADR-0009/0021), mà cả hai metric đều
"không kết luận được" (p=0,13 và 0,08–0,10) nên đổi không đổi được gì. → ADR-0021 addendum 31/10.

**Q2 — Gọi bản chất proxy của "con số đúng" ở đâu?**
Chốt: addendum ADR-0021 + một câu bắt buộc trong báo cáo: *(số đúng là proxy theo nhãn gold; 13/14 ca trượt
số ở G1 là câu mà nhánh gold không chứa con số, không phải model bịa — `unsupported = 0` toàn bộ)*.
Lý do: ADR-0021 đã có 3 addendum cùng loại; không mở ADR mới cho một phát hiện về metric.
→ ADR-0021 addendum 31/10 + `RESULTS.md` §7.1.

**Q3 — Bảng phụ "câu đúng hết số" lấy mẫu số nào?**
Chốt: 28 câu = nhánh gold **có** con số (thuộc tính của gold); kiểm độ nhạy bằng hai định nghĩa còn lại — 35 câu (output G1 có số) và 38 câu (G0 ∪ G1).
Lý do: định nghĩa theo output G1 là chọn mẫu *sau* điều trị — mẫu số tự đổi khi model thay output. Ba cách cho
+8,6 / +7,9 / +10,7 điểm, cả ba cận dưới CI đúng bằng 0 nên giá phải trả gần bằng 0. Bản nháp handoff dùng 22 câu
("gold có số **và** model ra số") cho +13,6 điểm, p=0,096 — đã bỏ vì chọn mẫu sau điều trị.
→ ADR-0021 + `RESULTS.md` §7.2.

**Q4 — Đóng băng đường trả lời sau gold?**
Chốt: đóng băng tuyệt đối; chỉ được sửa **instrumentation** (trace/log, không đổi hành vi); mọi thứ khác
thành limitations.
Lý do: sửa sau gold phá tính so sánh của RQ3, và ngân sách còn ~$2,96 nên không có đường đo lại; ADR-0022
buộc "số người dùng thấy = số trong báo cáo". → —

**Q5 — Chạy truy hồi gold-100 cho RQ1/RQ2 ngay phiên này?**
Chốt: chạy 9 hàng đã đăng ký **+ 1 hàng `b2s1s3a` khai báo trước khi chạy**, kèm dev cho hàng đó.
Lý do: RQ3 cần số truy hồi để tách "lỗi truy hồi" khỏi "lỗi generator"; `b2s1s3a` là cấu hình đang ship nhưng
chưa từng có hàng nào. Không tốn tiền, không đụng gold answer, không vi phạm ADR-0009 (truy hồi tất định).
→ `.scratch/p3-retrieval-seam/issues/18` + `artifacts/p3-ablation/gold-100.json`.

## Vòng 2 — carve-out, limitations, mặc định

**Q6 — Carve-out của đóng băng: duyệt danh sách ca được sửa.**
Bốn ca: (1) q85 generator bỏ cuộc ở cả G0/G1; (2) analyzer lật ý định q30/q52 (thinking bỏ qua `temperature`,
ADR-0022); (3) q16/q87 phải sinh lại một lần (hành vi thiết kế); (4) `_score()` không lưu chunk_id/text.
Chốt: chỉ (4) được sửa — thêm trường `chunks` vào row, không đổi hành vi trả lời; (1)(2)(3) thành limitations
có số.
Lý do: (1)(2) không sửa được nếu không đổi prompt/luồng, tức tự phá tính so sánh mà không lấy lại được gì;
(4) rẻ và P6/dev sau cần. → `RESULTS.md` §4 (ba ca q85, q30/q52, q16/q87) và §7.5 (giới hạn instrumentation).

**Q7 — Limitations cho tầng L3 viết bằng khung nào?**
Chốt: ba dòng — (i) cite R L3 0,483 vs 0,665 toàn bộ; (ii) S2 đang tắt vì trượt ADR-0019, hướng mở rộng là
mở rộng dev set L3 chứ không nới quy tắc; (iii) Recall@10 L3 trên gold làm trần truy hồi (điền sau khi run).
Lý do: phương án "giữ câu *chưa từng được đo*" sẽ sai ngay khi run xong — tự mâu thuẫn với bảng bên cạnh.
→ `RESULTS.md` §7.3.

**Q8 — Mặc định sản phẩm sau khi có hàng `b2s1s3a`?**
Chốt: giữ `b2s1s3a`, ghi đánh đổi có số vào addendum ADR-0020 kèm lập luận "hại nằm trong cửa sổ top-5,
ngân sách bằng chứng là N=10 nên ΔR@10 −0,002 (ns) mới là con số vận hành" (đó là số **dev** lúc chốt; gold 95
câu sau đó cho ΔR@10 −0,0053, p=0,737 — ADR-0020 addendum 01/11).
Lý do: đổi về `b2s1` là bỏ cơ chế tránh trích văn bản hết hiệu lực để lấy 6 điểm R@5. → ADR-0020 addendum 01/11.

**Q9 — Có thêm dòng "tỷ lệ nền" vào chương RQ3?**
Chốt: **không** chạy; ghi rõ lý do trong báo cáo.
Lý do: gold đã cho 4/159 = 2,5 % con số ngoài chunk (2 câu); chạy thêm dev chỉ nhân đôi cỡ mẫu của *cùng một*
ước lượng, không tạo sự kiện mới. Attack set tự soạn (phương án c) thì để sau freeze vì dễ thành "đo trên bài
tự ra đề". → —

## Vòng 3 — hệ quả của số gold

**Q10 — Số gold lật hai kết luận dev: xử lý ở đây hay đẩy sang phiên RQ1/RQ2?**
Chốt: ghi số vào Comments ticket 18 (mục "Bốn điều gold nói khác dev") rồi quay lại RQ3; phân tích RQ1/RQ2 để phiên riêng.
Lý do: ADR-0019 nói cổng ship xét trên **dev**, gold chỉ để báo cáo ⇒ không verdict nào bị vi phạm, nhưng câu
chữ RQ2 phải đổi ("rerank tăng X điểm" → "tăng trên dev, không tái lập trên gold") và việc đó cần đủ thời gian.
→ `.scratch/p3-retrieval-seam/issues/18`.

**Q11 — S3a: giữ nguyên hay tách trước freeze?**
Chốt: giữ nguyên, **nâng mức ghi chép** (dev và gold cùng dấu, p=0,000 ⇒ kết quả đo, không phải ghi chú phụ);
"tách ghi chú hiệu lực khỏi ưu tiên provision mới" vào "Để sau v1" của `PLAN.md`.
Lý do: tách ngay thì demo lệch số báo cáo (ADR-0022); đổi về `b2s1` là bỏ cơ chế tránh văn bản hết hiệu lực.
→ ADR-0020 addendum 01/11 + `PLAN.md`.

**Q12 — Duyệt câu chữ cuối của RQ3 (3 dòng limitations + bảng phụ).**
Chốt: duyệt nguyên văn 4 dòng: trần truy hồi L3 R@10 0,533 vs cite R 0,483 · S2 tắt + hướng mở rộng dev set ·
bảng phụ mẫu số 28 câu (+10,7 điểm, cận dưới CI = 0 ⇒ mô tả, không kết luận) · lượt gold 31/10 chạy trước khi
harness lưu chunk đã dùng nên không hậu kiểm được từng ca.
Lý do: gộp còn 2 dòng thì mất số của dòng S2 — thứ người phản biện hỏi đầu tiên. → `RESULTS.md` §7.3–§7.5.

## Rủi ro phải nêu khi viết chương

- Gold chỉ **95 câu tính điểm** (5 gold bị loại: không chunk nào cùng nhánh, ADR-0013), trong khi RQ3 báo
  n=100 — phải nói trước khi ai đó so hai chương.
- "R1 không tái lập trên gold" là **mô tả đúng ở n=95**; "rerank vô dụng" là kết luận quá tay (thiếu power).
