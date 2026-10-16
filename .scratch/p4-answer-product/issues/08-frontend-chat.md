# 08: Frontend React: trang chủ, chat, panel trích dẫn, guest localStorage

**What to build:** `frontend/` (React + Vite). Trang chủ theo mockup (+ màn của ticket 01 nếu có): ô hỏi, 4 câu gợi ý lấy từ dev set (không gold, sửa nhóm sai), **không** badge/số đếm corpus (ADR-0023), "Hướng dẫn" (modal tĩnh), dark mode bằng token CSS (cắt được). Chat: tiến trình SSE, bằng chứng hiện ngay khi có, câu trả lời với `[n]` bấm được, phần Căn cứ do UI render (địa chỉ, ngày hiệu lực, Ghi chú hiệu lực), panel nguyên văn (desktop phải, mobile sheet), banner cảnh báo + tô vàng số trượt, banner chế độ hạn chế, Từ chối, thông báo hết ngân sách/hạn mức, 👍/👎 + ghi chú. Guest: lịch sử ở localStorage, sidebar nhóm theo ngày, gửi 6 lượt gần nhất. **Mọi chức năng chưa có backend** (đính kèm ảnh, tra cứu văn bản trong ô nhập, Ctrl K, mục bị cắt) disabled, tooltip "(SẮP CÓ)". Dòng thông báo câu hỏi được lưu trong trace.

**Đọc trước:** [spec](../spec.md) (mục "API và SSE" — Bảng hợp đồng sự kiện SSE và Bảng quy ước lỗi/huỷ), [spec](../spec.md) (UI), `CONTEXT.md`, ADR-0011, ADR-0023, **mockup `docs/mockup/` 00–18** (nguồn HTML + token màu ở `docs/mockup/src/`, `shell.css`/`shell.js`).

**Chạy trên:** Ubuntu.

**Blocked by:** 07 (ticket 01 không chặn)

**Status:** ready-for-agent

**Bổ sung 16/10 (ADR-0025, lớp 5):** câu trả lời hiển thị **như văn bản** — chỉ biến `[n]` thành chip trích dẫn và giữ xuống
dòng / gạch đầu dòng; **không** render HTML hay markdown thô từ đầu ra model (chặn XSS). Áp cho cả câu trả lời lấy từ Câu trả
lời dựng sẵn (ticket 14).

- [ ] Chạy thật (skill `run`) luồng chính và đủ các trạng thái banner; ảnh chụp vào Comments
- [ ] Lịch sử guest còn sau khi tải lại trang
- [ ] Các mục "(SẮP CÓ)" hiện đúng tooltip
- [ ] Bố cục mobile không cuộn ngang

## Comments
