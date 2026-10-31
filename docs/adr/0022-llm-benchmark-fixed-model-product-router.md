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

**Addendum 31/10/2026 (chốt model chính, mức thinking và prompt zero-shot):** chủ dự án chốt cho lượt đo và sản phẩm:

- **Model chính:** `deepseek/deepseek-v4.1-flash-1017`, thinking **`low`** qua `LLM_ANALYZER_EFFORT` /
  `LLM_GENERATOR_EFFORT` (`answer/llm.py:161`). Theo `encoding/README.md` của dòng V4.1, alias `low` = **50/100** ngân sách
  reasoning ⇒ `low` không tắt thinking, chỉ giảm một nửa. Thinking mode **bỏ qua** `temperature`/`presence_penalty`/
  `frequency_penalty` (đặt vào không có tác dụng), nên khuyến nghị `temperature` 0,5–0,7 của R1 không áp dụng.
- **Ghim nhà cung cấp cho lượt đo:** **DeepInfra** (`--pin-provider deepinfra`). Kiểm 31/10: request ghim trả
  `provider: DeepInfra` ⇒ ghim hoạt động tới OpenRouter (mục này trước đó chưa từng chạy được vì `--pin-provider` hỏng).
- **Trần `MAX_TOKENS`:** **8 192** cho cả hai vai (`answer/llm.py:51`). Đo 31/10 (thinking `low`): trần cũ 2 048 làm
  `finish_reason="length"` ở 1–2/20 lượt phân tích (`reasoning_tokens` chạm đúng trần) ⇒ JSON bị cắt, rơi fallback 5–10 %;
  sau khi nâng, 0/30 lượt bị cắt, đỉnh thực tế 3 086 token. Trần chỉ là giới hạn, không phải chi phí.
- **Prompt: zero-shot.** A/B trên 30 câu dev (`devset-v1.jsonl`, `g1`, cùng Bản corpus, cùng seed/provider): thêm ví dụ mẫu
  **không** cải thiện metric — citation P 0,525 so với 0,520, citation R 0,500 so với 0,467, con số đúng 1/13 so với 2/17,
  1 câu khác trạng thái trong 30. Chốt bản zero-shot vì ngắn hơn ~20 % và không thua metric nào; mẫu số 13–17 con số
  chưa đủ để tuyên bố few-shot xấu hơn, chỉ đủ để nói "không thấy cải thiện". Mã băm đóng băng:
  analyzer `00cfdcda8b4f87dded06ab56205384ee86a86174bad7e6472c9e0e68ff93030f`,
  generator `69714aa66205bad79bb000b66956bd30260e8f3ded758fb000cb4b0d049edc6d`
  (nguồn: `.scratch/p4-answer-product/prompt-drafts/`, kết quả: `.scratch/p4-answer-product/ab-few-shot/RESULTS.md`).

**Addendum 31/10/2026 (đo 4 mức thinking — giữ `low`, không phân tầng):** đo trên 30 câu dev (`devset-v1.jsonl`, `g1`,
biến thể `b2s1s3a`, ghim DeepInfra, prompt zero-shot đóng băng) với `LLM_ANALYZER_EFFORT` = `LLM_GENERATOR_EFFORT` ∈
{`none`, `low`, `high`, `max`}: **không mức nào thắng `low`** (chênh lệch số đúng +0,0000, p=1,000; chênh cite P nằm
trong khoảng tin cậy). `high` và `max` đắt và chậm hơn mà không hơn chất lượng; p95 `max` = 124 s (so với 35,9 s ở
`low`) nên loại. `none` nhanh 4× (p50 4,7 s) nhưng chỉ rẻ hơn 14 % — chi phí do prompt Bằng chứng chi phối, không do
thinking — và bỏ cuộc trên câu có bằng chứng một phần (qid 15 trả đúng chuỗi cố định "không tìm thấy căn cứ" trong khi
`low` trả lời được). Tách vai (`analyzer=none, generator=low`) rẻ hơn 28 % nhưng làm analyzer xếp một câu hợp lệ thành
`ngoai_pham_vi` ⇒ Từ chối; không đáng. **Chốt: cố định `low` cho cả hai vai, không phân tầng.** Số đầy đủ:
`.scratch/p4-answer-product/effort-levels/RESULTS.md`.

Ghi chú cấu hình đo trực tiếp (không suy từ docs): OpenRouter chỉ nhận enum `max|xhigh|high|medium|low|minimal|none`
(gửi số ⇒ HTTP 400), nên "`low` = 50/100 ngân sách" ở trên là mapping nội bộ của DeepSeek, không điều khiển được;
để trống `LLM_*_EFFORT` = thinking **mặc định của provider**, không phải tắt; `minimal` **không** nằm dưới `low`
(probe 1 câu: 3 395 so với 794 token thinking) nên đừng giả định thứ tự alias.

Qwen3.7 Flash và Gemini 3.5 Flash-Lite giữ nháp prompt riêng ở cùng thư mục (cũng zero-shot, chưa đo); RQ3 vẫn so ba model
nếu ngân sách cho phép, nếu không báo cáo ghi rõ chỉ DeepSeek V4.1 Flash là model đã chốt và có số đo.
