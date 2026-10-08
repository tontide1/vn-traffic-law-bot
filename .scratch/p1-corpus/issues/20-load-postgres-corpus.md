# 20: Nạp corpus có cấu trúc vào PostgreSQL

**What to build:** Nạp `documents.jsonl`, `provisions.jsonl` và `relations.jsonl` vào PostgreSQL (ADR-0005), để P4 hiện nguyên văn provision trên UI và để join hội thoại với provision sau này. **Không chặn P2**: B0/B1/B2 chạy từ chunk và Qdrant, tra theo địa chỉ pháp lý (S1) có thể chạy từ bộ nhớ.

- Ba bảng: văn bản, provision, quan hệ. **Không** có bảng chunk (chunk nằm ở jsonl và payload Qdrant).
- `psycopg` 3 và **SQL migration thường**; **chưa dùng ORM** cho tới P4 (khi có bảng tài khoản, hội thoại). Tra tài liệu `psycopg` bằng `ctx7` theo phiên bản pin trước khi viết.
- Bộ nạp **idempotent** (nạp lại không nhân đôi, không làm mất dữ liệu cũ khi Bản corpus đổi: quy định rõ cách thay Bản corpus).
- Trạng thái hiệu lực theo provision (ticket 16) và mã Bản corpus có trong bảng.
- Truy vấn mẫu phải chạy được: provision theo ID, các con của một provision, quan hệ đi và đến (chiều ngược) của một provision.

**Đọc trước:** `.scratch/p1-corpus/spec.md`, ADR-0005, ADR-0012, ADR-0002, `docker-compose.yml`.

**Blocked by:** 15, 16, 17.

**Status:** done (08/10/2026; đóng theo HANDOFF §3, xem `## Comments`)

- [x] SQL migration tạo ba bảng, có khoá chính theo ID provision và chỉ mục cho truy vấn cha/con và quan hệ hai chiều
- [x] Nạp từ ba file jsonl của Bản corpus hiện tại; số hàng khớp số dòng của từng file
- [x] Nạp lại lần hai: số hàng không đổi; nạp Bản corpus mới thì thay đúng, không để hàng mồ côi
- [x] Truy vấn mẫu cho kết quả đúng trên dữ liệu thật: provision theo ID, các con, quan hệ đi và đến
- [x] Test tích hợp chạy được với docker compose (`postgres`), đánh dấu riêng để chạy trên Arch hoặc khi service sẵn sàng; không bắt chạy trên Ubuntu
- [x] `ruff check` sạch

## Comments

### Đồng bộ trạng thái (08/10/2026, Ubuntu)

Ticket đã xong theo HANDOFF §3 (kiến trúc sư kiểm độc lập trên Arch); dòng Status cũ `ready-for-agent` là lỗi thời nên đã đổi. Khi đồng bộ chỉ tích ô mà chính `## Comments` (hoặc tài liệu được dẫn) có bằng chứng; `ruff check .` sạch được kiểm lại ngày 08/10/2026 trên Ubuntu (mã nguồn = HEAD `5b75249`). Đã tích cả 6 ô: migration (`documents` khoá `doc_id`; `provisions` khoá `(doc_id, doc_order)` kèm chỉ mục duy nhất trên `id`, chỉ mục cha/con và theo văn bản; `relations` khoá `id` với chỉ mục theo nguồn và đích; view `relations_both`), số hàng 50 / 32.040 / 4.947 khớp ba file, truy vấn mẫu, các test `pg` (nạp lại không nhân đôi; Bản corpus mới thay không mồ côi) xanh trong suite Arch ở HANDOFF §5.

- Phiên bản pin: `psycopg[binary]==3.2.10` (tra tài liệu bằng ctx7 `/psycopg/psycopg`;
  dùng `psycopg.connect` context manager, `executemany` theo mẻ 2000, `dict_row`).
  Module mới `src/traffic_law_chatbot/db/` (`migrations/001_corpus.sql`, `migrate.py`,
  `load.py`, `queries.py`, `dsn.py`); migration SQL thường, chưa ORM.
- Cách thay Bản corpus: mỗi lần nạp thay TOÀN BỘ trong một transaction (xoá hết
  ba bảng rồi chèn). Nạp lại cùng bản → số hàng không đổi; nạp bản mới → bản cũ
  mất hẳn, không mồ côi; không bao giờ giữ hai bản cùng lúc. Chiều ngược KHÔNG
  lưu thành hàng (giữ đúng số dòng file) mà dựng qua view `relations_both`
  (`direction` = forward/reverse).
- Nạp bản chốt `2026-10-08@bfc575b04422`: documents 50, provisions 32040,
  relations 4947 — khớp số dòng ba file.
- Truy vấn mẫu (chạy thật trên DB dev, `docker compose` service `postgres`):
  - `provision_by_id('58/VBHN-BXD@2026-07-02#p1:Điều23.Khoản5')` → doc
    `58/VBHN-BXD@2026-07-02`, status `bi_sua_doi` via
    `['218/2026/NĐ-CP:Điều10.Khoản1']`, text mở đầu
    "5. Hồ sơ đề nghị cấp phù hiệu phải bảo đảm đủ các thành phần như sau:".
  - `children_of('168/2024/NĐ-CP:Điều6')` → 16 con (Khoản1..8 + …).
  - `relations_of('58/VBHN-BXD@2026-07-02#p1:Điều23.Khoản5')` → 3 dòng, gồm
    `reverse sua_doi` tới `218/2026/NĐ-CP:Điều10.Khoản1` (chiều ngược dựng khi
    nạp) và 2 `reverse tham_chieu` tới Khoản7/Khoản8 cùng Điều.
- Test `tests/test_db_corpus.py` đánh dấu `pg`, tự skip khi không có service.
