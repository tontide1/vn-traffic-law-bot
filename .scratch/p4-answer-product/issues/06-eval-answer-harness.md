# 06: `scripts/eval_answer.py`: đo G0/G1 cho RQ3

**What to build:** Harness gọi hàm một lượt của ticket 05: truy hồi bằng mặc định `b2s1s3a` **một lần**, cache Bằng chứng; chạy G0 và G1 trên cùng bằng chứng. Metric (ADR-0021): tỷ lệ con số đúng (nguyên văn trong gold provision kèm lời dẫn cha), citation P/R theo gold provision, tỷ lệ con số không có trong chunk được trích (phụ), tỷ lệ từ chối, độ trễ p50/p95, chi phí/câu; báo riêng nhóm SỐ; paired bootstrap tái dùng harness P3. Đầu ra in mã Bản corpus, biến thể, mã băm cấu hình, mã băm prompt, model. Tinh chỉnh prompt trên dev; gold chạy **một lần** sau P3-18 (ADR-0009).

**ADR-0022 (3 model):** tham số danh sách model (Gemini 3.5 Flash-Lite, Qwen3.7 Flash, DeepSeek V4.1 Flash qua OpenRouter), mỗi lần chạy một model, không dự phòng, ghim nhà cung cấp upstream (`provider.order` + `allow_fallbacks: false`). Mỗi model có cặp prompt riêng (analyzer + generator), cùng ngân sách tinh chỉnh trên dev; đóng băng + ghi mã băm trước gold. Bảng kết quả có một hàng mỗi (model × G0/G1), kèm tỷ lệ sinh lại thành số riêng. Cần thêm cơ chế chọn tệp prompt theo model trong `answer/` (analyzer + generator).

**Đọc trước:** [spec](../spec.md), `CONTEXT.md`, ADR-0021, ADR-0022, ADR-0009, spec (Harness đo RQ3), `scripts/eval_retrieval.py`.

**Chạy trên:** Viết + smoke trên Ubuntu (LLM giả, chế độ hạn chế); số đo thật trên Arch (dense).

**Blocked by:** 05

**Status:** ready-for-agent

- [ ] Smoke CLI trên vài câu dev với LLM giả; đầu ra có đủ mã định danh
- [ ] Cache bằng chứng dùng chung G0/G1 (kiểm bằng số lần gọi truy hồi)
- [ ] Kiểm từng hàng số của một lần chạy dev thật trước khi báo (MEMORY.md)
- [ ] Chạy dev thật trên Arch, bảng G0/G1 vào Comments; gold chỉ chạy khi kiến trúc sư cho phép
- [ ] `ruff check` sạch

## Comments
