# 07a: Pipeline đo faithfulness trên 100 câu dev (AFK)

**Status:** ready-for-agent
**Blocked by:** None - can start immediately
**Chạy trên:** Arch (gọi API).

**What to build:** danh sách **100 qid cố định** commit trong repo (kèm seed + luật chọn) để tái lập; sinh lại câu trả lời ở chế độ có kiểm
trích dẫn, **lấy câu trả lời + Bằng chứng + trích dẫn từ luồng SSE** (không sửa `answer/turn.py`), lưu thành tệp JSONL có text; chấm bằng
model **khác** model sinh (ghi tên model vào Comments) theo **rubric ba mức đã đăng ký trong addendum ADR-0032**; xuất bảng tỷ lệ ba mức
kèm mẫu số và danh sách ca judge gán nhãn + lý do ngắn.

**Tiêu chí:**

- [ ] Tệp 100 qid committed (seed + luật chọn ghi trong tệp); chạy lại lấy đúng tập con đó.
- [ ] Mỗi câu lưu: câu trả lời, Bằng chứng, trích dẫn, nhãn 3 mức, lý do ngắn; ghi model generator + model judge + ngày.
- [ ] Câu không có mệnh đề pháp lý (từ chối/xã giao) ghi riêng, không tính vào ba mức.
- [ ] Chi phí `usage.cost` ghi lại; vượt $0,15 ⇒ dừng báo chủ dự án.
- [ ] Xuất 20 câu mẫu ngẫu nhiên (seed cố định) thành tệp chấm tay cho 07b, kèm cột "nhãn của judge" để người chấm mù không thấy trước.

## Comments
