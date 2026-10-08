# 16: Bước chuẩn hoá truy vấn

**What to build:** Nối bảng chuẩn hoá đã được chủ dự án duyệt (ticket 04) vào bộ truy hồi như bước đầu tiên của pipeline. Khi bật, bước **thêm cụm luật vào cuối câu** (giữ nguyên chữ gốc, không viết lại thành câu dài) cho **cả BM25 lẫn dense**, để người hỏi "vượt đèn đỏ", "phạt nguội", "cà vẹt", "GPLX", "xe máy" vẫn trúng chữ luật. Chỉ áp các dòng có trạng thái `đã duyệt`. **Mặc định tắt** (ADR-0019); S3b **không lọc theo nhãn loại phương tiện** rút từ cấu trúc (ADR-0004, addendum 08/10/2026).

Điểm cần đúng: "xe máy" ứng với xe mô tô và xe gắn máy nhưng **không** ứng với xe máy chuyên dùng, nên khi câu có cụm dài hơn "xe máy chuyên dùng" thì dòng "xe máy" không được áp tại vị trí đó (khớp theo cụm dài nhất trước).

Nếu trễ có thể **cắt** ticket này (thứ tự cắt: R3, rồi S3b, rồi S2): khi đó bỏ nó khỏi "Blocked by" của ticket 18 và ghi hàng S3b là "chưa đo".

**Đọc trước:** [spec](../spec.md) (mục Chuẩn hoá truy vấn), ADR-0004 (addendum), ADR-0019, `CONTEXT.md` (Chuẩn hoá truy vấn, Loại phương tiện), danh sách dòng đã duyệt từ ticket 04.

**Chạy trên:** Ubuntu cho code và phía BM25; Arch cho phía dense (nhúng truy vấn đã chuẩn hoá). Chỉ chạy test nhắm đích trên Ubuntu. **Điều kiện chạy đo hybrid:** chỉ chạy phép kiểm có dense sau khi ADR-0018, ADR-0019 và spec đã nằm trong một commit (mốc đăng ký trước, ADR-0019; xem ticket 18).

**Blocked by:** 04 (Bảng chuẩn hoá truy vấn có nguồn), 09 (Thêm dense và RRF).

**Status:** ready-for-agent

- [ ] Mặc định tắt; cấu hình có tên bật S3b; câu không chứa cụm nào trong bảng được giữ **nguyên** (test).
- [ ] Khi bật, câu truy vấn gửi cho BM25 và cho dense là chữ gốc cộng các cụm luật nối cuối, mỗi cụm tối đa một lần; chữ gốc không bị sửa (test, ví dụ: câu có "vượt đèn đỏ" và "xe máy" sinh đúng cụm luật tương ứng).
- [ ] Dòng chưa `đã duyệt` không có hiệu lực (test); cụm "xe máy chuyên dùng" không kích hoạt dòng "xe máy" (test).
- [ ] Vết ghi các dòng đã áp cho mỗi câu; bước chạy trước hybrid và áp cho từng Câu hỏi con.
- [ ] Test của bảng (từ ticket 04) vẫn xanh: mọi dòng có nguồn và cụm luật nằm nguyên văn trong Bản corpus.
- [ ] Kiểm nhanh trên dữ liệu thật (BM25 trên Ubuntu; dense trên Arch) với câu 0-hit tự soạn hoặc ở dev set; đọc output và ghi vào `## Comments` (tham khảo, không phải số đo ablation, ticket 18 đo chính thức).
- [ ] `ruff check` sạch.
