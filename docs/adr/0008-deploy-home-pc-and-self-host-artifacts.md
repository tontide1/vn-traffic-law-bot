---
status: accepted
date: 2026-10-05
---

# Bản public chạy trên PC nhà qua Cloudflare Tunnel; bản tự host dùng artifact dựng sẵn

Bản public chạy trên PC của chủ dự án (Ryzen 5600, 32GB, GTX 1660S 6GB), mở ra internet qua Cloudflare Tunnel, với profile `gpu` để có reranker. Lý do: miễn phí, và chất lượng retrieval khớp với bản được đo trong đồ án. Người tự host chạy `docker compose` với profile `cpu` (mặc định, không reranker), `gpu`, hoặc `local-llm` (thêm Ollama). Họ tải artifact dựng sẵn (snapshot Qdrant, ~~thư mục index BM25 tự viết (ADR-0014)~~ (bỏ: xem addendum 08/10/2026), corpus jsonl) bằng `make bootstrap` thay vì tự ingest và embed.

## Consequences

- Uptime của bản public phụ thuộc vào PC nhà (GTX 1660S là host chính). Phương án tối ưu deploy (VPS, cloud GPU) sẽ xem lại nếu còn thời gian sau freeze: sau khi hệ thống xong, thử nghiệm thuê máy cloud GPU (mức 3090) chạy thử; nếu ổn thì để nó làm host thay cho PC nhà.
- Bản public bắt buộc có: guest với hạn mức thấp theo IP; tài khoản email/mật khẩu (JWT trong cookie httpOnly `SameSite=Strict`, sống 7 ngày, không có refresh token: token bị lộ vẫn dùng được tới khi hết hạn); rate limit; trần ngân sách LLM theo ngày; CORS giới hạn domain; câu miễn trừ trách nhiệm pháp lý.
- Tài khoản v1 không xác minh email và không có chức năng quên mật khẩu, vì cả hai đều cần dịch vụ SMTP. Số lần đăng ký bị giới hạn theo IP; chủ dự án đặt mật khẩu tạm qua trang admin, và người dùng tự đổi mật khẩu khi đã đăng nhập (phải nhập mật khẩu cũ). Xác minh email và đặt lại mật khẩu qua SMTP để sau v1.
- Trang admin là các trang React trong frontend, gọi `/api/admin/*`, và truy cập được từ internet. Mọi endpoint admin kiểm role ở server, không chỉ ẩn trên UI. Admin đầu tiên được tạo bằng lệnh CLI trong container backend; không tự phong admin theo email hay theo người đăng ký đầu tiên, vì email không được xác minh. Ngoài kiểm role, giới hạn đăng nhập sai và mật khẩu mạnh, `/admin` và `/api/admin/*` được đặt sau Cloudflare Access để phải xác thực ở tầng hạ tầng trước khi tới app; nếu ở P5 kiểm thấy gói miễn phí không hỗ trợ chắn theo đường dẫn thì chỉ giữ các lớp bảo vệ trong app.
- Trace lưu nguyên văn câu hỏi và câu trả lời của mọi người dùng, kể cả guest, để phân tích lỗi và so với gold set; UI thông báo rõ việc này, và dữ liệu được xoá sau khi bảo vệ đồ án. Nghĩa vụ pháp lý về dữ liệu cá nhân chưa tra; phải tra trước khi mở bản public.
- Deploy chạy thủ công; không chạy lệnh dọn volume (`docker system prune --volumes`).
- Reranker chạy trên CPU quá chậm (khoảng 47 s/câu theo đo của TRAFFIC_LAW_LLM_RAG_AGENTIC), nên profile `cpu` tắt reranker.
- **Addendum 08/10/2026 (artifact):** artifact gồm snapshot Qdrant, corpus jsonl và `chunks.jsonl` (chunk sẵn sàng index, đã áp trạng thái hiệu lực, mang mã Bản corpus); **không còn thư mục index BM25**: chỉ mục BM25 được dựng lại lúc khởi động từ `chunks.jsonl`. Đo trên Ubuntu 4 nhân, dựng lại cả chunk hoá mất khoảng 5,6 s và RAM đỉnh 524 MB (khởi động từ `chunks.jsonl` đo được khoảng 0,8 s và RAM đỉnh 156 MB, ticket P3-02); nạp pickle chỉ nhanh hơn khoảng 5 s nhưng gắn với phiên bản code và `pickle.load` không an toàn với file tải về. Nhờ `chunks.jsonl`, ranh giới chunk và ID chunk trong snapshot Qdrant không đổi theo phiên bản mã chunker hay tokenizer. `tokenizer.json` của model nhúng không nằm trong artifact mà được tải cùng model (kiểm SHA như hiện nay).

## Addendum 18/10/2026: hạn mức guest khi nhiều người dùng chung một mạng (demo)

Hạn mức guest tính **thuần theo IP** (`api/rate_limit.py`, `GUEST_HOURLY_LIMIT`, mặc định 20 câu/giờ/IP) và app chưa có định danh phiên nào
khác: frontend chỉ lưu lịch sử ở localStorage, không gửi id. Hệ quả: buổi demo 4–5 người ngồi cùng wifi/4G (một IP egress) chia nhau 20 câu/giờ,
mỗi người hết hạn mức sau khoảng 4 câu. Đây là nút thắt của demo, không phải token.

Chốt: **nới hạn mức theo IP là an toàn**, vì chốt chặn tiền là `DAILY_BUDGET_USD` chứ không phải số lượt. Với model rẻ (cỡ $0,002/lượt), trần
$5/ngày ≈ 2.500 lượt, hơn mười lần một buổi demo (~150 lượt); trường hợp xấu nhất chỉ làm hết ngân sách sớm chứ không tạo hoá đơn lớn.

- Ngày demo: nới `GUEST_HOURLY_LIMIT` (đề xuất 100) và nâng `DAILY_BUDGET_USD` (đề xuất 5); các biến khác giữ mặc định.
- Bản public: giữ `DAILY_BUDGET_USD` ở mức thấp và coi hạn mức theo IP là trần thô chống lạm dụng, **không** phải công cụ công bằng.
- Muốn công bằng giữa người dùng (mỗi người một hạn mức thay vì chia nhau một bucket IP) thì phải có định danh phiên: sinh `guest_id` (UUID ở
  localStorage, gửi qua header) và hạn mức theo `(ip, guest_id)`, IP giữ trần thô cao. Việc này làm **cùng ticket tài khoản P4-09**, không làm
  riêng; nếu bản public đông người thì đây là việc bắt buộc trước khi coi phần guest là xong.
