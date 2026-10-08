# 04: Bảng chuẩn hoá truy vấn có nguồn (nghiên cứu)

**What to build:** Đề xuất bảng tất định ánh xạ viết tắt hoặc từ đời thường sang cụm luật, để bước Chuẩn hoá truy vấn (ticket 16) **thêm** cụm luật vào cuối câu hỏi mà không viết lại câu (ADR-0004, addendum 08/10/2026). Phạm vi:

- viết tắt (GPLX, CSGT, …);
- 4 cụm 0-hit ở gold nháp: "vượt đèn đỏ", "phạt nguội", "cà vẹt", "bấm còi";
- từ loại xe đời thường ("xe máy", …).

Mỗi dòng ghi nguồn là ID provision chứa cụm luật. Điểm xuất phát đã đo (audit từ vựng trên đủ 19 đơn vị, Comments ticket P1-17 mục "Mốc (7)"): còn đúng 4 cụm 0 hit ("vượt đèn đỏ", "phạt nguội", "cà vẹt", "bấm còi"); "xe tải" và "xe đạp điện" đã hết 0 hit ("xe đạp điện" có 2 chunk nguồn: `151/2024` Điều 4 Khoản 3 và `55/VBHN` Điều 34 Khoản 2); viết tắt GPLX có 0 lần trong 3.199 chunk trong khi "giấy phép lái xe" có 1.341 lần; câu đời thường ngắn có thể thắng câu viết lại dài nên cụm nối thêm phải ngắn. Vì nghĩa pháp lý có rủi ro (ví dụ "xe máy" ứng với xe mô tô và xe gắn máy nhưng **không** ứng với xe máy chuyên dùng; "xe đạp điện" thuộc loại xe nào), chủ dự án **duyệt từng dòng**. Ticket chỉ đề xuất và kiểm, **chưa nối vào truy hồi**.

**Đọc trước:** [spec](../spec.md) (mục Chuẩn hoá truy vấn; Rủi ro số 6), ADR-0004 (addendum chuẩn hoá truy vấn và loại phương tiện), ADR-0009, `CONTEXT.md` (Loại phương tiện, Chuẩn hoá truy vấn), Comments ticket P1-17 mục "Mốc (7)" và `.scratch/p1-corpus/lexical-audit-16-html.md` (bản 16 văn bản HTML, phương pháp đo).

**Chạy trên:** Ubuntu. Nếu dùng subagent từ Claude Code thì chỉ `haiku` với `effort: high` (CLAUDE.md).

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [ ] Bảng gồm ba nhóm trên; mỗi dòng có cụm gốc, cụm luật, ít nhất một ID provision nguồn tồn tại trong Bản corpus chốt và không bị bãi bỏ, ghi chú, và trạng thái duyệt (`đề xuất` / `đã duyệt`).
- [ ] Test (không cần GPU): với mọi dòng, cụm luật xuất hiện nguyên văn (không phân biệt hoa thường) trong chữ của provision nguồn; ID nguồn tồn tại và còn hiệu lực.
- [ ] Mọi dòng mơ hồ về nghĩa pháp lý được gom thành danh sách riêng, mỗi dòng nêu các phương án và hệ quả nếu chọn sai. **Không tự duyệt**: dòng chưa được chủ dự án duyệt không có hiệu lực ở ticket 16.
- [ ] Kiểm nhanh bằng BM25 (tham khảo, không phải số đo chính thức): với mỗi dòng nhóm 4 cụm 0-hit, câu tự soạn có nối cụm luật có đưa provision nguồn vào top-10 hay không; ghi cả dòng không giúp được. **Không dùng gold nháp để chọn hay chỉnh dòng** (ADR-0009).
- [ ] Kiến trúc sư kiểm độc lập ngẫu nhiên một số dòng (cụm luật có thật trong provision nguồn, nghĩa đúng) trước khi trình chủ dự án duyệt.
