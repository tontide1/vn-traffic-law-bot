---
status: accepted
date: 2026-10-14
---

# Benchmark RQ3 trên 3 model cố định với prompt riêng; sản phẩm gọi LLM qua LiteLLM Router có thứ tự ưu tiên

Chủ dự án chốt ba model, cả ba gọi qua OpenRouter: Gemini 3.5 Flash-Lite, Qwen3.7 Flash và DeepSeek V4.1 Flash. Dùng cho cả analyzer lẫn generator. Quyết định này thay dòng "Model: `gemini/gemini-3.5-flash-lite`" trong spec P4.

**Benchmark (RQ3, `scripts/eval_answer.py`).** Mỗi lần chạy dùng đúng một model, không có dự phòng. Trên OpenRouter phải ghim nhà cung cấp upstream (`provider.order` + `allow_fallbacks: false`), vì cùng một model có thể do nhiều nhà cung cấp phục vụ với lượng tử hoá khác nhau. Truy hồi chạy một lần, Bằng chứng được cache rồi dùng chung cho cả ba model và cả hai chế độ G0/G1. **Mỗi model có prompt riêng** (analyzer và generator), vì mỗi model cần chỉ dẫn khác nhau mới đạt tốt nhất. Để so sánh vẫn công bằng: ba model có cùng ngân sách tinh chỉnh trên dev (cùng dev set, cùng số vòng sửa prompt); prompt được đóng băng và ghi mã băm trước khi chạy gold; gold chạy **một lần** cho cả ba model (ADR-0009). Đơn vị so sánh trong báo cáo là "model + prompt tốt nhất của nó", không phải model trần.

**Sản phẩm demo.** Gọi qua LiteLLM `Router` theo thứ tự ưu tiên, không xoay vòng đều. Model chính là model thắng benchmark, để thứ người dùng thấy khớp với số trong báo cáo. Các model còn lại làm dự phòng, chỉ dùng khi model chính trả 429, timeout hoặc 5xx; mỗi model dùng prompt riêng của nó. Được thêm key free hoặc trả phí của nhà cung cấp khác, nhưng mỗi nhà cung cấp chỉ một key của chủ dự án; không lập nhiều tài khoản để cộng dồn quota free. Mục tiêu tải: 3–5 user đồng thời. Giới hạn request đồng thời chuyển thành biến môi trường, mặc định 6.

**Ràng buộc.** Trace ghi model thực sự đã trả lời. Trần ngân sách chỉ tính được khi có `response_cost`; thiếu thì trace ghi cờ `cost_unknown` (ADR-0021). Mọi model, kể cả dự phòng, đều đi qua kiểm schema của analyzer và Kiểm tra trích dẫn. Trang giới thiệu và báo cáo ghi rõ câu hỏi có thể được gửi tới những nhà cung cấp nào.

## Consequences

- Kết quả RQ3 so sánh "model + prompt", nên báo cáo phải công bố cả ba prompt và mã băm của chúng.
- Một prompt cho mỗi model × hai vai (analyzer, generator) thành sáu tệp prompt. Trace và đầu ra harness ghi mã băm của đúng cặp prompt đã dùng.
- Khi model dự phòng trả lời, chất lượng có thể thấp hơn số đã báo cáo. Trace ghi đúng model để phân biệt được.
- OpenRouter là một điểm hỏng chung cho cả ba model; dự phòng ngoài OpenRouter (nếu thêm) giảm rủi ro này.

## Addendum 19/10/2026: ghim nhà cung cấp chuyển sang CLIProxyAPI

Xem ADR-0027. Ghim `provider.order` + `allow_fallbacks: false` không còn do app gửi (`LLM_PROVIDER_ORDER` đã bỏ) mà do
`payload.override-raw` của proxy theo alias của từng model đo. Sản phẩm không còn dùng LiteLLM `Router`: chuyển model dự
phòng tuần tự nằm ở `answer/llm.py` (`LLM_FALLBACK_MODELS`). Câu "mỗi nhà cung cấp chỉ một key; không lập nhiều tài khoản để
cộng dồn quota free" bị bỏ: sản phẩm được pool key free và CLI/OAuth của chủ dự án và bạn bè có đồng ý, chỉ sau alias
dự phòng (ranh giới ở ADR-0027). Phần còn lại (3 model, prompt riêng, gold một lần) giữ nguyên.

**Addendum 29/10/2026 (bỏ CLIProxyAPI):** ghim nhà cung cấp không còn nằm ở proxy mà ở chính app, chỉ cho lượt đo
(`scripts/eval_answer.py --pin-provider`); sản phẩm để OpenRouter tự chọn. Xem ADR-0028.
