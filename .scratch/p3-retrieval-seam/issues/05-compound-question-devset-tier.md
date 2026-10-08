# 05: Tầng dev set câu ghép (tất định)

**What to build:** Dev set hiện chưa có câu ghép (phạt tiền kèm trừ điểm, hai hành vi trong một câu), nên không tune được hạn mức của Câu hỏi con (ticket 17) và không đo được "vế này lấn chỗ vế kia". Thêm một tầng dev set **câu ghép L4**, sinh **tất định theo seed** như dev set template hiện có: nối hai câu dev có gold ở hai Điều khác nhau thành một câu; gold của câu ghép là **hợp** hai gold (cả hai bắt buộc). Mỗi dòng giữ thêm hai câu thành phần, vì chưa có analyzer (chủ đề 2) nên harness sẽ truyền chúng làm Câu hỏi con; câu ghép chưa tách (một phần) là baseline.

**Đọc trước:** [spec](../spec.md) (mục Câu hỏi con; Further Notes), ADR-0009, ADR-0013, báo cáo dev set hiện có (`docs/gold/devset-v1-report.md`).

**Chạy trên:** Ubuntu (không dùng LLM, không GPU).

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [ ] Sinh tất định: chạy lại cùng seed cho tệp byte-identical; có báo cáo tầng (cách sinh, seed, số câu giữ/bỏ, số văn bản phủ), cùng kiểu với báo cáo dev set hiện có.
- [ ] Gold = hợp hai gold; hai thành phần nằm ở hai Điều khác nhau; mỗi dòng có `tier` riêng (ví dụ `L4/compound`) để `--tier` chọn được, và giữ hai câu thành phần.
- [ ] Số câu là tham số cấu hình (giả định khởi đầu: 40 câu; ghi số thực tế và lý do nếu khác).
- [ ] Lọc gần trùng với gold set (nháp) bằng cách đang dùng ở dev set hiện có (Jaccard trên token pháp lý, ngưỡng 0,8) và bỏ tự trùng (ADR-0009); không dùng gold để chọn cặp.
- [ ] Harness hiện có đọc được tệp mới qua `--gold` (kể cả dạng hợp nhiều tệp) và in số theo tầng; test nhắm đích xanh trên Ubuntu, `ruff check` sạch.
