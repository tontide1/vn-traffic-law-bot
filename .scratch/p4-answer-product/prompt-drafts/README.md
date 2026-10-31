# Draft 6 tệp prompt theo model (ADR-0022) — **cặp DeepSeek ĐÃ CHỐT 31/10/2026**

**Cặp DeepSeek = zero-shot (bản ở thư mục này) là bản chốt**, mã băm đóng băng `00cfdcda…` (analyzer) và
`69714aa6…` (generator); bản few-shot ở `../ab-few-shot/` đã đo và **không dùng** (A/B N=30: không khác biệt, xem
`../ab-few-shot/RESULTS.md`). Qwen và Gemini vẫn là **draft chờ duyệt**.

**Chưa cài vào `src/`** (cài là đổi hành vi ngay). Chép vào `src/traffic_law_chatbot/answer/` khi chủ dự án duyệt.

## Cài sau khi duyệt

```bash
cp .scratch/p4-answer-product/prompt-drafts/*_prompt.*.md src/traffic_law_chatbot/answer/
uv run ruff check .      # không đổi gì (chỉ tệp .md)
sha256sum src/traffic_law_chatbot/answer/*_prompt.*.md   # đối chiếu bảng dưới
```

`answer/prompts.py:18` chọn tệp theo `model.rsplit("/", 1)[-1]`, nên tên tệp phải khớp **đuôi slug OpenRouter**:

| Model chốt | Slug OpenRouter | Khoá tên tệp |
|---|---|---|
| DeepSeek V4.1 Flash (model chính, thinking `low`) | `deepseek/deepseek-v4.1-flash-1017` | `deepseek-v4.1-flash-1017` |
| Qwen3.7 Flash | `qwen/qwen3.7-flash` | `qwen3.7-flash` |
| Gemini 3.5 Flash-Lite | `google/gemini-3.5-flash-lite` | `gemini-3.5-flash-lite` |

Slug kiểm bằng `GET https://openrouter.ai/api/v1/models` ngày 31/10/2026: cả ba tồn tại và đều báo hỗ trợ tham số
`reasoning`; riêng `qwen/qwen3.7-flash` **không** có `structured_outputs`.

## Thinking mức thấp

`LLM_ANALYZER_EFFORT=low`, `LLM_GENERATOR_EFFORT=low` trong `.env` (không commit), đọc ở `answer/llm.py:161`.
Đo bằng `scripts/eval_answer.py` dùng đúng hai biến này nên số gold ghi được "thinking low". Để trống = không gửi
`reasoning` (model tự quyết, khác `low`).

Theo `encoding/README.md` của dòng V4.1: `reasoning_effort` là **ngân sách số 1–100**, alias `low` → **50**, `high` → 75,
`max` → 100, mặc định 75. Vậy `low` **không phải tắt thinking** mà là nửa ngân sách ⇒ prompt vẫn phải tự mang đủ quy
trình, không thể dựa vào phần "model tự nghĩ".

## Nguyên tắc đã áp cho cặp DeepSeek (rewrite 31/10/2026)

Nguồn (tra 31/10/2026):

- **DeepSeek-R1 paper §Prompting Engineering**: "Few-shot prompting consistently degrades its performance […]
  recommend users directly describe the problem and specify the output format using a zero-shot setting". R1 repo cũng
  khuyến nghị temperature 0,5–0,7 và "avoid adding a system prompt; all instructions should be contained within the
  user prompt".
- **DeepSeek V4.1 `encoding/README.md`**: ngân sách effort dạng số + alias `low`=50 (ở trên).
- **OpenRouter docs — Reasoning Tokens**: `reasoning_tokens` bị tính vào `max_tokens`; nếu thinking ăn hết ngân sách thì
  `finish_reason="length"` và `content` rỗng.

Hệ quả, đã hiện trong hai tệp DeepSeek:

1. **Zero-shot, không ví dụ mẫu** — chỉ mô tả bài toán + hợp đồng đầu ra. (Bản trước cũng không có ví dụ; giữ nguyên
   nguyên tắc này và ghi rõ lý do.)
2. **Hợp đồng đầu ra đứng trước, máy kiểm được**: kiểu từng khoá, enum ASCII, `[]` thay `null`, không fence/markdown,
   ký tự đầu/cuối của JSON. Analyzer và generator đều có mục này ở đầu tệp.
3. **Quy trình đánh số, làm đúng thứ tự** thay cho văn xuôi mô tả: bù cho việc thinking bị cắt còn 50/100.
4. **Bảng quyết định** thay cho quy tắc rải rác: phân loại `y_dinh` (xét từ trên xuống, dừng ở dòng khớp đầu) và xử lý
   khi thiếu bằng chứng.
5. **Ràng buộc âm ngắn, riêng mục "Cấm tuyệt đối"**: prompt ngắn nhưng chặn đúng chỗ model hay trượt (thêm Điều/Khoản,
   đổi đơn vị, cộng dồn mức phạt, trả lời bằng tiếng Anh khi bị yêu cầu).
6. **Khớp từng ký tự với code**: hai câu cố định ghi đúng `citation_check.CAU_KHONG_CO_CAN_CU` /
   `CAU_CHUA_TIM_THAY` và đứng ngay sau nhãn `Kết luận:` (code kiểm `startswith` sau khi bỏ nhãn); bốn giá trị `loai`
   của `loi` chép đúng `con_so_khong_trich_dan`, `con_so_khong_khop`, `trich_dan_ngoai_bang_chung`, `thieu_trich_dan`.

Phần hợp đồng còn lại (khuôn `Kết luận:`/`Chi tiết:`, `[n]`, con số nguyên văn, ghi chú hiệu lực, `degraded`, sinh lại)
giữ nguyên ở cả 3 cặp — đó là ràng buộc code + ADR-0021/0024/0025, không phải chỗ tinh chỉnh.

## Khác biệt giữa 3 cặp

| Model | Tinh chỉnh | Căn cứ |
|---|---|---|
| DeepSeek (chính) | Zero-shot + quy trình đánh số + bảng quyết định + mục "Cấm tuyệt đối"; cấm cộng dồn nhiều hành vi | R1 paper (few-shot/verbose hại), effort `low` = 50/100 |
| Gemini | Cấm dùng kiến thức có sẵn, cấm nhắc NĐ 100/2019 hay văn bản ngoài `bang_chung`; yêu cầu viết ngắn | P0-05 đo được gemini bịa "NĐ 168 không tồn tại" và trích NĐ 100/2019 |
| Qwen | Khoá tiếng Việt, cấm khối mã/markdown, tự kiểm "đủ 5 trường" trước khi xuất | OpenRouter không có `structured_outputs` cho model này |

## Mã băm hiện tại (rewrite DeepSeek 31/10/2026)

```
00cfdcda8b4f87dded06ab56205384ee86a86174bad7e6472c9e0e68ff93030f  analyzer_prompt.deepseek-v4.1-flash-1017.md
69714aa66205bad79bb000b66956bd30260e8f3ded758fb000cb4b0d049edc6d  generator_prompt.deepseek-v4.1-flash-1017.md
7b5e4872e6ec5cec5c46a30791181d9759c9cbb8f1693f6381d3ca5e776594fa  analyzer_prompt.qwen3.7-flash.md
837af4ae66d60bdd2eb7d10c5891bf67ce48623fcef3eb146e4dd6161c6d658c  generator_prompt.qwen3.7-flash.md
7d2071bbc772999482c99b587f1e7f0d6c5d9b3f7f73637e0e011096a07227d2  analyzer_prompt.gemini-3.5-flash-lite.md
03892f86a911fb251399cabd0077de4a530ffb53e55f33ecd53bc76849933c94  generator_prompt.gemini-3.5-flash-lite.md
```

Sửa một chữ ⇒ đổi mã băm ⇒ ghi lại bảng này **trước** lượt chạy gold (ADR-0022 đòi công bố prompt + mã băm).

Kiểm máy đã chạy (31/10): đủ 5 khoá + 3 enum của analyzer có trong tệp; hai câu cố định khớp hằng số trong
`citation_check.py`; bốn `loai` lỗi có trong generator prompt; không có khối mã thật; `prompts.prompt_for` trỏ sang
thư mục draft chọn đúng 6/6 tệp và mã băm khớp `sha256sum`.

## Chưa kiểm / cần chủ dự án quyết

- Chưa chạy model nào với 6 tệp này ⇒ mọi tinh chỉnh là **giả thuyết**, chưa có số dev chứng minh.
- ~~Hai điểm lệch khuyến nghị DeepSeek~~ → **đã tra lại 31/10, không áp dụng**:
  1. **Giữ system prompt.** `encoding/README.md` của V4.1 đặt `{system_prompt}` ngay đầu khung chat (`BOS → system → <｜User｜> →
     <|EOT|> …`), liệt kê `system` là role chuẩn, và còn hỗ trợ **system message giữa cuộc** qua token `天尊`. Khuyến nghị
     "avoid system prompt" là đặc thù R1 (R1 không có role system trong template), **không** áp cho V4.1.
  2. **Không cần đặt `temperature`.** Thinking Mode guide: thinking mode **không hỗ trợ** `temperature`,
     `presence_penalty`, `frequency_penalty` — đặt vào không báo lỗi nhưng **không có tác dụng**; model card V4.1-Flash-1017
     ghi `temperature` 1.0, `top_p` 1.0. Nên khuyến nghị 0,5–0,7 của R1 vừa lỗi thời vừa không chạy được ở chế độ thinking.
     Lưu ý thêm: `top_p` của `deepseek-flash` **chỉ** có tác dụng trong thinking mode, khoảng hiệu lực 0,95–1,0; code không
     gửi `top_p` nên không phải sửa.
- **Zero-shot vẫn giữ, nhưng hạ mức chắc chắn**: nguồn duy nhất cho "few-shot làm giảm chất lượng" là paper **R1**; tài liệu
  V4.1 không nói vậy. Lý do giữ là prompt gọn, ít token, không phải vì đã chứng minh few-shot có hại trên V4.1.
- `response_format` JSON schema được chat template V4.1 **render vào system block** ⇒ analyzer gửi `json_schema`
  (`answer/analyzer.py:138`) là nhất quán với cách model đọc chỉ dẫn, không mâu thuẫn với prompt.
- `MAX_TOKENS` analyzer 2048 / generator 4096 (`answer/llm.py:47`): thinking `low` (= 50/100 ngân sách) vẫn tính vào trần
  này; nếu một lượt trả `finish_reason="length"` thì đó là dấu hiệu cần nâng trần, không phải lỗi prompt.
- Chưa kiểm citation P/R, độ đúng con số, tỷ lệ từ chối trên dev với prompt riêng; nếu giữ bản mặc định thì ba model dùng
  chung prompt và harness in cảnh báo.
- Layer 2 (prompt injection) đã có trong cả 6 tệp — phải xong trước khi đóng băng mã băm (ticket 12).
