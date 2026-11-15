# 01: Công cụ so sánh mọi cặp + hiệu chỉnh Holm

**Status:** ready-for-agent
**Blocked by:** None - can start immediately
**Chạy trên:** không cần GPU.

**What to build:** CLI đọc các tệp kết quả `eval_retrieval.py --out` (mỗi tệp một cấu hình), dựng ma trận **mọi cặp**, gọi đúng
`paired_bootstrap` sẵn có (seed 20261008, 1 000 mẫu), hiệu chỉnh Holm **riêng cho từng metric và từng ngân sách**, in bảng Markdown + JSON.
Nhãn `hơn`/`kém` chỉ khi p Holm < 0,05; CI95 báo **thô**. Từ chối chạy khi họ không đủ thành viên đăng ký, trừ khi có `--allow-subset`
(cờ này chỉ dùng cho fixture test, phải xuất hiện trong output). Abort khi hai tệp lệch mẫu số (`questions_scored`, `gold_tuples`, tập qid);
**thiếu khoá mẫu số** (`gold_tuples`/`unique_gold_provisions` chỉ có khi chạy `--drop-gold`) ⇒ abort kèm tên khoá + tệp, không coi là bằng nhau.

**Số học của họ (đăng ký trước):** ngân sách equal-token có **12 cấu hình ⇒ 66 cặp**; ngân sách `N = 10` chunk **11 cấu hình ⇒ 55 cặp**
(A8 không so ở ngân sách này, ADR-0033:131). Mỗi bảng in `family_size` + tên ngân sách.

**Tiêu chí:**

- [ ] Fixture equal-token 12 cấu hình ⇒ `family_size == 66`; fixture `N=10` 11 cấu hình ⇒ `family_size == 55`.
- [ ] p Holm ≥ p thô ở mọi cặp; nhãn chỉ xuất hiện khi p Holm < 0,05.
- [ ] Thiếu cấu hình mà không có `--allow-subset` ⇒ lỗi rõ ràng, exit ≠ 0; có cờ ⇒ chạy và in `subset: true` + danh sách thiếu.
- [ ] Lệch hoặc thiếu khoá mẫu số ⇒ abort kèm tên khoá + hai tệp.
- [ ] Chạy được trên ≥2 tệp thật cùng mẫu số (`artifacts/p6-rq4/*-n10.json`); dán bảng vào Comments.
- [ ] Test ở seam CLI (gọi `main([...])`, đọc stdout/JSON) như các test CLI của `eval_retrieval`.
- [ ] **Commit trên nhánh `p10/eval-metrics` trước khi chạy trên dữ liệu thật**; ghi hash commit đó vào Comments.

## Comments
