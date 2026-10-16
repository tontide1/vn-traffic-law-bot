# 14: Cổng quyết định Jev đầu lượt (ADR-0024) + lớp 4 phòng thủ injection

**What to build:** client **TypeSafe/Jev** và Cổng quyết định ở đầu mỗi lượt hỏi, theo **ADR-0024** (và mục 4 của ADR-0025).

**Client:** gọi API TypeSafe **trực tiếp, không đi qua LiteLLM Router** (Jev không sinh văn bản ⇒ không đổi ADR-0022). Khi
viết code phải **đọc docs API Jev hiện hành bằng ctx7**, không viết theo trí nhớ. Env: `JEV_ENABLED` (**mặc định tắt** —
harness RQ1–RQ3 và lượt chạy gold chạy với Jev tắt), khoá API, timeout (mặc định **1 s**).

**Một lần gọi Jev đầu lượt**, bốn câu hỏi chạy song song trên cùng câu của người dùng:
- **Q1 Choice — ý định:** `hoi_luat` / `xa_giao` / `ngoai_pham_vi` (cùng ba giá trị với analyzer, ADR-0004).
- **Q2 Choice — khớp Câu trả lời dựng sẵn:** lựa chọn là **top-k (mặc định 5)** câu hỏi của bộ dựng sẵn do BM25 + dense
  tìm trên **chính các câu hỏi của bộ**, cộng lựa chọn "không khớp" (Jev **không** chọn trong cả bộ).
- **Q3 Choice — loại phương tiện:** các loại xe dùng trong corpus, cộng "không rõ".
- **Q4 Noul — tín hiệu injection** (lớp 4 ADR-0025): xác suất ≥ ngưỡng ⇒ trả **Từ chối** mẫu; ngưỡng phải chọn sao cho
  **không từ chối nhầm câu hỏi thật** trên dev set. Xác suất thấp **không** được coi là bằng chứng an toàn.

**Ba nhánh:** (1) **Chặn sớm** khi Q1 là `xa_giao`/`ngoai_pham_vi` với xác suất ≥ ngưỡng ⇒ **0 lần gọi LLM** — nhưng câu có
địa chỉ pháp lý mà code phân giải được thì **không** bị chặn vì ý định (giữ ADR-0004). (2) **Đi tắt** trả Câu trả lời dựng
sẵn khi **đủ mọi** điều kiện: Q2 ≥ ngưỡng khớp; Q3 trùng loại phương tiện (hoặc câu dựng sẵn đã tách theo mọi loại xe); điểm
khớp truy hồi vượt sàn; câu dựng sẵn mang **mã Bản corpus đang chạy**; Q4 dưới ngưỡng. Thiếu một điều kiện ⇒ pipeline.
(3) **Còn lại** (kể cả Jev **lỗi/timeout/hết quota**) ⇒ pipeline đầy đủ như hiện nay; Jev **không** ghi đè ý định của
analyzer.

**Câu trả lời dựng sẵn:** không viết tay — sinh offline bằng chính pipeline mặc định (`b2s1s3a` + generator của model chính,
ADR-0022), phải qua Kiểm tra trích dẫn **không cảnh báo**, rồi **chủ dự án duyệt từng câu**. Mỗi câu lưu mã Bản corpus +
model + mã băm prompt; mint Bản corpus mới ⇒ mọi câu cũ **tự vô hiệu**. Bộ đầu **30 câu** phổ biến; câu hỏi của bộ phải
**rời gold set** (ADR-0009).

**Ngưỡng** (Q1, Q2, Q4, sàn điểm khớp) chọn trên dev set có **cặp gần giống cố ý** (mũ bảo hiểm lái xe máy / chở người / xe
đạp máy; vượt đèn đỏ xe máy / ô tô), mục tiêu **tỷ lệ khớp nhầm = 0**; tỷ lệ đi tắt là mục tiêu phụ.

**Trace/quan sát:** `trace["jev"]` ghi xác suất từng câu hỏi, nhánh đã chọn, `ms`, chi phí; chi phí Jev cộng vào **trần ngân
sách ngày**. Báo cáo Jev như **số vận hành sản phẩm** (tỷ lệ chặn sớm, tỷ lệ đi tắt, tỷ lệ khớp nhầm, độ trễ), không phải
một RQ. Q4 chặn lượt thì ghi `chan_boi = 4` (hợp đồng `chan_boi` ở `CONTEXT.md`). Bản tự host / profile `local-llm`: Jev **mặc định tắt**.

**Đọc trước:** **ADR-0024**, ADR-0025 (mục 4), ADR-0004 + addendum, ADR-0022, ADR-0021, `answer/turn.py`, `retrieval/`
(BM25 + dense để tìm top-k câu dựng sẵn), [spec](../spec.md).

**Chạy trên:** Ubuntu (code + test với Jev giả); lượt gọi TypeSafe thật trên máy có mạng, số thật ghi vào Comments.

**Blocked by:** 07 (cắm vào `turn.py` và luồng SSE — ADR-0024 chốt "code sau ticket P4-07")

**Status:** ready-for-agent

- [ ] `JEV_ENABLED=false`: không gọi Jev lần nào, đường đi giống hệt hiện nay (test đếm số lần gọi)
- [ ] Chặn sớm: 0 lần gọi LLM; câu có địa chỉ pháp lý phân giải được **không** bị chặn vì ý định
- [ ] Đi tắt: test từng điều kiện — thiếu **một** điều kiện bất kỳ ⇒ rơi về pipeline
- [ ] Jev lỗi **và** Jev timeout: pipeline, trace ghi nhánh + lý do; không có lượt nào hỏng vì Jev
- [ ] Q4: câu injection ≥ ngưỡng ⇒ Từ chối mẫu; **không** từ chối nhầm câu hỏi thật (số trên dev ghi vào Comments)
- [ ] Câu trả lời dựng sẵn: 30 câu, có mã Bản corpus + model + mã băm prompt; đổi mã Bản corpus ⇒ không câu nào được dùng
- [ ] `trace["jev"]` đủ trường; chi phí Jev vào trần ngân sách ngày
- [ ] Docs API Jev đã tra bằng ctx7 và ghi nguồn + ngày vào Comments
- [ ] `uv run ruff check` sạch

## Comments
