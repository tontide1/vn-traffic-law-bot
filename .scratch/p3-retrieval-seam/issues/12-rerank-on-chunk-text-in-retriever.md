# 12: Rerank trong bộ truy hồi: chấm text chunk, pool tách khỏi N và k

**What to build:** Đưa rerank vào bộ truy hồi và sửa ba lỗi của phép đo hiện tại (đã kiểm trên code 08/10/2026), mỗi lỗi một thay đổi riêng có bảng số trước/sau:

- Rerank hiện chấm **text của dòng provision** (chỉ tiêu đề hoặc Lời dẫn với provision có con), không phải text chunk thực sự gửi cho mô hình. Sửa: chấm **text chunk** (đúng chuỗi trong tệp chunk).
- Pool rerank hiện bị chặn ở độ sâu lớn nhất của metric: `--k 5,10` với `--rerank-candidates 20` thực chỉ rerank ≤ 10. Sửa: pool **tách khỏi N và khỏi k của metric** (khởi đầu R1 20, R2 10).
- Rerank nạp model hai lần trong một lần chạy. Sửa: nạp một lần mỗi tiến trình.

Rerank chỉ chấm **ứng viên hybrid** (chunk do bước cấu trúc chọn không bị chấm lại: tiền đề của S1 là địa chỉ nêu rõ thắng độ tương đồng). Profile không có reranker (cấu hình thiếu bước, hoặc máy không có extra) bỏ qua bước này mà không lỗi. R2 thiếu trọng số checkpoint-4500 thì lỗi rõ ràng khi được **chọn**, không bịa số (giữ hành vi hiện có). Sau khi sửa phải **đo lại R1**: kết luận "R1 làm hại" (HANDOFF §4) chưa đáng tin vì cả ba lỗi trên.

**Đọc trước:** [spec](../spec.md) (mục Hybrid và rerank; Problem Statement), ADR-0005, ADR-0016, thông điệp commit ead1dca (độ trễ 9,5 s cho 20 ứng viên, peak VRAM 1.177 MB, revision R1 đã ghim), HANDOFF §4 và §6.1.

**Chạy trên:** Ubuntu cho code và test (bộ chấm giả); Arch cho đo lại R1 (GPU). **Điều kiện chạy đo hybrid:** chỉ đo sau khi ADR-0018, ADR-0019 và spec đã nằm trong một commit (mốc đăng ký trước, ADR-0019; xem ticket 18). Lưu ý lập lịch: cạnh 13 ← 12 làm toàn bộ chuỗi 13–17 phải chờ lần chạy GPU này trên Arch, nên xếp lần chạy này sớm.

**Blocked by:** 09 (Thêm dense và RRF).

**Status:** ready-for-agent

- [ ] Test với bộ chấm giả ghi lại chuỗi nhận được: chunk có Lời dẫn và thân thì bộ chấm nhận đúng chuỗi chunk, không phải chuỗi của dòng provision.
- [ ] Test với bộ chấm giả đếm ứng viên: với `k = 5,10` pool vẫn đúng giá trị cấu hình (R1 20), độc lập với N và k.
- [ ] Bằng chứng sau rerank vẫn đúng N chunk; thứ tự theo điểm rerank; chunk ngoài pool không bị mất khỏi danh sách phía sau.
- [ ] Cấu hình không có bước rerank (hoặc không có extra) chạy bình thường, không lỗi; chọn R2 khi thiếu trọng số báo lỗi rõ ràng (test).
- [ ] Model reranker nạp một lần mỗi tiến trình (test bằng bộ nạp giả đếm số lần gọi); rerank đi qua cùng khoá GPU với bước nhúng.
- [ ] Đo lại R1 trên Arch (union dev, `--variant b2,b2r1`, so với b2 cùng N, paired bootstrap): bảng trước (b2 .2992 / .1994, b2r1 .2520 / .1492 với R@10 không đổi, tính trên text dòng provision và pool bị chặn ở 10) và sau; kèm độ trễ p50/p95 và peak VRAM.
- [ ] Kết luận trong `## Comments` nêu kết quả **dù vẫn âm**; câu "R1 làm hại" ở HANDOFF chỉ được giữ nếu số mới xác nhận. R2 vẫn chưa đo cho tới khi có trọng số.
- [ ] `ruff check` sạch; test nhắm đích xanh trên Ubuntu.
