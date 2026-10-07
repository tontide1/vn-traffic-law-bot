# 20: Nạp corpus có cấu trúc vào PostgreSQL

**What to build:** Nạp `documents.jsonl`, `provisions.jsonl` và `relations.jsonl` vào PostgreSQL (ADR-0005), để P4 hiện nguyên văn provision trên UI và để join hội thoại với provision sau này. **Không chặn P2**: B0/B1/B2 chạy từ chunk và Qdrant, tra theo địa chỉ pháp lý (S1) có thể chạy từ bộ nhớ.

- Ba bảng: văn bản, provision, quan hệ. **Không** có bảng chunk (chunk nằm ở jsonl và payload Qdrant).
- `psycopg` 3 và **SQL migration thường**; **chưa dùng ORM** cho tới P4 (khi có bảng tài khoản, hội thoại). Tra tài liệu `psycopg` bằng `ctx7` theo phiên bản pin trước khi viết.
- Bộ nạp **idempotent** (nạp lại không nhân đôi, không làm mất dữ liệu cũ khi Bản corpus đổi: quy định rõ cách thay Bản corpus).
- Trạng thái hiệu lực theo provision (ticket 16) và mã Bản corpus có trong bảng.
- Truy vấn mẫu phải chạy được: provision theo ID, các con của một provision, quan hệ đi và đến (chiều ngược) của một provision.

**Đọc trước:** `.scratch/p1-corpus/spec.md`, ADR-0005, ADR-0012, ADR-0002, `docker-compose.yml`.

**Blocked by:** 15, 16, 17.

**Status:** ready-for-agent

- [ ] SQL migration tạo ba bảng, có khoá chính theo ID provision và chỉ mục cho truy vấn cha/con và quan hệ hai chiều
- [ ] Nạp từ ba file jsonl của Bản corpus hiện tại; số hàng khớp số dòng của từng file
- [ ] Nạp lại lần hai: số hàng không đổi; nạp Bản corpus mới thì thay đúng, không để hàng mồ côi
- [ ] Truy vấn mẫu cho kết quả đúng trên dữ liệu thật: provision theo ID, các con, quan hệ đi và đến
- [ ] Test tích hợp chạy được với docker compose (`postgres`), đánh dấu riêng để chạy trên Arch hoặc khi service sẵn sàng; không bắt chạy trên Ubuntu
- [ ] `ruff check` sạch

## Comments
